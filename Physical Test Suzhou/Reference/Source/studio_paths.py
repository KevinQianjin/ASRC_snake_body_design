"""Screen round openings on sliced Bambu XY toolpaths. Model deposited lines by stated width, including G2/G3 arcs."""

from modm import *
import re
from collections import defaultdict


def extrusion(code):
    records = []
    z = w = x = y = None
    for s in Path("studio", code, "plate_1.gcode").read_text().splitlines():
        if s.startswith("; Z_HEIGHT:"):
            z = float(s.split(":")[1])
        if s.startswith("; LINE_WIDTH:"):
            w = float(s.split(":")[1])
        if z is None or not s.startswith(("G1 ", "G2 ", "G3 ", "G0 ")):
            continue
        a = {
            k: float(v)
            for k, v in re.findall(r" ([XYEIJK])(-?[0-9.]+)", s.split(";")[0])
        }
        if "X" not in a and "Y" not in a:
            continue
        nx, ny = a.get("X", x), a.get("Y", y)
        if a.get("E", 0) > 0 and x is not None and y is not None:
            if s[:2] in ("G2", "G3"):
                c, d = x + a.get("I", 0.0), y + a.get("J", 0.0)
                a0 = math.atan2(y - d, x - c)
                turn = 1 if s[:2] == "G3" else -1
                span = (turn * (math.atan2(ny - d, nx - c) - a0)) % (2 * math.pi)
                r = math.hypot(x - c, y - d)
                err = abs(r - math.hypot(nx - c, ny - d))
                records.append([x, y, nx, ny, w, z, turn, c, d, r, a0, span, err])
            else:
                records.append([x, y, nx, ny, w, z, 0, 0, 0, 0, 0, 0, 0])
        x, y = nx, ny
    return np.array(records)


def diameters(code, b):
    rec = extrusion(code)
    results = defaultdict(list)
    for p in b["items"]:
        k = p["part"]
        if k.startswith("K"):
            pts = [(k + "_" + str(abs(i)), i, pinpos(i)) for i in UNITS]
        elif k.startswith("Q"):
            pts = [(k, 0, 0)]
        else:
            continue
        for label, xx, yy in pts:
            x, y = (np.array(p["transform"]) @ [xx, yy, 0, 1])[:2]
            u, v, bx, by, w, z, turn, c, d, r, a0, span, err = rec.T
            du, dv = bx - u, by - v
            t = np.clip(
                ((x - u) * du + (y - v) * dv) / np.maximum(du**2 + dv**2, 1.0e-15), 0, 1
            )
            straight = np.hypot(x - u - du * t, y - v - dv * t)
            inarc = (((np.arctan2(y - d, x - c) - a0) * turn) % (2 * np.pi)) <= span
            arc = np.where(
                inarc,
                abs(np.hypot(x - c, y - d) - r),
                np.minimum(np.hypot(x - bx, y - by), np.hypot(x - u, y - v)),
            )
            dd = 2 * np.where(turn, arc, straight) - w
            j = np.argmin(dd)
            results[label].append(
                dict(
                    item=p["id"],
                    local_x=xx,
                    estimate_mm=round(dd[j], 5),
                    height_mm=z[j],
                    limiting_arc=bool(turn[j]),
                )
            )
    return dict(
        path_segments=len(rec), arcs=int((rec[:, 6] != 0).sum()), samples=results
    )


if __name__ == "__main__":
    beds = json.loads((OUT / "Checks/plates.json").read_text())
    data = {k: diameters(k, beds[k]) for k in ("C01", "K02", "K03")}
    save("studio_bores", data)
    for k, v in data.items():
        print(
            k,
            {
                l: min(s["estimate_mm"] for s in samples)
                for l, samples in v["samples"].items()
            },
        )
