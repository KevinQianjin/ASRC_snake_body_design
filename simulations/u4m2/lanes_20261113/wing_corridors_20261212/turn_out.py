"""Use the probe axis as an additional objective near the final circular bore."""

import sys
from unittest.mock import patch
from restore import J, scene, np, save
from refine_exit import bound, advance, centre
from retrieval import FAILURES
import retrieval


def aim(g, p, dr, a, horizon):
    A, err = centre(g, p, dr, a, horizon)
    r = g.inner_rims[-1]
    v = a @ r.basis
    Q = r.basis[:, 1:].T - np.outer(v[1:] / v[0], r.normal)
    # The mean corner is halfway from the probe mount to its face.
    pos = np.array([p[49], 2 * p[50:58].mean(axis=0) - p[49]])
    dp = np.array([dr[49], 2 * dr[50:58].mean(axis=0) - dr[49]])
    gap = pos @ Q.T - r.center[1:] + r.x * v[1:] / v[0]
    offset = np.sign(gap) * np.maximum(abs(gap) - np.array([[1.2], [8.0]]), 0.0)
    B = (Q @ dp).reshape(-1, 13)
    loss = np.clip(offset.ravel(), -18.0, 18.0)
    return np.vstack((A, 3.2 * B, -3.2 * B)), np.r_[err, 3.2 * loss, -3.2 * loss]


def steer(w, g, p, dr, m, dm, cushion):
    C, n = bound(w, g, p, dr, m, dm, cushion)
    return np.vstack((C[:-1], -3.0 * dm, C[-1])), np.r_[n[:-1], 3.0 * (m - 24.8), n[-1]]


if __name__ == "__main__":
    w, gs, t = scene()
    for trial in sys.argv[1:]:
        d = dict(np.load(J / "proposals" / ("partial_" + trial + ".npz")))
        i = str(d["id"])
        g = gs[str(d["port"])]
        name = trial + "_tip"
        with (
            patch.object(retrieval, "solve_step", advance),
            patch.object(retrieval, "align_circle", aim),
            patch.object(retrieval, "constraints", steer),
        ):
            try:
                retrieval.walk(
                    w,
                    g,
                    t[i],
                    d["base"],
                    d["root"][0],
                    {k: d[k][0] for k in ["z", "tension"]},
                    name,
                    support=d["support"],
                    limit=45,
                    base_step=1.4,
                    retreat=9.0,
                    refresh=1,
                    clear=7.8,
                    horizon=190.0,
                    feed_weight=2.0,
                    bend_weight=48.0,
                    wall_weight=1.0,
                    circle=True,
                    refined=True,
                    locked=True,
                    resume=trial,
                )
                (J / "logs" / (name + ".json")).replace(J / "refinements" / (name + ".json"))
            except FAILURES as e:
                save(
                    J / "refinements" / (name + ".json"),
                    dict(id=i, label=name, port=g.label, status=str(e)),
                )
                print(name, e)
