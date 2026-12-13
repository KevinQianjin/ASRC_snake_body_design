"""Optional generic slicing screen for these geometry-only builds.

PrusaSlicer 2.9.2 is used as a consistency check. Toolpaths are temporary
and must never be sent to a printer. The parser is specific to this
XY absolute, straight-segment output. Estimates use the reported extrusion
width and assume constant width along each commanded segment.
"""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from geometry import OUT

SETTINGS = [
    "--export-gcode",
    "--dont-arrange",
    "--center",
    "90,90",
    "--bed-shape",
    "0x0,180x0,180x180,0x180",
    "--max-print-height",
    "180",
    "--filament-diameter",
    "1.75",
    "--nozzle-diameter",
    "0.4",
    "--layer-height",
    "0.1",
    "--first-layer-height",
    "0.2",
    "--fill-pattern",
    "rectilinear",
    "--fill-density",
    "100%",
    "--skirts",
    "0",
    "--perimeters",
    "3",
    "--perimeter-generator",
    "arachne",
    "--gcode-comments",
]


def check(id, items, DIR):
    xy = re.compile(rb"^G1 X(-?[\d.]+) Y(-?[\d.]+)(?: E([\d.]+))?")
    a = np.array([x["bounds_mm"] for x in items])
    shift = 90 - (a[:, 0, :2].min(axis=0) + a[:, 1, :2].max(axis=0)) / 2
    g = DIR / (id + ".gcode")
    assert g.is_file()
    w = 0.45
    z = -10
    p = None
    new = []
    vol = 0
    layers = []

    def process(layer_data):
        if not layer_data:
            return
        arr = np.array(layer_data)
        xc = arr[:, :2].mean(axis=1)
        yc = arr[:, 2:4].mean(axis=1)
        mapped = np.zeros(len(arr), int)
        for i, item in enumerate(items):
            lo = a[i, 0]
            hi = a[i, 1]
            ii = (
                (xc >= lo[0] - 0.15)
                & (xc <= hi[0] + 0.15)
                & (yc >= lo[1] - 0.15)
                & (yc <= hi[1] + 0.15)
            )
            mapped += ii
            if ii.any():
                hits[i].append(z)
                if item["part"] not in (
                    "B06",
                    "B07",
                    "B08",
                    "B09",
                    "B11",
                    "B17",
                    "B18",
                ):
                    continue
                xx, endx, yy, endy, width = arr[ii].T
                dx = endx - xx
                dy = endy - yy
                pts = []
                if item["part"] == "B11":
                    pts = [(-12, 19.229), (12, 19.229)]
                if item["part"] in ("B06", "B07", "B08", "B09", "B17"):
                    pts = [(0, 0)]
                if item["part"] == "B18":
                    pts = [(21, 0), (24, 0), (28, 0)]
                for x, y in pts:
                    xy = (np.array(item["transform"]) @ [x, y, 0, 1])[:2]
                    ex = xy[0] - xx
                    ey = xy[1] - yy
                    s = np.clip((dx * ex + dy * ey) / (dx**2 + dy**2 + 1e-11), 0, 1)
                    r = (np.hypot(ex - s * dx, ey - s * dy) - width / 2).min()
                    gap[item["id"]] = min(gap.get(item["id"], 9.0), float(r))
        off.append(int((mapped != 1).sum()))

    hits = [[] for a1 in items]
    off = []
    gap = {}
    with g.open("rb") as f:
        for line in f:
            if line.startswith(b";Z:"):
                process(new)
                new = []
                z = float(line[3:])
                layers.append(z)
            elif line.startswith(b";WIDTH:"):
                w = float(line[7:])
            elif line.startswith(b"G1 X"):
                m = xy.match(line)
                if not m:
                    continue
                dest = (float(m[1]) - shift[0], float(m[2]) - shift[1])
                if p is not None and m[3] and z > 0 and b"wipe" not in line.lower():
                    new.append((p[0], dest[0], p[1], dest[1], w))
                p = dest
            elif line.startswith(b"; filament used [cm3]"):
                vol = float(line.split(b"=")[1])
    process(new)
    warn = (DIR / (id + ".log")).read_text()
    flags = [
        word
        for word in [
            "Loose extrusions",
            "Low bed adhesion",
            "Floating bridge anchors",
            "Floating cantilever",
            "Floating object",
            "Thin fragile part",
            "Long bridging extrusions",
        ]
        if word in warn
    ]
    rec = {
        "layers": len(layers),
        "cm3": vol,
        "positions": len(items),
        "at_first": sum(0.2 in h for h in hits),
        "unmapped": sum(off),
        "warnings": flags,
        "min_apparent_radial_clearance_mm": {k: round(v, 4) for k, v in gap.items()},
        "max_z": max(layers) if layers else 0,
    }
    print(id, rec, flush=True)
    assert rec["at_first"] == len(items) and not rec["unmapped"] and vol > 0
    return rec


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--slicer", default="prusa-slicer")
    p.add_argument(
        "--read-existing",
        type=Path,
        help="Directory with P01.gcode, P01.log, etc. from these exact builds and settings",
    )
    args = p.parse_args()
    info = json.loads((OUT / "beds.json").read_text())
    stats = {}
    with tempfile.TemporaryDirectory() as temp:
        dst = args.read_existing or Path(temp)
        for code, bed in info.items():
            if args.read_existing is None:
                with (dst / (code + ".log")).open("wb") as log:
                    subprocess.run(
                        [
                            args.slicer,
                            *SETTINGS,
                            "--output",
                            str(dst / (code + ".gcode")),
                            str(OUT / "Plates" / bed["filename"]),
                        ],
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        timeout=300,
                        check=True,
                    )
            stats[code] = check(code, bed["items"], dst)
    (OUT / "slice.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    main()
