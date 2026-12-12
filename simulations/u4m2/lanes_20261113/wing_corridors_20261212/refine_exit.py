"""Exploratory continuation using a 32-subdivision bound and a moving window.

Only a later bidirectional check of the assembled motion can award credit.
"""

from restore import scene, J, np, save
from transit import centre, box_terms, nearest, FAILURES
from unittest.mock import patch
import retrieval
import argparse


def bound(w, g, p, dr, m6, dm, cushion):
    A, b = box_terms(w, g, p, dr, m6, dm, 5.63)
    nodes = p[:50]
    v = np.diff(nodes, axis=0)
    length = np.linalg.norm(v, axis=1)
    near = w.point_gap(nodes[:-1] + v * 0.5) - 32.0 - length * 0.5 < 15.0
    u = np.linspace(0.0, 1.0, 33)[None, :, None]
    batch = nodes[:-1][near, None] + v[near, None] * u
    val, n = nearest(w, batch.reshape(-1, 3))
    val = val.reshape(-1, 33)
    ix = val.argmin(axis=1)
    kk = np.arange(len(ix))
    d = dr[:50]
    dd = np.diff(d, axis=0)[near]
    jac = d[:-1][near] + (ix / 32.0)[:, None, None] * dd
    dL = ((v[near] / length[near, None])[:, None, :] @ dd)[:, 0]
    L = (n.reshape(-1, 33, 3)[kk, ix, None] @ jac)[:, 0] - dL / 64.0
    gap = val[kk, ix] - 32.0 - length[near] / 64.0
    return np.vstack((0.16 * A[:-1], 2.5 * L, A[-1:])), np.r_[0.16 * b[:-1], 2.5 * (5.9 - gap), b[-1]]


def advance(f, H, Jf, p, dr, limit, B, err, C, needs, retreat, weight):
    # Keeping the initial force set can be better than immediately bending
    # at a narrow bore. Reduce an impossible pull on distant body sections.
    result = original(f, H, Jf, p, dr, limit, B * 0.3, err * 0.3, C, needs, retreat, weight)
    if np.max(abs(result)) < 0.01:
        result = np.r_[np.zeros(12), -retreat / 3]
    return result


original = retrieval.solve_step
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="+")
    parser.add_argument("--limit", type=int, default=54)
    args = parser.parse_args()
    w, gs, t = scene()
    (J / "refinements").mkdir(exist_ok=True)
    for trial in args.names:
        d = dict(np.load(J / "proposals" / ("partial_" + trial + ".npz")))
        i = str(d["id"])
        g = gs[str(d["port"])]
        key = trial + "_dense"
        q = {k: d[k][0] for k in ("z", "tension")}
        try:
            with (
                patch.object(retrieval, "constraints", bound),
                patch.object(retrieval, "align_circle", centre),
                patch.object(retrieval, "solve_step", advance),
            ):
                retrieval.walk(
                    w,
                    g,
                    t[i],
                    d["base"],
                    d["root"][0],
                    q,
                    key,
                    limit=args.limit,
                    base_step=1.95,
                    retreat=17.0,
                    clear=7.8,
                    support=d["support"],
                    refresh=3,
                    horizon=145.0,
                    feed_weight=3.5,
                    bend_weight=34.0,
                    wall_weight=1.0,
                    circle=True,
                    refined=True,
                    locked=True,
                    resume=trial,
                )
            (J / "logs" / (key + ".json")).replace(J / "refinements" / (key + ".json"))
        except FAILURES as e:
            save(
                J / "refinements" / (key + ".json"), dict(id=i, label=key, port=g.label, status=str(e))
            )
            print(key, e)
