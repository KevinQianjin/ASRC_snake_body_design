"""Render the as-modelled underside and a projected upward entry from the saved geometry."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Circle, Polygon, FancyArrowPatch
from scipy.spatial import ConvexHull
from main_round import J, np, read, read_gz, DEST, restricted, CASES, PORT, admit
from aperture_motion import corners

navy = "#132f43"
light = "#5a7280"
teal = "#007d73"
orange = "#bc5c1a"


def draw():
    w, g, t = restricted()
    port = g[PORT]
    marks = read(J / "upward/ports.json")
    poses = DEST / "upper.json.gz"
    name = CASES["upper"][0]
    item = read_gz(poses)[name] if poses.exists() else read_gz(J / "receipts" / (name + ".json.gz"))[0]
    tilt = admit(item, port)
    row = item["trace"]
    d = np.load(J / "upward/scene.npz")
    mesh = d["vertices"][d["faces"][d["part_ids"] == -1]]
    front = mesh[np.max(mesh[:, :, 1], axis=1) < -191]
    fig = plt.figure(figsize=(12, 6.25), facecolor="white")

    def title(x, y, s, size=11, col=navy, bold=False, **kw):
        fig.text(x, y, s, fontsize=size, color=col, weight="bold" if bold else "normal", **kw)

    title(0.036, 0.93, "ASRC    /    U4 + M2    /    500 g", 10, teal, True)
    title(0.036, 0.855, "One opening. Entry from below.", 26, navy, True)
    title(0.036, 0.76, "01     Looking up at the underside", 14, navy, True)
    title(0.603, 0.76, "02     Side view during entry", 14, navy, True)
    a = fig.add_axes([0.032, 0.238, 0.532, 0.47])
    a.set(xlim=(-228, 180), ylim=(-162, 30), aspect="equal")
    a.axis("off")
    a.add_collection(
        PolyCollection(
            front[:, :, [2, 0]] * np.array([1, -1]),
            facecolors="#d0dbe1",
            edgecolors="#b8cbd3",
            linewidths=0.18,
            clip_on=True,
        )
    )
    for key, m in marks.items():
        c = np.array(m["center_mm"])[[2, 0]] * [1, -1]
        color = teal if key == PORT else light
        for j, r in enumerate([m, *m["inner_rims"]]):
            radius = np.linalg.norm(np.array(r["outline_mm"])[0] - r["center_mm"])
            a.add_patch(
                Circle(
                    c,
                    radius,
                    fill=True,
                    ec=color,
                    fc=["#ecf2f4", "#d0e2e7", ("#e0f7f0" if key == PORT else "white")][j],
                    lw=[1, 1, 2.6][j],
                )
            )
        a.text(
            *c,
            "Ø87" if key == PORT else "Ø80",
            ha="center",
            va="center",
            color=color,
            fontsize=15,
            weight="bold",
        )
        a.text(
            c[0],
            -106,
            "RIB-1   /   USE" if key == PORT else "RIB-2   /   EXCLUDE",
            ha="center",
            va="center",
            fontsize=10,
            color="white",
            weight="bold",
            bbox=dict(boxstyle="round,pad=.40", facecolor=color, edgecolor="none"),
        )
    title(0.04, 0.205, "Larger circle only", 13, teal, True)
    title(0.04, 0.154, "Ø97 mm outside, Ø96 mm step, Ø87 mm clear bore.", 11, navy)
    title(0.04, 0.102, "The smaller circle and the oval side opening are excluded.", 10, light)
    b = fig.add_axes([0.592, 0.168, 0.369, 0.54])
    b.set(xlim=(-245, 238), ylim=(-463, 134), aspect="equal")
    b.axis("off")
    cx, cy, cz = marks[PORT]["center_mm"]
    b.axhspan(cy + 8, 138, color="#f2f7f8")
    b.text(-229, 99, "INSIDE", fontsize=10, color=light, weight="bold")
    b.text(-229, -433, "BELOW TANK", fontsize=10, color=light, weight="bold")
    for key, m in marks.items():
        zs = m["center_mm"][2]
        radius = np.ptp(np.array(m["inner_rims"][-1]["outline_mm"])[:, 2]) / 2
        for sign in [-1, 1]:
            b.plot([zs + sign * radius] * 2, [cy, cy + 7.5], lw=3, color=teal if key == PORT else light)
    for x1, x2 in [(-240, -194.90457), (-114.90457, cz - 43.5), (cz + 43.5, 238)]:
        b.fill_between([x1, x2], cy, cy + 7.5, color=navy)
    b.plot([-195, -115], [cy + 4, cy + 4], color=light, lw=1.5, ls="--")
    b.plot([-164, -146], [cy + 13, cy - 5], color=light, lw=2)
    b.plot([-164, -146], [cy - 5, cy + 13], color=light, lw=2)
    pose = row["entry"]["knots"][-1]
    nodes = np.asarray(pose["nodes_mm"])
    for u in nodes:
        b.add_patch(Circle(u[[2, 1]], 31.5, facecolor="#95dacf", ec="none", zorder=2))
    b.plot(nodes[:, 2], nodes[:, 1], lw=2.1, color=teal, zorder=3)
    hull = corners(port.probe, nodes[-1], np.array(pose["head_frame"]))[:, [2, 1]]
    b.add_patch(Polygon(hull[ConvexHull(hull).vertices], fc=navy, ec=navy, zorder=4))
    b.text(14, 70, "Probe", fontsize=10, color=navy)
    b.annotate("", xy=(-50, 70), xytext=(7, 70), arrowprops=dict(arrowstyle="-", color=light))
    b.add_patch(
        FancyArrowPatch((38, -406), (-9, -275), arrowstyle="-|>", mutation_scale=20, color=teal, lw=2.6)
    )
    b.text(-17, -355, "Upward", ha="right", fontsize=11, color=teal, weight="bold")
    b.annotate(
        "RIB-1",
        xy=(cz + 43.5, cy + 7),
        xytext=(110, -101),
        color=teal,
        weight="bold",
        fontsize=12,
        arrowprops=dict(arrowstyle="->", lw=1.5, color=teal),
    )
    title(0.601, 0.108, f"Example entry tilt   {tilt:.1f}° from vertical", 11, navy, True)
    title(
        0.038,
        0.034,
        "Native panel mesh  /  dimensions in mm  /  side projection of the A1-047 entry  /  simulation only",
        9,
        light,
    )
    DEST.mkdir(exist_ok=True, parents=True)
    fig.savefig(DEST / "large-round-entry.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    draw()
