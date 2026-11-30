"""Checkpointed, sharded stride-20 coupled sweep (same solve() as m5_coupled.py); one JSON line per state.

Output: results/sweep_<module>_shard<i>of<n>.jsonl (appended as each state finishes, so an
interrupted run keeps its completed states; rerunning skips states already recorded).
"""
import argparse, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import m5_coupled as MC  # noqa: E402

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("module"); p.add_argument("shard", type=int); p.add_argument("nshards", type=int)
p.add_argument("--stride", type=int, default=20)
p.add_argument("--steps", type=int, nargs="+", help="explicit states instead of the stride sweep")
p.add_argument("--tag", default="")
a = p.parse_args()
CN = MC.CN
cal = np.load(MC.MORNING / "results/frame_calibration.npz")
ring_z = np.load(CN.EV26 / "results/unit_poses.npz")["ring_z"]
S = dict(np.load(HERE / f"results/rod_steps_{a.module}.npz"))
rot = np.degrees(np.linalg.norm(S["end_rotvec"], axis=1))
phase = CN.ME.phase_of(len(rot))
steps = (a.steps or list(range(0, len(rot), a.stride)))[a.shard::a.nshards]
out = HERE / f"results/sweep_{a.module}{a.tag}_shard{a.shard}of{a.nshards}.jsonl"
done = {json.loads(l)["step"] for l in out.read_text().splitlines()} if out.exists() else set()
model = CN.CoupledModel(cal["K_locals"], ring_z, h=1.0)
x_prev, last = None, None
for s in steps:
    if s in done:
        continue
    warm = x_prev is not None and last is not None and abs(rot[s] - rot[last]) < 12.0
    x, r = MC.solve(model, S, s, x0=x_prev if warm else None)
    x_prev, last = (x, s) if r["converged"] else (None, None)
    r["phase"] = CN.ME.PHASES[phase[s]]
    with out.open("a") as f:
        f.write(json.dumps(r, default=float) + "\n")
