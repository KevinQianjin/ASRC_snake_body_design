"""Contact-aware bend redistribution (second stage; evening 4 Dec 2026). Copy of evening_20261203/redistribute.py
with ONE addition: optional linearised caps on the M5 (and M6) +/-12 mm guide-station force magnitudes, the
edge-contact model input that the 3 Dec run found to govern M5 rod/bore contact (--station-max, --m6-station-max).
Station forces are computed with evening_20261203/check_edge.inputs (cycle_closeout_20261119 guide_loads.record).
Original docstring follows.

Bend-redistribution feasibility at one archived 500 g pose (first stage, one pose; NOT a motion replay).

Starting from an archived controller equilibrium (cycle_closeout_20261119 yaw/pitch motion trace), move the
twelve rope tensions along a sequence of quasi-static equilibria that keeps the measured head yaw/elevation
at the archived values while reducing the M5 end bend (same rod_rotations metric as evening_20261129).

Per step (fixed-winch formulation, the archived LengthDrive rope law): linearise bend_M5, bend_M6, yaw and
elevation in the twelve rest lengths R via the exact equilibrium sensitivity dz/dR, solve an LP for dR (trust
region; tensions 3 N to --tmax, linearised), re-equilibrate z by Newton on the fixed-winch potential, accept only
if head angles stay within 0.5 deg, M5 does not increase and tensions stay in bounds.
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.linalg import cho_factor, cho_solve, eigvalsh
HERE = Path(__file__).resolve().parent; L = HERE.parent
sys.path.insert(0, str(L / "cycle_closeout_20261119"))
sys.path.insert(0, str(L.parent / "backbone_20261108"))
sys.path.insert(0, str(L / "evening_20261129"))
sys.path.insert(0, str(L / "evening_20261203"))
from replay import plant  # noqa: E402
from closed_loop_cycle import FeedbackDrive, angles, inspect, to_tank  # noqa: E402
from length_cycle import FastTank  # noqa: E402
import m5_rod_steps as MS  # noqa: E402
from check_edge import inputs as edge_inputs  # noqa: E402


def station_forces(rod, z, T, module):
    """|F| (N) at the -12 mm and +12 mm guide stations of a module (edge-contact model input)."""
    return np.linalg.norm(edge_inputs(rod, z, np.asarray(T).reshape(3, 4), module)[1][:, :3], axis=1)

SRC = L / "cycle_closeout_20261119/results/yaw_pitch"
TMIN, TMAX = 3.0, 250.0


def bends(rod, z):
    det = rod.base.kinematic_metrics(z)[1]
    b5 = np.degrees(np.linalg.norm(MS.rod_rotations(rod.base, det, 4)[0]))
    b6 = np.degrees(np.linalg.norm(MS.rod_rotations(rod.base, det, 5)[0]))
    F = det["frames"]
    mods = [np.degrees(np.arccos(np.clip((np.trace(F[8*k].T @ F[8*k+8]) - 1) / 2, -1, 1))) for k in range(6)]
    return b5, b6, mods


def feats(rod, z):
    y, e = angles(rod, z)
    b5, b6, _ = bends(rod, z)
    return np.array([b5, b6, y, e])


def fw_hessian(rod, drive, z, R):
    T = drive.force(z, R); J = rod.control_jacobian(z); act = T.ravel() > 1e-8
    H = rod.hessian(z, T)
    H += J[act].T @ ((drive.ea / R.ravel()[act])[:, None] * J[act])
    return H, J, T


def tank_gap(rod, tank, z):
    """Allowance-adjusted tank clearance (mm), the same construction as closed_loop_cycle.inspect at clamp 15 mm."""
    _, _, world = rod.metrics(z, np.zeros((3, 4)))
    return float(tank.clearance(to_tank(world * 1000, 20, 15.0, tank.entry_h))[0]) - 1.5


def equilibrate(rod, drive, z, R, tol=1e-9, maxit=40):
    """Fixed-winch Newton with Armijo line search on the total (rope-elastic) potential."""
    for it in range(maxit):
        E0, g = drive.energy(z, R)
        r = rod.residual(g)
        if r < tol:
            return z, r, it
        H = fw_hessian(rod, drive, z, R)[0]
        try:
            dz = -cho_solve(cho_factor(H), g)
        except np.linalg.LinAlgError:
            w, V = np.linalg.eigh(H); dz = -V @ ((V.T @ g) / np.maximum(np.abs(w), 1e-3))
        a = 1.0
        while a > 1e-5:
            zn = z + a * dz
            if drive.energy(zn, R)[0] <= E0 + 1e-4 * a * (g @ dz):
                break
            a *= 0.5
        z = zn
    r = rod.residual(drive.energy(z, R)[1])
    return (z if r < 1e-7 else None), r, maxit


def sensitivities(rod, drive, z, R, h=1e-6):
    """d(features)/dR and dT/dR at a fixed-winch equilibrium (R in metres)."""
    H, J, T = fw_hessian(rod, drive, z, R)
    Lf = rod.evaluate(z, detail=True)[2]["rope_lengths"].ravel() + drive.free
    dTdR_direct = -drive.ea * Lf / R.ravel() ** 2
    dZ = -cho_solve(cho_factor(H), J.T * dTdR_direct[None, :])  # (n,12)
    dT = (drive.ea / R.ravel())[:, None] * (J @ dZ) + np.diag(dTdR_direct)
    dT[T.ravel() <= 1e-8] = 0.0
    f0 = feats(rod, z); G = np.empty((4, 12))
    for i in range(12):
        s = h / max(np.linalg.norm(dZ[:, i]), 1e-12)
        G[:, i] = (feats(rod, z + s * dZ[:, i]) - feats(rod, z - s * dZ[:, i])) / (2 * s)
    return f0, G, dT, dZ, T.ravel()


def run(a):
    rod, _ = plant()
    d = np.load(SRC / "controller_states.npz")
    z = d["motion_z"][a.state].copy(); T = d["motion_tensions_N"][a.state].ravel().copy()
    R0 = d["motion_rest_m"][a.state]
    drive = FeedbackDrive(rod, 1., 1.); tank = FastTank()
    target = angles(rod, z)
    out = a.out; out.mkdir(parents=True, exist_ok=True)
    rows = []; t0 = time.time(); trust = a.trust

    def record(k, z, T, note):
        b5, b6, mods = bends(rod, z)
        rest = drive.inverse(z, np.asarray(T).reshape(3, 4))
        m, _ = inspect(rod, drive, z, rest, dict(clamp_s_mm=15.0), tank, target)
        row = dict(step=k, note=note, M5_bend_deg=b5, M6_bend_deg=b6, module_frame_bend_deg=mods,
                   yaw_deg=m["yaw_deg"], elevation_deg=m["elevation_deg"],
                   yaw_error_deg=m["yaw_error_deg"], elevation_error_deg=m["elevation_error_deg"],
                   tensions_N=T.tolist(), min_tension_N=float(T.min()), max_tension_N=float(T.max()),
                   rest_m=rest.ravel().tolist(), tank_clearance_after_allowance_mm=m["clearance_mm"] - 1.5,
                   fixed_winch_min_eig=m["minimum_eigenvalue"], residual=m["residual"],
                   geometry_pass=m["geometry_pass"], checks_pass=m["checks_pass"],
                   head_tank_mm=m["head_tank_mm"], elapsed_s=time.time() - t0,
                   M5_station_force_N=station_forces(rod, z, T, "M5").tolist(), M6_station_force_N=station_forces(rod, z, T, "M6").tolist())
        rows.append(row)
        print(f"{k:3d} {note:10s} M5 {b5:6.2f} M6 {b6:6.2f} mods {np.round(mods,1)} yaw {m['yaw_deg']:.3f} el {m['elevation_deg']:.3f} "
              f"T[{T.min():.2f},{T.max():.1f}] tank {m['clearance_mm']-1.5:.1f} eig {m['minimum_eigenvalue']:.3g} {time.time()-t0:.0f}s", flush=True)
        with (out / f"path_s{a.state}_cap{a.tmax:g}_{a.mode}{a.tag}.jsonl").open("a") as f:
            f.write(json.dumps(row) + "\n")
        return row

    (out / f"path_s{a.state}_cap{a.tmax:g}_{a.mode}{a.tag}.jsonl").unlink(missing_ok=True)
    record(0, z, T, "archived")
    R = R0.copy(); hist = []
    for k in range(1, a.steps + 1):
        if time.time() - t0 > a.budget:
            print("budget stop"); break
        f0, G, dTdR, dZ, T = sensitivities(rod, drive, z, R)
        err = f0[2:] - target
        if a.mode == "min_m5" and f0[0] <= a.goal + 0.25 and np.abs(err).max() < 0.05:
            print("goal reached"); break
        tr = trust / 1000.0
        # LP in dR (m): min dB5 ; angles restored ; tension bounds linearised ; |dR| <= trust
        A_eq = G[2:]; b_eq = -err
        # do not drive M5 below the goal (the archived target is M5 <= ~40 deg; overshoot only loads M6)
        A_ub = np.r_[dTdR, -dTdR, -G[0:1]]; b_ub = np.r_[np.maximum(a.tmax - T, 0), np.maximum(T - TMIN, 0), [f0[0] - a.goal]]  # 4 Dec: never demand a bound recovery in one step
        for gi, cap in ((1, a.b_sum_max), (2, a.c_sum_max)):  # groups B (M5 end) and C (M6 end) load the M5 guides
            if cap is not None:
                # ramped cap (4 Dec addition): when the current sum is above the cap, require a reduction of at most
                # --cap-ramp N per step instead of the full jump (the 3 Dec hard cap is LP-infeasible from the archived
                # state when the cap is below the archived group sum)
                S = T[4 * gi:4 * gi + 4].sum(); lim = max(cap, S - a.cap_ramp)
                A_ub = np.r_[A_ub, [dTdR[4 * gi:4 * gi + 4].sum(0)]]; b_ub = np.r_[b_ub, [lim - S]]
        for mod, cap in (("M5", a.station_max), ("M6", a.m6_station_max)):
            if cap is not None:
                F0 = station_forces(rod, z, T, mod); GF = np.empty((2, 12))
                for i in range(12):
                    sc = 1e-6 / max(np.linalg.norm(dZ[:, i]), 1e-12)
                    GF[:, i] = (station_forces(rod, z + sc * dZ[:, i], T + sc * dTdR[:, i], mod)
                                - station_forces(rod, z - sc * dZ[:, i], T - sc * dTdR[:, i], mod)) / (2 * sc)
                A_ub = np.r_[A_ub, GF]; b_ub = np.r_[b_ub, cap - F0]
        if a.tank_min is not None:
            g0 = tank_gap(rod, tank, z); gT = np.empty(12)
            for i in range(12):
                sc = 1e-5 / max(np.linalg.norm(dZ[:, i]), 1e-12)
                gT[i] = (tank_gap(rod, tank, z + sc * dZ[:, i]) - tank_gap(rod, tank, z - sc * dZ[:, i])) / (2 * sc)
            A_ub = np.r_[A_ub, [-gT]]; b_ub = np.r_[b_ub, [g0 - a.tank_min - a.tank_margin]]
        if a.mode == "minimax" and max(f0[0] - a.goal, f0[1] - a.m6_limit) <= -0.25 and np.abs(err).max() < 0.05:
            print("both limits met"); break
        if a.mode == "minimax":
            # variables (dR, t): minimise t with M5 - 40 <= t and M6 - m6_limit <= t (linearised)
            A_ub = np.r_[np.c_[A_ub[:24], np.zeros(24)], [np.r_[G[0], -1.0]], [np.r_[G[1], -1.0]],
                         np.c_[A_ub[25:], np.zeros(len(A_ub) - 25)]]
            b_ub = np.r_[b_ub[:24], [a.goal - f0[0], a.m6_limit - f0[1]], b_ub[25:]]
            lp = linprog(np.r_[np.zeros(12), 1.0], A_ub=A_ub, b_ub=b_ub, A_eq=np.c_[A_eq, np.zeros(2)], b_eq=b_eq,
                         bounds=[(-tr, tr)] * 12 + [(None, None)], method="highs")
            if lp.status == 0:
                lp.x = lp.x[:12]
                cur = max(f0[0] - a.goal, f0[1] - a.m6_limit)
                G0 = G[0] if f0[0] - a.goal >= f0[1] - a.m6_limit else G[1]
        elif a.mode == "min_bc":
            # 4 Dec: minimise the summed B+C (M5/M6-anchored) tension -- the M5 guide-station load -- at held head
            # pointing; optional ceiling on the M5 end bend (linearised)
            bc = T[4:12].sum()
            if bc <= a.bc_goal + 0.25 and np.abs(err).max() < 0.05:
                print("B+C goal reached"); break
            if a.m5_max is not None:
                A_ub = np.r_[A_ub, [G[0]]]; b_ub = np.r_[b_ub, [a.m5_max - f0[0]]]
            if a.m6_max is not None:  # ceiling on the M6 end bend; ramped like the group caps if currently above it
                A_ub = np.r_[A_ub, [G[1]]]; b_ub = np.r_[b_ub, [max(a.m6_max - f0[1], 0.0)]]
            A_ub = np.r_[A_ub, [-dTdR[4:12].sum(0)]]; b_ub = np.r_[b_ub, [bc - a.bc_goal]]  # do not overshoot the goal
            lp = linprog(dTdR[4:12].sum(0), A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=[(-tr, tr)] * 12, method="highs")
        else:
            lp = linprog(G[0], A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=[(-tr, tr)] * 12, method="highs")
        if lp.status != 0:
            # 4 Dec: with ramped caps a smaller trust region cannot restore feasibility; try a larger one first
            if a.grow_on_infeasible and trust < a.trust_max and not getattr(a, "_grown", False):
                trust = a.trust_max; a._grown = True; print("LP infeasible; retry with trust", trust); continue
            a._grown = False
            trust *= 0.5; print("LP infeasible", lp.message, "trust", trust)
            if trust < 1e-3: break
            continue
        a._grown = False
        dR = lp.x.reshape(3, 4)
        try:
            zn, res, it = equilibrate(rod, drive, z + dZ @ lp.x, R + dR)
            fn = feats(rod, zn) if zn is not None else None
        except ValueError as exc:  # e.g. C-rope bellmouth tangent domain exceeded at large M6 bend
            print("model domain:", exc); zn = None
        if zn is None:
            trust *= 0.5; print("equilibrium failed, trust", trust); continue
        Tn = drive.force(zn, R + dR).ravel()
        pred = G[0] @ lp.x
        worse = fn[0] > f0[0] + 0.02
        if a.mode == "minimax":
            pred = G0 @ lp.x
            worse = max(fn[0] - a.goal, fn[1] - a.m6_limit) > cur + 0.02
        if a.mode == "min_bc":
            pred = dTdR[4:12].sum(0) @ lp.x
            worse = Tn[4:12].sum() > T[4:12].sum() + 0.05 or (a.m5_max is not None and fn[0] > max(a.m5_max, f0[0]) + 0.5) \
                or (a.m6_max is not None and fn[1] > max(a.m6_max, f0[1]) + 0.5)
        for gi, cap in ((1, a.b_sum_max), (2, a.c_sum_max)):
            if cap is not None and Tn[4 * gi:4 * gi + 4].sum() > max(cap, T[4 * gi:4 * gi + 4].sum()) + 1.0:
                worse = True
        if a.tank_min is not None and tank_gap(rod, tank, zn) < a.tank_min:
            worse = True
        for mod, cap in (("M5", a.station_max), ("M6", a.m6_station_max)):
            if cap is not None and station_forces(rod, zn, Tn, mod).max() > cap + 1.0:
                worse = True
        if np.abs(fn[2:] - target).max() > 0.5 or worse or Tn.min() < TMIN - 0.5 or Tn.max() > a.tmax + 1:
            trust *= 0.5; print("rejected", np.round(fn, 3), Tn.min(), Tn.max(), "trust", trust)
            if trust < 1e-3: break
            continue
        if abs(pred) < (1e-3 if a.mode == "min_bc" else 1e-4) and np.abs(err).max() < 0.05:
            print("stationary: no further M5 reduction available"); break
        z, R = zn, R + dR; T = Tn
        if a.mode == "min_m5" and abs((fn[0] - f0[0]) - pred) < 0.3 * abs(pred): trust = min(trust * 1.5, a.trust_max)
        record(k, z, T, "step"); hist.append((k, z.copy(), R.copy()))
        if a.mode == "min_bc": trust = min(trust * 1.25, a.trust_max)
    # final polish of angles with no bend objective is implicit; save final state
    np.savez_compressed(out / f"final_s{a.state}_cap{a.tmax:g}_{a.mode}{a.tag}.npz", z=z, tensions_N=drive.force(z, R), rest_m=R, z0=d["motion_z"][a.state], rest0_m=R0)
    if hist:  # 4 Dec: every accepted step, for contact checks along the command path
        np.savez_compressed(out / f"steps_s{a.state}_cap{a.tmax:g}_{a.mode}{a.tag}.npz", step=np.array([h[0] for h in hist]),
                            z=np.array([h[1] for h in hist]), rest_m=np.array([h[2] for h in hist]))
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state", type=int, default=1843)
    p.add_argument("--goal", type=float, default=40.0)
    p.add_argument("--tmax", type=float, default=250.0)
    p.add_argument("--mode", choices=("min_m5", "minimax", "min_bc"), default="min_m5",
                   help="min_m5: reduce M5 to --goal; minimax: minimise max(M5 - goal, M6 - --m6-limit)")
    p.add_argument("--m6-limit", type=float, default=29.0)
    p.add_argument("--b-sum-max", type=float, help="cap on the summed B-group (M5-anchored) tension, N")
    p.add_argument("--c-sum-max", type=float, help="cap on the summed C-group (M6-anchored) tension, N")
    p.add_argument("--station-max", type=float, help="cap on each M5 +/-12 mm guide-station force magnitude, N")
    p.add_argument("--m6-station-max", type=float, help="cap on each M6 +/-12 mm guide-station force magnitude, N")
    p.add_argument("--bc-goal", type=float, default=0.0, help="min_bc: stop when the B+C tension sum reaches this, N")
    p.add_argument("--m5-max", type=float, help="min_bc: optional ceiling on the M5 end bend, deg")
    p.add_argument("--m6-max", type=float, help="min_bc: optional ceiling on the M6 end bend, deg")
    p.add_argument("--grow-on-infeasible", action="store_true", help="retry an infeasible LP once at --trust-max")
    p.add_argument("--cap-ramp", type=float, default=2.0, help="max required reduction of an over-cap group sum per step, N")
    p.add_argument("--tag", default="", help="suffix for output names")
    p.add_argument("--tank-min", type=float, default=5.0, help="allowance-adjusted tank clearance floor (mm)")
    p.add_argument("--tank-margin", type=float, default=1.0, help="extra linearisation margin on the tank constraint (mm)")
    p.add_argument("--trust", type=float, default=2.0)
    p.add_argument("--trust-max", type=float, default=10.0)
    p.add_argument("--steps", type=int, default=200)
    p.add_argument("--budget", type=float, default=1800)
    p.add_argument("--out", type=Path, default=HERE / "results")
    a = p.parse_args()
    run(a)
