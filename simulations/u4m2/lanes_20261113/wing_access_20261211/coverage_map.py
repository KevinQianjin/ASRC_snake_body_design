"""Plot the 168 actual fastener centers on their three local panel projections."""

import csv
from collections import Counter
from pathlib import Path

R = Path(__file__).resolve().parent / "results"
with (R / "fasteners.csv").open() as stream:
    markers = list(csv.DictReader(stream))
assert len(markers) == len({p["id"] for p in markers}) == 168


def category(row):
    return "New" if row["new_pass"] == "1" else row["evidence"]


counts = Counter(category(p) for p in markers)
score = counts["New"] + counts["Verified round trip"]
out = [
    f"""<svg xmlns="http://www.w3.org/2000/svg" width="1380" height="740" viewBox="0 0 1380 740" role="img" aria-labelledby="title desc">
<title id="title">Source-panel route map for all 168 fasteners</title>
<desc id="desc">{score} simulated round trips, including {counts["New"]} new ones. The lower strip of Area 1 has its first verified routes.</desc>
<rect width="1380" height="740" rx="20" fill="#eff4f7"/>
<g font-family="DejaVu Sans, Arial, sans-serif" fill="#153344">"""
]


def text(x, y, body, size=17, bold=False, fill="#163342", align="start"):
    out.append(
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{700 if bold else 400}" text-anchor="{align}">{body}</text>'
    )


def mark(x, y, kind, label="", scale=1):
    out.append(f'<g transform="translate({x:.2f} {y:.2f}) scale({scale})">')
    if label:
        out.append(f"<title>{label} | {kind}</title>")
    out.append(
        {
            "New": '<circle r="6.5" fill="#00a67e" stroke="#005948" stroke-width="1.3"/><path d="M-3 0h6M0 -3v6" stroke="#fff" stroke-width="1.8"/>',
            "Verified round trip": '<circle r="5.3" fill="#215987"/>',
            "Loaded hold only": '<path d="M0 -7.4L7.4 0L0 7.4L-7.4 0Z" fill="#e18b15" stroke="#9b5500"/>',
            "Geometric candidate": '<circle r="4.7" fill="white" stroke="#899da9" stroke-width="2"/>',
            "Probe only": '<path d="M-4 -4L4 4M-4 4L4 -4" stroke="#a8495b" stroke-width="2.5" stroke-linecap="round"/>',
        }[kind]
        + "</g>"
    )


text(36, 50, "Whole-robot access by fastener", 32, True)
text(1344, 50, f"{score} / 168   ·   {100 * score / 168:.1f}% verified", 26, True, "#006651", "end")
for x, category_name, description in [
    (47, "New", "New routes"),
    (273, "Verified round trip", "Prior routes"),
    (511, "Loaded hold only", "Loaded hold only"),
    (793, "Geometric candidate", "Geometry only"),
    (1067, "Probe only", "Local probe only"),
]:
    mark(x, 91, category_name, scale=1.38)
    text(x + 19, 97, f"{description}   {counts[category_name]}", 18)
for x, y, width, height in [(26, 131, 667, 555), (710, 131, 644, 305), (710, 451, 644, 235)]:
    out.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="15" fill="#fff"/>')
for a, x, y, dim, scale, origin_x, origin_y in [
    (1, 50, 175, "z", 1.09, 282, 303),
    (2, 734, 175, "z", 0.81, 930, 226),
    (3, 734, 494, "x", 0.65, 1139, 570),
]:
    rows = [p for p in markers if p["area"] == str(a)]
    count = sum(p["evidence"] == "Verified round trip" for p in rows)
    added = sum(p["new_pass"] == "1" for p in rows)
    text(x, y, f"Area {a}     {count} / {len(rows)}", 24, True)
    text(x + 244, y, f"+{added} new", 19, True, "#007557")
    if a in (1, 2):
        text(x + 586, y, f"{dim.upper()} →   Y ↑", 16, False, "#576b79", "end")
    else:
        text(x, 524, "X →   Y ↑", 16, False, "#576b79")
    if a == 1:
        lower = [p for p in rows if float(p["native_y_mm"]) < -310]
        n = sum(p["evidence"] == "Verified round trip" for p in lower)
        text(356, 326, "Upper strip", 18, True, "#607686", "middle")
        text(356, 410, "Four central fasteners", 18, True, "#607686", "middle")
        text(356, 436, "Two projected pairs at the left edge", 15, False, "#607686", "middle")
        out.append('<path d="M86 423H179" stroke="#8ca1ad" stroke-width="1.4"/>')
        text(356, 590, f"Lower strip    0 → {n} / {len(lower)} routes", 20, True, "#007557", "middle")
    if a == 3:
        hold = "  ".join(p["id"] for p in rows if p["evidence"] == "Loaded hold only")
        if hold:
            text(x, 601, hold, 22, True, "#99550d")
            text(x, 628, "Loaded view found", 17)
            text(x, 652, "Return still open", 17)
        elif count == len(rows):
            text(x, 601, "All 25 routes verified", 22, True, "#007557")
            text(x, 630, "Source-panel model only", 17)
    for p in rows:
        xpos = origin_x + scale * float(p["native_" + dim + "_mm"])
        ypos = origin_y - scale * float(p["native_y_mm"])
        mark(
            xpos,
            ypos,
            category(p),
            p["id"],
            0.43 if a == 1 and -150 < float(p["native_y_mm"]) < -80 else 1,
        )
text(
    36,
    721,
    "Native CAD centres, separate panel scales. A route includes exterior entry, a simulated exposure and a full return.",
    17,
    False,
    "#3c5c6a",
)
out.append("</g></svg>")
(R / "coverage_map.svg").write_text("\n".join(out) + "\n")
