"""Matched M5/M6 summary: gauge series vs module end bend, superposition cross-check, tier agreement.

Output: results/summary.json, results/gauge_series.npz
"""
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
R = HERE / "results"
EV28 = HERE.parent / "evening_20261128/results"
PH = [l.split(",") for l in (HERE.parent / "closeout_20261128/results/mission/phase_summary.csv").read_text().splitlines()[1:]]


def loads(m):
    S = np.load(R / f"rod_steps_{m}.npz")
    return (np.c_[S["end_rotvec"], S["station_wrench"][:, 0], S["station_wrench"][:, 1]],
            np.degrees(np.linalg.norm(S["end_rotvec"][:, :2], axis=1)))


def series(modes, C):
    return np.abs(np.linalg.eigvalsh(np.einsum("ijm,sm->sij", modes, C))).max(1)


def threshold(bend, eps, level):
    """Smallest bend above which the gauge exceeds `level` (least-squares line for bends > 10 deg)."""
    k = bend > 10
    slope, icpt = np.polyfit(bend[k], eps[k], 1)
    over = bend[eps > level]
    return dict(slope_pct_per_deg=float(slope * 100), intercept_pct=float(icpt * 100),
                line_crossing_deg=float((level - icpt) / slope), min_bend_of_exceeding_state_deg=float(over.min()) if len(over) else None)


C5, b5 = loads("M5"); C6, b6 = loads("M6")
q7, fine, m6 = (json.loads((R / f).read_text()) for f in ("m5_q7.json", "m5_fine.json", "m6_q7_repro.json"))
z5, zf, z6a = np.load(R / "m5_q7.npz"), np.load(R / "m5_fine.npz"), np.load(EV28 / "attr_native_control.npz")
out = dict(module_end_bend_max_deg=dict(M5=float(b5.max()), M6=float(b6.max())),
           M5_states_bend_gt_29deg=int((b5 > 29).sum()), M6_states_bend_gt_29deg=int((b6 > 29).sum()))
# 1. Superposition cross-check: archived M6 control modes x M5 loads must equal the new M5 run at the same site.
cross = series(z6a["peak_whole_lattice__r0.5"], C5).max()
out["superposition_check"] = dict(archived_M6_modes_with_M5_loads_pct=float(cross * 100),
                                  new_M5_run_at_same_site_pct=q7["sites"]["m6_crown_peak"]["0.5"]["mission_max"] * 100,
                                  M6_repro_vs_archived_pct=[m6["sites"]["peak_whole_lattice"]["0.5"]["mission_max"] * 100,
                                                            json.loads((EV28 / "attr_native_control.json").read_text())["sites"]["peak_whole_lattice"]["0.5"]["mission_max"] * 100])
# 2. Matched table.
rows, store = {}, {}
for label, key5, key6 in (("crown_peak_0.5", "peak_crown_neighborhood__r0.5", "peak_crown_neighborhood__r0.5"),
                          ("crown_peak_1.0", "peak_crown_neighborhood__r1.0", "peak_crown_neighborhood__r1.0"),
                          ("ring_1_0.5", "peak_inner_rings__r0.5", "peak_inner_rings__r0.5"),
                          ("ring_1_1.0", "peak_inner_rings__r1.0", "peak_inner_rings__r1.0"),
                          ("m6_crown_site_0.5", "m6_crown_peak__r0.5", "peak_whole_lattice__r0.5"),
                          ("ring3_arch_0.5", "ring3_arch__r0.5", "ring3_arch__r0.5")):
    e5, e6 = series(z5[key5], C5), series(z6a[key6], C6)
    store[label + "_M5"], store[label + "_M6"] = e5, e6
    rows[label] = dict(M5_max_pct=float(e5.max() * 100), M5_state=int(e5.argmax()), M6_max_pct=float(e6.max() * 100),
                       M6_state=int(e6.argmax()), ratio_M5_M6=float(e5.max() / e6.max()),
                       M5_states_gt_1p2=int((e5 > 0.012).sum()), M6_states_gt_1p2=int((e6 > 0.012).sum()),
                       M5_states_gt_0p98=int((e5 > 0.0098).sum()), M6_states_gt_0p98=int((e6 > 0.0098).sum()),
                       M5_vs_bend_1p2=threshold(b5, e5, 0.012), M6_vs_bend_1p2=threshold(b6, e6, 0.012),
                       M5_per_phase_max_pct={n: float(e5[int(a):int(b) + 1].max() * 100) for n, a, b, *_ in PH},
                       M6_per_phase_max_pct={n: float(e6[int(a):int(b) + 1].max() * 100) for n, a, b, *_ in PH})
out["matched"] = rows
# 3. Mesh tier agreement (same fixed centres; own peaks also listed).
tier = {}
for site, fsite in (("peak_crown_neighborhood", "m5_q7_crown_peak"), ("peak_inner_rings", "m5_q7_ring_1"),
                    ("m6_crown_peak", "m6_crown_peak"), ("m6_ring_1", "m6_ring_1"), ("ring0_arch", "ring0_arch")):
    for r in ("0.5", "1.0"):
        a, b = q7["sites"][site][r]["mission_max"], fine["sites"][fsite][r]["mission_max"]
        tier[f"{site}|{r}"] = dict(q7_pct=a * 100, fine_pct=b * 100, rel_change=float(b / a - 1))
tier["own_peaks_0.5"] = dict(q7_pct=q7["sites"]["peak_crown_neighborhood"]["0.5"]["mission_max"] * 100,
                             fine_pct=fine["sites"]["peak_crown_neighborhood"]["0.5"]["mission_max"] * 100)
tier["own_peaks_0.5"]["rel_change"] = tier["own_peaks_0.5"]["fine_pct"] / tier["own_peaks_0.5"]["q7_pct"] - 1
out["mesh_tiers"] = dict(q7=q7["mesh"]["tets"], fine=fine["mesh"]["tets"], sites=tier,
                         max_abs_rel_change_fixed_sites=max(abs(v["rel_change"]) for k, v in tier.items() if "|" in k))
out["element_peaks_q7_pct"] = {s: {k: v["strain"] * 100 for k, v in d.items()} for s, d in q7["element_center_peak_regions"].items()}
out["element_peaks_fine_pct"] = {s: {k: v["strain"] * 100 for k, v in d.items()} for s, d in fine["element_center_peak_regions"].items()}
a = q7["sites"]["peak_crown_neighborhood"]["0.5"]
out["M5_crown_attribution_at_max_pct"] = {k: v * 100 for k, v in a["attribution_at_max_signed"].items()}
out["M5_crown_rotation_only_pct"], out["M5_crown_wrench_only_pct"] = a["rotation_only_mission_max"] * 100, a["wrench_only_mission_max"] * 100
out["M5_crown_with_station_moments_removed_pct"] = {k: a["strain_with_group_removed_at_max"][k] * 100 for k in ("station0_moment", "station1_moment")}
def coupled_rows(m):
    """M6: complete m5_coupled.py output.  M5: checkpointed sweep_shard.py rows (the serial run timed out)."""
    if m == "M6":
        d = json.loads((R / "coupled_M6.json").read_text())
        return d["sweep_rows"], d["key_steps"]
    rows = [json.loads(l) for f in sorted(R.glob("sweep_M5_shard*of2.jsonl")) for l in f.read_text().splitlines()]
    key = [json.loads(l) for l in (R / "sweep_M5_key_shard0of1.jsonl").read_text().splitlines()] \
        if (R / "sweep_M5_key_shard0of1.jsonl").exists() else []
    return sorted(rows, key=lambda r: r["step"]), {str(r["step"]): r for r in key}


for m in ("M5", "M6"):
    crows, key = coupled_rows(m)
    ok = [r for r in crows if r["converged"]]
    planned = len(range(0, 3405, 20))
    summ = dict(stride=20, planned_sweep_states=planned if m == "M5" else len(crows), completed_states=len(crows),
                converged_states=len(ok), not_converged_steps=[r["step"] for r in crows if not r["converged"]],
                worst_converged=min(ok, key=lambda r: r["min_gap_mm"]),
                converged_negative_gap_states=int(sum(r["min_gap_mm"] < 0 for r in ok)),
                converged_gap_below_0p25_states=int(sum(r["min_gap_mm"] < 0.25 for r in ok)),
                converged_contact_force_states=int(sum(r["total_contact_force_N"] > 0 for r in ok)),
                first_converged_gap_below_0p25=min((r for r in ok if r["min_gap_mm"] < 0.25), key=lambda r: r["step"], default=None),
                min_bend_of_converged_contact_deg=min((r["D1_rot_deg"] for r in ok if r["total_contact_force_N"] > 0), default=None),
                max_bend_of_converged_no_contact_gap_ge_0p25_deg=max((r["D1_rot_deg"] for r in ok if r["min_gap_mm"] >= 0.25), default=None),
                max_niti_bending_strain_converged=max(ok, key=lambda r: r["max_niti_bending_strain"]))
    if m == "M5":
        by_phase = {}
        for r in crows:
            p = by_phase.setdefault(r.get("phase", "?"), dict(states=0, converged=0, min_gap_converged=None))
            p["states"] += 1
            if r["converged"]:
                p["converged"] += 1
                p["min_gap_converged"] = r["min_gap_mm"] if p["min_gap_converged"] is None else min(p["min_gap_converged"], r["min_gap_mm"])
        summ["per_phase"] = by_phase
    out[f"coupled_{m}"] = dict(summ, key_steps={k: {q: v.get(q) for q in ("D1_rot_deg", "min_gap_mm", "min_gap_ring",
                               "total_contact_force_N", "max_niti_bending_strain", "rod_axial_force_mean_N", "res_inf", "converged")}
                               for k, v in key.items()})
out["linear_clearance"] = json.loads((R / "linear_clearance.json").read_text())
if (R / "contact_refinement.json").exists():
    out["contact_refinement"] = json.loads((R / "contact_refinement.json").read_text())
np.savez_compressed(R / "gauge_series.npz", bend_M5=b5, bend_M6=b6, **store)
(R / "summary.json").write_text(json.dumps(out, indent=2, default=float) + "\n")
print(json.dumps({k: out[k] for k in ("superposition_check", "mesh_tiers")}, indent=1, default=float))
for k, v in rows.items():
    print(k, round(v["M5_max_pct"], 3), round(v["M6_max_pct"], 3), round(v["ratio_M5_M6"], 2), v["M5_states_gt_1p2"], v["M6_states_gt_1p2"],
          round(v["M5_vs_bend_1p2"]["line_crossing_deg"], 1), round(v["M6_vs_bend_1p2"]["line_crossing_deg"], 1), round(v["M5_vs_bend_1p2"]["slope_pct_per_deg"], 4), round(v["M6_vs_bend_1p2"]["slope_pct_per_deg"], 4))
