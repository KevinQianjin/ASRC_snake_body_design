"""Tabulate this run's attribution/variant results into results/evening_20261128_summary.json."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
R = HERE / "results"
CASES = ["native_control", "depth_0p42_archived", "depth_0p70", "depth_0p42_g1", "depth_0p70_g1"]
FIXED = ["ring0_arch", "ring0_opposed_arch", "ring3_arch", "ring3_opposed_arch"]
out = {}
for case in CASES:
    d = json.loads((R / f"attr_{case}.json").read_text())
    s = d["sites"]
    crown = max(FIXED + ["peak_crown_neighborhood"], key=lambda k: s[k]["0.5"]["mission_max"])
    peaks = d["element_center_peak_regions"]
    out[case] = dict(
        tets=d["mesh"]["tets"], EI_Nmm2=d["combined_EI_Nmm2"], peak_RSS_MiB=d["peak_RSS_MiB"],
        relative_residual=d["relative_residual"],
        governing_crown_site=crown,
        crown_0p5mm_max=s[crown]["0.5"]["mission_max"], crown_0p5mm_state=s[crown]["0.5"]["mission_max_state"],
        crown_1p0mm_max=max(s[k]["1.0"]["mission_max"] for k in FIXED + ["peak_crown_neighborhood"]),
        crown_states_above_1p2=s[crown]["0.5"]["states_above_screen"],
        inner_ring_0p5mm_max=s["peak_inner_rings"]["0.5"]["mission_max"],
        inner_ring_states_above_1p2=s["peak_inner_rings"]["0.5"]["states_above_screen"],
        overall_0p5mm_max=max(v["0.5"]["mission_max"] for v in s.values()),
        crown_element_peak_1884=peaks["1884"]["crown_neighborhood"]["strain"],
        crown_element_peak_point_1884=peaks["1884"]["crown_neighborhood"]["point_mm"],
        linear_rod_gap_mm=None,
        attribution_crown=s[crown]["0.5"]["attribution_at_max_signed"],
        rotation_only_crown_max=s[crown]["0.5"]["rotation_only_mission_max"],
        wrench_only_crown_max=s[crown]["0.5"]["wrench_only_mission_max"],
    )
base = out["native_control"]["EI_Nmm2"]
for case, row in out.items():
    row["EI_change_percent"] = [100 * (a / b - 1) for a, b in zip(row["EI_Nmm2"], base)]
    row["crown_change_vs_control_percent"] = 100 * (row["crown_0p5mm_max"] / out["native_control"]["crown_0p5mm_max"] - 1)
(R / "evening_20261128_summary.json").write_text(json.dumps(out, indent=2) + "\n")
for case, row in out.items():
    print(f"{case:22s} tets={row['tets']:7d} crown0.5={100*row['crown_0p5mm_max']:.3f}% ({row['crown_change_vs_control_percent']:+.1f}%) "
          f"1.0={100*row['crown_1p0mm_max']:.3f}% n>1.2={row['crown_states_above_1p2']} inner={100*row['inner_ring_0p5mm_max']:.3f}% "
          f"overall={100*row['overall_0p5mm_max']:.3f}% elemPeak={100*row['crown_element_peak_1884']:.2f}% EI={row['EI_change_percent'][0]:+.2f}% site={row['governing_crown_site']}")
