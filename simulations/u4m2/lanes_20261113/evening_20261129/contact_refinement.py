"""Rod-element refinement at the M5 contact states: is the node-only bore contact resolved?

``CoupledModel`` penalises rod *nodes* inside each bore band, but reports the gap from 9 sub-samples
per element.  If the reported overlap shrinks with h, it is a discretisation artefact; if a positive
contact force persists, the contact is real.  Output: results/contact_refinement.json
"""
import json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import m5_coupled as MC  # noqa: E402

CN = MC.CN
cal = np.load(MC.MORNING / "results/frame_calibration.npz")
ring_z = np.load(CN.EV26 / "results/unit_poses.npz")["ring_z"]
S = dict(np.load(HERE / "results/rod_steps_M5.npz"))
out = {}
for h, nls in ((1.0, 3), (0.5, 6), (0.25, 8)):
    model = CN.CoupledModel(cal["K_locals"], ring_z, h=h)
    for s in (895, 1779):
        for fol in (False, True):
            _, r = MC.solve(model, S, s, follower=fol, nls=nls)
            out[f"h{h}_s{s}_{'follower' if fol else 'D0'}"] = r
            print(h, s, fol, {k: r.get(k) for k in ("min_gap_mm", "min_gap_ring", "total_contact_force_N",
                                                    "max_niti_bending_strain", "rod_axial_force_mean_N", "res_inf")}, flush=True)
(HERE / "results/contact_refinement.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
