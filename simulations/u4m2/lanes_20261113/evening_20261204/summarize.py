"""Summarise the 4 Dec 2026 evening contact-aware redistribution study (tables + figure).

Selection rule per archived state (min_bc command paths): among accepted steps whose M5 AND M6 edge-inclusive
contact was computed, keep those meeting every 3 Dec handoff Priority-1 acceptance item -- M5 contact <= 2.2 N
(r_e 0.5 mm shakedown force) or zero, M6 contact zero, head yaw/elevation error <= 0.05 deg, allowance-adjusted
tank gap >= 5 mm, tensions 2.5-250 N, controller `inspect` checks_pass -- and report the one with the lowest
peak rope tension. M6 FE end bend (<= 29 deg crown-strain screen) is reported but was NOT an acceptance item.
"""
import glob, json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent; RES = HERE / "results"
ARCH30 = HERE.parent / "evening_20261130/results"


def jl(p):
    return [json.loads(l) for l in open(p)] if Path(p).exists() else []


def archived_contact():
    rows = [r for p in glob.glob(str(ARCH30 / "yaw_subset_shard*of4.jsonl")) for r in jl(p)]
    out = {r["step"]: r["total_contact_force_N"] for r in rows}
    out.setdefault(1843, 37.04)  # exact archived-input reproduction, evening_20261203/results/checked_states.md (not in the 20-step subset)
    return out


def edge_by_step(state, module):
    out = {}
    for r in jl(RES / f"edge_{module}_s{state}_min_bc_steps.jsonl"):
        out[r["step"]] = r
    return out


def main():
    arch = archived_contact()
    states = sorted(int(Path(p).stem.split("_")[1][1:]) for p in glob.glob(str(RES / "path_s*_cap249_min_bc.jsonl")))
    table, summary = [], {}
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
    for s in states:
        path = jl(RES / f"path_s{s}_cap249_min_bc.jsonl")
        e5, e6 = edge_by_step(s, "M5"), edge_by_step(s, "M6")
        a0 = path[0]; T0 = a0["tensions_N"]
        ks = [r["step"] for r in path[1:] if r["step"] in e5]
        ax[0].plot([0] + ks, [arch.get(s, np.nan)] + [e5[k]["total_contact_force_N"] for k in ks], "o-", ms=3, label=f"state {s}")
        ax[1].plot([r["step"] for r in path], [r["max_tension_N"] for r in path], "o-", ms=3, label=f"state {s}")
        ax[2].plot([r["M5_bend_deg"] for r in path], [r["M6_bend_deg"] for r in path], "o-", ms=3, label=f"state {s}")
        cands = []
        for r in path[1:]:
            k = r["step"]
            if k not in e5 or k not in e6:
                continue
            ok = (e5[k]["total_contact_force_N"] <= 2.2 and e6[k]["total_contact_force_N"] == 0
                  and max(abs(r["yaw_error_deg"]), abs(r["elevation_error_deg"])) <= 0.05
                  and r["tank_clearance_after_allowance_mm"] >= 5 and r["min_tension_N"] >= 2.5 and r["max_tension_N"] <= 250
                  and r["checks_pass"])
            if ok:
                cands.append((r["max_tension_N"], r))
        best = min(cands, key=lambda c: c[0])[1] if cands else None
        row = dict(state=s, archived_M5_contact_N=arch.get(s), archived_M5_bend_deg=a0["M5_bend_deg"], archived_M6_bend_deg=a0["M6_bend_deg"],
                   archived_group_sums_N=[sum(T0[i:i + 4]) for i in (0, 4, 8)], archived_peak_N=a0["max_tension_N"],
                   steps_recorded=len(path) - 1, steps_contact_checked_M5=len(e5), steps_contact_checked_M6=len(e6),
                   accepted_step=None)
        if best:
            k = best["step"]; T = best["tensions_N"]
            row.update(accepted_step=k, M5_bend_deg=best["M5_bend_deg"], M6_bend_deg=best["M6_bend_deg"],
                       U_bend_deg=best["module_frame_bend_deg"][:4], group_sums_N=[sum(T[i:i + 4]) for i in (0, 4, 8)],
                       min_tension_N=best["min_tension_N"], peak_tension_N=best["max_tension_N"],
                       yaw_error_deg=best["yaw_error_deg"], elevation_error_deg=best["elevation_error_deg"],
                       tank_gap_mm=best["tank_clearance_after_allowance_mm"], fixed_winch_min_eig=best["fixed_winch_min_eig"],
                       checks_pass=best["checks_pass"], M5_station_force_N=best["M5_station_force_N"],
                       M5_contact_N=e5[k]["total_contact_force_N"], M5_gap_mm=e5[k]["min_gap_mm"],
                       M5_niti_strain=e5[k]["max_niti_bending_strain"], M6_contact_N=e6[k]["total_contact_force_N"],
                       M6_gap_mm=e6[k]["min_gap_mm"], M6_niti_strain=e6[k]["max_niti_bending_strain"])
            ax[0].plot([k], [e5[k]["total_contact_force_N"]], "k*", ms=12)
        summary[s] = row; table.append(row)
    ax[0].axhline(2.2, color="r", ls="--", lw=1, label="2.2 N (r_e 0.5 mm shakedown)")
    ax[0].set(xlabel="accepted command step (0 = archived)", ylabel="M5 rod/bore contact force (N)", title="M5 contact along min-(B+C) command paths")
    ax[1].axhline(250, color="r", ls="--", lw=1); ax[1].set(xlabel="accepted command step", ylabel="peak rope tension (N)", title="Peak tension (A-group drift after plateau)")
    ax[2].axhline(29, color="r", ls="--", lw=1, label="M6 29° crown-strain screen"); ax[2].axvline(40, color="gray", ls=":", lw=1)
    ax[2].set(xlabel="M5 FE end bend (deg)", ylabel="M6 FE end bend (deg)", title="Bend moves from M5 to M6")
    for a in ax: a.grid(alpha=.3); a.legend(fontsize=7)
    fig.suptitle("Evening 4 Dec 2026: contact-aware redistribution at held 500 g head pointing (ideal rod + edge-contact model; held poses, not a motion replay)", fontsize=9)
    fig.tight_layout(); fig.savefig(RES / "evening_20261204_summary.png", dpi=130)
    (RES / "summary.json").write_text(json.dumps(summary, indent=2, default=float) + "\n")
    L = ["| State | Archived M5 contact | Accepted step | M5 / M6 bend | U1–U4 bend | Group sums A/B/C (N) | T range (N) | Head err (°) | Tank gap | M5 contact / gap | M6 contact / gap | NiTi M5 / M6 |",
         "|---:|---:|---:|---|---|---|---|---|---:|---|---|---|"]
    for r in table:
        if r["accepted_step"] is None:
            L.append(f"| {r['state']} | {r['archived_M5_contact_N']} N | none | | | | | | | | | |"); continue
        L.append(f"| {r['state']} | {r['archived_M5_contact_N']:.1f} N | {r['accepted_step']} | {r['M5_bend_deg']:.1f}° / {r['M6_bend_deg']:.1f}° | "
                 f"{min(r['U_bend_deg']):.1f}–{max(r['U_bend_deg']):.1f}° | {'/'.join(f'{x:.0f}' for x in r['group_sums_N'])} | "
                 f"{r['min_tension_N']:.2f}–{r['peak_tension_N']:.1f} | {max(abs(r['yaw_error_deg']), abs(r['elevation_error_deg'])):.3f} | "
                 f"{r['tank_gap_mm']:.1f} mm | {r['M5_contact_N']:.2f} N / {r['M5_gap_mm']:+.3f} mm | {r['M6_contact_N']:.2f} N / {r['M6_gap_mm']:+.3f} mm | "
                 f"{100*r['M5_niti_strain']:.2f}% / {100*r['M6_niti_strain']:.2f}% |")
    (RES / "accepted_states.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
