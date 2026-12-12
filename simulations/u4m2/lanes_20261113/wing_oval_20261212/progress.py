"""Snapshot of non-overlapping target status, using actual projected CAD coordinates."""

from pathlib import Path
import os, json, numpy as np
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

J = Path(os.environ["J"])
BASE = Path(__file__).resolve().parent / "results"


def read2(p):
    return json.loads((BASE / "bay" / p).read_text())


def snapshot():
    t = read2("targets.json")
    h = read2("source_evidence.json")["aperture"]
    r = read2("excluded_circles.json")

    def collect(kind):
        return {p.stem[:6] for p in (J / kind).glob("A*")}

    groups = [set(i["id"] for i in t), collect("holds"), collect("assisted"), collect("verified")]
    cats = ("Still searching", "Loaded pose only", "Moving support path", "Fixed-base verified")
    c = ["#c54e2c", "#7292b0", "#008373", "#622dba"]
    ids = [i["id"] for i in t]
    status = {k: max(i for i, s in enumerate(groups) if k in s) for k in ids}
    now = datetime.now(timezone.utc)
    f = plt.figure(figsize=(14, 7.5), dpi=130, facecolor="#f6f8fc")

    def txt(x, y, s, size=11, col="#162940", bold="normal"):
        f.text(x, y, s, fontsize=size, color=col, weight=bold)

    txt(0.055, 0.925, "ASRC    /    SINGLE-OVAL ACCESS     +     500 g", 11, "#086856", "bold")
    txt(0.055, 0.855, "Route search  /  168 fasteners", 24, bold="bold")
    txt(
        0.656,
        0.908,
        now.astimezone(ZoneInfo("America/New_York")).strftime("%d %b %Y    %H:%M %Z")
        + now.strftime("    /    %H:%M UTC"),
        11,
    )
    txt(0.656, 0.852, "Simulation snapshot   •   each target counted once", 11)
    for i, lab in enumerate(cats):
        x = 0.06 + 0.231 * i
        txt(x, 0.767, str(list(status.values()).count(i)), 19, c[i], "bold")
        txt(x + 0.045, 0.77, lab, 11, c[i], "bold")
    for i in range(1, 4):
        ax = f.add_axes([0.035 + 0.317 * (i - 1), 0.169, 0.298, 0.490], aspect="equal")
        ax.set_xlim(-269, 269)
        ax.set_ylim(-310, 291)
        ax.axis("off")
        if i == 1:
            ax.add_patch(
                Polygon(
                    json.loads((BASE / "registration.json").read_text())["floor_outline_xz_mm"],
                    fc="#dfe7f0",
                    ec="#9aadc3",
                )
            )
            for j, rim in enumerate([h, h["inner_rims"][0]]):
                ax.add_patch(
                    Polygon(
                        np.array(rim["outline_mm"])[:, [0, 2]],
                        fc=["#bfccda", "#f6f8fc"][j],
                        ec="#68839a",
                    )
                )
            ax.text(
                0, -5, "ONLY ENTRY\nfrom below", color="#1a4768", ha="center", va="center", weight="bold"
            )
        if i == 2:
            ax.add_patch(Rectangle((-164.61, -288.83), 335, 550, fc="#dfe7f0", ec="#9aadc3"))
        if i == 3:
            ax.add_patch(Rectangle((-210.11, 63.1 - 136), 426, 145.89, fc="#dfe7f0", ec="#9aadc3"))
            for q in r.values():
                xy = np.array(q["outline_mm"])[:, :2] - [0, 136]
                ax.add_patch(Polygon(xy, fc="#adbdce", ec="#859cb5"))
            ax.text(0, -120, "Both openings backed", ha="center", va="center", color="#1a4768")
        subset = [s for s in t if s["area"] == i]
        for s in subset:
            x, y, z = s["center_mm"]
            k = status[s["id"]]
            ax.scatter(
                x,
                y - 136 if i == 3 else z,
                s=21 if k != 3 else 46,
                marker="o" if k != 3 else "D",
                color=c[k],
                edgecolor="white",
                linewidth=0.55,
                zorder=4,
            )
        txt(
            0.084 + 0.317 * (i - 1),
            0.68,
            ["A1    /    Lower skin", "A2    /    Upper skin", "A3    /    Two-hole end panel"][i - 1]
            + "   ·   "
            + str(len(subset)),
            12,
            bold="bold",
        )
    txt(
        0.054,
        0.100,
        "Projected CAD coordinates in a closed simulation bay. The added 5 mm walls and backing are assumed.",
        11,
    )
    txt(
        0.054,
        0.057,
        "Moving support paths require extra fixture motion. No hardware or thermal detection pass is implied.",
        11,
    )
    f.savefig(BASE / "route-status.png")
    print({lab: list(status.values()).count(i) for i, lab in enumerate(cats)})


if __name__ == "__main__":
    snapshot()
