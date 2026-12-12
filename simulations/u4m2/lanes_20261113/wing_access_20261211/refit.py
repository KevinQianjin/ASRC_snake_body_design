"""Continuation at a fixed camera pose under gravity, with clearance feedback.

For each trial z the base is the target camera frame times the transpose of
the rod's final frame. The implicit tangent therefore includes the change in
local gravity produced by each cell. Artificial intermediate loads are only
an optimization homotopy and never enter the mission or the coverage ledger.
"""

import argparse
import json
import numpy as np
from common import J, O, ev, scene
from active_motion import Rejected
from aperture_motion import body_margin
from native_clearance import centerline_segments, for_rims
from place_routes import FAILURES
from port_study import NativeClearance, read_gz, save
from retrieval import constraints
from rod_catalog import FixedWinch, HEAD_COM_MM, InspectionPlant, equilibrium, make_record
from scipy.linalg import solve
from scipy.optimize import minimize
from scipy.optimize import root
from spatial_model import rotation
from numba import njit


@njit(cache=True)
def gravity_jac(z, scale, world_row):
    q = (z / scale).reshape((-1, 4))
    prefix = np.empty((len(q), 3, 3))
    deriv = np.empty((len(q), 3, 3, 3))
    rr = np.empty_like(prefix)
    F = np.eye(3)
    for i in range(len(q)):
        prefix[i] = F
        rr[i], deriv[i] = rotation(np.array([q[i, 0], -q[i, 2], q[i, 1]]))
        F = F @ rr[i]
    up = F @ world_row
    J = np.zeros((3, len(z)))
    suffix = world_row
    for i in range(len(q) - 1, -1, -1):
        for m, k, s in ((0, 0, 1.0), (1, 2, 1.0), (2, 1, -1.0)):
            J[:, 4 * i + m] = (prefix[i] @ deriv[i, k] @ suffix) * (s / scale[4 * i + m])
        suffix = rr[i] @ suffix
    return up, J


def pose(plant, z, F, h):
    n, fr, bend, d = make_record(plant, z)
    b = F @ fr[-1].T
    ns = h + (n - n[-1]) @ b.T
    return np.vstack((ns, corners_dummy(h, F, 0.0), corners_dummy(h, F, 6.0))), bend[-1], b


def corners_dummy(h, F, ex):
    a = np.array(
        [
            [x, y, k]
            for x in [-ex, 66.0 + ex]
            for y in [-12.0 - ex, 12.0 + ex]
            for k in [-16.0 - ex, 16.0 + ex]
        ]
    )
    return h + a @ F.T


def linearise(plant, z, f, original, progress, F, H):
    g, j = gravity_jac(z, plant.scale, np.ascontiguousarray(F[1]))
    up = original + (g - original) * progress
    plant.base.gw = up
    if H is None:
        H = plant.hessian(z, f.reshape(3, 4))
    st = plant.evaluate(z, f.reshape(3, 4))[1]
    change = []
    for v in np.eye(3):
        plant.base.gw = up + v
        change.append(plant.evaluate(z, f.reshape(3, 4))[1] - st)
    plant.base.gw = up
    newH = H + progress * np.column_stack(change) @ j
    D = solve(newH, -np.column_stack((plant.control_jacobian(z).T, st)))
    return H, newH, D


def constrained_step(plant, z, f, F, h, w, g, D, original, trust=5.0, cushion=9.0, bounded=False):
    points, m6, b = pose(plant, z, F, h)
    eps = 0.0001
    samples = [pose(plant, z + eps * d, F, h) for d in D.T]
    dr = ((np.array([s[0] for s in samples]) - points) / eps).transpose(1, 2, 0)
    dm = (np.array([s[1] for s in samples]) - m6) / eps
    C, need = constraints(w, g, points, dr, m6, dm, cushion)
    if bounded:
        # Plan for the 40 mm support as well as the 63 mm body. A smaller
        # probe-to-target offset is of no benefit if the shaft misses the port.
        C[-1] *= 2.0
        need[-1] = (m6 - 25.8) * 2.0
        arm = points[0] - 1020.0 * b[:, 0]
        A = np.stack([(x[0][0] - 1020.0 * x[2][:, 0] - arm) / eps for x in samples], axis=1)
        slope = np.vstack([g.normal @ A, -100.0 * g.normal @ (dr[0] - dr[1]) / -20.0])
        extra = np.array([g.x + 50.0 - g.normal @ arm, 100.0 * (b[:, 0] @ g.normal + 0.22)])
        C = np.vstack((C, slope))
        need = np.r_[need, extra]
        locations = points[0] + np.arange(0.0, 840.0, 12.0)[:, None] * (-b[:, 0])
        deriv = dr[0] + np.arange(0.0, 840.0, 12.0)[:, None, None] / 1020.0 * (A - dr[0])
        for r in (g, *g.inner_rims):
            near = abs(locations @ g.normal - r.x) < 45.0
            if not near.any():
                continue
            q = locations[near] @ r.basis
            v = q[:, 1:] @ r.planes[:, :2].T + r.planes[:, 2]
            j = v.argmax(axis=1)
            axial = q[:, 0] - r.x
            lateral = np.minimum(0, v[np.arange(len(v)), j])
            grad = np.column_stack((axial, lateral[:, None] * r.planes[j, :2])) @ r.basis.T
            lengths = np.sqrt(axial**2 + lateral**2)
            changes = ((grad / np.maximum(1.0e-6, lengths)[:, None])[:, None] @ deriv[near])[:, 0]
            C = np.vstack((C, changes))
            need = np.r_[need, 20.5 + cushion - lengths]
    # The camera and probe are fixed; keeping the upstream body on its
    # original side of each obstacle matters more than exact shape tracking.
    M = dr[:50:3].reshape(-1, 13)
    offset = (points[:50:3] - original[:50:3]).ravel()
    T = np.vstack((M[:, :12] * 0.075, np.eye(12) * 0.40))
    B = np.r_[0.075 * (M[:, 12] + offset), 0.05 * (f - 15.0)]

    def objective(x):
        u = T @ x + B
        v = np.maximum(0.0, need - C[:, 12] - C[:, :12] @ x)
        return ((u @ u + 30.0 * (v @ v)) * 0.5, T.T @ u - 30.0 * C[:, :12].T @ v)

    lo = np.maximum(-trust, 2.59 - f)
    hi = np.minimum(trust, 29.85 - f)
    ans = minimize(
        objective,
        np.zeros(12),
        method="L-BFGS-B",
        bounds=list(zip(lo, hi)),
        jac=True,
        options={"maxiter": 220, "ftol": 1.0e-11, "maxcor": 18},
    )
    return ans.x


def solve_loaded(
    plant, up, F, h, z, f, w, g, maxiters=29, rate=0.16, trust=6.0, cushion=8.2, bounded=False
):
    orig = pose(plant, z, F, h)[0]
    progress = 0.0
    step = rate
    hist = []
    H = None
    for it in range(maxiters):
        trial = min(1.0, progress + step)
        H, K, D = linearise(plant, z, f, up, trial, F, H)
        df = constrained_step(
            plant, z, f, F, h, w, g, D, orig, trust=trust, cushion=cushion, bounded=bounded
        )
        forces = f + df
        guess = z + D @ np.r_[df, 1.0]

        def objective(zz):
            row = gravity_jac(zz, plant.scale, np.ascontiguousarray(F[1]))[0]
            plant.base.gw = up + (row - up) * trial
            return plant.evaluate(zz, forces.reshape(3, 4))[1]

        try:
            sol = root(
                objective, guess, method="hybr", jac=lambda _: K, options={"xtol": 1.0e-9, "maxfev": 68}
            )
            residual = plant.residual(objective(sol.x))
        except FAILURES:
            residual = 1.0e8
        if residual > 1.0e-7 or np.max(abs(sol.x - guess)) > 0.16:
            hist.append([round(trial, 4), "correction"])
            step *= 0.5
            H = None
            if step < 0.007:
                break
            continue
        z = sol.x
        f = forces
        progress = trial
        points, m6, b = pose(plant, z, F, h)
        nodes = points[:50]
        rim = for_rims(g, centerline_segments(nodes), 31.5)
        wall = body_margin(w, nodes)
        hist.append([round(progress, 4), round(m6, 3), round(rim, 3), round(wall, 3)])
        if progress == 1.0 and min(rim, wall) > 5.35 and m6 <= 26.94:
            break
        if progress == 1.0 and sum(1 for x in hist if x[0] == 1.0) > 4:
            break
        H = None
        step = min(rate, step * 1.5)
    return z, f, hist, progress


def evaluate(w, g, t, plant, seed, frame, head, name, **kwargs):
    plant.orient(seed["root_frame"])
    up = seed["root_frame"][1].copy()
    z, f, hist, progress = solve_loaded(
        plant, up, frame, head, seed["z"].copy(), seed["tension"].ravel().copy(), w, g, **kwargs
    )
    ns, m6, b = pose(plant, z, frame, head)
    root = ns[0]
    support = root - 1020 * b[:, 0]
    plant.orient(b)
    record = dict(
        id=t["id"],
        name=name,
        port=g.label,
        progress=float(progress),
        history=hist,
        m6_deg=float(m6),
        rim_mm=for_rims(g, centerline_segments(ns[:50]), 31.5),
        wall_mm=body_margin(w, ns[:50]),
        range_N=[float(f.min()), float(f.max())],
    )
    try:
        if progress != 1.0:
            raise Rejected("gravity_continuation_stalled")
        if b[:, 0] @ g.normal >= -0.01 or support @ g.normal <= g.x + 5:
            raise Rejected("exterior_axis")
        guard = NativeClearance(g, b[:, 0], support)
        record["gaps_mm"] = list(guard.static(w, ns[:50], frame))
        record["coil_mm"] = ev(w, g, t, ns[:50], frame).tolist()
        command = FixedWinch(plant).drive.inverse(z, f.reshape(3, 4))
        state, reason = equilibrium(plant, z, command)
        if state is None:
            raise Rejected(reason)
        if min(record["gaps_mm"]) < 5.28:
            raise Rejected("static_only_reserve")
        record["result"] = "loaded"
        (J / "holds").mkdir(exist_ok=True)
        np.savez_compressed(
            J / "holds" / (name + ".npz"), **state, base=b, root=root, port=g.label, id=t["id"]
        )
    except FAILURES as exc:
        record["result"] = str(exc)
    print(
        name,
        record["result"],
        record["progress"],
        np.round([m6, record["rim_mm"], record["wall_mm"]], 2),
    )
    save(J / "refit" / (name + ".json"), record)
    return record


def run():
    args = argparse.ArgumentParser()
    args.add_argument("ids", nargs="*")
    args.add_argument("--count", type=int, default=2)
    args.add_argument("--rate", type=float, default=0.2)
    args.add_argument("--prefix", default="locked")
    args.add_argument("--bounded", action="store_true")
    a = args.parse_args()
    w, ports, t = scene()
    plant = InspectionPlant(HEAD_COM_MM)
    req = read_gz(O / "search_records.json.gz")
    bank = dict(np.load(J / "prev/studies/gravity/exact_states.npz"))
    windows = {r["id"]: r["poses"] for r in read_gz(J / "prev/inputs/optical-windows.json.gz")}
    for i in a.ids:
        rows = [
            (v, row["port"])
            for key in ["matrix", "dense-matrix"]
            for row in req[key]
            if row["id"] == i
            for v in row["offers"]
        ]
        rows.sort(key=lambda e: e[0]["gravity_change_deg"] - 0.4 * min(e[0]["gaps_mm"]))
        for k, (r, label) in enumerate(rows[: a.count]):
            file = J / "refit" / (i + "_" + a.prefix + str(k) + ".json")
            if file.exists():
                if json.loads(file.read_text())["result"] == "loaded":
                    break
                continue
            j = r["seed"]
            m = r["custom_window"] if "custom_window" in r else windows[i][r["window"]]
            seed = {key: bank[key][j] for key in ["root_frame", "z", "tension"]}
            R0 = evaluate(
                w,
                ports[label],
                t[i],
                plant,
                seed,
                np.asarray(m["frame"]),
                np.asarray(m["head_mm"]),
                i + "_" + a.prefix + str(k),
                rate=a.rate,
                bounded=a.bounded,
            )
            if R0["result"] == "loaded":
                break


if __name__ == "__main__":
    run()
