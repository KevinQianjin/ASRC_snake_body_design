"""Optimize a neighbourhood of a native camera window, including all 12 forces.

A trial can change the camera attitude and the target coordinates in the
sensor frame, while the equilibrium equations determine the fixture. The
provisional optical and clearance derivatives only guide the search.
"""

import argparse
import numpy as np
from common import J, O, ev, scene
from active_motion import Rejected
from aperture_motion import body_margin
from collections import Counter
from native_clearance import centerline_segments, for_rims
from place_routes import FAILURES
from port_study import NativeClearance, read_gz, save
from refit import gravity_jac, linearise, pose
from retrieval import constraints
from rod_catalog import FixedWinch, HEAD_COM_MM, InspectionPlant, equilibrium
from scipy.linalg import solve
from scipy.optimize import minimize, root
from scipy.spatial.transform import Rotation
from aim_windows import GRID, FRONT, COSINE


def move(ctr, F, h, x):
    # Coordinates in hundredths of a radian and millimetres.
    R = Rotation.from_rotvec(0.01 * x[:3]).as_matrix() @ F
    return R, ctr - R @ (F.T @ (ctr - h) + x[3:6])


def vision(w, g, t, F, h):
    pts = slice(5 * t["owner"], 5 * t["owner"] + 5)
    P = w.centers[pts]
    N = w.normals[pts]
    corners = GRID * np.r_[0.0, g.probe.span] + FRONT
    start = h + corners @ F.T
    d, cell = w.first_hit(start, start + 110.0 * F[:, 0])
    origins = []
    normal = []
    for i, face in enumerate(cell):
        if face < 0 or not np.isfinite(d[i]):
            origins.append(t["center_mm"])
            normal.append(t["normal"])
            continue
        tri = w.tri[face]
        v = np.cross(tri[1] - tri[0], tri[2] - tri[0])
        origins.append(tri[0])
        normal.append(v / max(1.0e-10, np.linalg.norm(v)))
    origins = np.asarray(origins)
    normal = np.asarray(normal)

    def loss(R, head):
        v = P - head - 12.0 * R[:, 0]
        coords = v @ R
        proj = coords[:, 0] - 54.0
        incidence = -np.sum(v * N, axis=1) / np.linalg.norm(v, axis=1)
        den = normal @ R[:, 0]
        den = np.where(abs(den) < 0.12, np.where(den >= 0.0, 0.12, -0.12), den)
        coil = np.sum((origins - head - corners @ R.T) * normal, axis=1) / den
        off = coords[:, 1:]
        return np.r_[
            (off + g.probe.effective - 0.75).ravel(),
            (g.probe.effective - 0.75 - off).ravel(),
            proj - 6.6,
            27.0 - proj,
            60.0 * (incidence - COSINE - 0.01),
            coil - 4.0,
            26.8 - coil,
        ]

    return loss


def shaft(g, ns, b, align=False):
    x = ns[0]
    a = b[:, 0]
    support = x - 1020.0 * a
    out = [support @ g.normal - g.x - 20.0, 120.0 * (-0.12 - a @ g.normal)]
    for r in (g, *g.inner_rims):
        local = x @ r.basis
        d = a @ r.basis
        s = np.clip((local[0] - r.x) / min(-0.08, d[0]), 0.0, 1020.0)
        q = local - d * s
        v = r.planes[:, :2] @ q[1:] + r.planes[:, 2]
        rdist = np.sqrt((q[0] - r.x) ** 2 + min(0.0, v.max()) ** 2)
        out.append(rdist - 28.5)
    if align:
        # The 20 mm radius carriage can fit even when the 31.5 mm radius
        # first straight body segment cannot pass along the same axis.
        r = g.inner_rims[-1]
        axis = a @ r.basis
        point = x @ r.basis
        radial = point[1:] + (r.x - point[0]) * axis[1:] / min(-0.1, axis[0]) - r.center[1:]
        out.extend(2.5 * (0.36 - np.r_[radial, -radial]))
        out.extend(6.0 * (0.14 - np.r_[axis[1:], -axis[1:]]))
    return np.array(out)


def project(plant, z, f, F, h, up, trial, w, g, t, H, align=False):
    H, K, D = linearise(plant, z, f, up, trial, F, H)
    center = np.asarray(t["center_mm"])
    eps = 0.00015
    local_poses = [move(center, F, h, xx) for xx in eps * np.eye(6)]
    delta = []
    for R, head in local_poses:
        row = gravity_jac(z, plant.scale, np.ascontiguousarray(R[1]))[0]
        plant.base.gw = up + (row - up) * trial
        delta.append(plant.evaluate(z, f.reshape(3, 4))[1])
    row = gravity_jac(z, plant.scale, np.ascontiguousarray(F[1]))[0]
    plant.base.gw = up + (row - up) * trial
    base = plant.evaluate(z, f.reshape(3, 4))[1]
    D2 = solve(K, -(np.array(delta) - base).T / eps)
    deriv = np.column_stack((D[:, :12], D2, D[:, 12]))
    optics = vision(w, g, t, F, h)
    clear = optics(F, h)
    optic_j = (np.array([optics(R, p) for R, p in local_poses]) - clear).T / eps
    ns, angle, b = pose(plant, z, F, h)
    other = [(F, h)] * 12 + local_poses + [(F, h)]
    shapes = [pose(plant, z + eps * d, R, p) for (R, p), d in zip(other, deriv.T)]
    dr = ((np.array([q[0] for q in shapes]) - ns) / eps).transpose(1, 2, 0)
    dm = (np.array([q[1] for q in shapes]) - angle) / eps
    C, need = constraints(w, g, ns, dr, angle, dm, 7.35)
    # Strengthen the M6 angle constraint independently of the number of wall samples.
    C[-1] *= 2.8
    need[-1] = (angle - 25.65) * 2.8
    shaft_gap = shaft(g, ns, b, align)
    shaft_j = (np.array([shaft(g, p, r, align) for p, a, r in shapes]) - shaft_gap).T / eps
    C = np.vstack(
        (C, shaft_j, 2.0 * np.column_stack((np.zeros((len(clear), 12)), optic_j, np.zeros(len(clear)))))
    )
    need = np.r_[need, -shaft_gap, -2.0 * clear]
    motion = dr[:50:3].reshape(-1, 19) * 0.042
    W = np.vstack(
        (motion[:, :-1], np.diag(np.r_[np.full(12, 0.24), np.full(3, 0.43), np.full(3, 0.56)]))
    )
    e = np.r_[motion[:, -1], 0.025 * (f - 16.0), np.zeros(6)]
    lo = np.r_[np.maximum(-7.0, 2.56 - f), np.full(3, -6.0), np.full(3, -2.0)]
    hi = np.r_[np.minimum(7.0, 29.87 - f), np.full(3, 6.0), np.full(3, 2.0)]

    def cost(x):
        u = W @ x + e
        v = np.maximum(0.0, need - C[:, -1] - C[:, :-1] @ x)
        return (0.5 * (u @ u + 13.0 * v @ v), W.T @ u - 13.0 * C[:, :-1].T @ v)

    sol = minimize(
        cost,
        np.zeros(18),
        method="L-BFGS-B",
        jac=True,
        bounds=list(zip(lo, hi)),
        options={"maxiter": 210, "ftol": 1.0e-10, "maxcor": 24},
    )
    R, head = move(center, F, h, sol.x[12:])
    return K, z + deriv @ np.r_[sol.x, 1.0], f + sol.x[:12], R, head, H


def solve_free(w, g, t, plant, seed, window, name, rate=0.28, limit=20, align=False):
    up = seed["root_frame"][1].copy()
    z = seed["z"].copy()
    f = seed["tension"].copy().ravel()
    F = np.asarray(window["frame"])
    h = np.asarray(window["head_mm"])
    plant.orient(seed["root_frame"])
    step = rate
    progress = 0.0
    history = []
    failures = Counter()
    H = None
    rec = dict(
        name=name, id=t["id"], port=g.label, history=history, failures=failures, result="unresolved"
    )
    for it in range(limit):
        trial = min(1.0, progress + step)
        K, guess, fc, R, head, H = project(plant, z, f, F, h, up, trial, w, g, t, H, align)

        def obj(y):
            row = gravity_jac(y, plant.scale, np.ascontiguousarray(R[1]))[0]
            plant.base.gw = up + (row - up) * trial
            return plant.evaluate(y, fc.reshape(3, 4))[1]

        try:
            sol = root(
                obj, guess, jac=lambda _: K, method="hybr", options={"xtol": 1.0e-9, "maxfev": 65}
            )
            res = plant.residual(obj(sol.x))
        except FAILURES:
            res = 1.0e7
        if res > 1.0e-7 or np.max(abs(sol.x - guess)) > 0.2:
            failures["correction"] += 1
            step *= 0.52
            H = None
            if step < 0.007:
                break
            continue
        z = sol.x
        f = fc
        F = R
        h = head
        progress = trial
        step = min(rate, step * 1.5)
        ns, angle, b = pose(plant, z, F, h)
        gap = for_rims(g, centerline_segments(ns[:50]), 31.5)
        wall = body_margin(w, ns[:50])
        history.append([round(trial, 4), round(angle, 4), round(gap, 4), round(wall, 4)])
        H = None
        if progress < 1.0:
            continue
        plant.orient(b)
        if angle <= 27.0 and wall > -0.5 and gap > -1.0:
            # These states must still pass the exact model and optical checks.
            (J / "leads").mkdir(exist_ok=True)
            np.savez_compressed(
                J / "leads" / (name + "_" + str(it) + ".npz"),
                id=t["id"],
                port=g.label,
                z=z,
                tension=f,
                base=b,
                root=ns[0],
                head=h,
                frame=F,
                m6=angle,
            )
        try:
            rec.update(
                progress=progress,
                m6_deg=angle,
                rim_mm=gap,
                wall_mm=wall,
                force_range_N=[f.min(), f.max()],
            )
            if angle > 27.0:
                raise Rejected("M6_above_limit")
            supp = ns[0] - 1020.0 * b[:, 0]
            if b[:, 0] @ g.normal >= -0.01 or supp @ g.normal <= g.x + 5:
                raise Rejected("axis")
            guard = NativeClearance(g, b[:, 0], supp)
            margins = guard.static(w, ns[:50], F)
            coil = ev(w, g, t, ns[:50], F)
            cmd = FixedWinch(plant).drive.inverse(z, f.reshape(3, 4))
            if align:
                r = g.inner_rims[-1]
                rec["root_offset_mm"] = float(
                    np.linalg.norm(r.line_offset(ns[0], b[:, 0]) @ r.basis - r.center)
                )
                if rec["root_offset_mm"] > 1.0:
                    raise Rejected("off_axis")
            state, reason = equilibrium(plant, z, cmd)
            if state is None:
                raise Rejected(reason)
            if min(margins[:2]) < 5.28:
                raise Rejected("insufficient_sweep_reserve")
            rec.update(result="loaded", gaps_mm=list(margins), coil_mm=coil.tolist())
            (J / "holds").mkdir(exist_ok=True)
            np.savez_compressed(
                J / "holds" / (name + ".npz"), **state, base=b, root=ns[0], port=g.label, id=t["id"]
            )
            break
        except FAILURES as e:
            failures[str(e)] += 1
            rec.update(result=str(e))
        if sum(1 for row in history if row[0] == 1.0) >= 5:
            break
    rec.update(progress=progress)
    save(J / "free" / (name + ".json"), rec)
    print(name, rec["result"], round(progress, 3), history[-1] if history else "no step")
    return rec


def run():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--lower", action="store_true")
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--rate", type=float, default=0.28)
    ap.add_argument("--tag", default="free")
    ap.add_argument("--align", action="store_true")
    a = ap.parse_args()
    w, ports, t = scene()
    plant = InspectionPlant(HEAD_COM_MM)
    src = read_gz(O / "search_records.json.gz")
    bank = dict(np.load(J / "prev/studies/gravity/exact_states.npz"))
    wins = {r["id"]: r["poses"] for r in read_gz(J / "prev/inputs/optical-windows.json.gz")}
    ids = a.ids or [i for i, d in t.items() if d["area"] == 1 and d["center_mm"][1] < -310]
    for i in ids:
        proposals = [
            (s, r["port"])
            for k in ["matrix", "dense-matrix", "throat"]
            for r in src[k]
            if r["id"] == i
            for s in r["offers"]
        ]
        proposals.sort(key=lambda e: e[0]["gravity_change_deg"] - 0.35 * min(e[0]["gaps_mm"]))
        if not proposals and t[i]["area"] == 1:
            # A1-024 and the corner targets lacked archived offers. Transfer a
            # nearby real window only as a seed; rays must hit the new owner.
            y = np.asarray(t[i]["center_mm"])
            donor = min(
                (
                    r
                    for r in src["dense-matrix"]
                    if r["offers"] and r["area"] == 1 and r["port"] == "oval"
                ),
                key=lambda r: np.linalg.norm(y - np.asarray(t[r["id"]]["center_mm"])),
            )
            for s in donor["offers"]:
                trial = {**s["custom_window"]}
                trial["head_mm"] = np.array(trial["head_mm"]) + (y - t[donor["id"]]["center_mm"])
                proposals.append(({**s, "custom_window": trial}, "oval"))
        for k, (r, label) in enumerate(proposals[: a.count]):
            key = i + "_" + a.tag + str(k)
            if (J / "free" / (key + ".json")).exists():
                continue
            seed = {x: bank[x][r["seed"]] for x in ["root_frame", "z", "tension"]}
            m = r["custom_window"] if "custom_window" in r else wins[i][r["window"]]
            try:
                out = solve_free(w, ports[label], t[i], plant, seed, m, key, rate=a.rate, align=a.align)
            except FAILURES as e:
                save(J / "free" / (key + ".json"), dict(name=key, id=i, port=label, result=str(e)))
                print(key, "failed", e)
                continue
            if out["result"] == "loaded":
                break


if __name__ == "__main__":
    run()
