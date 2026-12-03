"""Summarise the edge contact submodel runs: convergence, strength screens, plastic-flattening
estimate, and the summary figure (Evening 2 Dec 2026)."""
import json
import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import edge_submodel as M

R = Path("results")
rows = [json.loads(l) for f in ("edge_submodel_envelope.jsonl", "edge_submodel_large_radius.jsonl")
        for l in open(R / f)]

# PA12 strength values: only the EOS PA 2200 data sheet tensile strength (50 MPa) is cited in the
# repository; the yield stress of the printed lot is unknown. 40 MPa is a sensitivity value.
SIGMA_Y = {"50 MPa (EOS tensile strength, upper bound)": 50.0, "40 MPa (sensitivity)": 40.0}
HARDNESS_FACTOR = 2.8          # fully plastic mean pressure ~ 2.8-3 sigma_y (Tabor); polymers often lower
SHAKEDOWN_P0_OVER_K = 4.7      # frictionless point contact, elastic-perfectly plastic (Johnson 1985)
# 30 Nov edge-radius re-solves (states 895 / 1,779): contact force ratio vs the sharp edge
FORCE_RATIO = {"ring_0": {0.25: (20.6 / 22.29 + 20.76 / 22.466) / 2, 0.5: (18.82 / 22.29 + 18.99 / 22.466) / 2},
               "ring_1": {0.25: (11.61 / 12.165 + 11.72 / 12.279) / 2, 0.5: (11.05 / 12.165 + 11.16 / 12.279) / 2}}

conv, table = [], []
for ring in ("ring_0", "ring_1"):
    for r_e in sorted({r["r_edge_mm"] for r in rows if r["ring"] == ring}):
        by = {r["N"]: r for r in rows if r["ring"] == ring and r["r_edge_mm"] == r_e}
        f, c = by[256], by[128]
        dp = abs(f["p_max_MPa"] - c["p_max_MPa"]) / f["p_max_MPa"]
        dv = abs(f["vm_max_MPa"] - c["vm_max_MPa"]) / f["vm_max_MPa"]
        dh = abs(f["hemi05_max_abs_principal_pct"] - c["hemi05_max_abs_principal_pct"]) / f["hemi05_max_abs_principal_pct"]
        conv.append({"ring": ring, "r_edge_mm": r_e, "dp_max": dp, "dvm_max": dv, "dhemi": dh,
                     "pass_5pct": bool(max(dp, dh) < 0.05)})
        k = f["vm_max_MPa"]
        table.append({
            "ring": ring, "r_edge_mm": r_e, "force_N": f["force_N"], "p_max_MPa": f["p_max_MPa"],
            "p_mean_MPa": f["p_mean_MPa"], "contact_area_mm2": f["contact_area_mm2"],
            "contact_half_extent_mm": f["contact_half_extent_mm"], "a_over_r_edge": f["a_over_r_edge"],
            "halfspace_valid": f["halfspace_valid"], "vm_max_MPa": k, "vm_depth_mm": f["vm_max_depth_mm"],
            "hemi05_pct": f["hemi05_max_abs_principal_pct"],
            "vm_over_sigma_y50": k / 50.0,
            "p0_over_shakedown_sigma_y50": f["p_max_MPa"] / (SHAKEDOWN_P0_OVER_K * 50.0 / math.sqrt(3)),
            # Hertzian scaling p, vm ~ F^(1/3): force at which first yield (vm = 50 MPa) or the
            # shakedown limit (p0 = 4.7 k) would be reached at this edge radius
            "F_first_yield_sigma50_N": f["force_N"] * (50.0 / k) ** 3,
            "F_shakedown_sigma50_N": f["force_N"] * ((SHAKEDOWN_P0_OVER_K * 50.0 / math.sqrt(3)) / f["p_max_MPa"]) ** 3,
            "p_max_with_30nov_force_reduction_MPa": (f["p_max_MPa"] * FORCE_RATIO[ring][r_e] ** (1 / 3)
                                                     if r_e in FORCE_RATIO[ring] else None),
        })

# plastic flattening estimate: rigid-plastic, area {gap <= delta} carries F at H = 2.8 sigma_y
recs = M.load_records([f"../evening_20261201/results/{n}" for n in
                       ("contact_loads_s1760.jsonl", "contact_loads_s1812.jsonl", "contact_loads_s1843.jsonl")])
plastic = []
for ring in ("ring_0", "ring_1"):
    rec = next(r for r in recs[ring] if r["step"] == 1843)
    pts = np.array(rec["rod_point_local_mm"])
    if rec["surface_point_local_mm"][0][2] < 0:
        pts = pts * np.array([1, 1, -1])
    t = pts[-1] - pts[0]; t /= np.linalg.norm(t)
    F = max(r["force_N"] for r in rows if r["ring"] == ring)
    for r_e in (0.05, 0.25, 0.5, 1.0):
        X0, n, axn, _ = M.contact_frame(pts.mean(0), t, r_e)
        Lw, N = 1.2, 241
        xs = np.linspace(-Lw, Lw, N); X, Y = np.meshgrid(xs, xs, indexing="ij")
        g, _, _ = M.gap_function(X0, n, axn, t, r_e, X, Y)
        dA = (xs[1] - xs[0]) ** 2
        gs = np.sort(g.ravel())
        for label, sy in SIGMA_Y.items():
            A_req = F / (HARDNESS_FACTOR * sy)
            k = int(math.ceil(A_req / dA))
            plastic.append({"ring": ring, "r_edge_mm": r_e, "sigma_y_MPa": sy, "H_MPa": HARDNESS_FACTOR * sy,
                            "area_required_mm2": A_req, "flattening_depth_mm": float(gs[k]),
                            "force_N": F})

summary = {"convergence_128_vs_256": conv, "table": table, "plastic_flattening": plastic,
           "assumptions": {"E_star_MPa": M.E_STAR, "sigma_y_MPa": list(SIGMA_Y.values()),
                           "hardness_factor": HARDNESS_FACTOR, "shakedown_p0_over_k": SHAKEDOWN_P0_OVER_K,
                           "force_ratio_30nov": {k: {str(a): b for a, b in v.items()} for k, v in FORCE_RATIO.items()}}}
(R / "summary.json").write_text(json.dumps(summary, indent=1))

print("convergence (128 vs 256):", all(c["pass_5pct"] for c in conv),
      "max dp %.4f%% dhemi %.2f%%" % (100 * max(c["dp_max"] for c in conv), 100 * max(c["dhemi"] for c in conv)))
print(f"{'ring':6} {'r_e':>5} {'F':>6} {'pmax':>7} {'pmean':>7} {'vm':>6} {'z_vm':>6} {'a/r':>5} {'valid':>5} {'hemi%':>6} {'vm/50':>6} {'p0/sd':>6} {'p_red':>6}")
for t in table:
    print(f"{t['ring']:6} {t['r_edge_mm']:5.2f} {t['force_N']:6.2f} {t['p_max_MPa']:7.1f} {t['p_mean_MPa']:7.1f} "
          f"{t['vm_max_MPa']:6.1f} {t['vm_depth_mm']:6.3f} {t['a_over_r_edge']:5.2f} {str(t['halfspace_valid']):>5} "
          f"{t['hemi05_pct']:6.2f} {t['vm_over_sigma_y50']:6.2f} {t['p0_over_shakedown_sigma_y50']:6.2f} "
          f"{(t['p_max_with_30nov_force_reduction_MPa'] or float('nan')):6.1f} "
          f"Fy={t['F_first_yield_sigma50_N']:6.2f} Fsd={t['F_shakedown_sigma50_N']:6.2f}")
for p in plastic:
    print(f"plastic {p['ring']} r_e={p['r_edge_mm']:.2f} sy={p['sigma_y_MPa']:.0f}: A={p['area_required_mm2']:.3f} mm2 depth={1000*p['flattening_depth_mm']:.1f} um")

# figure
fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
cols = {"ring_0": "#2a6fdb", "ring_1": "#d9772b"}
for ring in ("ring_0", "ring_1"):
    tt = [t for t in table if t["ring"] == ring]
    re = [t["r_edge_mm"] for t in tt]
    for key, ls, lab in (("p_max_MPa", "-", "peak pressure"), ("vm_max_MPa", "--", "max von Mises (sub-surface)")):
        ax[0].plot(re, [t[key] for t in tt], ls, marker="o", color=cols[ring], label=f"{ring} {lab}")
        inval = [t for t in tt if not t["halfspace_valid"]]
        ax[0].plot([t["r_edge_mm"] for t in inval], [t[key] for t in inval], "x", color="k", ms=9)
    ax[2].plot(re, [t["hemi05_pct"] for t in tt], marker="o", color=cols[ring], label=ring)
ax[0].axhline(50, color="r", lw=1); ax[0].text(0.06, 53, "PA12 tensile strength 50 MPa (EOS data sheet)", color="r", fontsize=8)
ax[0].axhline(SHAKEDOWN_P0_OVER_K * 50 / math.sqrt(3), color="purple", lw=1, ls=":")
ax[0].text(0.06, 140, "point-contact shakedown p0 = 4.7k (k = 50/√3)", color="purple", fontsize=8)
ax[0].set_xscale("log"); ax[0].set_xlabel("bore exit edge radius r_e (mm)"); ax[0].set_ylabel("MPa")
ax[0].set_title("Elastic half-space contact, envelope force\n(x = half-space invalid, a/r_e > 0.5; r_e = 5 mm hypothetical)", fontsize=9)
ax[0].legend(fontsize=7)
# pressure map, ring_0 r_e = 0.5 mm
rec = next(r for r in recs["ring_0"] if r["step"] == 1843)
pts = np.array(rec["rod_point_local_mm"]); t = pts[-1] - pts[0]; t /= np.linalg.norm(t)
X0, n, axn, _ = M.contact_frame(pts.mean(0), t, 0.5)
N, L = 128, 0.35
dx = 2 * L / N; xs = (np.arange(N) - (N - 1) / 2) * dx; X, Y = np.meshgrid(xs, xs, indexing="ij")
g, _, _ = M.gap_function(X0, n, axn, t, 0.5, X, Y)
p, *_ = M.solve_contact(g, dx, dx, max(r["force_N"] for r in rows if r["ring"] == "ring_0"))
im = ax[1].imshow(p.T, origin="lower", extent=[-L, L, -L, L], cmap="viridis")
plt.colorbar(im, ax=ax[1], label="contact pressure (MPa)")
ax[1].set_xlabel("along rod axis (mm)"); ax[1].set_ylabel("across rod (mm)")
ax[1].set_title("ring_0 +z exit edge, r_e = 0.5 mm, F = 23.9 N", fontsize=9)
ax[2].axhline(1.2, color="r", lw=1); ax[2].text(0.06, 1.23, "1.2% screen", color="r", fontsize=8)
ax[2].set_xscale("log"); ax[2].set_ylim(0, 1.8); ax[2].set_xlabel("r_e (mm)")
ax[2].set_ylabel("max |principal| of mean strain, 0.5 mm hemisphere (%)")
ax[2].set_title("0.5 mm hemisphere strain at the edge (half-space;\nignores the corner's free faces)", fontsize=9)
ax[2].legend(fontsize=8)
fig.suptitle("M5 hub-ring bore exit edge: local rod-on-edge contact (Evening 2 Dec 2026; linear elastic, frictionless, no hardware data)", fontsize=10)
fig.tight_layout()
fig.savefig(R / "evening_20261202_summary.png", dpi=130)
print("figure written")
