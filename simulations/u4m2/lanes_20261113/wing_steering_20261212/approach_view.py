"""A measured clearance comparison and a slow-motion approach in the local replay."""

import csv, json
from pathlib import Path

R = Path(__file__).resolve().parent / "results"


def graph():
    with (R / "terminal_comparison.csv").open() as f:
        data = list(csv.DictReader(f))
    assert len(data) == 33
    blue = "#16374a"
    green = "#087259"
    red = "#b83f32"
    dim = "#516975"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 375" role="img" aria-label="A1-064. Staged axial feed keeps the probe above 5 mm.">',
        '<rect width="980" height="375" rx="16" fill="#f3f7f7"/>',
        '<g font-family="DejaVu Sans,Arial,sans-serif">',
    ]

    def text(x, y, s, size=15, fill=dim, bold=False, anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{fill}" font-weight="{700 if bold else 400}">{s}</text>'
        )

    def X(v):
        return round(84 + 850 * v, 2)

    def Y(e):
        return round(300 - (e - 4.0) * 37.5, 2)

    text(31, 37, "A1-064   /   Final approach", 23, blue, True)
    text(31, 64, "Sampled probe box clearance (mm)", 16)
    for x, color, label in [(479, red, "Direct interpolation"), (720, green, "Staged axial feed")]:
        out.append(f'<rect x="{x}" y="31" width="27" height="5" fill="{color}"/>')
        text(x + 37, 39, label, 16, color, True)
    out.append(f'<rect x="84" y="{Y(5)}" width="850" height="37.5" fill="#fae9e7"/>')
    for v in range(4, 11):
        y = Y(v)
        out.append(
            f'<path d="M84 {y}H934" stroke="{red if v == 5 else "#d4e0e0"}" stroke-width="{1.6 if v == 5 else 1}" stroke-dasharray="{"6 5" if v == 5 else "none"}"/>'
        )
        text(65, y + 5, str(v), 15, red if v == 5 else dim, v == 5, "end")
    for v in [0, 0.25, 0.5, 0.75, 1]:
        text(X(v), 324, f"{v:.0%}", 15, dim, False, "middle")
    for field, col in [("original", red), ("staged", green)]:
        pts = [(X(float(d["command_fraction"])), Y(float(d[field + "_box_margin_mm"]))) for d in data]
        line = " ".join(f"{x},{y}" for x, y in pts)
        out.append(
            f'<polyline points="{line}" fill="none" stroke="{col}" stroke-linejoin="round" stroke-width="3.2"/>'
        )
        for x, y in pts:
            out.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="{col}"/>')
    text(91, 286, "Below 5 mm", 15, red, True)
    text(X(0.625), 94, "+6.5 mm feed", 16, green, True, "middle")
    out.append(
        f'<path d="M{X(0.625)} 102V138" stroke="{green}" stroke-width="1.7" stroke-dasharray="3 3"/>'
    )
    text(503, 355, "Fraction of the last winch command change", 16, blue, True, "middle")
    out.append("</g></svg>")
    svg = "".join(out)
    (R / "terminal_comparison.svg").write_text(svg + "\n")
    return svg


def add_detail(text, items):
    svg = graph()
    info = json.loads((R / "terminal_summary.json").read_text())
    r = next(a["trace"] for a in items if a["trace"]["target_id"] == "A1-064")
    count = sum(len(q["knots"]) - 1 for q in r["steering"][-2:])
    with (R / "new_timeline.csv").open() as f:
        frames = [v for v in csv.DictReader(f) if v["id"] == "A1-064" and v["phase"] == "Steer and feed"]
    begin = float(frames[-count]["time_s"])
    text = text.replace(
        '<option value="1">1×', '<option value="0.25">0.25×</option><option value="1">1×', 1
    )
    style = """<style>
    .detour-note{background:#f3f7f7;border:1px solid #d7e5e3;border-radius:12px;margin-bottom:14px;color:#16374a}
    .detour-note summary{font-size:14px;font-weight:700;cursor:pointer;padding:11px 15px}
    .detour-note .review{display:grid;grid-template-columns:1.45fr 1fr;gap:18px;align-items:center;padding:0 14px 14px}
    .detour-note svg{width:100%;display:block}
    .detour-note p{font-size:14px;line-height:1.5;color:#26465a;margin:0 0 10px}
    #last-turn{color:white;background:#075f50;font-weight:700;padding:9px 15px;border:none;border-radius:8px;cursor:pointer}
    @media(max-width:800px){.detour-note .review{display:block}.detour-note p{font-size:13px}}
    </style>"""
    block = f"""<details class="detour-note" id="why-turn"><summary>Why the final turn changed · A1-064</summary>
    <div class="review">{svg}<div>
    <p>The direct approach fell to <b>{info["original_min_mm"]:.3f} mm</b> between two clear poses.
    At 62.5% of the last command, an extra 6.5 mm of feed lets the probe turn before it approaches the wall.</p>
    <p>The lowest of 33 staged samples is <b>{info["staged_min_mm"]:.3f} mm</b>.
    The stricter motion bound is <b>{info["staged_swept_probe_mm"]:.3f} mm</b>. Hardware margin remains unverified.</p>
    <button type="button" id="last-turn">Replay A1-064 approach at 0.25×</button></div></div></details>"""
    code = """  $("last-turn").onclick=()=>{
    stop(); autoRun=-1; openingRun=false;
    $("area").value="0";options();
    select(data.targets.findIndex(t=>t.id==="A1-064"));
    $("why-turn").open=false;$("rate").value="0.25";
    time=STARTTIME;draw();$("play").click();
    $("play").scrollIntoView({block:"center",behavior:"smooth"});
  };
""".replace("STARTTIME", str(begin))
    assert text.count('<p id="error"') == 1 and text.count("  function runEntry(n){") == 1
    text = text.replace("</head>", style + "</head>", 1).replace(
        '<p id="error"', block + '<p id="error"', 1
    )
    return text.replace("  function runEntry(n){", code + "  function runEntry(n){", 1)
