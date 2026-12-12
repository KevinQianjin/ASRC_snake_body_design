"""Screen small fixture changes around an optically feasible withdrawal."""

import argparse
from collections import Counter
from types import SimpleNamespace
from scipy.stats import qmc
from scipy.spatial.transform import Rotation
from setup_study import J, np, scene, save
from common import ev
from steer import InspectionPlant, HEAD_COM_MM, NativeClearance, FAILURES
from rod_catalog import make_record
from aim_windows import optical, box_clear
from native_clearance import centerline_segments, for_rims
from retrieval import rankfeed, corners
from active_motion import Rejected


def trim(w, g, t, d, label, power, limit):
    base = d["base"]
    axis = base[:, 0]
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(base)
    shapes = [make_record(plant, z) for z in d["z"]]
    ns = np.array([x[0] for x in shapes]) @ base.T + d["root"][:, None]
    F = base @ np.array([x[1][-1] for x in shapes])
    goal = np.array(t["center_mm"])
    shift = goal - np.array(
        w.records[next(i for i, row in enumerate(w.records) if row["id"] == str(d["id"]))]["center_mm"]
    )
    seq = qmc.Sobol(4, scramble=True, seed=1000 + t["owner"]).random_base2(power) - 0.5
    u = np.vstack((np.zeros((1, 4)), seq * 0.09, seq * 0.27, seq)) * [8.0, 6.0, 6.0, 6.0]
    rot = Rotation.from_euler("y", u[:, :1], degrees=True).as_matrix()
    frames = rot @ F[0]
    heads = goal + rot @ (ns[0, 49] + shift - goal) + u[:, 1:]
    count = Counter(placements=len(rot))
    ok, coil = optical(w, g.probe, t["owner"], heads, frames, count)
    mask = np.all((w.low_tri < goal + 180) & (w.high_tri > goal - 180), axis=1)
    proxy = SimpleNamespace(**{key: getattr(w, key)[mask] for key in ("tri", "low_tri", "high_tri")})
    short = []
    for i in ok:
        if not box_clear(proxy, g.probe, heads[i], frames[i], np.zeros(3), 5.295):
            continue
        count["box"] += 1
        a = rot[i] @ axis
        loc = (ns - ns[0, 49]) @ rot[i].T + heads[i]
        rear = loc[0, 0] - 1020.0 * a
        if rear @ g.normal < g.x + 5.0:
            continue
        if for_rims(g, centerline_segments(loc[0]), 31.5) < 5.35:
            continue
        if for_rims(g, np.array([[rear, loc[0, 0]]]), 20.0) < 5.35:
            continue
        count["cap"] += 1
        end = loc[-1]
        travel = (g.x + 115.0 - min(end @ g.normal)) / (-a @ g.normal)
        free = for_rims(g, centerline_segments(end, -travel * a), 31.5)
        if free < 5.0:
            continue
        count["rim"] += 1
        short.append((free, int(i)))
    options = []
    for free, i in sorted(short, reverse=True)[:150]:
        v = rot[i] @ base
        loc = (ns - ns[0, 49]) @ rot[i].T + heads[i]
        support = loc[0, 0] - 1020.0 * v[:, 0]
        guard = NativeClearance(g, v[:, 0], support)
        fr = rot[i] @ F
        try:
            gap = guard.static(w, loc[0], fr[0])
            if min(gap) < 5.27:
                raise Rejected("reserve")
            ev(w, g, t, loc[0], fr[0])
            p = dict(points=np.vstack((loc[-1], corners(g.probe, loc[-1, -1], fr[-1]))), frame=fr[-1])
            ok, pair, why = rankfeed(w, guard, p)
            if not ok:
                raise Rejected(why)
            gaps = [guard.static(w, y, f) for y, f in zip(loc, fr)]
            if np.min(gaps) < 5.23:
                raise Rejected("motion reserve")
        except FAILURES as e:
            count[str(e)] += 1
            continue
        name = label + "_" + str(len(options))
        out = dict(d, id=t["id"], base=v, support=support, root=loc[:, 0])
        np.savez_compressed(J / "proposals" / (name + ".npz"), **out)
        options.append(dict(name=name, settings=u[i].tolist(), margins_mm=gap, feed_mm=pair))
        print("FOUND", name, gap, pair)
        if len(options) >= limit:
            break
    print(label, dict(count))
    save(J / "trims" / (label + ".json"), dict(id=t["id"], counts=dict(count), options=options))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("requests", nargs="+")
    p.add_argument("--power", type=int, default=10)
    p.add_argument("--limit", type=int, default=2)
    args = p.parse_args()
    w, ports, t = scene()
    for s in args.requests:
        name, goals = s.split("=")
        d = dict(np.load(J / "proposals" / (name + ".npz")))
        for i in goals.split(","):
            trim(w, ports[str(d["port"])], t[i], d, i + "_trim_" + name, args.power, args.limit)
