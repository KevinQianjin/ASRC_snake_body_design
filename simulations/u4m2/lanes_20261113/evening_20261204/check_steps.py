"""Edge-inclusive M5/M6 rod/bore contact (evening_20261130 EdgeContactModel, unedited; same settings as
evening_20261203/check_edge.py) at selected accepted steps of a redistribution command path (steps_*.npz)."""
import argparse, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "evening_20261203"))
from check_edge import plant, inputs, FeedbackDrive, EC  # noqa: E402

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("steps_npz"); p.add_argument("--module", default="M5", choices=("M5", "M6"))
p.add_argument("--every", type=int, default=1); p.add_argument("--last", action="store_true", help="always include the last step")
p.add_argument("--steps", type=int, nargs="*", help="explicit step numbers (overrides --every)")
p.add_argument("--out", required=True)
a = p.parse_args()
rod, _ = plant(); drive = FeedbackDrive(rod, 1., 1.)
Kl, rz, _ = EC.load(a.module)
model = EC.EdgeContactModel(Kl, rz, h=1.0, r_edge=0.0, k_l=2.0e4, exact_rot=True)
f = np.load(a.steps_npz); n = len(f["step"])
idx = sorted(set(list(range(0, n, a.every)) + ([n - 1] if a.last else [])))
if a.steps:
    idx = [int(np.where(f["step"] == s)[0][0]) for s in a.steps]
with open(a.out, "a") as fo:
    for i in idx:
        z, R = f["z"][i], f["rest_m"][i]; T = drive.force(z, R)
        end, W = inputs(rod, z, T, a.module)
        _, r = EC.run_state(model, dict(end_rotvec=end[None], station_wrench=W[None]), 0)
        r.update(case=f"{Path(a.steps_npz).stem}:step{int(f['step'][i])}", module=a.module, step=int(f["step"][i]),
                 end_bend_deg=float(np.degrees(np.linalg.norm(end))), group_sum_N=T.sum(1).tolist(), peak_tension_N=float(T.max()),
                 station_force_N=np.linalg.norm(W[:, :3], axis=1).tolist())
        print(r["case"], EC.short(r), flush=True)
        fo.write(json.dumps(r, default=float) + "\n")
