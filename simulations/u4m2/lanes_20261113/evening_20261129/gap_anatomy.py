"""Where along ring_0 does the reported M5 overlap occur?  (node vs. between-node, band position)

Output: results/gap_anatomy.json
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
for h in (1.0, 0.5):
    model = CN.CoupledModel(cal["K_locals"], ring_z, h=h)
    x, r = MC.solve(model, S, 895, nls=3 if h == 1.0 else 6)
    om = S["end_rotvec"][895]
    R_d1 = CN.exp_so3(om)
    Rs, ps, _ = model.unpack_body(x[:model.n_body], R_d1)
    rn = model.rod_nodes(x, R_d1)
    rows = {}
    for b, ridx in enumerate(CN.RING_IDX[:2]):
        q = (rn - ps[ridx]) @ Rs[ridx]
        hb = model.ring_half[b]
        rho = np.hypot(q[:, 0], q[:, 1])
        band = np.abs(q[:, 2]) <= hb
        ss = np.linspace(0, 1, 9)[:, None, None]
        seg = (q[:-1][None] + ss * (q[1:] - q[:-1])[None]).reshape(-1, 3)
        ins = np.abs(seg[:, 2]) <= hb
        rs = np.hypot(seg[:, 0], seg[:, 1])
        k = np.flatnonzero(ins)[np.argmax(rs[ins])]
        rows[f"ring_{b}"] = dict(half_length_mm=float(hb), nodes_in_band=int(band.sum()),
                                 node_max_radial_mm=float(rho[band].max()) if band.any() else None,
                                 node_gap_mm=float(CN.C_RAD - rho[band].max()) if band.any() else None,
                                 sample_gap_mm=float(CN.C_RAD - rs[k]), sample_axial_mm=float(seg[k, 2]),
                                 nearest_outside_node_radial_mm=float(rho[~band][np.argmin(np.abs(np.abs(q[~band, 2]) - hb))]))
    out[f"h{h}"] = dict(converged=r["converged"], res_inf=r["res_inf"], contact_force_N=r["total_contact_force_N"], rings=rows)
    print(h, json.dumps(out[f"h{h}"], indent=0))
(HERE / "results/gap_anatomy.json").write_text(json.dumps(out, indent=1) + "\n")
