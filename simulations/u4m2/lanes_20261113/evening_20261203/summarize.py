"""Summary table + figure for the 3 Dec evening bend-redistribution study."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = Path(__file__).resolve().parent / "results"


def rows(p):
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


runs = {p.stem.replace("path_", ""): rows(p) for p in sorted(R.glob("path_s*.jsonl"))}
edge = {}
for p in R.glob("edge_*.jsonl"):
    for r in rows(p):
        edge[(r.get("module", "M5"), r["case"])] = r
summary = dict(runs={}, edge={f"{m}:{c}": dict(converged=r["converged"], min_gap_mm=r["min_gap_mm"],
                                               total_contact_force_N=r["total_contact_force_N"],
                                               ring_forces_N=[c_["force_N"] for c_ in r["rings"]],
                                               niti_peak_strain=r["max_niti_bending_strain"],
                                               end_bend_deg=r.get("end_bend_deg", r.get("M5_end_bend_deg")))
                                     for (m, c), r in sorted(edge.items())})
for k, rr in runs.items():
    a, b = rr[0], rr[-1]
    summary["runs"][k] = dict(accepted_steps=len(rr) - 1, start=dict((x, a[x]) for x in ("M5_bend_deg", "M6_bend_deg", "module_frame_bend_deg", "max_tension_N", "tank_clearance_after_allowance_mm")),
                              final={x: b[x] for x in ("M5_bend_deg", "M6_bend_deg", "module_frame_bend_deg", "yaw_error_deg", "elevation_error_deg",
                                                      "min_tension_N", "max_tension_N", "tank_clearance_after_allowance_mm", "fixed_winch_min_eig", "checks_pass")},
                              U_frame_bend_sum_final_deg=float(sum(b["module_frame_bend_deg"][:4])),
                              meets_M5_le_40=b["M5_bend_deg"] <= 40.25, meets_M6_le_29=b["M6_bend_deg"] <= 29.0)
(R / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

W = json.loads((R / "station_wrenches.json").read_text())
table = []
for name, w in W.items():
    e5 = edge.get(("M5", name)); e6 = edge.get(("M6", name))
    table.append(dict(case=name, peak_tension_N=w["peak_tension_N"], group_sum_N=w["group_sum_N"],
                      M5_bend_deg=w["M5"]["end_bend_deg"], M6_bend_deg=w["M6"]["end_bend_deg"],
                      M5_station_force_N=w["M5"]["station_force_N"], M6_station_force_N=w["M6"]["station_force_N"],
                      M5_contact_N=e5 and e5["total_contact_force_N"], M5_niti_strain=e5 and e5["max_niti_bending_strain"],
                      M5_rod_force_N=e5 and e5["rod_axial_force_mean_N"], M5_min_gap_mm=e5 and e5["min_gap_mm"],
                      M6_contact_N=e6 and e6["total_contact_force_N"], M6_min_gap_mm=e6 and e6["min_gap_mm"],
                      M6_niti_strain=e6 and e6["max_niti_bending_strain"]))
summary["checked_states"] = table
(R / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
with (R / "checked_states.md").open("w") as f:
    f.write("| Case | Peak T (N) | Group sums A/B/C (N) | M5 bend | M6 bend | M5 station F (N) | M5 contact (N) | M5 NiTi | M6 contact (N) / gap (mm) |\n|---|---:|---|---:|---:|---|---:|---:|---|\n")
    for t in table:
        f.write(f"| `{t['case']}` | {t['peak_tension_N']:.0f} | {'/'.join(f'{x:.0f}' for x in t['group_sum_N'])} | {t['M5_bend_deg']:.1f} | {t['M6_bend_deg']:.1f} | "
                f"{'/'.join(f'{x:.1f}' for x in t['M5_station_force_N'])} | {'' if t['M5_contact_N'] is None else f'{t[chr(77)+'5_contact_N']:.2f}'} | "
                f"{'' if t['M5_niti_strain'] is None else f'{100*t[chr(77)+'5_niti_strain']:.2f}%'} | "
                f"{'' if t['M6_contact_N'] is None else f'{t[chr(77)+'6_contact_N']:.2f} / {t[chr(77)+'6_min_gap_mm']:+.3f}'} |\n")

fig, ax = plt.subplots(1, 3, figsize=(17, 4.8))
for k, rr in runs.items():
    m5 = [r["M5_bend_deg"] for r in rr]; m6 = [r["M6_bend_deg"] for r in rr]; t = [r["max_tension_N"] for r in rr]
    ls = "-" if "minimax" in k else "--"
    ax[0].plot(m5, m6, ls, marker=".", ms=3, label=k)
    ax[1].plot(t, m5, ls, label=f"{k} M5"); ax[1].plot(t, m6, ls, alpha=.5)
ax[0].add_patch(plt.Rectangle((0, 0), 40, 29, color="tab:green", alpha=.15, label="M5 <= 40, M6 <= 29 (target)"))
ax[0].set_xlabel("M5 FE end bend (deg)"); ax[0].set_ylabel("M6 FE end bend (deg)"); ax[0].set_xlim(0, 95); ax[0].set_ylim(0, 100)
ax[0].set_title("Held head yaw/elevation: M5/M6 bend paths"); ax[0].legend(fontsize=7)
ax[1].set_xlabel("peak rope tension (N)"); ax[1].set_ylabel("end bend (deg): M5 solid, M6 faint")
ax[1].axhline(40, color="k", lw=.6); ax[1].axhline(29, color="k", lw=.6, ls=":"); ax[1].set_title("Bend vs peak tension"); ax[1].legend(fontsize=7)
for t in table:
    if t["M5_contact_N"] is not None:
        ax[2].scatter(max(t["M5_station_force_N"]), t["M5_contact_N"], s=25)
        ax[2].annotate(t["case"].replace("final_", "").replace("_minimax", " mm"), (max(t["M5_station_force_N"]), t["M5_contact_N"]), fontsize=6)
ax[2].set_xscale("symlog", linthresh=10); ax[2].set_yscale("symlog", linthresh=1)
ax[2].set_xlabel("max M5 guide-station force (N)"); ax[2].set_ylabel("M5 rod/bore edge contact force (N)")
ax[2].set_title("M5 contact follows guide-station load, not end bend")
fig.tight_layout(); fig.savefig(R / "evening_20261203_summary.png", dpi=130)
print(json.dumps(summary["runs"], indent=1)[:3000])
