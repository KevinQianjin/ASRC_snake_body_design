"""Conservative half-trough extrusion model. Extruded roads have flat layer tops, capsule XY."""

from common_c6 import *
import re
from shapely import LineString


def getlines(code, reg):
    a = np.array([x["bounds_mm"] for x in reg])
    shift = 90 - (a[:, 0, :2].min(axis=0) + a[:, 1, :2].max(axis=0)) / 2
    x = y = z = None
    w = 0.40
    rg = re.compile(r"G1 X([0-9.]+) Y([0-9.]+)( E[0-9.]+)?")
    lines = []
    for s in open("slices/" + code + ".gcode"):
        if s.startswith(";Z:"):
            z = float(s[3:])
            if z > 1.6001:
                break
        if s.startswith(";WIDTH:"):
            w = float(s[7:])
        mt = rg.match(s)
        if mt:
            a, b = map(float, mt.groups()[:2])
            if mt.group(3) and z and x is not None and "wipe" not in s and z > 0.85:
                lines.append([x, y, a, b, w, z])
            x, y = a, b
    ar = np.array(lines)
    return ar - np.r_[shift, shift, 0, 0]


def assess(code, d):
    lines = getlines(code, d)
    results = {}
    for p in d:
        k = p["part"]
        if k not in ("A", "B"):
            continue
        P = np.array(p["transform"])
        for a in HINGES:
            cf = Rot(a * (1 if k == "A" else -1))
            orig = (P @ cf @ [RP, 0, 0, 1])[:2]
            roi = lines[np.max(abs(lines[:, :2] - orig), axis=1) < 7.0]
            segs = (roi[:, :4].reshape(-1, 2, 2) - orig) @ cf[:2, :2]
            roads = sh.linestrings(segs)

            def fit(half):
                # The pin has flat ends. Intersect the finite barrel span with each XY road first.
                clip = sh.box(-1.2, -half, 1.2, half)
                sel = sh.distance(roads, clip) < roi[:, 4] * 0.5 + 1.0e-6
                filled = sh.buffer(roads[sel], roi[sel, 4] * 0.5, quad_segs=14)
                material = sh.intersection(filled, clip)
                dist = np.ones(len(roads)) * 2.0
                dist[sel] = np.nan_to_num(
                    sh.distance(material, LineString([(0, -half), (0, half)])), nan=2.0
                )
                gap = np.hypot(H - roi[:, 5], dist)
                return float(gap.min() - 0.5)

            results[k + str(a)] = {
                "pin_center_gap_mm": fit(3.0),
                "shaft_sides_mm": fit(2.65),
            }
    return results


beds = json.loads((OUT / "Checks/plates.json").read_text())
res = {}
for k, v in beds.items():
    res[k] = assess(k, v["items"])
    print(
        k,
        [round(r["pin_center_gap_mm"], 4) for r in res[k].values()],
        [round(r["shaft_sides_mm"], 4) for r in res[k].values()],
        flush=True,
    )
save("slot_tracks", res)
