"""Add the oriented probe to the backward path search, not the verifier."""

from setup_study import J, scene, np, save
from steer import limiting_faces
from retrieval import constraints, corners, FAILURES
from unittest.mock import patch
import retrieval
import argparse


def box_terms(w, g, points, dr, m6, dm6, cushion):
    C, need = constraints(w, g, points, dr, m6, dm6, cushion)
    K = np.linalg.pinv(corners(g.probe, np.zeros(3), np.eye(3)))
    F = (K @ (points[50:58] - points[49])).T
    np.testing.assert_allclose(F.T @ F, np.eye(3), atol=1.0e-7)
    dFt = np.einsum("ij,jka->ika", K, dr[50:58] - dr[49])
    h = points[49]
    n, p, gaps = limiting_faces(w, g, h, F)
    if len(gaps):
        jac = np.einsum("nl,lka,nk->na", n, dFt, p - h) - (n @ F.T) @ dr[49]
        C = np.vstack((C[:-1], 3.0 * jac, C[-1:]))
        need = np.r_[need[:-1], 3.0 * (6.45 - gaps), need[-1]]
    return C, need


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--tag", default="box")
    ap.add_argument("--horizon", type=float, default=480.0)
    ap.add_argument("--weight", type=float, default=1.25)
    ap.add_argument("--retreat", type=float, default=11.0)
    ap.add_argument("--limit", type=int, default=34)
    ap.add_argument("--wall", type=float, default=1.0)
    ap.add_argument("--bend", type=float, default=22.0)
    ap.add_argument("--resume")
    args = ap.parse_args()
    w, ports, t = scene()
    with patch.object(retrieval, "constraints", box_terms):
        for name in args.names:
            data = dict(np.load(J / "holds" / (name + ".npz")))
            goal = name + "_" + args.tag
            try:
                retrieval.walk(
                    w,
                    ports[str(data["port"])],
                    t[str(data["id"])],
                    data["base"],
                    data["root"],
                    data,
                    goal,
                    limit=args.limit,
                    base_step=2.0,
                    clear=8.0,
                    refresh=1,
                    retreat=args.retreat,
                    horizon=args.horizon,
                    feed_weight=args.weight,
                    bend_weight=args.bend,
                    wall_weight=args.wall,
                    locked=True,
                    resume=args.resume,
                )
            except FAILURES as e:
                save(J / "failures" / (goal + ".json"), dict(name=goal, reason=str(e)))
                print(goal, e)
