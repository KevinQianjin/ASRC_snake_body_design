"""Summary figure: matched M5/M6 crown gauge vs end bend, per-phase maxima, coupled rod/bore gap."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import summarize as SM  # noqa: E402  (re-runs the summary)

HERE = Path(__file__).resolve().parent
R = HERE / "results"
g = np.load(R / "gauge_series.npz")
s = json.loads((R / "summary.json").read_text())
C5, C6 = "#c2410c", "#1d4ed8"
fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))
a = ax[0]
a.scatter(g["bend_M6"], 100 * g["crown_peak_0.5_M6"], s=3, c=C6, alpha=.4, label="M6 crown 0.5 mm")
a.scatter(g["bend_M5"], 100 * g["crown_peak_0.5_M5"], s=3, c=C5, alpha=.4, label="M5 crown 0.5 mm")
a.axhline(1.2, c="k", ls="--", lw=1); a.text(1, 1.28, "1.2% screen", fontsize=8)
a.set_xlabel("module FE end bend (deg)"); a.set_ylabel("max |principal| gauge strain (%)")
a.set_title("Linear FE, same lattice + NiTi sleeve, 3,405 states"); a.legend(markerscale=4, fontsize=8)
a = ax[1]
ph = list(s["matched"]["crown_peak_0.5"]["M5_per_phase_max_pct"])
x = np.arange(len(ph)); w = .38
a.bar(x - w / 2, [s["matched"]["crown_peak_0.5"]["M6_per_phase_max_pct"][p] for p in ph], w, color=C6, label="M6")
a.bar(x + w / 2, [s["matched"]["crown_peak_0.5"]["M5_per_phase_max_pct"][p] for p in ph], w, color=C5, label="M5")
a.axhline(1.2, c="k", ls="--", lw=1); a.set_xticks(x, ph, rotation=60, ha="right", fontsize=8)
a.set_ylabel("crown 0.5 mm gauge, phase max (%)"); a.set_title("Per-phase maximum"); a.legend(fontsize=8)
a = ax[2]
for m, c in (("M6", C6), ("M5", C5)):
    rows = SM.coupled_rows(m)[0]
    ok = [r for r in rows if r["converged"]]
    a.scatter([r["D1_rot_deg"] for r in ok], [max(r["min_gap_mm"], -0.6) for r in ok], s=10, c=c, label=f"{m} converged ({len(ok)}/{len(rows)})")
    bad = [r["step"] for r in rows if not r["converged"]]
    if bad:
        bend = np.degrees(np.linalg.norm(np.load(R / f"rod_steps_{m}.npz")["end_rotvec"][bad], axis=1))
        a.scatter(bend, np.full(len(bad), -0.55), marker="x", c=c, s=14, label=f"{m} not converged ({len(bad)})")
a.axhline(0.25, c="k", ls="--", lw=1); a.axhline(0, c="grey", lw=.8)
a.text(1, 0.3, "0.25 mm acceptance", fontsize=8)
a.set_xlabel("D1 rotation magnitude incl. twist (deg)"); a.set_ylabel("min rod/bore gap, coupled model (mm)")
a.set_title("Coupled corotational body + NiTi rod (h = 1 mm)"); a.legend(fontsize=7)
fig.suptitle("Evening 29 Nov 2026 — matched M5/M6 screen (simulation only, linear lattice FE / reduced coupled model)", fontsize=10)
fig.tight_layout()
fig.savefig(R / "evening_20261129_summary.png", dpi=130)
print("saved")
