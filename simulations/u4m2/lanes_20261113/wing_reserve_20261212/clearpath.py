"""Construct segments between views and certify with the original bay sweep."""

from pathcheck import *
from guards import body, probe
from tour import cycle, closure
from itertools import combinations
from scipy.sparse.csgraph import connected_components


def evaluate(G, s, v, res=1.0, buf=1.0):
    t = qs(s, v)
    p = np.vstack([t[0][1:], t[1]])
    dp = np.zeros((58, 3, 4))
    dp[:, :, :3] = np.eye(3)
    dp[:, :, 3] = shape_rotation(p - v[:3])
    a, u = body(G, p, dp, res, buf)
    b, w = probe(G, p, dp, res, buf)
    return (
        np.vstack((a, b)),
        np.r_[u, w],
        np.array([u.min(initial=buf), w.min(initial=buf)]) + res,
    )


SCALE = np.array([1.0, 1.0, 1.0, 0.01])


def open_space(G, s, a, spare=0.5, goal=None, steps=7, verbose=0, penalty=80.0):
    bound = np.array([4.0, 3.0, 4.0, 2.0])
    W = np.diag([0.9, 1.0, 1.0, 3.0])
    q = a.copy()
    best = None
    if goal is None:
        goal = a
    for it in range(steps):
        jac, r, gap = evaluate(G, s, q, res=spare, buf=2.0)
        d = (q - goal) / SCALE
        value = np.linalg.norm(W @ d) + penalty * np.linalg.norm(
            np.minimum(0.0, gap - spare)
        )
        if verbose:
            print(" step", it, "err", round(value, 3), "gap", gap.round(4), q.round(4))
        if best is None or value < best[0]:
            best = value, q, gap
        if np.all(gap >= spare - 0.001):
            break
        inc = bounded_fit(W, W @ d, -bound, bound, jac, -r, loss=penalty)
        if np.linalg.norm(inc) < 0.00025:
            break
        q = q + inc * SCALE
    return best[1:]


def trial(env, label):
    s, q, meta, d = load_pass(env, label)
    print(label)
    for k, v in q.items():
        sol, gap = open_space(env.G, s, v, 1.0, verbose=0)
        print(
            k,
            gap.round(4),
            (sol - v).round(4),
            "reachable",
            env.G.proof(s, [v, sol])[0],
        )


if __name__ == "__main__":
    env = Scene()
    for label in sys.argv[1:]:
        trial(env, label)
