"""Estimates from XY extrusion centrelines. No machine code is released."""

from modm import *
import re


def holes(item):
    k = item["part"]
    if k in ("A", "B"):
        sign = 1 if k == "A" else -1
        for a in HINGES:
            for _, y, _ in PINS:
                yield "bolt", (Rot(sign * a) @ np.array([XSC, y, 0, 1]))[:2]
        for a in ANG:
            for r in LANES:
                yield "rope", (Rot(a) @ np.array([r, 0, 0, 1]))[:2]
    elif k[0] == "Q":
        yield k, [0.0, 0.0]
    elif k[0] == "K":
        for z in UNITS:
            yield k + "_" + str(abs(z)), [z, pinpos(z)]


def analyze(code, build):
    points = []
    labels = []
    a = np.array([x["bounds_mm"] for x in build["items"]])
    shift = 90 - (a[:, 0, :2].min(axis=0) + a[:, 1, :2].max(axis=0)) / 2
    for item in build["items"]:
        for label, pos in holes(item):
            points.append(
                (np.array(item["transform"]) @ [pos[0], pos[1], 0.0, 1.0])[:2] + shift
            )
            labels.append(label)
    x = y = z = None
    w = 0.4
    rg = re.compile(r"G1 X([0-9.]+) Y([0-9.]+)( E[0-9.]+)?")
    lines = []
    kinds = set()
    for s in open("slices/" + code + ".gcode"):
        if s.startswith(";Z:"):
            z = float(s[3:])
        if s.startswith(";TYPE:"):
            kinds.add(s[6:].strip())
        if s.startswith(";WIDTH:"):
            w = float(s[7:])
        mt = rg.match(s)
        if mt:
            a, b = map(float, mt.groups()[:2])
            if mt.group(3) and z and x is not None and "wipe" not in s:
                lines.append([x, y, a - x, b - y, w, z])
            x, y = a, b
    ar = np.array(lines)
    out = {}
    for (x, y), label in zip(points, labels):
        u, v, du, dv, w, z = ar[
            (np.abs(ar[:, 0] - x) < 6) & (np.abs(ar[:, 1] - y) < 6)
        ].T
        t = np.clip(
            ((x - u) * du + (y - v) * dv) / np.maximum(du**2 + dv**2, 1.0e-15), 0, 1
        )
        hole = 2 * np.hypot(x - u - du * t, y - v - dv * t) - w
        out.setdefault(label, []).append(float(hole.min()))
    return dict(
        inferred_diameters_mm={
            k: [round(min(z), 4), round(max(z), 4), len(z)] for k, z in out.items()
        },
        types=sorted(kinds),
        segments=len(lines),
    )


beds = json.loads((OUT / "Checks/plates.json").read_text())
res = {}
for code, d in beds.items():
    if code not in ("C01", "K02", "K03"):
        continue
    res[code] = analyze(code, d)
    print(code, res[code], flush=True)
save("gcode_apertures", res)

"""Conservative half-trough extrusion model. Extruded roads have flat layer tops, capsule XY."""

from modm import *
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
        if k not in ("A", "B", "D", "E"):
            continue
        P = np.array(p["transform"])
        for a in HINGES:
            cf = Rot(a * (1 if k in ("A", "D") else -1))
            orig = (P @ cf @ [(RP if k in ("A", "B") else ROW), 0, 0, 1])[:2]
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
    if k not in ("C01", "C04", "C05"):
        continue
    res[k] = assess(k, v["items"])
    print(
        k,
        [round(r["pin_center_gap_mm"], 4) for r in res[k].values()],
        [round(r["shaft_sides_mm"], 4) for r in res[k].values()],
        flush=True,
    )
save("slot_tracks", res)
