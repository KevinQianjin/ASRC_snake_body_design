"""Render a two-page engineering brief directly from the audited CSV records."""

import csv, json, os
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth, registerFont
from reportlab.pdfbase.ttfonts import TTFont

font_path = Path(os.environ.get("ASRC_FONT_DIR", "/usr/share/fonts/truetype/liberation"))
if (font_path / "LiberationSans-Regular.ttf").exists():
    registerFont(TTFont("Body", str(font_path / "LiberationSans-Regular.ttf")))
    registerFont(TTFont("Bold", str(font_path / "LiberationSans-Bold.ttf")))
    default_fonts = ("Body", "Bold")
else:
    default_fonts = ("Helvetica", "Helvetica-Bold")

D = Path(__file__).parent / "results"


def rows(name):
    with (D / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def clock(x):
    m, s = divmod(round(float(x)), 60)
    return f"{m}:{s:02d}"


navy = "#112B3B"
teal = "#007B70"
pale = "#E8F6F2"
soft = "#EFF4F6"
slate = "#49606E"
mint = "#93E8CF"
warn = "#A64012"
paper = "#FFFFFF"
blue = "#367BA1"
light = "#DCE7EC"
w, h = 620, 840
c = Canvas(str(D / "ASRC-168-Constrained-Brief.pdf"), pagesize=(w, h), invariant=True)
c.setTitle("ASRC | Constrained single-oval inspection")
c.setAuthor("ASRC Engineering")


def box(x, y, dx, dy, col, r=0):
    c.setFillColor(HexColor(col))
    c.roundRect(x, h - y - dy, dx, dy, r, fill=1, stroke=0)


def txt(x, y, s, sz=10, col=navy, b=False, right=False, lim=None):
    face = default_fonts[int(b)]
    if lim is not None:
        assert stringWidth(s, face, sz) <= lim, (s, stringWidth(s, face, sz), lim)
    c.setFont(face, sz)
    c.setFillColor(HexColor(col))
    (c.drawRightString if right else c.drawString)(x, h - y, s)


def heading(num, title, sub):
    box(0, 0, w, 5, teal)
    txt(34, 33, "ASRC    /    U4 + M2     •     500 g HEAD     /     12 ROPES", 9, teal, True)
    txt(w - 34, 33, "12 DEC 2026     /     SIMULATION", 9, slate, True, True)
    txt(34, 74, title, 25, navy, True, lim=552)
    txt(34, 95, sub, 10.2, slate, lim=552)
    box(34, 797, 552, 1, light)
    txt(
        34,
        817,
        "Closed single-bay surrogate    /    Adjustable external support required    /    Simulation only",
        9,
        slate,
    )
    txt(586, 817, f"0{num}   /   02", 9, teal, True, True)


def notes(y, lines):
    for i, text in enumerate(lines):
        txt(34, y + 15 * i, text, 10, slate, lim=552)


records = rows("comparison")
m = json.loads((D / "metrics.json").read_text())
legs = rows("passes")
caps = rows("headroom")
setups = rows("setup_comparison")
floor = records[-1]
heading(
    1,
    "All 168 fasteners in 14 insertions",
    "The shortest complete schedule found under the trial limits uses the large underside oval for every pass.",
)
box(34, 116, 552, 84, navy, 9)
for x, num, label in [
    (52, "168 / 168", "Simulated views"),
    (197, clock(floor["nominal_s"]), "Pass time"),
    (328, clock(setups[-1]["ranked_scenario_s"]), "With changeovers*"),
    (467, "2 to 25", "Views per pass"),
]:
    txt(x, 154, num, 20, paper, True)
    txt(x, 177, label, 9.5, mint, True)
txt(34, 231, "Where the time went", 15, navy, True)
txt(586, 230, "min:sec    /    common time scale", 9, slate, False, True)
labels = ["Earlier balanced", "First constrained", "Grouped", "Selected"]
for i, (r, label) in enumerate(zip([records[0], *records[2:]], labels)):
    y = 251 + 32 * i
    txt(34, y + 12, label, 10, navy, i == 3)
    txt(176, y + 12, r["entries"] + " passes", 9, slate, False, True)
    x = 187
    for k, c0 in [("dwell_s", teal), ("motion_s", blue)]:
        y1 = float(r[k]) * 0.105
        box(x, y, y1, 16, c0)
        x += y1
    txt(584, y + 12, clock(r["nominal_s"]), 10, navy, True, True)
for x, col, lab in [
    (34, teal, "32:12 fixed settling and heating"),
    (258, blue, "Entry, moves and return"),
]:
    box(x, 385, 9, 9, col)
    txt(x + 16, 393, lab, 9, slate)
notes(
    417,
    [
        "The selected route saves 8 min 52 s against the first constrained plan and 1 min 06 s against the earlier",
        "balanced route. It keeps the full 1.5 s settle and 10 s heating and imaging hold for every fastener.",
        "* The 13 exterior changes add an estimated 4 min 28 s if all axes can move together. The changeovers",
        "have no collision or load verification. Preparation, cooling, acceleration and operator delays are excluded.",
    ],
)
txt(34, 501, "How the limits changed coverage", 15, navy, True)
txt(
    34,
    522,
    "A failed pass loses all its views in this screen. The selected plan uses newly solved routes.",
    10,
    slate,
)
levels = rows("limits")
old = [x for x in levels if x["schedule"] == "Previous balanced"][:6]
new = [x for x in levels if x["schedule"] == "Selected"][:6]


def columns(y, vals, header=False):
    for x, val in zip([45, 192, 275, 365, 479, 571], vals):
        txt(x, y, val, 9.3, slate if header else navy, header or x == 571, x != 45)


box(34, 536, 552, 24, soft)
columns(552, ["Stage", "Max / rope", "M5 max", "M6 max", "Earlier", "Selected"], True)
for i, (a, b) in enumerate(zip(old, new)):
    y = 577 + i * 21
    if i == 5:
        box(34, y - 14, 552, 20, pale)
    columns(
        y,
        [
            str(i + 1),
            a["cap_N"] + " N",
            a["M5_deg"] + "°",
            a["M6_deg"] + "°",
            a["passing_views"] + " / 168",
            b["passing_views"] + " / 168",
        ],
    )
txt(34, 717, "What this result supports", 13, navy, True)
notes(
    738,
    [
        "A1 lower skin 80 / 80. A2 upper skin 63 / 63. A3 two-hole panel 25 / 25 in one pass from inside.",
        "The target count measures camera and heating access. Thermal contrast and flaw detection remain untested.",
        "The trial limits have no hardware qualification. Do not use the simulated commands to drive a prototype.",
    ],
)
c.showPage()
heading(
    2,
    "Where the margin runs out",
    "Pass peaks are from the saved commands. Orange marks less than 0.15 N or 0.15° of upper headroom.",
)
box(34, 114, 552, 25, navy)
xx = [44, 100, 167, 240, 319, 384, 454, 517, 576]
for x, t in zip(xx, ["Run", "Panel", "Views", "Entry", "Time", "Tilt", "Peak N", "M5", "M6"]):
    txt(x, 131, t, 9.2, paper, True, x != 44)
for j, (p, a) in enumerate(zip(legs, caps)):
    y = 156 + j * 23
    if j % 2 == 0:
        box(34, y - 15, 552, 22, soft)
    t = [
        p["run"][-2:],
        p["panel"],
        p["stops"],
        p["entry"].title(),
        clock(p["duration_s"]),
        "%.1f°" % float(p["tilt_from_vertical_deg"]),
        "%.3f" % float(a["max_N"]),
        "%.2f°" % float(a["M5_deg"]),
        "%.2f°" % float(a["M6_deg"]),
    ]
    for i, (x, v) in enumerate(zip(xx, t)):
        risk = i >= 6 and float(a[["high_margin_N", "M5_margin_deg", "M6_margin_deg"][i - 6]]) < 0.15
        txt(x, y, v, 9.6, warn if risk else navy, risk or not i, i != 0)
notes(
    487,
    [
        "Tilt is measured from upward vertical. Steer uses winches during entry and exit. Fixture and Axial use a",
        "held arm shape. All passes use the external support for positioning between exposures.",
    ],
)
txt(34, 539, "Three priorities before a hardware trial", 15, navy, True)
for i, (title, a, b) in enumerate(
    [
        (
            "1    Increase steering and tension margins",
            "Run 14 reaches 26.983° at M6. Run 13 reaches 29.883 N on A-right. The four long A1 runs reach",
            "104.871° at M5. Reducing the M6 screen to 26.9° removes 11 views from these fixed routes.",
        ),
        (
            "2    Improve the viewing distance at the lower skin",
            "The nine-ray front grid reaches 27.977 mm against a 28 mm upper limit. Refit Run 03 with a reserve for",
            "pose and part errors. Measure the probe, mounting offsets, tracking error and real repeatability.",
        ),
        (
            "3    Model the support and every exterior transfer",
            "The rear support positions span 2.23 × 0.73 × 2.24 m across setups. Test real travel limits, shaft",
            "clearance and changeovers before treating the estimated 47:11 as an achievable cycle time.",
        ),
    ]
):
    y = 567 + i * 63
    txt(34, y, title, 10.5, teal, True)
    notes(y + 17, [a, b])
box(34, 747, 552, 38, pale, 4)
txt(
    44,
    762,
    "342 loaded states   /   969 swept moves   /   328 additional active half-step solutions",
    9.6,
    navy,
    True,
)
txt(
    44,
    777,
    "5 mm modeled clearance floor. Quasi-static checks do not establish dynamic stability or hardware safety.",
    9.25,
    navy,
)
c.showPage()
c.save()
