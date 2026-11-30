"""M5 rod/bore clearance, NiTi strain and sleeve shear with the 27 Nov coupled corotational model.

Reuses ``morning_20261127/coupled_nonlinear.CoupledModel`` unchanged (corotational 7-segment lattice
calibrated on the same cropped Medium_Stiffness_96 lattice, extensible elastica NiTi rod, unilateral
bore contact).  M5 and M6 share the FE lattice crop (results/m5_m6_body_identity.json), so only the
mission loads change: ``results/rod_steps_M5.npz``.  The M6 run of the same driver is a reproduction
check against the archived morning result.  Output: results/coupled_<module>.json
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MORNING = HERE.parent / "morning_20261127"
sys.path.insert(0, str(MORNING))
import coupled_nonlinear as CN  # noqa: E402

KEEP = ("D1_rot_deg", "min_gap_mm", "min_gap_ring", "rod_axial_force_mean_N", "sleeve_bond_avg_shear_MPa",
        "max_niti_bending_strain", "max_niti_axial_strain", "total_contact_force_N",
        "sleeve_tip_moment_prox_Nmm", "sleeve_tip_moment_dist_Nmm")


TOL = 1e-5   # accepted residual (archived morning sweep retried above 1e-5)


def solve(model, S, s, follower=False, x0=None, nls=3):
    """Archived load stepping, with retries.  Divergent attempts are recorded, never hidden."""
    om = S["end_rotvec"][s]; Wm, Wp = S["station_wrench"][s, 0], S["station_wrench"][s, 1]
    best = None
    for k, (start, steps) in enumerate(((x0, nls), (None, nls + 3), (None, 2 * nls + 6), (None, 4 * nls + 12))):
        try:
            x, g = model.solve_step(om, Wm, Wp, x0=start, n_load_steps=steps, contact=True, follower_wrenches=follower)
            rep = model.report(x, om)
        except (ValueError, FloatingPointError, np.linalg.LinAlgError):
            continue
        r = float(np.max(np.abs(g)))
        if best is None or r < best[0]:
            best = (r, x, rep)
        if r <= TOL:
            break
    if best is None:
        return x0, dict(step=int(s), converged=False, res_inf=float("nan"))
    _, x, rep = best
    g = np.array([best[0]])
    row = {k: rep[k] for k in KEEP} | dict(step=int(s), gaps_mm=[b["gap_mm"] for b in rep["bores"]],
                                           res_inf=float(np.max(np.abs(g))), converged=bool(np.max(np.abs(g)) <= TOL))
    return x, row


def main(module, stride, out):
    t0 = time.monotonic()
    cal = np.load(MORNING / "results/frame_calibration.npz")
    ring_z = np.load(CN.EV26 / "results/unit_poses.npz")["ring_z"]
    S = dict(np.load(HERE / f"results/rod_steps_{module}.npz"))
    n = len(S["end_rotvec"])
    rot = np.degrees(np.linalg.norm(S["end_rotvec"], axis=1))
    phase = CN.ME.phase_of(n)
    pmax = {ph: int(np.flatnonzero(phase == i)[np.argmax(rot[phase == i])]) for i, ph in enumerate(CN.ME.PHASES)}
    key = sorted(set(pmax.values()) | {1709, 1796, 1812, 1843, 1866, 1869, 1884})
    model = CN.CoupledModel(cal["K_locals"], ring_z, h=1.0)
    keyrows = {}
    for s in key:
        _, r = solve(model, S, s)
        r["phase"] = CN.ME.PHASES[phase[s]]
        keyrows[str(s)] = r
        if not r["converged"]:
            print(module, s, r["phase"], "NOT CONVERGED", r.get("res_inf"), flush=True); continue
        print(module, s, r["phase"], f"{r['D1_rot_deg']:.1f}deg gap {r['min_gap_mm']:.3f} {r['min_gap_ring']} "
              f"eps {r['max_niti_bending_strain']*100:.2f}% N {r['rod_axial_force_mean_N']:+.2f} F {r['total_contact_force_N']:.2f} "
              f"|g| {r['res_inf']:.1e}", flush=True)
    sweep, x_prev = [], None
    steps = sorted(set(range(0, n, stride)) | set(key))
    for k, s in enumerate(steps):
        warm = x_prev is not None and abs(rot[s] - rot[steps[k - 1]]) < 12.0
        x_new, r = solve(model, S, s, x0=x_prev if warm else None)
        x_prev = x_new if r["converged"] else None
        sweep.append(r)
    ok = [r for r in sweep if r["converged"]]
    worst = sorted(ok, key=lambda r: r["min_gap_mm"])[:3]
    fine = CN.CoupledModel(cal["K_locals"], ring_z, h=0.5)
    sens = {}
    for r in worst:
        s = r["step"]
        sens[str(s)] = dict(h1p0=r, h0p5=solve(fine, S, s, nls=6)[1], follower_wrench=solve(model, S, s, follower=True)[1])
        print("sens", s, {k: (round(v["min_gap_mm"], 3), v["converged"]) for k, v in sens[str(s)].items() if "min_gap_mm" in v}, flush=True)
    fol = [solve(model, S, s, follower=True)[1] for s in key]
    doc = dict(module=module, source="morning_20261127/coupled_nonlinear.CoupledModel (unchanged)",
               loads=f"results/rod_steps_{module}.npz", stride=stride, phase_max_steps=pmax, key_steps=keyrows,
               key_steps_follower_wrench={str(r["step"]): r for r in fol},
               sweep_summary=dict(n_states=len(sweep), converged_states=len(ok), worst=worst[0],
                                  not_converged_steps=[r["step"] for r in sweep if not r["converged"]],
                                  negative_gap_states=int(sum(r["min_gap_mm"] < 0 for r in ok)),
                                  gap_below_0p25_states=int(sum(r["min_gap_mm"] < 0.25 for r in ok)),
                                  contact_states=int(sum(r["total_contact_force_N"] > 0 for r in ok)),
                                  max_niti_bending_strain=max(ok, key=lambda r: r["max_niti_bending_strain"]),
                                  max_abs_axial=max(ok, key=lambda r: abs(r["rod_axial_force_mean_N"])),
                                  max_res_inf_converged=max(r["res_inf"] for r in ok)),
               worst_state_sensitivity=sens, sweep_rows=sweep, elapsed_s=time.monotonic() - t0)
    Path(out).write_text(json.dumps(doc, indent=1, default=float) + "\n")
    print("done", out, f"{time.monotonic() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("module", choices=("M5", "M6"))
    p.add_argument("--stride", type=int, default=20)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    main(a.module, a.stride, a.out)
