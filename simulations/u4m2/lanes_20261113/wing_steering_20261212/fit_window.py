"""Search the real fixture and camera jointly with full 500 g gravity.

The original planner uses x-y aperture offsets to propose support directions.
Here the proposals account for oblique incidence by checking the complete
line segment across each opening. Include oriented-box separation in the
linearized image loss. The original exact acceptance checks are unchanged.
"""

from setup_study import np, scene, J, save
from steer import limiting_faces, FAILURES, InspectionPlant, HEAD_COM_MM, local
from native_clearance import rim_distance
from free_pose import vision, shaft, solve_free
import free_pose
from unittest.mock import patch
import argparse


def fixture(g, ns, b, align=False):
    x = ns[0]
    a = b[:, 0]
    support = x - 1020.0 * a
    out = [support @ g.normal - g.x - 20.0, 120.0 * (-0.12 - a @ g.normal)]
    for r in [g, *g.inner_rims]:
        segment = np.ascontiguousarray(np.array([[support, x]]) @ r.basis)
        gap = rim_distance(segment, r.planes, r.x, 100.0)
        out.extend([gap - 28.3])
    if align:
        out.extend(shaft(g, ns, b, True)[-8:])
    return np.array(out)


def lens(w, g, t, F, h):
    base = vision(w, g, t, F, h)
    n, pts, gaps = limiting_faces(w, g, h, F)
    proj0 = (((pts - h) @ F) * n).sum(axis=1)

    def loss(R, q):
        optics = base(R, q)
        # A small proposal reserve leaves room for solver nonlinearity.
        optics[:20] += 0.53
        optics[-18:] += 0.4
        proxy = gaps - 5.82 + (((pts - q) @ R) * n).sum(axis=1) - proj0
        return np.r_[optics, proxy]

    return loss


def fit(w, g, t, plant, args, source, tag):
    d = dict(np.load(J / "proposals" / (source + ".npz")))
    b = d["base"]
    plant.orient(b)
    nodes, m, F = local(plant, d["z"][0], g)
    R = b @ F
    ctr = np.array(t["center_mm"])
    h = nodes[49] @ b.T + d["root"][0]
    seed = dict(root_frame=b, z=d["z"][0], tension=d["tension"][0])
    offset = (ctr - h) @ R
    row = R[1, 1:]
    side = np.sign((ctr - h)[1])
    ideal = ctr - R @ np.r_[82.0, np.array([6.6, 10.1]) * row * side]
    start = ctr - R @ np.clip(offset, [75.0, -7.0, -10.0], [86.0, 7.0, 10.0])
    cases = [("clip", start), ("ideal", ideal)]
    if args.as_is:
        cases = [("raw", h)]
    for key, y in cases:
        label = t["id"] + "_" + tag + "_" + key + "_" + source
        if (J / "free" / (label + ".json")).exists():
            continue
        print("start", label, "offset", np.round(offset, 2))
        try:
            result = solve_free(
                w, g, t, plant, seed, dict(frame=R, head_mm=y), label, rate=0.50, limit=18
            )
            if result["result"] == "loaded":
                break
        except FAILURES as e:
            save(
                J / "free" / (label + ".json"), dict(id=t["id"], name=label, port=g.label, result=str(e))
            )
            print(label, e)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pairs", nargs="+")
    ap.add_argument("--as-is", action="store_true")
    ap.add_argument("--tag", default="joint")
    args = ap.parse_args()
    w, ports, targets = scene()
    plant = InspectionPlant(HEAD_COM_MM)
    # Replace only the heuristic callbacks for this search. Keep evaluation
    # of optical hits, clearance and equilibrium in solve_free unchanged.
    with patch.object(free_pose, "vision", lens), patch.object(free_pose, "shaft", fixture):
        for pair in args.pairs:
            target, source = pair.split("=")
            fit(w, ports["oval"], targets[target], plant, args, source, args.tag)
