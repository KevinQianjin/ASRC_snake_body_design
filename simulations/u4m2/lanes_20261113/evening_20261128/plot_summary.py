"""Three-panel summary figure for the 28 Nov 2026 evening study."""
import json
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
R = HERE / "results"
sys.path.insert(0, str(HERE.parent / "closeout_20261128"))
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e5e5e5"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False})
S = json.loads((R / "evening_20261128_summary.json").read_text())
xs = json.loads((R / "attr_depth_0p42_archived_xsites.json").read_text())["sites"]
fine = {n: json.loads((R / f"fine_{n}.json").read_text()) for n in ("native_control", "depth_0p42_g1")}
fig, ax = plt.subplots(1, 3, figsize=(13.5, 4.2), constrained_layout=True)

# (a) governing 0.5 mm crown gauge by variant
labels = ["Control", "0.42\narch.\nscreen", "0.42\narch.\nshoulder", "0.42\nG1", "0.70\narch.\nscreen", "0.70\nG1"]
vals = [S["native_control"]["crown_0p5mm_max"], S["depth_0p42_archived"]["crown_0p5mm_max"],
        max(xs["g1_0p42_peak"]["0.5"]["mission_max"], xs["g1_0p70_peak"]["0.5"]["mission_max"]),
        S["depth_0p42_g1"]["crown_0p5mm_max"], S["depth_0p70"]["crown_0p5mm_max"], S["depth_0p70_g1"]["crown_0p5mm_max"]]
cols = [MUTED, ORANGE, ORANGE, BLUE, ORANGE, BLUE]
bars = ax[0].bar(range(6), [100 * v for v in vals], color=cols, width=0.62, edgecolor="white", linewidth=2)
for b, v in zip(bars, vals):
    ax[0].text(b.get_x() + b.get_width() / 2, 100 * v + 0.03, f"{100*v:.2f}", ha="center", va="bottom", color=INK, fontsize=8)
ax[0].axhline(1.2, color=INK, lw=1, ls="--"); ax[0].text(-0.4, 1.23, "1.2% screen", ha="left", color=INK, fontsize=8)
ax[0].set_xticks(range(6), labels, fontsize=7.5); ax[0].set_ylabel("Max 0.5 mm gauge strain over 3,405 states (%)")
ax[0].set_ylim(0, 2.6); ax[0].yaxis.grid(True, color=GRID); ax[0].set_axisbelow(True)
ax[0].set_title("(a) Crown gauge (q7): orange archived seam,\nblue corrected G1 spline", fontsize=8.5, loc="left", color=INK)

# (b) attribution at the governing state (control)
att = S["native_control"]["attribution_crown"]
names = list(att); v = np.array([100 * att[k] for k in names])
order = np.argsort(np.abs(v))
ax[1].barh(range(len(v)), v[order], color=[BLUE if "rot" in names[i] else ORANGE for i in order], height=0.6)
ax[1].set_yticks(range(len(v)), [names[i].replace("_", " ") for i in order], fontsize=8)
for y, x in enumerate(v[order]):
    ax[1].text(x + (0.03 if x >= 0 else -0.03), y, f"{x:+.2f}", va="center", ha="left" if x >= 0 else "right", fontsize=8, color=INK)
ax[1].axvline(0, color=MUTED, lw=0.8); ax[1].set_xlim(-0.5, 2.3)
ax[1].set_xlabel("Contribution to governing principal strain (%)")
ax[1].set_title("(b) Control crown peak, step 1,884:\nblue end rotation, orange guide wrenches", fontsize=8.5, loc="left", color=INK)

# (c) strain vs M6 end bend
import crown_mesh as cm
with np.load(cm.INPUTS) as s:
    rv, sw = s["end_rotvec"], s["station_wrench"]
loads = np.c_[rv, sw[:, 0], sw[:, 1]]
bend = np.degrees(np.linalg.norm(rv[:, :2], axis=1))
modes = np.load(R / "attr_native_control.npz")["peak_whole_lattice__r0.5"]
e = 100 * np.abs(np.linalg.eigvalsh(np.einsum("ijm,sm->sij", modes, loads))).max(1)
ax[2].scatter(bend, e, s=8, color=BLUE, alpha=0.5, linewidths=0)
ax[2].axhline(1.2, color=INK, lw=1, ls="--"); ax[2].axhline(0.98, color=MUTED, lw=1, ls=":")
ax[2].text(1, 1.25, "1.2% screen", fontsize=8, color=INK); ax[2].text(1, 0.86, "0.98% endurance (low)", fontsize=8, color=MUTED)
ax[2].set_xlabel("M6 FE end bend |rotvec_xy| (deg)"); ax[2].set_ylabel("Control crown 0.5 mm gauge (%)")
ax[2].yaxis.grid(True, color=GRID); ax[2].set_axisbelow(True)
ax[2].set_title("(c) All 3,405 states: crown strain\ntracks M6 bend (max 47.3°)", fontsize=8.5, loc="left", color=INK)
fig.savefig(R / "evening_20261128_summary.png", dpi=150)
print("saved")
