"""Collect the evening_20261130 JSONL results into results/summary.json and a summary figure."""
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
R = HERE / "results"
ARCH = HERE.parent / "evening_20261129/results"


def rows(name):
    p = R / name
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def slim(r):
    keys = ("module", "step", "h_mm", "r_edge_mm", "k_l", "follower", "exact_rot", "converged", "res_inf",
            "lam_reached", "follower_mu_reached", "D1_rot_deg", "min_gap_mm", "min_gap_ring", "total_contact_force_N",
            "max_niti_bending_strain", "rod_axial_force_mean_N", "sleeve_bond_avg_shear_MPa", "seconds")
    d = {k: r.get(k) for k in keys}
    d["ring_force_N"] = [c["force_N"] for c in r["rings"]]
    d["ring_contact_z_local_mm"] = [c["contact_z_local_mm"] for c in r["rings"]]
    return d


groups = {k: [slim(r) for r in rows(f)] for k, f in dict(
    acceptance_h1="accept_h1.jsonl", acceptance_h05="accept_h05.jsonl", m6_reproduction="m6_repro.jsonl",
    edge_radius="edge_radius.jsonl", penalty_x5="penalty.jsonl", legacy_rotation_gradient="legacy_rot.jsonl",
    follower_homotopy="follower.jsonl", key_states="key_states.jsonl").items()}
sweep = []
for p in sorted(R.glob("yaw_subset_shard*.jsonl")):
    sweep += [slim(json.loads(l)) for l in p.read_text().splitlines()]
sweep.sort(key=lambda r: r["step"])

# h-convergence of the acceptance quantities
acc = {}
for s in (895, 1779):
    for fol in (False, True):
        src1 = groups["follower_homotopy"] if fol else groups["acceptance_h1"]
        src2 = groups["follower_homotopy"] if fol else groups["acceptance_h05"]
        a = [r for r in src1 if r["step"] == s and r["follower"] == fol and r["h_mm"] == 1.0]
        b = [r for r in src2 if r["step"] == s and r["follower"] == fol and r["h_mm"] == 0.5]
        if a and b:
            a, b = a[0], b[0]
            ch = {q: (b[q] - a[q]) / abs(a[q]) if a[q] and a["converged"] and b["converged"] else None for q in
                  ("total_contact_force_N", "max_niti_bending_strain", "rod_axial_force_mean_N")}
            acc[f"{s}_{'follower' if fol else 'D0'}"] = dict(
                both_converged=bool(a["converged"] and b["converged"]), rel_change_h1_to_h05=ch,
                passes_5pct=bool(a["converged"] and b["converged"] and all(abs(v) < 0.05 for v in ch.values() if v is not None)))

arch = {}
for p in ARCH.glob("sweep_M5_shard*of2.jsonl"):
    for l in p.read_text().splitlines():
        r = json.loads(l); arch[r["step"]] = r
summary = dict(acceptance=acc, groups=groups, yaw_subset=dict(
    n=len(sweep), converged=sum(r["converged"] for r in sweep),
    archived_converged_same_states=sum(arch[r["step"]]["converged"] for r in sweep if r["step"] in arch),
    contact_states=sum(r["converged"] and r["total_contact_force_N"] > 0 for r in sweep),
    max_contact_force=max((r for r in sweep if r["converged"]), key=lambda r: r["total_contact_force_N"], default=None),
    max_niti=max((r for r in sweep if r["converged"]), key=lambda r: r["max_niti_bending_strain"], default=None),
    max_ring_force_N=[max((r["ring_force_N"][b] for r in sweep if r["converged"]), default=None) for b in range(4)],
    rows=sweep))
(R / "summary.json").write_text(json.dumps(summary, indent=1, default=float) + "\n")

if sweep:
    ok = [r for r in sweep if r["converged"]]
    bad = [r for r in sweep if not r["converged"]]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
    rot = np.array([r["D1_rot_deg"] for r in ok])
    for b, c in zip(range(4), ("C0", "C1", "C2", "C3")):
        ax[0].scatter(rot, [r["ring_force_N"][b] for r in ok], s=14, c=c, label=f"ring_{b}")
    ax[0].set(xlabel="M5 FE end bend (deg)", ylabel="bore contact force on rod (N)", title="Ring contact force (sharp edge, h = 1 mm)")
    ax[0].legend()
    ax[1].scatter(rot, [100 * r["max_niti_bending_strain"] for r in ok], s=14, label="edge-contact model")
    ar = [arch[r["step"]] for r in ok if r["step"] in arch and arch[r["step"]]["converged"]]
    ax[1].scatter([a["D1_rot_deg"] for a in ar], [100 * a["max_niti_bending_strain"] for a in ar], s=14, marker="x", c="k",
                  label="archived node contact (converged)")
    ax[1].set(xlabel="M5 FE end bend (deg)", ylabel="NiTi peak bending strain (%)", title="NiTi strain"); ax[1].legend()
    ax[2].scatter(rot, [r["rod_axial_force_mean_N"] for r in ok], s=14)
    if bad:
        for a in ax:
            for r in bad:
                a.axvline(r["D1_rot_deg"], c="r", lw=0.5, alpha=0.4)
    ax[2].set(xlabel="M5 FE end bend (deg)", ylabel="rod axial force (N)", title="Rod axial force (red lines: not converged)")
    fig.suptitle("Evening 2026-11-30 — M5 yaw subset (stride-20 states with archived gap < 0.5 mm or non-convergence)")
    fig.tight_layout(); fig.savefig(R / "evening_20261130_summary.png", dpi=110)
print(json.dumps(acc, indent=1)); print({k: len(v) for k, v in groups.items()}, len(sweep))
