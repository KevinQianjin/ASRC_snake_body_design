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
    page.set_viewport_size(dict(width=980, height=375))
    page.set_content("<style>body{margin:0}</style>" + (R / "terminal_comparison.svg").read_text())
    page.screenshot(path=str(j / "detour.png"))
    browser.close()
for key, end in [("D", ""), ("B", "-Bold")]:
    m.registerFont(TTFont(key, "/usr/share/fonts/truetype/dejavu/DejaVuSans" + end + ".ttf"))
target = art / "ASRC-Wing-Inspection-Brief-2026-12-12.pdf"
rl_config.useA85 = 0
c = Canvas(str(target), pagesize=(620, 860), invariant=True)
c.setTitle("ASRC | Wing fastener inspection | 12 December 2026")
c.setAuthor("ASRC engineering")
book = (
    "https://github.com/KevinQianjin/ASRC_snake_body_design/blob/"
    + (sys.argv[1] if len(sys.argv) > 1 else "main")
    + "/simulations/u4m2/lanes_20261113/wing_steering_20261212/"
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
    text(586, 39, "12 DEC 2026", 10, green, True, "right")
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
        link="results/ASRC-Wing-Inspection-2026-12-12.html?raw=true",
    )
    text(261, 836, "Open targets ↗", 9, green, True, link="results/open_targets.csv")
    text(586, 836, "SOURCE CAD     /     " + str(n) + "   OF   2", 9, mute, True, "right")


read = lambda name: json.loads((R / name).read_text())
data = read("coverage.json")
plan = read("inspection_schedule.json")
n = data["source_panel_round_trips"]
add = n - 114
e = data["evidence"]
new = list(csv.DictReader(open(R / "new_routes.csv")))
offset = list(csv.DictReader(open(R / "fixture_sensitivity.csv")))
allgood = [i for i in data["new"] if all(z["status"] == "boundary pass" for z in offset if z["id"] == i)]
page(1, "Which fasteners can the robot reach?")
assert (
    para(
        34,
        105,
        f"The robot gained {add} verified routes. All 38 upper targets in Area 1 now have a return path. The lower strip advanced from 10 to {len(data['lower_strip']['verified'])} of 38. Area 2 gained a route to A2-001.",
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
    f"{e['Loaded hold only']} have a full-load pose without a verified return. {e['Geometric candidate']} have a geometric candidate and {e['Probe only']} have local probe evidence only. All routes use the oval opening. Times exclude setup changes and thermal recovery.",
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
page(2, "A short feed change clears the probe")
v = read("terminal_summary.json")
end = para(
    34,
    106,
    f"The direct motion to A1-064 missed the 5 mm requirement at {v['original_below']} of {v['samples']} samples. The solver added {v['feed_mm']:.1f} mm of feed at {100 * v['fraction']:.1f}% of the last command change, then returned to the original capture pose.",
)
assert end <= 148
c.drawImage(str(j / "detour.png"), 34, 860 - 149 - 211.22, width=552, height=211.22)
for i, (key, caption, col) in enumerate(
    [
        ("original_min_mm", "Direct samples", red),
        ("staged_min_mm", "Staged samples", green),
        ("staged_swept_probe_mm", "Staged motion bound", blue),
    ]
):
    x = 34 + i * 186
    rect(x, 373, 180, 62, grey, 8)
    text(x + 12, 398, f"{v[key]:.3f} mm", 17, col, True)
    text(x + 12, 420, caption, 10, mute)
text(34, 465, "Where the remaining margin goes", 15, blue, True)
end = para(
    34,
    486,
    f"The accepted motion bound leaves only {1000 * (v['staged_swept_probe_mm'] - 5):.1f} micrometres above the requirement. A fixture offset or compliance could consume it. The earlier and revised sample minima describe only the last command.",
)
assert end <= 539
lo = min(float(v["tension_min_N"]) for v in new)
hi = max(float(v["tension_max_N"]) for v in new)
m6 = max(float(v["max_M6_deg"]) for v in new)
end = para(
    34,
    549,
    f"Across {add} new routes, tension ranged from {lo:.3f} to {hi:.3f} N. Peak M6 rotation reached {m6:.3f}° of 27°. The boundary checks passed {data['perturbations_passing']} of {data['perturbations']} fixture offsets. {len(allgood)} routes passed all twelve offsets. A full motion with those offsets remains unverified.",
)
assert end <= 603
text(34, 620, "What the circular opening test settled", 15, blue, True)
end = para(
    34,
    642,
    "At A2-006, A2-009 and A2-012, continuous distances to the CAD triangles give 6.843–7.038 mm of clearance for the straight adapter. The articulated body, probe and return path remain open. No circular route received credit.",
)
assert end <= 699
rect(34, 713, 552, 83, "#e6f3ee", 8)
text(46, 735, "Next test", 11, green, True)
end = para(
    46,
    755,
    "Check the physical head envelope and calibrated fixture pose on an inert mock-up. Start with a mechanically forgiving target. Establish temperature response and repeatability before treating an exposure as defect evidence.",
    525,
    9.6,
    12.5,
)
assert end <= 802
c.showPage()
c.save()
with fitz.open(target) as doc:
    assert len(doc) == 2 and sum(len(p.get_links()) for p in doc) == 6
    for i, pg in enumerate(doc):
        assert len(pg.get_images()) == 1
        pg.get_pixmap().save(str(j / f"brief{i + 1}.png"))
print(target.name)
