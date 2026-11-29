"""Per-module relative bend angles along the archived 28 Nov 500 g mission equilibria."""
import json
from pathlib import Path
import sys
import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
CLOSEOUT = HERE.parent / "closeout_20261128"
sys.path.insert(0, str(CLOSEOUT))
import mission_screen as ms  # noqa: E402

plant, _ = ms.replay.plant()
with np.load(CLOSEOUT / "results/mission/equilibria.npz") as z:
    steps, states = z["steps"], z["z"]
sub = plant.sub
angles = []
for state in states:
    frames = plant.base.kinematic_metrics(state)[1]["frames"]
    idx = list(range(0, len(frames), sub))
    if idx[-1] != len(frames) - 1:
        idx.append(len(frames) - 1)
    rel = [Rotation.from_matrix(frames[a].T @ frames[b]).magnitude() for a, b in zip(idx[:-1], idx[1:])]
    angles.append(np.degrees(rel))
angles = np.asarray(angles)
with np.load(ms.HERE.parent / "evening_20261125/results/rod_steps.npz") as s:
    m6 = np.degrees(np.linalg.norm(s["end_rotvec"][:, :2], axis=1))
corr = [float(np.corrcoef(angles[:, k], m6)[0, 1]) for k in range(angles.shape[1])]
rows = {}
for step in (913, 1001, 1709, 1869, 1884, 2390, 2819):
    rows[str(step)] = dict(module_bend_deg=angles[step].round(3).tolist(), total_deg=float(angles[step].sum()),
                           archived_M6_end_bend_deg=float(m6[step]))
out = dict(frames_per_module=sub, frames=len(plant.base.kinematic_metrics(states[0])[1]["frames"]),
           module_max_deg=angles.max(0).round(3).tolist(), module_max_state=angles.argmax(0).tolist(),
           correlation_with_archived_M6_end_rotation=corr, selected_states=rows)
(HERE / "results/module_bend.json").write_text(json.dumps(out, indent=2) + "\n")
np.savez_compressed(HERE / "results/module_bend.npz", steps=steps, module_bend_deg=angles)
print(json.dumps(out, indent=1))
