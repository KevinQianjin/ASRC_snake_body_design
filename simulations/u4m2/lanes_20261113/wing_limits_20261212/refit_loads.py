"""Rebuild each motion sample under force and rotation bounds; no force clipping of a saved state."""

from fit import *
from cast import dbl
from scipy.optimize import LinearConstraint
from scipy.linalg import cho_factor, cho_solve
from profiles import reflected
import argparse
from connect import qs, Q


def points(d):
    return d["root"][:, None, :] + d["nodes"] @ d["base"].T


def shapes(g, d):
    # Support carriages can translate transverse to the feed while the arm steers.
    a = make_shapes(g, d)
    b = d["base"][:, 0]
    for s in a:
        v = s[0][1] - s[0][0]
        s[0][0] = s[0][1] - b * (v @ b)
    return a


def flip(d):
    v = reflected(d)
    M = np.diag([1.0, 1.0, -1.0])
    v["nodes"] = v["nodes"] @ M
    v["frames"] = M @ v["frames"] @ M
    return v


def rebuild(plant, z, f, b, x):
    f = f.reshape(3, 4)
    plant.orient(b)
    n, F, bends, detail = make_record(plant, z)
    fw = FixedWinch(plant)
    rest = fw.drive.inverse(z, f)
    force = fw.drive.force(z, rest)
    assert np.max(abs(force - f)) < 1.0e-6
    res = plant.residual(plant.evaluate(z, force)[1])
    assert res <= 2.0e-7
    assert plant.geometry_constraints(z, detail).min() >= -1.0e-7
    return dict(
        z=z,
        tension=force.ravel(),
        nodes=n,
        frames=F[:: plant.sub],
        rest=rest.ravel() * 1.0e3,
        root=x,
        bend=bends,
        residual=res,
    )


def quadratic(W, r, lb, ub, C, v):
    # Dense small constrained quadratic. Transform variables to reduce condition number.
    import clarabel as cl
    from scipy.sparse import csc_matrix

    I = np.eye(len(lb))
    A = np.vstack([I, -I, -C])
    g = np.r_[ub, -lb, -v]
    P = csc_matrix(np.triu(W.T @ W))
    settings = cl.DefaultSettings()
    settings.verbose = False
    settings.max_iter = 60
    settings.max_threads = 1
    ans = cl.DefaultSolver(P, W.T @ r, csc_matrix(A), g, [cl.NonnegativeConeT(len(g))], settings).solve()
    if str(ans.status) in ("Solved", "AlmostSolved"):
        return np.array(ans.x)


def step(
    p, m, dp, dm, orig, f, f0, x, x0, ulim, m6, m5, head, orig_n, extra=None, apply=None, prev=None
):
    N = dp.shape[2]
    orient = N == 18
    mask = np.r_[[0.035] * 15, [0.15] * 22, [0.26] * 12, [head] * 9]
    R = dp * mask[:, None, None]
    pos = p - orig
    weight = np.r_[np.full(12, 0.19), [0.24] * (N - 15), [0.026] * 3]
    W = np.vstack([R.reshape(-1, N), np.diag(weight)])
    r = np.r_[(pos * mask[:, None]).ravel(), weight * np.r_[f - f0, np.zeros(N - 15), x - x0]]
    if prev is not None:
        pw = np.r_[np.full(12, 0.6), np.zeros(N - 15), [0.15] * 3]
        W = np.vstack([W, np.diag(pw)])
        r = np.r_[r, pw * np.r_[(f - f0) - prev[:12], np.zeros(N - 15), (x - x0) - prev[-3:]]]
    lim = np.r_[np.full(N - 15, 7.0), [100.0] * 3]
    lo = np.r_[2.57 - f, -lim]
    hi = np.r_[ulim - 0.12 - f, lim]
    C = -dm[-2:]
    v = m[-2:] - [m5 - 0.2, m6 - 0.25]
    if extra is not None:
        U, a = extra(p, dp)
        # Prefer contact-free poses. Exact collision validation is separate.
        for reserve in [0.0, -0.4, -1.0, -2.5]:
            h = quadratic(W, r, lo, hi, np.vstack([C, U]), np.r_[v, a + reserve])
            if h is not None:
                return h
    return quadratic(W, r, lo, hi, C, v)


def fit(plant, d, i, b, ulim, m6, m5, head, H=None, extra=None, cycles=3, prev=None):
    x0 = d["root"][i]
    f0 = d["tension"][i]
    z0 = d["z"][i]
    x = x0.copy()
    z = z0.copy()
    f = f0.copy()
    orig, mc = rec(plant, z, d["base"], x)
    plant.orient(b)
    if abs(b - d["base"]).max() > 1.0e-9:
        if H is None:
            H = plant.hessian(z, f.reshape(3, 4))
        z = correct(plant, z, f, H)
        if z is None:
            raise ValueError("base transform")
    best = None
    err = 1.0e9
    for k in range(cycles):
        p, m, dp, dm, H, D = diff(plant, z, f, b, x, H)
        y = step(p, m, dp, dm, orig, f, f0, x, x0, ulim, m6, m5, head, None, extra=extra, prev=prev)
        if y is None:
            raise ValueError("infeasible linearization")
        znew = correct(plant, z + D @ y[:12], f + y[:12], H)
        if znew is None:
            H = None
            if k == cycles - 1 and best is None:
                raise ValueError("Newton")
            continue
        x = x + y[-3:]
        z = znew
        f = f + y[:12]
        p, m = rec(plant, z, b, x)
        de = np.linalg.norm(p - orig, axis=1)
        cost = np.linalg.norm(de[-9:]) * head + 0.25 * np.linalg.norm(de[16:49])
        if extra is not None:
            U, a = extra(p, dp)
            cost += 40.0 * np.linalg.norm(np.maximum(a, 0))
        if m[-1] < m6 - 0.01 and m[-2] < m5 - 0.01 and cost < err:
            best = rebuild(plant, z, f, b, x)
            err = cost
        if best is not None and (
            k >= 1 and np.linalg.norm(y) < 0.20 or k == 0 and np.linalg.norm(y) < 0.002
        ):
            break
        if np.linalg.norm(y[:12]) > 15.0 and k == 0:
            H = None
    return best, H


def stack(q, d, b):
    return dict(base=b, id=d["id"], **{k: np.array([r[k] for r in q]) for k in q[0]})


def critical(G, w, q, clear=37.4, extra=0.3):
    # Use the full triangle set. Add edge and face samples on the probe to the local correction.
    from itertools import product

    weights = np.array(
        [
            [
                (x if i >= 4 else 1 - x) * (y if i % 4 >= 2 else 1 - y) * (z if i % 2 else 1 - z)
                for i in range(8)
            ]
            for x, y, z in product(np.linspace(0.0, 1.0, 7), [0.0, 0.5, 1.0], [0.0, 0.5, 1.0])
        ]
    )

    def solve_geom(p, dp):
        n = p[:50]
        dn = dp[:50]
        probe = weights @ p[50:]
        pp = np.vstack([n[:], (n[1:] + n[:-1]) / 2, probe])
        dd = np.vstack([dn[:], (dn[1:] + dn[:-1]) / 2, np.einsum("kj,jls->kls", weights, dp[50:])])
        radius = np.r_[np.full(99, clear), np.full(len(probe), 5.65 + extra)]
        C = []
        v = []
        for r in q:
            R = yaw(np.rad2deg(r[3]))
            P = pp @ R.T + r[:3]
            keep = G.distance(P) < radius + 9.0
            dist, u = nearest(w, P[keep])
            C.append(np.einsum("ij,ijk->ik", u @ R, dd[keep]))
            v.extend(radius[keep] - dist)
        return np.vstack(C), np.array(v)

    return solve_geom


def inputs(name):
    if name in ["A1-020", "A2-027", "A2-003", "A2-036"]:
        return raw(name)
    return standard(dict(np.load(next((J / "holds").glob(name + "*.npz")))))


def run(plant, G, w, g, t, k, a):
    d = inputs(k)
    b = d["base"]
    dest = L / "profiles" / (k + "_" + a.tag + ".npz")
    if dest.exists():
        return
    q = []
    H = None
    prev = None
    ixs = list(range(len(d["z"])))
    if a.hold:
        ixs = [0]
    if a.selection:
        ixs = [int(x) for x in a.selection.split(",")]
    for i in ixs:
        if i % a.refresh == 0:
            H = None
        roots = [np.zeros(4)]
        if k == "A1-020":
            roots += [np.r_[5.8, 0.0, 0.0, np.pi]]
        geom = critical(G, w, roots, clear=a.gap, extra=a.extra) if not a.blind else None
        h = a.head if i == 0 else a.neutral
        for retry in range(3):
            try:
                r, H = fit(plant, d, i, b, a.limit, a.m6, a.m5, h, H, geom, a.cycles + retry, prev)
                if r is not None:
                    break
            except ValueError as e:
                print("retry", k, i, str(e))
            H = None
        if r is None:
            raise ValueError("failed at " + str(i))
        prev = np.r_[r["tension"] - d["tension"][i], r["root"] - d["root"][i]]
        q.append(r)
        vec = stack(q, d, b)
        s = shapes(g, vec)
        v = s[-1]
        sc = bridge(G, v, v)[0]
        rc = bridge(G, s[-2], v)[0] if len(s) > 1 else 0
        if i == 0:
            print("hold", k, optical_test(w, g, t[k], v))
        print(
            k,
            i,
            "static",
            sc,
            "sweep",
            rc,
            "bend",
            r["bend"][-2:].round(2),
            "N",
            round(r["tension"].max(), 3),
            "dx",
            prev[-3:].round(1),
        )
        if i == 0 or i % 10 == 0:
            np.savez_compressed(L / "cache" / dest.name, **vec)
    end = feed(s[-1])
    print("end", k, bridge(G, s[-1], end)[0] if end else "short")
    np.savez_compressed(dest, **vec)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("ids", nargs="+")
    p.add_argument("--tag", default="f1")
    for name, v in [
        ("m5", 105.0),
        ("m6", 27.0),
        ("limit", 30.0),
        ("gap", 37.65),
        ("extra", 0.6),
        ("head", 3.0),
        ("neutral", 0.85),
    ]:
        p.add_argument("--" + name, type=float, default=v)
    p.add_argument("--refresh", type=int, default=5)
    p.add_argument("--cycles", type=int, default=3)
    p.add_argument("--blind", action="store_true")
    p.add_argument("--hold", action="store_true")
    p.add_argument("--selection")
    a = p.parse_args()
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    plant = InspectionPlant(HEAD_COM_MM)
    for k in a.ids:
        try:
            run(plant, G, w, g, t, k, a)
        except Exception:
            import traceback

            traceback.print_exc()
