"""Plot the CAD-derived aperture stack and normal-ray audit."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from shapely.geometry import Polygon


def plot(old_scene, new_scene, output):
    old = json.loads((old_scene / "source_evidence.json").read_text(encoding="utf-8"))["aperture"]
    new = json.loads((new_scene / "source_evidence.json").read_text(encoding="utf-8"))["aperture"]
    audit = json.loads((new_scene / "aperture_audit.json").read_text(encoding="utf-8"))
    legacy = np.asarray(Polygon(np.asarray(old["outline_mm"])[:, 1:]).buffer(0.).exterior.coords)
    rim = np.asarray(new["outline_mm"])
    throat = np.asarray(new["inner_rims"][0]["outline_mm"])
    hits = np.asarray(audit["oval_ray_audit"]["hit_coordinates_mm"])
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, (front, profile) = plt.subplots(1, 2, figsize=(12.4, 5.25), layout="constrained",
                                         gridspec_kw={"width_ratios": [1.6, 1]})
    fig.suptitle("ASRC wing inspection | Native oval access", fontsize=19, fontweight="bold", color="#142635")
    front.set_title("Rims viewed along the opening normal", loc="left", fontweight="bold")
    front.fill(legacy[:, 1], legacy[:, 0], color="#d2e2f2", label="Legacy search window")
    front.scatter(hits[:, 1], hits[:, 0], s=6, color="#925842", alpha=.46, label="Blocked normal-ray sample")
    for data, color, name in ((rim, "#27465d", "Outer STEP rim"), (throat, "#168377", "Inner STEP rims")):
        closed = np.vstack((data, data[:1]))
        front.plot(closed[:, 2], closed[:, 1], color=color, linewidth=2., label=name)
    front.set(xlabel="World Z (mm)", ylabel="World Y (mm)",
              xlim=(-202, 369), ylim=(-280, 26))
    front.set_aspect("equal", adjustable="box")
    front.legend(ncol=2, loc="lower center", bbox_to_anchor=(.5, -.31), frameon=False)
    front.grid(alpha=.22)

    inner = audit["native_inner_rims"]
    stations = [item["plane_x_mm"] for item in reversed(inner)] + [audit["common_plane_x_mm"]]
    widths = [item["dimensions_mm"][1] for item in reversed(inner)] + [audit["corrected_rim_dimensions_mm"][1]]
    heights = [item["dimensions_mm"][0] for item in reversed(inner)] + [audit["corrected_rim_dimensions_mm"][0]]
    profile.set_title("Dimensions at the three CAD rim planes", loc="left", fontweight="bold")
    for x, w, h in zip(stations, widths, heights, strict=True):
        profile.vlines(x, h, w, color="#b1c2c4", linewidth=1.5)
    profile.scatter(stations, widths, color="#27465d", s=42, zorder=3, label="Spanwise width")
    profile.scatter(stations, heights, color="#168377", s=42, zorder=3, label="Vertical height")
    for x, y, offset in ((stations[0], widths[0], 18.), (stations[0], heights[0], -33.),
                         (stations[-1], widths[-1], 14.), (stations[-1], heights[-1], -36.)):
        profile.text(x, y + offset, f"{y:.1f} mm", ha="center", color="#142635")
    profile.set(xlabel="World X (mm), insertion toward lower X", ylabel="Rim dimension (mm)",
                ylim=(155, 562), xlim=(160., 176.))
    profile.set_xticks(stations, [f"{x:.2f}" for x in stations])
    profile.legend(loc="center right", frameon=False)
    profile.grid(alpha=.22)
    fig.savefig(output, dpi=170, facecolor="white", bbox_inches="tight", pad_inches=.16)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("old", "revised", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    plot(args.old, args.revised, args.output)
