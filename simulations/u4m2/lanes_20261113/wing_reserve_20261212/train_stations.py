"""Solve a common loaded shape and a set of translated and yawed views.

Work from a fixed single-oval baseline. Rebuild commands under gravity and
apply the original optical and static envelope checks to each proposal.
"""

import numpy as np
from turns import supporting
from guards import Scene, H, PRE, body, probe, optics, frame, read, save
from refit_loads import diff, change, correct, stack, rebuild, rec, shapes, qs
from cast import bridge, optical_test, yaw
from rod_catalog import InspectionPlant, HEAD_COM_MM
from scipy.spatial.transform import Rotation
from scipy import sparse
from pathlib import Path
import argparse, time, clarabel, sys, traceback


def bounded_fit(W, e, lo, hi, guards, lower, loss=90.0, damping=0.01):
    # One nonnegative slack per contact or view inequality. Never relax
    # actuator bounds here. The audit also checks the nonlinear solution.
    A = sparse.csc_matrix(guards)
    m, n = A.shape
    W = sparse.csc_matrix(W)
    scale = np.clip(np.asarray(loss) + np.zeros(m), 0.005, 1.0e5)
    P = sparse.block_diag(
        (sparse.triu(W.T @ W + sparse.eye(n) * damping**2), sparse.diags(scale**2)),
        format="csc",
    )
    q = np.r_[W.T @ e, 5.0e-3 * scale**2]
    I = sparse.eye(n, format="csc")
    T = sparse.eye(m, format="csc")
    M = sparse.bmat([[I, None], [-I, None], [-A, -T], [None, -T]], format="csc")
    h = np.r_[hi, -lo, -lower, np.zeros(m)]
    settings = clarabel.DefaultSettings()
    settings.max_threads = 1
    settings.max_iter = 55
    settings.verbose = False
    settings.tol_gap_rel = 3.0e-7
    settings.tol_gap_abs = 3.0e-8
    ans = clarabel.DefaultSolver(
        P, q, M, h, [clarabel.NonnegativeConeT(len(h))], settings
    ).solve()
    if str(ans.status) in (
        "Solved",
        "AlmostSolved",
        "MaxIterations",
        "InsufficientProgress",
    ):
        y = np.array(ans.x[:n])
        if np.all((lo - 1.0e-5 <= y) & (y <= hi + 1.0e-5)):
            return y
    raise ValueError("QP " + str(ans.status))


def quality(d, main=True):
    bend = d["bend"]
    force = d["tension"]
    return np.min(force), np.max(force), np.max(bend[..., 4]), np.max(bend[..., 5])


def excess(f, bend):
    return max(0.0, 2.5 - f.min(), f.max() - 28.0, bend[-2] - 100.0, bend[-1] - 25.0)


def good(d):
    a, b, c, e = quality(d)
    return a >= 2.5 and b <= 28.0 and c <= 100 and e <= 25.0


def start_from(env, j, from_name=None, keys=None):
    job, d, target = env.plan(j)
    if from_name:
        file = H / "holds" / from_name
        d = dict(np.load(file.with_suffix(".npz")))
        row = read(file.with_suffix(".json"))
        target = {k: np.array(v) for k, v in zip(row["keys"], row["q"])}
    if keys:
        target = {k: target[k] for k in keys}
    return d, target


def off(q):
    return yaw(np.rad2deg(q[3]))


def verify(env, d, poses):
    s = shapes(env.g, d)[0]
    failed = {}
    proof = {}
    for k, q in poses.items():
        a = qs(s, q)
        rc = bridge(env.G, a, a)[0]
        z = optical_test(env.w, env.g, env.t[k], a)
        if rc or z is None:
            failed[k] = [int(rc), bool(z is not None)]
        proof[k] = [int(rc), None if z is None else z.tolist()]
    return failed, proof


def addcol(v, ix, n):
    m = np.zeros((len(v), n))
    m[:, ix] = v
    return m


def shape_rotation(a):
    return a[:, [2, 1, 0]] * [0.01, 0.0, -0.01]


def solve_views(
    env,
    plant,
    j,
    d,
    poses,
    label,
    steps=22,
    caps=(27.7, 99.65, 24.64),
    low=2.68,
    body_res=0.45,
    box_res=0.55,
    view_res=0.48,
    reg=0.18,
    fixture=0.025,
    tilt=True,
    tweight=0.36,
    limit=24.0,
    remodel=True,
    verbose=1,
    pressure=None,
    center_weight=0.0,
    goal=4.0,
):
    b0 = d["base"]
    b = b0.copy()
    z = d["z"][0].copy()
    f = d["tension"][0].copy()
    f0 = f.copy()
    x = d["root"][0].copy()
    keys = list(poses)
    q = np.array(list(poses.values()))
    q0 = q.copy()
    ne = len(q)
    m = (15 if tilt else 12) if remodel else 0
    n = m + 4 * ne
    cap, m5, m6 = caps
    base_center = rec(plant, z, b, x)[0]
    init = np.array([base_center @ off(a).T + a[:3] for a in q])
    goal_path = H / "holds" / label
    if pressure is not None:
        pressure = np.array(pressure, dtype=float)
        assert m >= 12 and np.any(pressure > 0.0) and np.all(pressure >= 0.0)
    best = float("inf")
    stable = 0
    last = None
    Hess = None
    start = time.monotonic()
    for it in range(steps):
        if m:
            Hess = None
            p, r, dp, dr, Hess, D = diff(plant, z, f, b, x, Hess, tilt)
        else:
            p, r = rec(plant, z, b, x)
            dp = np.empty((58, 3, 0))
        yawtilt = Rotation.from_matrix(b @ b0.T).as_rotvec() * 100
        C = []
        dif = []
        W = []
        error = []
        stiff = []
        allmin = []
        rear = []
        rearJ = []
        delta = np.linalg.norm(q - q0, axis=0)
        if m:
            bendC, bendV = supporting(plant, z, D, r, [m5, m6], n)
            C.append(bendC)
            dif.append(bendV)
            stiff.append(np.full(len(bendV), 15.0))
        for k, (key, u) in enumerate(zip(keys, q)):
            R = off(u)
            P = p @ R.T + u[:3]
            ix = np.r_[0:m, m + 4 * k : m + 4 * k + 4].astype(int)
            dy = np.zeros((58, 3, m + 4))
            dy[:, :, :m] = R @ dp[:, :, :m]
            dy[:, :, m : m + 3] = np.eye(3)
            dy[:, :, m + 3] = shape_rotation(P - u[:3])
            gset = [
                body(env.G, P, dy, body_res),
                probe(env.G, P, dy, box_res),
                optics(env.w, env.g, env.t[key], P, dy, view_res),
            ]
            allmin.append([v.min(initial=5.0) for c, v in gset])
            for (c, v), weight in zip(gset, [1.0, 1.0, 0.9]):
                C.append(addcol(c, ix, n))
                dif.append(v)
                stiff.append(np.full(len(v), weight))
            # Preserve a route close to the known collision-free one, but
            # allow the tool face to move within its window and the shaft to pivot.
            mask = np.r_[[0.007] * 14, [0.019] * 16, [0.031] * 19, [reg] * 9]
            W.append(addcol((dy * mask[:, None, None]).reshape(-1, m + 4), ix, n))
            error.append(((P - init[k]) * mask[:, None]).ravel())
            shaft = R @ (-1020 * b[:, 0])
            end = P[0] + shaft
            J = dy[0].copy()
            if m == 15:
                J[:, 12:15] += R @ np.cross(np.eye(3), -10.2 * b[:, 0]).T
            J[:, -1] += shape_rotation(shaft[None])[0]
            rear.append(end)
            rearJ.append(addcol(J, ix, n))
        # Reduce spread of rear positions instead of optimizing the head alone.
        rear = np.array(rear)
        rearJ = np.array(rearJ)
        W.append(fixture * (rearJ - rearJ.mean(axis=0)).reshape(-1, n))
        error.append(fixture * (rear - rear.mean(axis=0)).ravel())
        C = np.vstack(C)
        dif = np.concatenate(dif)
        stiff = np.concatenate(stiff)
        allmin = np.array(allmin)
        minval = allmin.min(axis=0)
        act = np.array([body_res, box_res, view_res])
        err = excess(f, r)
        neg = np.linalg.norm(np.minimum(0, allmin + act))
        cost = (
            1.0e5 * err
            + neg * 500
            + np.linalg.norm(np.minimum(0.0, dif))
            + 0.00025 * np.linalg.norm(np.concatenate(error))
        )
        if pressure is not None:
            headroom = np.array([cap - f.max(), m5 - r[-2], m6 - r[-1]])
            merit = np.min(headroom[pressure > 0] / pressure[pressure > 0])
            cost = (
                1.0e5 * err
                + neg * 500
                + 10 * np.linalg.norm(np.minimum(0.0, dif))
                - merit
                + 0.001 * np.linalg.norm(np.concatenate(error))
            )
        if verbose and (it < 6 or it % 2 == 1 or cost < 0.01):
            print(
                label,
                it,
                "cost",
                round(cost, 4),
                "peak",
                round(f.max(), 3),
                r[-2:].round(3),
                "shift",
                yawtilt.round(2),
                "spare",
                (minval + act).round(4),
                "elapsed",
                round(time.monotonic() - start, 1),
            )
        if (
            cost < best - 1.0e-5
            and err < 1.0e-6
            and (neg < 0.15 or it % 5 == 4 or it == steps - 1)
        ):
            try:
                rr = rebuild(plant, z, f, b, x)
            except AssertionError:
                rr = None
            if rr is not None:
                save_d = stack([rr], d, b)
                verdict, checks = verify(env, save_d, dict(zip(keys, q)))
                penalty = 1.0e4 * len(verdict)
                score = cost + penalty
                if score < best:
                    best = score
                    np.savez_compressed(goal_path.with_suffix(".npz"), **save_d)
                    meta = dict(
                        run=j,
                        keys=keys,
                        q=q.tolist(),
                        label=label,
                        step=it,
                        limits=list(caps),
                        floor=low,
                        margins=[body_res, box_res, view_res],
                        spare=(allmin + act).tolist(),
                        failed=verdict,
                        checks=checks,
                        score=score,
                        angles_change=yawtilt.tolist(),
                    )
                    save(goal_path.with_suffix(".json"), meta)
                    if verbose:
                        print(
                            "saved",
                            label,
                            len(keys) - len(verdict),
                            "/",
                            ne,
                            list(verdict)[:6],
                        )
                    last = meta
        if it >= steps - 1 or (
            pressure is None
            and minval.min() > -0.015
            and err == 0
            and (not m or min(bendV) > -0.015)
            and it >= 4
            and best < 100.0
        ):
            break
        # Add a reference state and local trust region.
        regq = np.tile([0.007, 0.007, 0.007, 0.12], ne)
        if m:
            mu = np.r_[np.full(12, 0.155), np.full(m - 12, tweight), regq]
            e = np.r_[
                f - f0, yawtilt[: m - 12], ((q - q0) * [1.0, 1.0, 1.0, 100.0]).ravel()
            ]
        else:
            mu = regq
            e = ((q - q0) * [1.0, 1.0, 1.0, 100.0]).ravel()
        W.append(np.diag(mu))
        error.append(e * mu)
        L = np.tile([19.0, 12.0, 20.0, 4.8], ne)
        if m:
            hi = np.r_[
                np.minimum(5.0, cap - f), np.minimum(3.5, limit - yawtilt[: m - 12]), L
            ]
            lo = np.r_[
                np.maximum(-5.0, low - f),
                np.maximum(-3.5, -limit - yawtilt[: m - 12]),
                -L,
            ]
        else:
            hi, lo = L, -L
        softness = 6.0 if it < 3 else 12.0
        W = np.vstack(W)
        error = np.concatenate(error)
        if pressure is None:
            y = bounded_fit(W, error, lo, hi, C, -dif, softness * stiff, 0.055)
        else:
            # A single auxiliary variable buys simultaneous headroom in
            # newtons and degrees. Every rope and all directional bend cuts
            # constrain the same variable. Reserve the original hard caps.
            room = np.zeros((len(dif), 1))
            room[: len(bendV), 0] = -np.repeat(pressure[1:], len(bendV) // 2)
            force = -np.eye(12, n + 1)
            force[:, -1] = -pressure[0]
            C = np.vstack((np.c_[C, room], force))
            dif = np.r_[dif, cap - f]
            stiff = np.r_[stiff, np.full(12, 5.0)]
            gain = 1.2
            W1 = np.zeros((13, n + 1))
            W1[-1, -1] = gain
            W1[:12, :12] = np.eye(12) * center_weight
            W = np.vstack([np.c_[W * 0.23, np.zeros(len(W))], W1])
            error = np.r_[error * 0.23, center_weight * (f - 13.0), -gain * goal]
            yall = bounded_fit(
                W, error, np.r_[lo, -5.0], np.r_[hi, goal], C, -dif, 65.0 * stiff, 0.012
            )
            y = yall[:-1]
            if it > 5 and abs(merit - yall[-1]) < 0.0008 and np.linalg.norm(y) < 0.08:
                break
        scale = min(1.0, 3.9 / (abs(y[:12]).max() + 1e-9)) if m else 1.0
        if m == 15:
            scale = min(scale, 1.6 / (abs(y[12:15]).max() + 1e-10))
        if it > 5:
            scale = min(scale, 0.68 if it < 15 else 0.48 if it < 22 else 0.28)
        if np.linalg.norm(y) < 0.002:
            break
        if m:
            zh = None
            for attempt in range(8):
                bn = change(b, y[12:15] * scale) if m == 15 else b
                plant.orient(bn)
                ft = f + y[:12] * scale
                zh = correct(plant, z + scale * (D @ y[:m]), ft, Hess)
                if zh is not None:
                    newpose, newbend = rec(plant, zh, bn, x)
                    errj = np.linalg.norm(
                        newpose - p - (dp[:, :, :m] @ (y[:m] * scale)), axis=1
                    ).max()
                    budget = 0.18 + max(np.linalg.norm(y[:12]), 0.75) * 0.105
                    errturn = np.max(
                        newbend[-2:]
                        - np.maximum([m5, m6], r[-2:] + (dr[-2:, :m] @ y[:m]) * scale)
                    )
                    if (errj < budget and errturn < 0.085) or scale < 0.025:
                        break
                    zh = None
                scale *= 0.5
            if zh is None:
                break
            z = zh
            b = bn
            f = ft
        q += scale * y[m:].reshape(ne, 4) * [1.0, 1.0, 1.0, 0.01]
    print(
        "Result",
        label,
        "none"
        if last is None
        else (
            len(keys) - len(last["failed"]),
            len(keys),
            round(best, 4),
            np.min(last["spare"], axis=0).round(3),
        ),
    )
    return last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", type=int)
    ap.add_argument("--tag", default="trial")
    ap.add_argument("--start")
    ap.add_argument("--pick", nargs="+", type=int)
    ap.add_argument("--steps", type=int, default=22)
    ap.add_argument("--caps", nargs=3, type=float, default=[27.7, 99.65, 24.64])
    ap.add_argument("--low", type=float, default=2.68)
    ap.add_argument("--gaps", nargs=3, type=float, default=[0.45, 0.55, 0.48])
    ap.add_argument("--reg", type=float, default=0.18)
    ap.add_argument("--fixture", type=float, default=0.025)
    ap.add_argument("--tweight", type=float, default=0.36)
    ap.add_argument("--tilt-limit", type=float, default=24.0)
    ap.add_argument("--fix", action="store_true")
    ap.add_argument("--lock-shape", action="store_true")
    args = ap.parse_args()
    env = Scene()
    plant = InspectionPlant(HEAD_COM_MM)
    for j in args.runs:
        try:
            d, q = start_from(env, j, args.start)
            if args.pick:
                q = {k: v for k, v in q.items() if int(k[-3:]) in args.pick}
            solve_views(
                env,
                plant,
                j,
                d,
                q,
                f"p{j:02}_{args.tag}",
                args.steps,
                args.caps,
                args.low,
                *args.gaps,
                args.reg,
                args.fixture,
                not args.fix,
                args.tweight,
                args.tilt_limit,
                not args.lock_shape,
            )
        except Exception:
            traceback.print_exc()
            if len(args.runs) == 1:
                raise


if __name__ == "__main__":
    main()
