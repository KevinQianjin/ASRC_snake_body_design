"""M6 PA12 crown / inner-ring gauge strain at the redistributed states (linear superposition, no new FE solve).

Uses the per-mode 0.5/1.0 mm gauge strain tensors stored by the 28 Nov load-path attribution
(evening_20261128/results/attr_<variant>.npz: 3x3x15 per site; loads = [M6 end rotvec (3), station -12 mm
wrench (6), station +12 mm wrench (6)], the closeout_20261128 crown_mesh pipeline, q7 tier). The M6 inputs of
each new state are recomputed with evening_20261203/check_edge.inputs (the same guide_loads.record function
that produced rod_steps.npz). Check 1: the archived 3,405-state mission maxima of the 28 Nov JSON are
reproduced from rod_steps.npz. Check 2: inputs() reproduces rod_steps.npz at the archived source states.
"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; L = HERE.parent
sys.path.insert(0, str(L / "evening_20261203"))
from check_edge import plant, inputs, FeedbackDrive, SRC  # noqa: E402

SCREEN = 0.012
VARIANTS = ("native_control", "depth_0p42_g1")


def principal(modes, load):
    return float(np.abs(np.linalg.eigvalsh(np.einsum("ijm,m->ij", modes, load))).max())


def main():
    rod, _ = plant(); drive = FeedbackDrive(rod, 1., 1.)
    S = np.load(L / "evening_20261125/results/rod_steps.npz")
    loads_arch = np.c_[S["end_rotvec"], S["station_wrench"][:, 0], S["station_wrench"][:, 1]]
    summ = json.load(open(RES / "summary.json"))
    arch = np.load(SRC / "controller_states.npz")
    cases, repro = [], {}
    for s, r in summ.items():
        s = int(s)
        z = arch["motion_z"][s]; T = arch["motion_tensions_N"][s].reshape(3, 4)
        e, W = inputs(rod, z, T, "M6")
        repro[s] = float(np.abs(np.r_[e, W.ravel()] - loads_arch[s]).max())
        cases.append((f"archived_{s}", np.r_[e, W[0], W[1]], r["archived_M6_bend_deg"]))
        f = np.load(RES / f"steps_s{s}_cap249_min_bc.npz"); i = int(np.where(f["step"] == r["accepted_step"])[0][0])
        zz, R = f["z"][i], f["rest_m"][i]; TT = drive.force(zz, R)
        e, W = inputs(rod, zz, TT, "M6")
        cases.append((f"s{s}_step{r['accepted_step']}", np.r_[e, W[0], W[1]], r["M6_bend_deg"]))
    out = dict(input_reproduction_max_abs=repro, screen=SCREEN, variants={})
    for v in VARIANTS:
        modes = np.load(L / f"evening_20261128/results/attr_{v}.npz")
        ref = json.load(open(L / f"evening_20261128/results/attr_{v}.json"))["sites"]
        vres = dict(mission_max_reproduction={}, cases={})
        for key in modes.files:
            site, rad = key.split("__r")
            mm = max(principal(modes[key], l) for l in loads_arch[::1])
            vres["mission_max_reproduction"][key] = dict(recomputed=mm, archived=ref[site][rad]["mission_max"])
        for name, load, bend in cases:
            vals = {k: principal(modes[k], load) for k in modes.files}
            g05 = {k: x for k, x in vals.items() if k.endswith("__r0.5")}
            kmax = max(g05, key=g05.get)
            vres["cases"][name] = dict(M6_FE_bend_deg=bend, max_0p5mm=g05[kmax], max_site=kmax,
                                       inner_rings_0p5mm=vals.get("peak_inner_rings__r0.5"), all=vals)
            print(v, name, f"M6 {bend:.1f} deg  max 0.5 mm gauge {100*g05[kmax]:.3f}% ({kmax})  inner rings {100*vals.get('peak_inner_rings__r0.5', np.nan):.3f}%", flush=True)
        out["variants"][v] = vres
    (RES / "m6_crown_strain.json").write_text(json.dumps(out, indent=2) + "\n")
    worst = max(abs(x["recomputed"] - x["archived"]) for v in out["variants"].values() for x in v["mission_max_reproduction"].values())
    print("input reproduction", repro, "mission-max reproduction worst abs diff", worst)


RES = HERE / "results"
if __name__ == "__main__":
    main()
