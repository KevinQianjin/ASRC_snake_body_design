"""Build the two-page English brief from the exact release tables and rendered map."""

from reportlab.pdfgen.canvas import Canvas
from reportlab import rl_config
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as m
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path
from reportlab.lib.utils import simpleSplit
import os, sys, csv, json, fitz
from playwright.sync_api import sync_playwright
import shutil

R = Path(__file__).resolve().parent / "results"
art = R
j = Path(os.environ["J"])
assert json.loads((R / "coverage.json").read_text())["areas"][2]["source_aperture_passes"] == 25
with sync_playwright() as driver:
    browser = driver.chromium.launch(
        executable_path=shutil.which("chromium"), args=["--disable-dev-shm-usage", "--no-sandbox"]
    )
    page = browser.new_page(viewport={"width": 1380, "height": 740}, offline=True)
    page.set_content("<style>body{margin:0}</style>" + (R / "coverage_map.svg").read_text())
    assert page.locator("svg g[transform] title").count() == 168
    page.screenshot(path=str(j / "plot.png"))
    browser.close()
for key, end in [("D", ""), ("B", "-Bold")]:
    m.registerFont(TTFont(key, "/usr/share/fonts/truetype/dejavu/DejaVuSans" + end + ".ttf"))
target = art / "ASRC-Wing-Inspection-Brief-2026-12-11.pdf"
rl_config.useA85 = 0
c = Canvas(str(target), pagesize=(620, 860), invariant=True)
c.setTitle("ASRC | Wing fastener inspection | 11 December 2026")
c.setAuthor("ASRC engineering")
book = (
    "https://github.com/KevinQianjin/ASRC_snake_body_design/blob/"
    + (sys.argv[1] if len(sys.argv) > 1 else "main")
    + "/simulations/u4m2/lanes_20261113/wing_access_20261211/"
)
blue = "#132e42"
green = "#006f60"
mute = "#426175"
grey = "#eff4f7"
red = "#b53f2e"


def text(x, y, s, size=10, color=blue, b=False, a="left", link=None):
    font = "B" if b else "D"
    v = m.stringWidth(s, font, size)
    x0 = x if a == "left" else x - v
    assert x0 >= 17 and x0 + v <= 603, (s, x0, v)
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    c.drawString(x0, 860 - y, s)
    if link:
        c.linkURL(book + link, (x0, 860 - y - 3, x0 + v, 860 - y + size), relative=0, thickness=0)


def rect(x, y, w, h, color, r=0):
    c.setFillColor(HexColor(color))
    c.roundRect(x, 860 - y - h, w, h, r, fill=1, stroke=0)


def para(x, y, s, width=548, size=10.5, line=15, color=mute):
    for st in simpleSplit(s, "D", size, width):
        text(x, y, st, size, color)
        y += line
    return y


def page(n, head):
    rect(0, 0, 620, 7, green)
    text(
        34,
        39,
        "ASRC    /    WING INSPECTION                                        U4+M2    •    500 g",
        10,
        green,
        True,
    )
    text(586, 39, "11 DEC 2026", 10, green, True, "right")
    text(34, 80, head, 25, blue, True)
    rect(34, 815, 552, 1, "#ccdae0")
    text(34, 836, "Engineering report ↗", 9, green, True, link="README.md")
    text(
        170,
        836,
        "3D replay ↗",
        9,
        green,
        True,
        link="results/ASRC-Wing-Inspection-2026-12-11.html?raw=true",
    )
    text(261, 836, "Open targets ↗", 9, green, True, link="results/open_targets.csv")
    text(586, 836, "SOURCE CAD     /     " + str(n) + "   OF   2", 9, mute, True, "right")


read = lambda name: json.loads((R / name).read_text())
data = read("coverage.json")
plan = read("inspection_schedule.json")
n = data["source_panel_round_trips"]
add = n - 90
e = data["evidence"]
new = list(csv.DictReader(open(R / "new_routes.csv")))
offset = list(csv.DictReader(open(R / "fixture_sensitivity.csv")))
allgood = [i for i in data["new"] if all(z["status"] == "boundary pass" for z in offset if z["id"] == i)]
page(1, "Which fasteners can the robot reach?")
assert (
    para(
        34,
        105,
        f"The simulation verified {n} round trips, up from 90. All 25 targets in Area 3 now have routes. On the lower strip of Area 1, the robot reached 10 of the 38 targets for the first time.",
    )
    < 143
)
for k, (val, label) in enumerate(
    [
        (f"{n} / 168", "Verified round trips"),
        (str(plan["minimum_entries"]), "Exterior entries"),
        (f"{plan['selected_time_s'] / 60:.2f} min", "Motion and exposure"),
    ]
):
    x = 34 + k * 186
    rect(x, 144, 180, 68, blue, 8)
    text(x + 12, 174, val, 20, "#ffffff", True)
    text(x + 12, 198, label, 10, "#cde6ea")
c.drawImage(str(j / "plot.png"), 34, 860 - 229 - 296, width=552, height=296)
text(34, 558, "What counts as a complete route", 14, blue, True)
end = para(
    34,
    578,
    "The loaded arm enters through an existing opening, steers, settles for 1.5 s, then holds for 10 s of simulated heating and imaging. Camera and heater rays must reach the same fastener. The entire arm must withdraw while maintaining the 5 mm clearance requirement.",
)
assert end <= 634
text(34, 650, f"What blocks the other {168 - n} fasteners", 14, blue, True)
end = para(
    34,
    670,
    f"{e['Loaded hold only']} have a full-load viewing pose but no verified return. {e['Geometric candidate']} have only a body-placement candidate. The remaining {e['Probe only']} have local probe evidence only. All verified routes use the oval opening. The schedule excludes fixture relocation and thermal recovery.",
)
assert end <= 730
rect(34, 733, 552, 65, "#e6f3ee", 9)
text(46, 754, "Scope of evidence", 11, green, True)
end = para(
    46,
    771,
    "The three supplied panels provide no registered enclosing wing. Installed access remains 0/168. Wall-area coverage and detection of real defects are still unverified.",
    521,
    9.8,
    13,
)
assert end < 800
c.showPage()
page(2, "New routes and operating margins")
end = para(
    34,
    105,
    "Steering is net tip displacement relative to the carriage. Feed is the carriage contribution during steering. Turn measures the change in viewing axis. The final column includes complete withdrawal.",
)
assert end <= 143
y = 140
cols = [
    ((x), label, key, dec)
    for x, label, key, dec in [
        (155, "Turn °", "turn_deg", 1),
        (242, "Steer mm", "tip_by_steering_mm", 1),
        (318, "Feed mm", "feed_while_steering_mm", 1),
        (433, "Rope range N", "range", 2),
        (510, "M6 °", "max_M6_deg", 2),
        (576, "Time s", "return_s", 2),
    ]
]
rect(34, y, 552, 22, blue, 4)
text(44, y + 15, "ID", 9, "#ffffff", True)
for x, lab, _, _ in cols:
    text(x, y + 15, lab, 9, "#ffffff", True, "right")
y += 22
for idx, r in enumerate(new):
    if idx % 2 == 0:
        rect(34, y, 552, 18.5, grey)
    if r["id"] == "A2-004":
        rect(34, y, 552, 18.5, "#ccf1de")
    text(44, y + 13, r["id"], 9.1, blue, True)
    for x, lab, key, dec in cols:
        t = (
            f"{float(r['tension_min_N']):.3f} – {float(r['tension_max_N']):.3f}"
            if key == "range"
            else f"{float(r[key]):.{dec}f}"
        )
        flag = key == "max_M6_deg" and float(r[key]) >= 26.75
        text(x, y + 13, t, 9.1, red if flag else blue, flag, "right")
    y += 18.5
assert y <= 609
text(
    34,
    623,
    "Red marks M6 peaks within 0.25° of the 27° model limit. Green marks the first bench candidate.",
    9.2,
    mute,
)
text(34, 655, "Where to start on an inert test panel", 14, blue, True)
end = para(
    34,
    675,
    f"Only {len(allgood)} of {add} new paths passed all 12 fixture translations at motion boundaries. A2-004 also retained the tighter 2.75–29.75 N tension window. Start there and measure all 12 tensions, pose and clearance before attempting A1-006, which reached 26.90° at M6.",
)
assert end <= 736
end = para(
    34,
    747,
    "Each shift moved the fixture by ±0.5 or ±1 mm along one axis. The sensitivity test sampled segment boundaries and the final view. Physical stiffness, friction, actuator response, continuous tolerance and thermal contrast still require testing.",
    552,
    9.7,
    14,
)
assert end < 804
c.save()
with fitz.open(str(target)) as pdf:
    for idx, page in enumerate(pdf):
        assert len(page.get_links()) == 3
        assert not any(0x3400 <= ord(x) <= 0x9FFF for x in page.get_text())
        page.get_pixmap(matrix=fitz.Matrix(0.82, 0.82)).save(str(j / f"brief{idx}.png"))
print(target, target.stat().st_size)
