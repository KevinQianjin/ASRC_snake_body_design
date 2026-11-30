"""Linear rod/bore radial clearance over all 3,405 states for M5 and M6 (superposed unit poses).

Uses the archived 26 Nov unit responses of the same cropped lattice with the CAD NiTi sleeve
(``evening_20261126/results/unit_poses.npz``: cad_sleeve_L66_rings / _d1) and the archived
``bore_contact.linear_offsets(..., "cad")`` measure; 3.30 mm is the Ø8.40 bore minus the Ø1.80 rod
radial clearance.  Linear kinematics beyond ~30 deg are a screening estimate only.
Output: results/linear_clearance.json
"""
import json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "evening_20261126"))
import bore_contact as BC  # noqa: E402

u = np.load(HERE.parent / "evening_20261126/results/unit_poses.npz")
out = {}
for m in ("M6", "M5"):
    S = np.load(HERE / f"results/rod_steps_{m}.npz")
    C = np.c_[S["end_rotvec"], S["station_wrench"][:, 0], S["station_wrench"][:, 1]]
    rings = np.einsum("rdk,sk->srd", u["cad_sleeve_L66_rings"], C)
    d1 = C @ u["cad_sleeve_L66_d1"].T
    gap = 3.30 - BC.linear_offsets(rings, d1, u["ring_z"], "cad")
    bend = np.degrees(np.linalg.norm(S["end_rotvec"][:, :2], axis=1))
    s, r = np.unravel_index(np.argmin(gap), gap.shape)
    small = bend <= 30
    out[m] = dict(min_gap_mm=float(gap[s, r]), state=int(s), ring=f"ring_{r}", bend_deg=float(bend[s]),
                  states_gap_below_0p25=int((gap.min(1) < 0.25).sum()), states_negative=int((gap.min(1) < 0).sum()),
                  min_gap_states_bend_le_30deg=float(gap[small].min()),
                  per_ring_min_mm=gap.min(0).round(4).tolist())
    print(m, out[m])
(HERE / "results/linear_clearance.json").write_text(json.dumps(out, indent=2) + "\n")
