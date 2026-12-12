"""Resume the other five circular searches with exact rim gradients in the planner.

Retain the same hard static gate and the same 5.34 mm proposal reserve. These
trials have no route credit on their own. All files reference the parent
withdrawal and keep the unmodified camera pose and fixed gravity orientation.
"""

from restore import J, scene, np
from refine_exit import bound, advance, centre
from native_clearance import centerline_segments, for_rims, chords
from turn_out import aim
from unittest.mock import patch
from steer import limiting_faces
from retrieval import corners
import retrieval, sys


def rims(g, p):
    return np.array(
        [for_rims(g, centerline_segments(p[:50]), 31.5), for_rims(g, chords(p[50:58]), 0.0)]
    )


def gradient(w, g, p, dr, m, dm, cushion):
    C, n = bound(w, g, p, dr, m, dm, cushion)
    D = [C[:-1]]
    b = [n[:-1]]
    gap = rims(g, p)
    if min(gap) < 18.0:
        h = 1.0e-5
        slope = np.array(
            [(rims(g, p + h * col) - rims(g, p - h * col)) / (2 * h) for col in dr.transpose(2, 0, 1)]
        ).T
        D.append(6.0 * slope)
        b.append(6.0 * (5.86 - gap))
    K = np.linalg.pinv(corners(g.probe, np.zeros(3), np.eye(3)))
    F = (K @ (p[50:58] - p[49])).T
    u, points, margin = limiting_faces(w, g, p[49], F)
    if len(margin):
        dFt = np.einsum("ij,jka->ika", K, dr[50:58] - dr[49])
        jac = np.einsum("nl,lka,nk->na", u, dFt, points - p[49]) - (u @ F.T) @ dr[49]
        D.append(4.3 * jac)
        b.append(4.3 * (6.06 - margin))
    return np.vstack([*D, -1.9 * dm, C[-1]]), np.r_[np.concatenate(b), 1.9 * (m - 25.35), n[-1]]


def run(w, gates, targets, key, tag, limit):
    d = dict(np.load(J / "proposals" / ("partial_" + key + ".npz")))
    i = str(d["id"])
    g = gates[str(d["port"])]
    name = key + "_" + tag
    s = d["support"]
    align = aim if tag == "face" else centre
    with (
        patch.object(retrieval, "solve_step", advance),
        patch.object(retrieval, "constraints", gradient),
        patch.object(retrieval, "align_circle", align),
    ):
        r = retrieval.walk(
            w,
            g,
            targets[i],
            d["base"],
            d["root"][0],
            {k: d[k][0] for k in ("z", "tension")},
            name,
            support=s,
            limit=limit,
            base_step=1.45,
            retreat=10.5,
            refresh=1,
            clear=7.8,
            horizon=162.0,
            feed_weight=2.7,
            bend_weight=40.0,
            wall_weight=1.0,
            circle=True,
            refined=True,
            locked=True,
            resume=key,
        )
    (J / "logs" / (name + ".json")).replace(J / "refinements" / (name + ".json"))
    print("Finished", name, r["status"])


if __name__ == "__main__":
    w, g, t = scene()
    for key in sys.argv[3:]:
        run(w, g, t, key, sys.argv[1], int(sys.argv[2]))
