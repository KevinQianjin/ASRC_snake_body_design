"""M5/M6 +/-12 mm guide-station wrench magnitudes (inputs of the edge-contact model) for archived and redistributed states."""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_edge import plant, inputs, FeedbackDrive, SRC  # noqa: E402
rod, _ = plant(); drive = FeedbackDrive(rod, 1., 1.)
arch = np.load(SRC / "controller_states.npz")
cases = [(f"archived_{s}", arch["motion_z"][s], arch["motion_tensions_N"][s].reshape(3, 4)) for s in (1843, 1760)]
for p in sorted((HERE / "results").glob("final_*.npz")):
    f = np.load(p); cases.append((p.stem, f["z"], drive.force(f["z"], f["rest_m"])))
out = {}
for name, z, T in cases:
    row = dict(peak_tension_N=float(T.max()), group_sum_N=T.sum(1).round(2).tolist())
    for m in ("M5", "M6"):
        end, W = inputs(rod, z, T, m)
        row[m] = dict(end_bend_deg=float(np.degrees(np.linalg.norm(end))),
                      station_force_N=np.linalg.norm(W[:, :3], axis=1).round(2).tolist(),
                      station_moment_Nmm=np.linalg.norm(W[:, 3:], axis=1).round(1).tolist())
    out[name] = row; print(name, json.dumps(row), flush=True)
(HERE / "results/station_wrenches.json").write_text(json.dumps(out, indent=2) + "\n")
