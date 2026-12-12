"""Show the selected route, every fastener and clock on the registered panel coordinates."""

from pathlib import Path
import sys, csv, json, numpy as np
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import fitz

BASE = Path(__file__).resolve().parent
BAY = BASE.parent / "wing_oval_20261212/results/bay"


def read(p):
    return json.loads(p.read_bytes())


def table(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def timecode(t):
    return "%02d:%02d" % divmod(round(t), 60)


def plot(data, dest):
    groups = table(data / "passes.csv")
    changes = table(data / "exterior/changeovers.csv")
    stations = table(data / "captures.csv")
    targets = {x["id"]: np.array(x["center_mm"]) for x in read(BAY / "targets.json")}
    meta = read(BAY / "source_evidence.json")
    circles = read(BAY / "excluded_circles.json")
    ts = sum(float(x["duration_s"]) for x in groups)
    ext = sum(float(x["s"]) for x in changes)
    total = ts + ext
    assert (
        len(groups) == 12
        and len(stations) == len(targets) == 168
        and len(changes) == 11
    )
    dest.mkdir(exist_ok=True, parents=True)
    stem = "ASRC-168-Route"
    for name, suffix in [("D", ""), ("B", "-Bold")]:
        pdfmetrics.registerFont(
            TTFont(name, f"/usr/share/fonts/truetype/dejavu/DejaVuSans{suffix}.ttf")
        )
    w, h = 1190, 815
    pdf = dest / (stem + ".pdf")
    c = Canvas(str(pdf), pagesize=(w, h))
    c.setTitle("ASRC | 168 fasteners in 12 multi-target passes")
    c.setAuthor("ASRC Engineering")
    c.setLineCap(1)
    ink = "#102D43"
    sub = "#496374"
    white = "#FFFFFF"
    faint = "#CADAE0"
    tint = "#F1F6F7"
    green = "#007E74"
    cyan = "#6FDED1"
    amber = "#BC5519"
    col = [
        None,
        "#155DB9",
        "#007D94",
        "#543F9B",
        "#996039",
        "#A24260",
        "#D26A13",
        "#AB351A",
        "#0866A6",
        "#835299",
        "#11805D",
        "#274A91",
        "#148168",
    ]

    def text(x, y, s, size=11, color=ink, bold=0, align="l"):
        c.setFont("B" if bold else "D", size)
        c.setFillColor(HexColor(color))
        {"l": c.drawString, "r": c.drawRightString, "m": c.drawCentredString}[align](
            x, h - y, str(s)
        )

    def rect(x, y, ww, hh, fill, r=0, line=None):
        c.setFillColor(HexColor(fill))
        c.setLineWidth(0.9)
        if line:
            c.setStrokeColor(HexColor(line))
        c.roundRect(x, h - y - hh, ww, hh, r, stroke=int(line is not None), fill=1)

    def path(nodes, stroke, width=1, fill=None):
        u = c.beginPath()
        u.moveTo(nodes[0][0], h - nodes[0][1])
        for x, y in nodes[1:]:
            u.lineTo(x, h - y)
        c.setLineWidth(width)
        c.setStrokeColor(HexColor(stroke))
        if fill:
            u.close()
            c.setFillColor(HexColor(fill))
        c.drawPath(u, stroke=1, fill=bool(fill))

    def dot(x, y, r, clr, edge=white, width=0.9):
        c.setFillColor(HexColor(clr))
        c.setLineWidth(width)
        c.setStrokeColor(HexColor(edge))
        c.circle(x, h - y, r, stroke=1, fill=1)

    def tag(x, y, n, r=10):
        dot(x, y, r, col[n], white, 0.9)
        text(x, y + 3, ("%02d" % n), 8.3, white, 1, "m")

    rect(0, 0, w, h, "#F6F8F9")
    rect(0, 0, w, 119, ink)
    text(
        25,
        27,
        "ASRC     /     THERMAL INSPECTION     •     ROUTE PREVIEW                                       U4 + M2     /     500 g HEAD",
        10,
        cyan,
        1,
    )
    text(25, 66, "168 fasteners in 12 passes", 29, white, 1)
    text(
        26,
        94,
        "Enter from below through the large oval. The two round openings stay closed.",
        12,
        "#D7E7F0",
    )
    for x, k, v in [
        (718, "TOTAL SIM. TIME", timecode(total)),
        (880, "PEAK ROPE", "25.98 N"),
        (1037, "M5   /   M6", "98° / 24°"),
    ]:
        text(x, 38, k, 10, cyan, 1)
        text(x, 69, v, 22, white, 1)
        text(
            x,
            92,
            {
                718: "11 transfers included",
                880: "Run 04  ·  A left",
                1037: "Screening limits",
            }[x],
            10,
            "#D7E7F0",
        )
    rect(23, 138, 705, 541, white, 10, faint)
    rect(745, 138, 422, 541, white, 10, faint)
    text(42, 166, "Where each pass scans", 17, ink, 1)
    text(
        42,
        185,
        "Dots show CAD fastener centres. Numbered colours match the pass order at right.",
        10.3,
        sub,
    )
    # X-Z projections of the two skins. A3 looks toward the twin-opening panel.
    panels = [
        (1, 213, 381, 0.51, "A1   Lower skin", "80 / 80"),
        (2, 542, 381, 0.51, "A2   Upper skin", "63 / 63"),
        (3, 187, 607, 0.39, "A3   End panel", "25 / 25"),
    ]
    for area, cx, cy, k, title, counts in panels:
        planar = area != 3

        def p(v):
            return (cx + k * v[0], cy - k * (v[2] + 13 if planar else v[1] - 142.5))

        if planar:
            pts = [p([x, 0, z]) for x, z in meta["floor_outline_xz_mm"]]
            path(pts, "#8CA4B0", 1.1, tint)
            text(cx - 128, 214, title, 12, ink, 1)
            text(cx + 127, 214, counts, 11, green, 1, "r")
        else:
            rect(cx - 247 * k, cy - 142 * k, 495 * k, 284 * k, tint, 3, "#8CA4B0")
            for u in circles.values():
                path([p(q) for q in u["outline_mm"]], "#7891A3", 1, "#DBE5EA")
        if area == 1:
            path(
                [p(q) for q in meta["aperture"]["outline_mm"]],
                "#128F83",
                1.5,
                "#DAF2EB",
            )
            for j, ss in enumerate(["SOLE", "ENTRY", "↑"]):
                text(cx, cy - 11 + 17 * j, ss, 11 if j < 2 else 18, green, 1, "m")
        for n, g in enumerate(groups, 1):
            if g["panel"] != "A" + str(area):
                continue
            pts = np.array([p(targets[u]) for u in g["sequence"].split()])
            for x, y in pts:
                dot(x, y, 3.3 if n != 7 else 2.65, col[n], white, 0.6)
            x, y = pts.mean(axis=0)
            dx, dy = {
                1: (24, 0),
                2: (-23, 0),
                3: (-32, 0),
                4: (-32, 0),
                5: (-23, 0),
                6: (24, 0),
                7: (32, -2),
                8: (-92, 0),
                9: (24, 0),
                10: (32, 0),
                11: (32, 0),
                12: (24, 0),
            }[n]
            tag(x + dx, y + dy, n)
    text(315, 565, "A3   End panel", 13, ink, 1)
    text(469, 565, "25 / 25", 11, green, 1)
    text(315, 589, "Run 08 covers all 25 end-panel targets in one visit.", 11, ink)
    text(315, 610, "The two shaded circles are closed in the simulation.", 10.5, sub)
    text(315, 632, "A1 and A2 share the same X–Z view. A3 is shown face-on.", 10.5, sub)
    text(315, 653, "The 3D replay shows the actual simulated path.", 10.5, sub)
    text(763, 166, "Pass order", 17, ink, 1)
    text(763, 185, "Each row includes entry, acquisition and withdrawal.", 10.3, sub)
    rect(758, 201, 396, 25, "#EDF3F5", 4)
    for x, s, d in [
        (769, "RUN", "l"),
        (808, "FIRST  →  LAST", "l"),
        (981, "VIEWS", "r"),
        (1051, "PASS", "r"),
        (1139, "NEXT MOVE", "r"),
    ]:
        text(x, 218, s, 9, sub, 1, d)
    elapsed = 0.0
    flat = []
    for n, g in enumerate(groups, 1):
        y = 243 + (n - 1) * 32.2
        ids = g["sequence"].split()
        if n % 2 == 0:
            rect(758, y - 13, 396, 30, "#F7F9FA", 4)
        tag(779, y + 1, n, 10.8)
        text(808, y + 5, ids[0] + " → " + ids[-1], 10.8, ink, 1)
        t = float(g["duration_s"])
        t2 = 0.0 if n == 12 else float(changes[n - 1]["s"])
        text(981, y + 5, len(ids), 11.5, ink, 1, "r")
        text(1051, y + 5, timecode(t), 11, ink, 0, "r")
        text(1139, y + 5, timecode(t2) if n < 12 else "—", 11, sub, 0, "r")
        for s in stations:
            if s["run"] == g["run"]:
                stamp = elapsed + float(s["capture_s"])
                flat.append(
                    dict(
                        order=len(flat) + 1,
                        fastener=s["id"],
                        run=n,
                        stop=s["stop"],
                        end_mm_ss=timecode(stamp),
                        capture_elapsed_s=stamp,
                        heating_start_s=stamp - 10.0,
                        **{
                            k: v
                            for k, v in s.items()
                            if k
                            not in (
                                "id",
                                "capture_s",
                                "run",
                                "stop",
                                "heat_start_s",
                                "elapsed_capture_s",
                            )
                        },
                    )
                )
        elapsed += t + t2
    assert len(flat) == 168 and abs(elapsed - total) < 1.0e-6
    with (dest / (stem + ".csv")).open("w", newline="") as f:
        writer = csv.DictWriter(f, list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
    rect(758, 626, 396, 36, "#DBF1EB", 5)
    for x, s, d in [
        (770, "TOTAL", "l"),
        (981, 168, "r"),
        (1051, timecode(ts), "r"),
        (1139, timecode(ext), "r"),
    ]:
        text(x, 649, s, 12, green, 1, d)
    rect(23, 696, 1144, 95, white, 10, faint)
    text(42, 723, "Time budget", 15, ink, 1)
    x = 42
    for t, s, clr in [
        (1680, "Heating + imaging", green),
        (252, "Settling", "#69B8AA"),
        (ts - 1932, "In-pass motion", "#3567A3"),
        (ext, "Transfers", "#C67327"),
    ]:
        rect(x, 737, 617 * t / total, 13, clr, 2)
        x += 617 * t / total
    x = 42
    for t, s, clr, dx in [
        (1680, "Heating + imaging", green, 185),
        (252, "Settling", "#489788", 128),
        (ts - 1932, "In-pass motion", "#3567A3", 162),
        (ext, "Transfers", "#AD5E18", 144),
    ]:
        dot(x + 4, 770, 4, clr, clr)
        text(x + 15, 774, s + "  " + timecode(t), 9.8, ink)
        x += dx
    text(724, 724, "Reading the result", 13, ink, 1)
    text(
        724,
        745,
        "Quasi-static simulation with 10 s heating and 1.5 s settling per target.",
        10.4,
        sub,
    )
    text(
        724,
        762,
        "The clock excludes acceleration, cooling and hardware delays.",
        10.4,
        sub,
    )
    text(
        724,
        779,
        "The record shows geometric access. Thermal detection is unverified.",
        10.4,
        sub,
    )
    c.showPage()
    c.save()
    with fitz.open(pdf) as doc:
        for scale, post in [(1.65, ""), (0.94, "-small")]:
            doc[0].get_pixmap(matrix=fitz.Matrix(scale, scale)).save(
                dest / (stem + post + ".png")
            )


if __name__ == "__main__":
    plot(Path(sys.argv[1]), Path(sys.argv[2]))
