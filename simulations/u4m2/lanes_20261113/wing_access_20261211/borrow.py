"""Transfer a whole backward path by yaw and offset, then re-test native panels."""

import argparse
import numpy as np
from common import J, scene
from active_motion import Rejected
from aim_windows import optical
from aperture_motion import corners
from collections import Counter
from native_clearance import centerline_segments, chords, for_rims
from place_routes import FAILURES
from port_study import NativeClearance, save
from retrieval import rankfeed
from rod_catalog import HEAD_COM_MM, InspectionPlant, make_record
from scipy.spatial.transform import Rotation
from scipy.stats import qmc
from aim_windows import box_clear
from types import SimpleNamespace


def check_windows(w, gate, t, name, power, stop, limit=3):
    path = dict(np.load(J / "proposals" / (name + ".npz")))
    src = w.records[next(j for j, r in enumerate(w.records) if r["id"] == str(path["id"]))]
    v = path["base"]
    n = len(path["z"])
    upto = n - 1 if stop < 0 else min(n - 1, stop)
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(v)
    nodes = []
    frames = []
    for k in range(upto + 1):
        ns, fr, b, _ = make_record(plant, path["z"][k])
        nodes.append(ns @ v.T + path["root"][k])
        frames.append(v @ fr[-1])
    nodes = np.array(nodes)
    frames = np.array(frames)
    heads0 = nodes[0, -1]
    origin = np.array(src["center_mm"])
    center = np.array(t["center_mm"])
    u = qmc.Sobol(4, scramble=True, seed=900 + t["owner"]).random_base2(power)
    u = np.vstack((np.zeros((1, 4)), 0.32 * (u[: len(u) // 4] - 0.5), u - 0.5))
    draws = u * [32.0, 19.0, 15.0, 19.0]
    rot = Rotation.from_euler("y", -draws[:, :1], degrees=True).as_matrix()
    F = rot @ frames[0]
    heads = center + rot @ (heads0 - origin) + (F @ draws[:, 1:, None])[:, :, 0]
    shift = heads - rot @ heads0
    base = rot @ v
    flags = Counter()
    flags["placements"] = len(u)
    ok, coils = optical(w, gate.probe, t["owner"], heads, F, flags)
    screen = np.all((w.low_tri <= center + 220.0) & (w.high_tri >= center - 220.0), axis=1)
    proxy = SimpleNamespace(**{k: getattr(w, k)[screen] for k in ("tri", "low_tri", "high_tri")})
    promising = []
    for i in ok:
        if not box_clear(proxy, gate.probe, heads[i], F[i], np.zeros(3), 5.38):
            continue
        flags["guarded_capture"] += 1
        b = base[i]
        a = b[:, 0]
        ns = nodes @ rot[i].T + shift[i]
        if a @ gate.normal >= 0.0:
            continue
        rear = ns[0, 0] - 1020.0 * a
        if rear @ gate.normal <= gate.x + 5.0:
            continue
        if for_rims(gate, centerline_segments(ns[0]), 31.5) < 5.45:
            continue
        flags["capture_rim"] += 1
        fr = rot[i] @ frames[upto]
        shell = corners(gate.probe, ns[upto, -1], fr)
        rate = -a @ gate.normal
        dist = max(
            1.0,
            (gate.x + 30.0 - min((ns[upto] @ gate.normal).min() - 31.5, (shell @ gate.normal).min()))
            / rate,
        )
        entry_gap = for_rims(gate, centerline_segments(ns[upto], -dist * a), 31.5)
        if entry_gap < 5.0:
            continue
        flags["body_sweep_rim"] += 1
        head_gap = for_rims(gate, chords(np.vstack((shell, shell - dist * a))), 0.0)
        if head_gap < 5.0:
            continue
        flags["head_sweep_rim"] += 1
        # Quick conservative filter on actual body samples for a placement score.
        near = ns[:: max(1, upto // 5)].reshape(-1, 3)
        inside = np.all((near >= w.bounds[0] - 55.0) & (near <= w.bounds[1] + 55.0), axis=1)
        gap = float(w.point_gap(near[inside]).min() - 33.4)
        if gap < 5.25:
            continue
        flags["body_points"] += 1
        promising.append((min(entry_gap, head_gap, gap) + 0.02 * entry_gap + 0.12 * gap, int(i)))
    results = []
    for score, i in sorted(promising, reverse=True)[:120]:
        a = base[i, :, 0]
        ns = nodes @ rot[i].T + shift[i]
        fr = rot[i] @ frames
        support = ns[0, 0] - 1020.0 * a
        guard = NativeClearance(gate, a, support)
        try:
            rg = guard.static(w, ns[0], fr[0])
            p = dict(points=np.vstack((ns[-1], corners(gate.probe, ns[-1, -1], fr[-1]))), frame=fr[-1])
            status, pair, why = rankfeed(w, guard, p)
            if not status:
                raise Rejected(why)
            gaps = [guard.static(w, ns[j], fr[j]) for j in range(1, upto + 1)]
            if min(np.vstack([rg, *gaps])[:, :2].ravel()) < 5.34:
                raise Rejected("small_reserve")
        except FAILURES as err:
            flags[str(err)] += 1
            continue
        results.append(
            dict(
                index=i,
                score=float(score),
                rotation=rot[i].tolist(),
                shift=shift[i].tolist(),
                count=upto + 1,
            )
        )
        if len(results) >= limit:
            break
    key = t["id"] + "_from_" + name + "_" + str(stop)
    print(key, dict(flags), len(results))
    save(
        J / "borrow" / (key + ".json"),
        dict(id=t["id"], source=name, counts=dict(flags), candidates=results),
    )
    for j, q in enumerate(results):
        out = {k: path[k][: upto + 1] for k in ("z", "depth", "rest", "tension")}
        i = q["index"]
        out.update(
            base=base[i],
            id=t["id"],
            port=gate.label,
            root=path["root"][: upto + 1] @ rot[i].T + shift[i],
            support=rot[i] @ path["support"] + shift[i],
        )
        np.savez_compressed(J / "proposals" / (key + "_" + str(j) + ".npz"), **out)
    return results


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("source")
    a.add_argument("targets", nargs="+")
    a.add_argument("--power", type=int, default=11)
    a.add_argument("--stop", type=int, default=-1)
    opt = a.parse_args()
    w, ports, targets = scene()
    for i in opt.targets:
        check_windows(w, ports["oval"], targets[i], opt.source, opt.power, opt.stop)
