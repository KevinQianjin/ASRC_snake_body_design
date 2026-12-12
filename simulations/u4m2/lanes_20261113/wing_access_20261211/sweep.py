"""Search every open target across the three actual access ports.

Rotations about world +Y and reflections in a vertical plane preserve gravity.
A placement still has to pass owner, finite wall, support and independent motion
checks. The broad screen uses an optimistic rectangular opening, only to reject.
"""

import json
import numpy as np
from common import J, loaded, prior, scene
from active_motion import Rejected
from aim_windows import optical
from aperture_motion import corners
from collections import Counter
from native_clearance import centerline_segments, for_rims
from place_routes import FAILURES
from port_study import NativeClearance, digest, read_gz, save
from retrieval import IDS, rankfeed
from scipy.spatial.transform import Rotation
from scipy.stats import qmc
from numba import njit
from aim_windows import COSINE, box_clear
from types import SimpleNamespace
from native_clearance import REAR_RADIUS_MM
import argparse


@njit(cache=True)
def planes(nodes, indices, bases, heads, normal, basis, bounds, sections):
    out = np.full(len(indices), -1.0e4)
    for i in range(len(indices)):
        b = bases[i]
        m = indices[i]
        n = nodes[m]
        axis = b[:, 0]
        if axis[0] * normal[0] + axis[1] * normal[1] + axis[2] * normal[2] >= -0.01:
            continue
        # Test rear support and all body crossings in gate coordinates.
        u = basis.T @ b
        h = basis.T @ heads[i] - u @ n[-1]
        a = h - u[:, 0] * 1020.0
        if a[0] <= sections[0] + 5.0:
            continue
        gap = 1000.0
        for k in range(len(n)):
            y = h + u @ n[k]
            r = 20.0 if k == 0 else 31.5
            for j in range(len(sections)):
                if (a[0] - sections[j]) * (y[0] - sections[j]) > 0.0:
                    continue
                f = (sections[j] - a[0]) / (y[0] - a[0] + 1.0e-30)
                for l in range(2):
                    c = a[l + 1] + (y[l + 1] - a[l + 1]) * f
                    gap = min(gap, c - bounds[j, 0, l] - r - 0.5, bounds[j, 1, l] - c - r - 0.5)
            a = y
            if gap < 0.0:
                break
        out[i] = gap
    return out


def offers(w, old):
    # Retain a deterministic provenance key for every shape.
    def sources():
        for fn in ("studies/gravity/exact_states.npz", "inputs/loaded-catalogue.npz"):
            raw = dict(np.load(J / "prev" / fn))
            for k in range(len(raw["z"])):
                yield (
                    fn + ":" + str(k),
                    raw["root_frame"][k],
                    raw["nodes"][k],
                    raw["frames"][k, -1],
                    raw["z"][k],
                    raw["tension"][k].ravel(),
                )
        for i in IDS:
            d, s, b, x = loaded(i)
            yield i, b, s["nodes"], s["frames"][-1], s["z"], s["tension"].ravel()
        for i, p in sorted(old.items()):
            b = np.array(p["root_frame"])
            for j, e in enumerate(p["steering"]):
                k = e["knots"][-1]
                yield (
                    i + ":" + str(j),
                    b,
                    (np.array(k["nodes_mm"]) - k["root_mm"]) @ b,
                    b.T @ k["head_frame"],
                    np.array(k["z"]),
                    np.array(k["tensions_N"]),
                )

    seen = set()
    for source, b, n, F, z, f in sources():
        for s in [1, -1]:
            mirror = np.diag([1.0, 1.0, s])
            basis = mirror @ b @ mirror
            nodes = n @ mirror
            frame = mirror @ F @ mirror
            key = tuple(np.round(np.r_[basis[1] * 50, nodes[::8].ravel() / 2.0, frame.ravel() * 55]))
            if key in seen:
                continue
            seen.add(key)
            yield (
                source + ("" if s > 0 else ":reflect"),
                basis,
                nodes,
                frame,
                z if s > 0 else (z.reshape(-1, 4) * [-1.0, 1.0, -1.0, 1.0]).ravel(),
                f if s > 0 else f.reshape(3, 4)[:, [0, 3, 2, 1]].ravel(),
            )


def archive(w):
    old = prior()
    for key in ["A3-001_fresh", "A2-007_initial_s"]:
        item = read_gz(J / "receipts" / (key + ".json.gz"))[0]
        assert json.loads((J / "verified" / (key + ".json")).read_text())["trace_sha256"] == digest(
            item["trace"]
        )
        old[item["trace"]["target_id"]] = item["trace"]
    out = {
        k: np.ascontiguousarray(v)
        for k, v in zip(("source", "base", "nodes", "frame", "z", "tension"), zip(*offers(w, old)))
    }
    print("distinct gravity-equivalent templates", len(out["source"]))
    np.savez_compressed(J / "search_bank.npz", **out)
    return old, out


def place(w, ports, t, bank, power=7, limit=70):
    head_forward = (bank["base"] @ bank["frame"])[:, :, 0]
    heading = np.arctan2(head_forward[:, 2], head_forward[:, 0])
    normal = -np.array(t["normal"])
    yaw = np.arctan2(normal[2], normal[0]) - heading
    sample = qmc.Sobol(4, scramble=True, seed=1083 + t["owner"]).random_base2(power)
    sample = np.vstack(([0.5, 0.5, 0.5, 0.5], sample))
    span = np.maximum(
        0.0,
        np.minimum(
            1.0,
            (COSINE - 0.035 - normal[1] * head_forward[:, 1])
            / np.maximum(
                1.0e-9, np.linalg.norm(normal[[0, 2]]) * np.linalg.norm(head_forward[:, [0, 2]], axis=1)
            ),
        ),
    )
    valid = np.flatnonzero(span < 1.0)
    angles = yaw[valid, None] + np.arccos(span[valid, None]) * (2.0 * sample[:, 0] - 1.0)
    indices = np.repeat(valid, len(sample))
    rot = Rotation.from_euler("y", -angles.reshape(-1, 1)).as_matrix()
    b = rot @ bank["base"][indices]
    f = b @ bank["frame"][indices]
    uv = (sample - 0.5) * [1.0, 21.0, 13.0, 18.0] + [0.0, 81.0, 0.0, 0.0]
    heads = np.asarray(t["center_mm"]) - (f @ np.tile(uv[:, 1:, None], (len(valid), 1, 1)))[:, :, 0]
    result = []
    # A 220 mm local AABB contains the entire candidate camera housing and
    # its clearance reserve for every sampled sensor offset.
    keep = np.all(
        (w.low_tri <= np.array(t["center_mm"]) + 220.0)
        & (w.high_tri >= np.array(t["center_mm"]) - 220.0),
        axis=1,
    )
    proxy = SimpleNamespace(**{k: getattr(w, k)[keep] for k in ("tri", "low_tri", "high_tri")})
    for label, gate in ports.items():
        rims = [gate, *gate.inner_rims]
        approx = planes(
            bank["nodes"],
            indices,
            b,
            heads,
            gate.normal,
            gate.basis,
            np.array([r.bounds for r in rims]),
            np.array([r.x for r in rims]),
        )
        test = np.flatnonzero(approx > 0.0)
        counts = Counter(
            placed=len(indices),
            coarse_at_63=int(sum(approx >= 5.0)),
            optimistic_at_58=int(sum(approx >= 2.5)),
        )
        found = []
        best = None
        if len(test):
            # Limit the size of each ray bundle and keep a deterministic search order.
            for a in range(0, len(test), 8000):
                batch = test[a : a + 8000]
                hits, coils = optical(w, gate.probe, t["owner"], heads[batch], f[batch], counts)
                for index, coil in zip(batch[hits], coils):
                    if not gate.keeps_inboard(heads[index], f[index]):
                        continue
                    j = indices[index]
                    base = b[index]
                    nodes = bank["nodes"][j] @ base.T
                    ns = nodes + heads[index] - nodes[-1]
                    supp = ns[0] - 1020.0 * base[:, 0]
                    rear = for_rims(gate, np.array([[supp, ns[0]]]), REAR_RADIUS_MM)
                    if rear < 5.25:
                        counts["rear_rim"] += 1
                        continue
                    rim = for_rims(gate, centerline_segments(ns), 31.5)
                    if best is None or best["gap_mm"] < rim:
                        best = dict(
                            gap_mm=float(rim),
                            source=str(bank["source"][j]),
                            index=int(j),
                            base=base.tolist(),
                            root=ns[0].tolist(),
                        )
                    if rim < 5.3:
                        counts["body_rim"] += 1
                        continue
                    if power > 7 and not box_clear(
                        proxy, gate.probe, heads[index], f[index], np.zeros(3), reserve=5.35
                    ):
                        counts["probe_shortlist"] += 1
                        continue
                    found.append((min(rear, rim), int(index), coil))
        accepted = []
        seen = set()
        for _, idx, coil in sorted(found, key=lambda e: -e[0]):
            j = indices[idx]
            base = b[idx]
            nodes = bank["nodes"][j] @ base.T
            ns = nodes + heads[idx] - nodes[-1]
            support = ns[0] - 1020.0 * base[:, 0]
            key = (j, tuple(np.rint(heads[idx] / 3.0)))
            if key in seen:
                continue
            seen.add(key)
            guard = NativeClearance(gate, base[:, 0], support)
            if len(seen) > limit:
                break
            counts["static_tests"] += 1
            try:
                gap = guard.static(w, ns, f[idx])
                if min(gap) < 5.35:
                    raise Rejected("reserve")
            except FAILURES as e:
                counts[str(e)] += 1
                continue
            p = dict(points=np.vstack((ns, corners(gate.probe, ns[-1], f[idx]))), frame=f[idx])
            success, pair, why = rankfeed(w, guard, p)
            accepted.append(
                dict(
                    index=int(j),
                    source=str(bank["source"][j]),
                    base=base.tolist(),
                    root=ns[0].tolist(),
                    gaps_mm=list(gap),
                    entry=success,
                    entry_gaps_mm=pair,
                    entry_issue=why,
                    coil_mm=coil.tolist(),
                )
            )
            if len(accepted) >= 8:
                break
        result.append(
            dict(id=t["id"], port=label, counts=dict(counts), best_rim=best, static_candidates=accepted)
        )
    return result


def run():
    args = argparse.ArgumentParser()
    args.add_argument("--power", type=int, default=7)
    args.add_argument("--only", nargs="*")
    opt = args.parse_args()
    w, ports, t = scene()
    old, bank = archive(w)
    ids = opt.only or sorted(
        set(t) - set(old),
        key=lambda i: (
            i
            not in (
                "A1-040",
                "A1-024",
                "A1-003",
                "A1-076",
                "A2-015",
                "A3-022",
                "A1-045",
                "A2-004",
                "A2-008",
            ),
            i,
        ),
    )
    for i in ids:
        rows = place(w, ports, t[i], bank, opt.power, 260 if opt.power > 7 else 70)
        save(J / ("screens" if opt.power == 7 else "dense") / (i + ".json"), rows)
        print(
            i,
            [
                (
                    r["port"],
                    r["counts"].get("all_five_native_owner_passes", 0),
                    len(r["static_candidates"]),
                )
                for r in rows
            ],
        )


if __name__ == "__main__":
    run()
