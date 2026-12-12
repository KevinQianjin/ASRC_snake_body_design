"""Plan through tight openings with CAD clearance and a moving centreline objective.

The objective uses the same five-node segment bounds as the parent study.
It remains a search heuristic. Acceptance always uses the archived full verifier.
"""

from restore import J, scene, np, save
from exit_fit import box_terms
from retrieval import nearest, FAILURES
from unittest.mock import patch
import retrieval, argparse


def local_constraints(w, g, points, dr, m6, dm6, cushion):
    if g.label == "oval":
        return box_terms(w, g, points, dr, m6, dm6, cushion)
    a, need = box_terms(w, g, points, dr, m6, dm6, 5.52)
    n = points[:50]
    ds = dr[:50]
    step = np.diff(n, axis=0)
    grad = np.diff(ds, axis=0)
    length = np.linalg.norm(step, axis=1)
    dlen = ((step / length[:, None])[:, None, :] @ grad)[:, 0]
    fraction = np.linspace(0.0, 1.0, 5)[None, :, None]
    samples = n[:-1, None] + fraction * step[:, None]
    jac = ds[:-1, None] + fraction[..., None] * grad[:, None]
    dist, direction = nearest(w, samples.reshape(-1, 3))
    cell_gap = dist - 32.0 - np.repeat(length / 8.0, 5)
    active = cell_gap < 24.0
    J0 = (direction[:, None, :] @ jac.reshape(-1, 3, 13))[:, 0] - np.repeat(dlen / 8.0, 5, axis=0)
    # Reduce the effect of the older coarse objective at the bore.
    return np.vstack((0.22 * a[:-1], 2.8 * J0[active], a[-1:])), np.r_[
        0.22 * need[:-1], 2.8 * (5.68 - cell_gap[active]), need[-1]
    ]


def centre(g, points, dr, axis, horizon):
    ring = g.inner_rims[-1]
    ns = points[:50] @ ring.basis
    direction = axis @ ring.basis
    Q = ring.basis[:, 1:].T - np.outer(direction[1:] / direction[0], ring.normal)
    axial = (ns[:, 0] - ring.x) / direction[0]
    off = ns[:, 1:] - ring.center[1:] - axial[:, None] * direction[1:]
    # Blend current radial error, future approach to the aperture and probe alignment.
    weight = (
        6.0 * np.exp(-(((axial - 12) / 29) ** 2))
        + 0.65 * np.exp(-(((axial - 45) / horizon) ** 2))
        + 0.035
    )
    loss = np.clip(weight[:, None] * off, -16.0, 16.0)
    C = (weight[:, None, None] * (Q @ dr[:50])).reshape(-1, 13)
    return np.vstack((C, -C)), np.r_[loss.ravel(), -loss.ravel()]


def run(args):
    w, gates, targets = scene()
    for label in args.names:
        d = dict(np.load(J / "holds" / (label + ".npz")))
        gate = gates[str(d["port"])]
        x = d["root"]
        b = d["base"]
        support = x - args.length * b[:, 0]
        assert support @ gate.normal > gate.x + 5
        key = label + "_" + args.tag
        try:
            with (
                patch.object(retrieval, "constraints", local_constraints),
                patch.object(retrieval, "align_circle", centre),
            ):
                retrieval.walk(
                    w,
                    gate,
                    targets[str(d["id"])],
                    b,
                    x,
                    d,
                    key,
                    limit=args.limit,
                    base_step=args.step,
                    retreat=args.feed,
                    clear=7.8,
                    support=support,
                    refresh=args.refresh,
                    horizon=args.horizon,
                    feed_weight=args.weight,
                    bend_weight=args.bend,
                    wall_weight=args.wall,
                    circle=gate.label != "oval",
                    locked=True,
                    resume=args.resume,
                )
        except FAILURES as ex:
            print(key, str(ex))
            save(J / "failures" / (key + ".json"), dict(name=key, reason=str(ex)))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("names", nargs="+")
    p.add_argument("--tag", default="centred")
    p.add_argument("--length", type=float, default=770.0)
    p.add_argument("--step", type=float, default=2.0)
    p.add_argument("--limit", type=int, default=70)
    p.add_argument("--refresh", type=int, default=3)
    p.add_argument("--weight", type=float, default=3.0)
    p.add_argument("--bend", type=float, default=18.0)
    p.add_argument("--feed", type=float, default=14.0)
    p.add_argument("--wall", type=float, default=1.0)
    p.add_argument("--horizon", type=float, default=94.0)
    p.add_argument("--resume")
    run(p.parse_args())
