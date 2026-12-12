"""Re-equilibrate below-bay transfers between tilted setups, using the same 500 g load.

The rear and root move on independent chords. Their separation determines
shaft direction and sliding feed. Roll advances uniformly about the shaft.
Each waypoint records solved payout and tension, never a clipped measurement.
"""

from sequence import *
from kinematics import *
from rod_catalog import InspectionPlant, HEAD_COM_MM
from scipy.linalg import solve
from train_stations import bounded_fit
from turns import supporting
from guards import Scene
import traceback, hashlib
from itertools import pairwise
from scipy.optimize import minimize, Bounds, LinearConstraint


def stage(job, states=None):
    e = job["entry"]
    d = profile(e["source"], states)
    u, x, b, rest = point(job, d)
    i = 0 if e["mode"] == "fixture" else e.get("access_count", len(d["z"])) - 1
    a = get(d, i)
    assert np.max(abs(a["rest"] - rest.ravel())) < 1.0e-8
    a.update(base=b, root=x, length=np.linalg.norm(u - x))
    assert np.linalg.norm(rear(a) - u) < 1.0e-6
    return a


def ceiling(r):
    s = shape(r)
    return max(s[0][1:, 1].max() + 31.5, s[1][:, 1].max(), s[0][0, 1] + 20.0)


def cap(r, limits):
    return (
        check(r)
        and max(r["tension"]) <= limits[0]
        and np.all(r["bend"][-2:] <= limits[1:])
    )


def metrics(r):
    return np.r_[min(r["tension"]), max(r["tension"]), r["bend"][-2:], ceiling(r)]


def recover(p, r, limits, goal=None, debug=False):
    # A local tensile correction around the fixed-length tangent. The
    # optimizer changes free lengths, not the computed endpoint forces.
    seed = r
    p.orient(r["base"])
    drive = FixedWinch(p).drive
    bounds = np.asarray(limits) - [0.9, 1.15, 1.1]
    for it in range(11):
        T = r["tension"]
        z = r["z"]
        if cap(r, limits) and (
            min(T) >= 2.91
            and max(T) <= bounds[0] + 0.6
            and np.all(r["bend"][-2:] <= bounds[1:] + 0.5)
            or it >= 5
        ):
            return r
        C = p.control_jacobian(z)
        rest = drive.inverse(z, T.reshape(3, 4)).ravel()
        k = drive.ea / rest
        K = p.hessian(z, T.reshape(3, 4)) + C.T @ (k[:, None] * C)
        D = solve(K, -C.T, assume_a="sym")
        jac = np.eye(12) + k[:, None] * (C @ D)
        cuts, h = supporting(p, z, D, r["bend"], bounds[1:], 12)
        A = np.vstack([jac, -jac, cuts])
        rhs = np.r_[3.48 - T, T - bounds[0], -h]
        cost = np.r_[np.ones(24), np.full(len(h), 3.0)]
        # Penalize changes of length. Preserve the settled shape where possible.
        J = np.diag(-1000 * rest / (drive.ea + T))
        W = np.vstack([J, 0.14 * jac])
        e = np.r_[
            (rest * 1000 - (seed["rest"] if goal is None else goal)), np.zeros(12)
        ]
        y = bounded_fit(
            W,
            e,
            np.maximum(-T + 0.5, -90.0),
            np.full(12, 135.0),
            A,
            rhs,
            loss=50.0 * cost,
        )
        if debug:
            print("adjust", it, metrics(r).round(3), np.linalg.norm(y), flush=True)
        # The equivalent pre-extension may be negative in a differential
        # prediction. Resolve every physical command with the original drive.
        u = None
        for scale in (1.0, 0.65, 0.25, 0.1):
            try:
                cmd = drive.inverse(z, (T + scale * y).reshape(3, 4)).ravel() * 1000.0
                u = solve_length(
                    p,
                    z + D @ (scale * y),
                    r["root"],
                    r["base"],
                    cmd,
                    r["length"],
                    False,
                )
                break
            except Exception:
                continue
        if u is None:
            return
        r = u
    if cap(r, limits):
        return r


def interpolate(p, a, b, t, strong=False):
    try:
        return equilibrium(p, a, b, t, strong)
    except Exception:
        # Use the loaded shape interpolation only as a fresh starting guess.
        R, L = frame_rule(a, b)[0](t)
        mean = lambda k: (1 - t) * a[k] + t * b[k]
        z = mean("z")
        x = mean("root")
        p.orient(R)
        fw = FixedWinch(p)
        cmd = fw.drive.inverse(z, mean("tension").reshape(3, 4)).ravel() * 1000.0
        return solve_length(p, z, x, R, cmd, L, strong)


def candidate(p, a, b, t, limits, debug=False):
    r = interpolate(p, a, b, t)
    if (
        not cap(r, limits)
        or min(r["tension"]) < 3.0
        or max(r["tension"]) > limits[0] - 0.5
        or any(r["bend"][-2:] > np.array(limits[1:]) - 0.65)
    ):
        adj = recover(p, r, limits, debug=debug)
        if adj is not None:
            r = adj
    if not cap(r, limits):
        raise ValueError(("Could not balance below the bay", metrics(r)))
    return r


def direct_ok(env, p, a, b, limits):
    m = equilibrium(p, a, b, 0.5, False)
    ok = cap(m, limits) and ceiling(m) < -15.0
    if not ok:
        return False, m
    s, t, u = map(shape, (a, m, b))
    if bridge(env.G, s, t)[0] or bridge(env.G, t, u)[0] or bridge(env.G, s, u)[0]:
        return False, m
    return True, m


def split(env, p, a, b, limits, k=0, debug=False):
    if k > 6:
        raise ValueError(("failed transfer subdivision", metrics(a), metrics(b)))
    try:
        ok, m = direct_ok(env, p, a, b, limits)
    except Exception:
        ok = False
        m = None
    if ok:
        return [b]
    if debug:
        print("split", k, None if m is None else metrics(m).round(2), flush=True)
    if m is None:
        mid = candidate(p, a, b, 0.5, limits)
    elif not cap(m, limits):
        mid = recover(p, m, limits, debug=debug)
    else:
        mid = m
    if mid is None:
        raise ValueError(("Unresolved transfer midpoint", metrics(m)))
    if ceiling(mid) > -31.05:
        mid = dict(mid, root=mid["root"] + np.r_[0.0, -31.3 - ceiling(mid), 0.0])
    return split(env, p, a, mid, limits, k + 1, debug) + split(
        env, p, mid, b, limits, k + 1, debug
    )


def slide_height(rows):
    # Solve a convex program for downward clearance of the fixed poses.
    # The rise/fall must respect BOTH carriage points, payout and rotation.
    n = len(rows)
    A = np.array([u["root"] for u in rows])
    B = np.array([rear(u) for u in rows])
    y = A[:, 1].copy()
    up = np.array([min(0.0, -31.04 - ceiling(u)) for u in rows])
    up[[0, -1]] = 0.0
    mats = []

    def deltas(pos):
        v = np.diff(pos, axis=0)
        return np.linalg.norm(v[:, ::2], axis=1) / 30.0, v[:, 1] / 30.0

    aa, da = deltas(A)
    ab, db = deltas(B)
    base = np.array(
        [
            max(
                frame_rule(u, v)[1] / 10.0,
                abs(u["rest"] - v["rest"]).max() / 12.0,
                0.001,
            )
            for u, v in pairwise(rows)
        ]
    )
    height = up / 30.0

    def times(z):
        d = np.diff(z)
        return np.maximum.reduce([base, np.hypot(aa, da + d), np.hypot(ab, db + d)])

    if n <= 2:
        return rows
    k = n - 1
    initial = np.r_[height[1:-1], times(height) + 1.0e-7]

    def constraints(u):
        d = np.diff(np.r_[0.0, u[: k - 1], 0.0])
        duration = u[k - 1 :]
        return np.r_[duration - np.hypot(aa, da + d), duration - np.hypot(ab, db + d)]

    res = minimize(
        lambda u: u[k - 1 :].sum() + 0.00022 * np.linalg.norm(u[: k - 1]) ** 2,
        initial,
        method="SLSQP",
        bounds=Bounds(
            np.r_[np.full(k - 1, -60.0), base], np.r_[height[1:-1], np.full(k, 300.0)]
        ),
        constraints={"type": "ineq", "fun": constraints},
        options=dict(maxiter=110, ftol=1.0e-8),
    )
    dy = 30.0 * (np.r_[0.0, res.x[: k - 1], 0.0] if res.success else height)
    return [dict(u, root=u["root"] + np.r_[0.0, v, 0.0]) for u, v in zip(rows, dy)]


def path(env, p, a, b, limits=(26.0, 98.0, 24.0), debug=False, n=None):
    assert cap(a, limits) and cap(b, limits)
    assert ceiling(a) < -30.999 and ceiling(b) < -30.999
    rate = frame_rule(a, b)[1]
    winch = np.max(abs(a["rest"] - b["rest"]))
    if n is None:
        n = max(2, int(np.ceil(max(rate / 22.0, winch / 14.0))))
    if debug:
        print(
            "direct",
            round(link_time(a, b), 3),
            "angle",
            round(rate, 3),
            "winch",
            round(winch, 3),
            "parts",
            n,
        )
    rows = (
        [a] + [candidate(p, a, b, t, limits, debug) for t in np.arange(1, n) / n] + [b]
    )
    rows = slide_height(rows)
    out = [rows[0]]
    for u, v in pairwise(rows):
        out += split(env, p, u, v, limits, debug=debug)
    return out


def stats(rows):
    m = np.array([metrics(s) for s in rows])
    return dict(
        waypoints=len(rows),
        s=sum(link_time(a, b) for a, b in pairwise(rows)),
        min_N=m[:, 0].min(),
        max_N=m[:, 1].max(),
        M5_deg=m[:, 2].max(),
        M6_deg=m[:, 3].max(),
        max_envelope_y_mm=m[:, 4].max(),
        lowest_support_y_mm=min(rear(r)[1] for r in rows),
        rear_motion_mm=sum(
            np.linalg.norm(rear(u) - rear(v)) for u, v in pairwise(rows)
        ),
    )


def state_key(a):
    h = hashlib.sha256()
    for k in ("base", "root", "z", "rest", "length"):
        h.update(np.asarray(a[k]).round(10).tobytes())
    return h.hexdigest()[:16]


def connect(env, p, a, b, limits=(26.0, 98.0, 24.0), debug=0, n=None, reuse=True):
    store = H / "changes"
    store.mkdir(exist_ok=True)
    x, y = state_key(a), state_key(b)
    k = "-".join([*sorted([x, y]), str(n), *(str(v) for v in limits)])
    f = store / (k + ".npz")
    if f.exists() and reuse:
        d = dict(np.load(f))
        rows = [get(d, i) for i in range(len(d["z"]))]
        if state_key(rows[0]) != x:
            rows.reverse()
        assert state_key(rows[0]) == x and state_key(rows[-1]) == y
        return rows
    out = path(env, p, a, b, limits, debug, n)
    np.savez_compressed(f, **batch(out, k))
    return out


def test(plan, indices, limits, folder=None, debug=False):
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    for i in indices:
        try:
            a, b = stage(plan[i - 1], folder), stage(plan[i], folder)
            print("START", i, plan[i - 1]["name"], plan[i]["name"], flush=True)
            out = connect(env, p, a, b, limits, debug=debug)
            print("PASSED", i, np.round(list(stats(out).values()), 3), flush=True)
        except Exception:
            traceback.print_exc()


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=Path)
    ap.add_argument("indices", type=int, nargs="*")
    ap.add_argument("--limits", type=float, nargs=3, default=[26.0, 98.0, 24.0])
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    jobs = read(a.path / "sweeps.json")
    test(jobs, a.indices or range(1, len(jobs)), a.limits, a.path / "states", a.debug)
