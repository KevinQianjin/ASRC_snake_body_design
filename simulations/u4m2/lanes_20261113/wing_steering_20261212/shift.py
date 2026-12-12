"""Small world-yaw and translation trials preserving gravity in the rod axes."""

import argparse
from collections import Counter
from types import SimpleNamespace
from scipy.stats import qmc
from scipy.spatial.transform import Rotation
from setup_study import J, np, scene, save
from common import ev
from steer import InspectionPlant, HEAD_COM_MM, FixedWinch, NativeClearance, FAILURES
from rod_catalog import equilibrium
from aim_windows import optical, box_clear
from native_clearance import centerline_segments, for_rims
from active_motion import Rejected


def trial(w, ports, t, plant, f, tag, power, labels, reserve):
    data = dict(np.load(f))
    b = data["base"]
    plant.orient(b)
    cmd = FixedWinch(plant).drive.inverse(data["z"], data["tension"].reshape(3, 4))
    pose, why = equilibrium(plant, data["z"], cmd)
    if pose is None:
        return []
    g = ports[str(data["port"])]
    nodes = pose["nodes"] @ b.T + data["root"]
    F = b @ pose["frames"][-1]
    target = t[str(data["id"])]
    ctr = np.asarray(target["center_mm"])
    u = qmc.Sobol(4, scramble=True, seed=300 + target["owner"]).random_base2(power) - 0.5
    u = np.vstack((np.zeros((1, 4)), u * 0.22, u)) * [6.0, 8.0, 8.0, 8.0]
    rot = Rotation.from_euler("y", u[:, :1], degrees=True).as_matrix()
    frames = rot @ F
    heads = ctr + rot @ (nodes[-1] - ctr) + u[:, 1:]
    count = Counter(placements=len(rot))
    ok, coil = optical(w, g.probe, target["owner"], heads, frames, count)
    mask = np.all((w.low_tri < ctr + 180) & (w.high_tri > ctr - 180), axis=1)
    proxy = SimpleNamespace(**{key: getattr(w, key)[mask] for key in ("tri", "low_tri", "high_tri")})
    winners = []
    for i in ok:
        if not box_clear(proxy, g.probe, heads[i], frames[i], np.zeros(3), 5.42):
            continue
        count["box"] += 1
        loc = (nodes - nodes[-1]) @ rot[i].T + heads[i]
        new = rot[i] @ b
        support = loc[0] - 1020.0 * new[:, 0]
        if new[:, 0] @ g.normal >= 0 or support @ g.normal < g.x + 5.0:
            continue
        if for_rims(g, centerline_segments(loc), 31.5) < 5.4:
            continue
        if for_rims(g, np.array([[support, loc[0]]]), 20.0) < 5.4:
            continue
        count["rims"] += 1
        guard = NativeClearance(g, new[:, 0], support)
        try:
            gaps = guard.static(w, loc, frames[i])
            if min(gaps) < reserve:
                raise Rejected("low reserve")
            ev(w, g, target, loc, frames[i])
        except FAILURES as exc:
            count[str(exc)] += 1
            continue
        winners.append((min(gaps) + 0.05 * sum(np.minimum(gaps, 10.0)), int(i), list(gaps)))
        if len(winners) >= 18:
            break
    print(f.stem, dict(count), len(winners))
    results = []
    for score, i, gaps in sorted(winners, reverse=True)[:labels]:
        new = rot[i] @ b
        ns = (nodes - nodes[-1]) @ rot[i].T + heads[i]
        name = f.stem + "_" + tag + "_" + str(i)
        np.testing.assert_allclose(b[1], new[1], atol=1.0e-12, rtol=0.0)
        np.savez_compressed(
            J / "holds" / (name + ".npz"), **pose, base=new, root=ns[0], port=g.label, id=target["id"]
        )
        print("FOUND", name, gaps)
        results.append(dict(name=name, settings=u[i].tolist(), gaps_mm=gaps))
    save(
        J / "shifts" / (f.stem + "_" + tag + ".json"),
        dict(
            id=target["id"],
            source=f.stem,
            static_reserve_mm=reserve,
            counts=dict(count),
            winners=results,
        ),
    )
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("patterns", nargs="+")
    p.add_argument("--tag", default="trim")
    p.add_argument("--reserve", type=float, default=5.34)
    p.add_argument("--limit", type=int, default=2)
    p.add_argument("--power", type=int, default=10)
    args = p.parse_args()
    w, g, t = scene()
    plant = InspectionPlant(HEAD_COM_MM)
    for name in args.patterns:
        for f in sorted((J / "leads").glob(name + ".npz"), reverse=True)[: args.limit]:
            if trial(w, g, t, plant, f, args.tag, args.power, 1, args.reserve):
                break
