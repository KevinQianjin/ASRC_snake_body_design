"""Estimates from XY extrusion centrelines. No machine code is released."""

from common_c6 import *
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
    elif k[0] == "F":
        for z in [-12, 12]:
            yield k, [z, RP]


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
    res[code] = analyze(code, d)
    print(code, res[code], flush=True)
save("gcode_apertures", res)
