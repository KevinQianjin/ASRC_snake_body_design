"""Three-page route and sensitivity brief, drawn from checked tables."""

from pathlib import Path
from reportlab import rl_config
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as pdf
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from playwright.sync_api import sync_playwright
import os, shutil, json, csv, fitz

rl_config.useA85 = 0
R = Path(__file__).resolve().parent / "results"
work = Path(os.environ["J"])


def rows(name):
    with (R / name).open() as f:
        return list(csv.DictReader(f))


def read(name):
    return json.loads((R / name).read_text())


data = read("coverage.json")
plan = read("inspection_schedule.json")
new = rows("new_routes.csv")
offsets = rows("fixture_sensitivity.csv")
test = read("candidate_check.json")
counts = data["evidence"]
n = data["source_panel_round_trips"]
refined = "A2-003" in data["new"]
assert n == 135 + len(data["refined_method_ids"]) and len(new) == n - 127
shared = read("circular_pass.json")
evts = shared["events"]
nc = len(evts)
assert nc == len(data["refined_method_ids"])
samples = sorted(rows("circular_candidate.csv"), key=lambda r: int(r["index"]))
with sync_playwright() as driver:
    browser = driver.chromium.launch(
        executable_path=shutil.which("chromium"), args=["--disable-dev-shm-usage", "--no-sandbox"]
    )
    page = browser.new_page(
        viewport={"width": 1380, "height": 740}, offline=True, device_scale_factor=1.6
    )
    page.set_content("<style>body{margin:0}</style>" + (R / "coverage_map.svg").read_text())
    assert page.locator("svg g[transform] title").count() == 168
    page.screenshot(path=str(work / "plot.png"))
    browser.close()

for token, suffix in (("D", ""), ("B", "-Bold")):
    pdf.registerFont(TTFont(token, "/usr/share/fonts/truetype/dejavu/DejaVuSans" + suffix + ".ttf"))
target = R / "ASRC-Wing-Corridors-Brief-2026-12-12.pdf"
c = Canvas(str(target), pagesize=(620, 860), invariant=True)
c.setTitle("ASRC | Fastener access and fixture sensitivity | 12 December 2026")
c.setAuthor("ASRC engineering")
ink = "#142f40"
teal = "#056656"
dim = "#486270"
pale = "#eff4f7"
orange = "#b05022"


def text(x, y, msg, size=10, color=ink, bold=False, right=False):
    font = "B" if bold else "D"
    width = pdf.stringWidth(msg, font, size)
    start = x - width if right else x
    assert start >= 15 and start + width <= 604, (msg, width)
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    c.drawString(start, 860 - y, msg)


def rect(x, y, w, h, color, r=0):
    c.setFillColor(HexColor(color))
    c.roundRect(x, 860 - y - h, w, h, r, fill=1, stroke=0)


def para(y, msg, x=34, w=550, size=10.5, line=15):
    for part in simpleSplit(msg, "D", size, w):
        text(x, y, part, size, dim)
        y += line
    return y


def page(num, title):
    rect(0, 0, 620, 6, teal)
    text(34, 38, "ASRC    /    WING ACCESS     •     U4+M2     •     500 g", 10, teal, True)
    text(586, 38, "12 DEC 2026", 10, teal, True, True)
    text(34, 78, title, 24, ink, True)
    rect(34, 815, 552, 1, "#d4e2e7")
    text(
        34, 836, "Source-panel simulation    /    Native CAD    /    Unmodified access openings", 9, dim
    )
    text(586, 836, f"{num}   /   3", 9, teal, True, True)


page(1, f"{len(new)} more fasteners have a return path")
assert (
    para(
        105,
        f"Of the 41 open targets, eight gained routes through the oval opening. Finer clearance checks verified {nc} more in one trip through the upper circular opening.",
    )
    <= 139
)
for pos, (value, caption) in enumerate(
    [
        (f"{n} / 168", "Verified round trips"),
        (str(plan["minimum_entries"]), "Exterior entries"),
        (f"{plan['selected_time_s'] / 60:.2f} min", "Motion and exposure"),
    ]
):
    x = 34 + 186 * pos
    rect(x, 144, 180, 68, ink, 8)
    text(x + 13, 175, value, 20, "#ffffff", True)
    text(x + 13, 196, caption, 10, "#cfebe8")
c.drawImage(str(work / "plot.png"), 34, 860 - 225 - 296, width=552, height=296)
text(34, 551, "What qualifies as a complete route?", 15, ink, True)
assert (
    para(
        575,
        "The loaded robot enters, steers, settles for 1.5 s, holds the intended fastener in view for a 10 s simulated exposure and returns outside. The verifier checks the whole assembly at a 5 mm clearance threshold. Each new path was checked in both directions.",
    )
    <= 632
)
text(34, 650, "What remains open?", 15, ink, True)
assert (
    para(
        674,
        f"{counts['Geometric candidate']} targets have geometric candidates and {counts['Probe only']} have only local probe evidence. Shared entries save {plan['nominal_time_saved_s'] / 60:.1f} minutes over individual trips. Timing excludes fixture changes and thermal recovery.",
    )
    <= 726
)
rect(34, 736, 552, 64, "#e5f4ed", 9)
text(46, 757, "Evidence limit", 11, teal, True)
assert (
    para(
        775,
        "No installed-wing route has been verified. Wall-area coverage and detection of actual defects still require registered geometry and physical tests.",
        46,
        524,
        9.8,
        13,
    )
    < 805
)
c.showPage()
page(2, "Small offsets can interrupt imaging")
assert (
    para(
        105,
        "Each cell tests a single fixture translation in millimetres at the motion boundaries and the capture pose. The test does not repeat the entire swept motion.",
    )
    <= 142
)
rect(34, 140, 552, 39, ink, 6)
for x, s in ((43, "Target"), (108, "Turn"), (161, "M6 max"), (538, "Pass")):
    text(x, 164, s, 9, "#ffffff", True)
for j, a in enumerate("XYZ"):
    x = 228 + 101 * j
    text(x + 44, 154, a, 9, "#ffffff", True)
    for k, txt in enumerate(("-1", "-0.5", "+0.5", "+1")):
        text(x + 3 + 23 * k, 171, txt, 7.5, "#eff6f8")
fill = {
    "boundary pass": "#087b6a",
    "view": "#df8035",
    "probe_guard": "#a4434e",
    "body_guard": "#a4434e",
}
for i, r in enumerate(new):
    y = 184 + min(22, 420 / len(new)) * i
    if i % 2 == 0:
        rect(34, y, 552, 21, pale)
    text(43, y + 15, r["id"], 9, ink, True)
    text(108, y + 15, f"{float(r['turn_deg']):.1f}°", 9)
    text(161, y + 15, f"{float(r['max_M6_deg']):.3f}°", 9)
    values = {
        (v["translation_axis"], float(v["offset_mm"])): v["status"]
        for v in offsets
        if v["id"] == r["id"]
    }
    assert len(values) == 12
    for j, a in enumerate("XYZ"):
        for k, step in enumerate((-1.0, -0.5, 0.5, 1.0)):
            status = values[a, step]
            x = 228 + 101 * j + 23 * k
            rect(x, y + 3, 20, 17, fill.get(status, "#a4434e"), 3)
            text(
                x + 6,
                y + 15,
                {
                    "boundary pass": "+",
                    "view": "V",
                    "probe_guard": "P",
                    "body_guard": "B",
                    "body_at_native_rim": "B",
                    "head_at_native_rim": "P",
                }[status],
                9,
                "#ffffff",
                True,
            )
    text(540, y + 15, f"{sum(s == 'boundary pass' for s in values.values())}/12", 9, ink, True)
for x, lab, col in (
    (35, "+  Pass", teal),
    (139, "V  View rejected", orange),
    (286, "P  Probe gap", "#963948"),
    (444, "B  Body gap", "#963948"),
):
    text(x, 628, lab, 9.5, col, True)
lo = min(float(r["tension_min_N"]) for r in new)
hi = max(float(r["tension_max_N"]) for r in new)
limiting = max(new, key=lambda r: float(r["max_M6_deg"]))["id"]
assert (
    para(
        653,
        f"{data['perturbations_passing']} of {len(offsets)} offsets passed. A1-020 needed 2.75 mm of extra feed after capture. {limiting} approached the 27° M6 limit most closely. New paths used {lo:.2f} to {hi:.2f} N of the allowed 2.5 to 30 N.",
    )
    <= 710
)
rect(34, 717, 552, 81, "#e5f4ed", 8)
text(46, 739, "Fixture alignment matters", 11, teal, True)
assert (
    para(
        759,
        "These are independent translations of the fixture at saved motion boundaries. A pass gives no guarantee for the full shifted sweep. Before any physical run, measure alignment, verify probe size and check the actual loaded robot in a guarded fixture.",
        46,
        524,
        9.5,
        13,
    )
    < 805
)
c.showPage()
page(3, "One circular entry, separate captures")
assert (
    para(
        105,
        f"The arm turns 105° to reach A2-003. All {nc} captures and the return take {shared['duration_s']:.1f} s. Each 10 s exposure follows a 1.5 s settling period. Times start at entry.",
    )
    <= 142
)
rect(34, 144, 552, 28, ink, 6)
for x, k in (
    (43, "Fastener"),
    (123, "Exposure (s)"),
    (254, "Standoff (mm)"),
    (386, "Feed (mm)"),
    (490, "Peak M6"),
):
    text(x, 162, k, 9, "#ffffff", True)
byid = {r["id"]: r for r in new}
for i, event in enumerate(evts):
    row = byid[event["id"]]
    y = 177 + min(24, 252 / nc) * i
    if i % 2 == 0:
        rect(34, y, 552, 22, pale)
    text(43, y + 15, event["id"], 9, ink, True)
    text(123, y + 15, f"{event['exposure_start_s']:.2f} – {event['capture_s']:.2f}", 9)
    text(254, y + 15, f"{float(row['standoff_min_mm']):.2f} – {float(row['standoff_max_mm']):.2f}", 9)
    text(386, y + 15, f"{float(row['feed_while_steering_mm']):.1f}", 9)
    text(490, y + 15, f"{float(row['max_M6_deg']):.2f}°", 9)
assert (
    para(
        446,
        "Feed sums the axial travel during steering up to each capture. Peak M6 includes all preceding motion. Standoff is the range over the nine heating-plane samples.",
        size=9.8,
        line=13,
    )
    <= 480
)
text(34, 490, "A2-003   /   A tighter bound at the circular opening", 14, ink, True)
text(34, 512, "Body clearance bound (mm)    •    Capped at 9 mm for display", 9, dim)
for v in (4, 5, 6, 7, 8, 9):
    y = 643 - 22 * (v - 4)
    rect(67, y, 502, 1, "#b8443d" if v == 5 else "#d8e3e8")
    text(56, y + 3, str(v), 8.5, dim, False, True)
for key, col in (("original_body_mm", orange), ("refined_body_mm", teal)):
    c.setStrokeColor(HexColor(col))
    c.setLineWidth(1.35)
    series = [
        (67 + 502 * (k / 102), 860 - (643 - 22 * (min(9.0, float(r[key])) - 4)))
        for k, r in enumerate(samples)
    ]
    for u, v in zip(series, series[1:]):
        c.line(*u, *v)
for k in (0, 25, 50, 75, 102):
    text(68 + 502 * k / 102, 660, str(k + 1), 8, dim, False, True)
text(34, 683, "Withdrawal pose", 9, ink, True)
text(184, 683, "4 subdivisions", 9, orange, True)
text(333, 683, "32 subdivisions", 9, teal, True)
text(483, 683, "5 mm threshold", 9, "#b8443d", True)
assert (
    para(
        708,
        "The static check rose from 49 to 103 passes. Bounding the entire rear shaft separately allowed independent forward and reverse checks of all 103 motion segments. The original method still rejects this route."
        if refined
        else "The original static check passed 49 of 103 poses. Refining the same body segments raised this to 103 of 103. The sampled poses do not establish continuous access under the original verifier.",
    )
    <= 754
)
rect(34, 757, 552, 43, "#e5f4ed", 8)
assert (
    para(
        775,
        "Next, compare both bounds against a calibrated bore fixture. Recheck the head envelope and tension tracking before a loaded hardware trial.",
        46,
        524,
        9.5,
        12,
    )
    < 803
)
c.showPage()
c.save()
with fitz.open(target) as doc:
    assert len(doc) == 3
    for n, pg in enumerate(doc):
        assert "ASRC" in pg.get_text()
        pg.get_pixmap().save(work / f"brief-{n}.png")
print(target.name)
