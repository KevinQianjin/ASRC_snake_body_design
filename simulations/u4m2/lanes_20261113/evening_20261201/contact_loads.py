"""Export the resolved M5 rod/bore-edge contact loads in each hub ring's corotated (reference) frame.

Re-solves the requested M5 states with the 30 Nov ``EdgeContactModel`` (unchanged; h = 1 mm, sharp
edge, D0-frame station wrenches) and writes, per ring and per active contact sample, the contact point
on the rod centre line, the corresponding nearest point on the ring solid (bore exit edge) and the
force exerted *on the ring* -- all expressed in the ring's corotated frame, i.e. in the undeformed FE
reference frame used by the linear body screen.  The row also carries the 30 Nov summary values so the
re-solve can be checked against ``evening_20261130/results/key_states.jsonl`` / yaw-subset rows.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
EV30 = HERE.parent / "evening_20261130"
sys.path.insert(0, str(EV30))
import edge_contact as EC  # noqa: E402
CN = EC.CN


def nearest_on_ring(q, hb):
    """Nearest point of the sharp-edged ring solid {rho >= R_BORE, |z| <= hb} to points q (ring frame)."""
    rho = np.hypot(q[:, 0], q[:, 1]); u = q[:, :2] / rho[:, None]
    z = np.clip(q[:, 2], -hb, hb)
    r = np.maximum(rho, EC.R_BORE)
    return np.c_[r[:, None] * u, z]


def export(model, S, s):
    x, row = EC.run_state(model, S, s)
    om = S["end_rotvec"][s] * row["lam_reached"]
    R_d1 = CN.exp_so3(om)
    Rs, ps, _ = model.unpack_body(x[:model.n_body], R_d1)
    rn = model.rod_nodes(x, R_d1)
    rings = []
    for b, (ridx, (gN, fP, P)) in enumerate(zip(EC.RING_IDX, model.contact_terms(rn, Rs, ps))):
        act = gN.ravel() < 0
        q = (P.reshape(-1, 3)[act] - ps[ridx]) @ Rs[ridx]
        f_ring_local = fP.reshape(-1, 3)[act] @ Rs[ridx]          # force on the ring, ring frame
        surf = nearest_on_ring(q, model.ring_half[b]) if act.any() else np.zeros((0, 3))
        rings.append(dict(ring=f"ring_{b}", ring_index=ridx, ring_center_ref_mm=CN.P0_NODES[ridx].tolist(),
                          ring_rotation_deg=float(np.degrees(np.linalg.norm(CN.log_so3(Rs[ridx])))),
                          rod_point_local_mm=q.tolist(), surface_point_local_mm=surf.tolist(),
                          force_on_ring_local_N=f_ring_local.tolist(),
                          resultant_local_N=f_ring_local.sum(0).tolist(),
                          moment_about_center_local_Nmm=np.cross(surf, f_ring_local).sum(0).tolist()))
    row["export_rings"] = rings
    return row


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--steps", type=int, nargs="+", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    Kl, rz, S = EC.load("M5")
    model = EC.EdgeContactModel(Kl, rz, h=1.0)
    out = Path(a.out)
    done = {json.loads(l)["step"] for l in out.read_text().splitlines()} if out.exists() else set()
    for s in a.steps:
        if s in done:
            continue
        r = export(model, S, s)
        print(EC.short(r), flush=True)
        with out.open("a") as f:
            f.write(json.dumps(r, default=float) + "\n")
