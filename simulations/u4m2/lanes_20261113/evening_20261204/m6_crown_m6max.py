"""M6 crown 0.5 mm gauge strain (28 Nov stored modes, native control and 0.42 mm G1) at the last step of the
M6-capped min_bc command paths (steps_*_M6max*.npz). Same superposition as m6_crown_check.py."""
import glob, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; L = HERE.parent
sys.path.insert(0, str(HERE))
from m6_crown_check import plant, inputs, FeedbackDrive, principal, VARIANTS  # noqa: E402
rod, _ = plant(); drive = FeedbackDrive(rod, 1., 1.); out = {}
for p in sorted(glob.glob(str(HERE / "results/steps_*M6max*.npz"))):
    f = np.load(p); z, R = f["z"][-1], f["rest_m"][-1]; T = drive.force(z, R)
    e, W = inputs(rod, z, T, "M6"); load = np.r_[e, W[0], W[1]]
    row = dict(step=int(f["step"][-1]), M6_end_bend_deg=float(np.degrees(np.linalg.norm(e))), peak_tension_N=float(T.max()),
               group_sum_N=T.sum(1).tolist())
    for v in VARIANTS:
        modes = np.load(L / f"evening_20261128/results/attr_{v}.npz")
        row[v] = max(principal(modes[k], load) for k in modes.files if k.endswith("__r0.5"))
    out[Path(p).stem] = row; print(Path(p).stem, json.dumps(row), flush=True)
(HERE / "results/m6_crown_strain_M6max.json").write_text(json.dumps(out, indent=2) + "\n")
