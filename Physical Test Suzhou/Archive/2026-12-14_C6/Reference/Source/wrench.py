from modm import *


def tool():
    pts = [
        (-0.90, 2.21),
        (-0.90, 2.91),
        (0.0, 3.12),
        (2, 3.37),
        (5, 3.37),
        (12, 2.98),
        (28, 2.98),
        (34, 5.8),
        (51, 5.8),
    ]
    arc = [(2.48, 0), (1.25, 2.12), (-0.63, 2.12)]
    g = Polygon(
        pts + [(x, -y) for x, y in pts[::-1]] + [(x, -y) for x, y in arc[:0:-1]] + arc
    )
    return extrude(g.buffer(-0.16, quad_segs=4).buffer(0.16, quad_segs=4), 1.3).cut(
        cy(46, 0, 2.6)
    )


if __name__ == "__main__":
    store_shape("V", tool())
    sample = objs("M5")
    for zz in [12, 24]:
        for j in [0, 1]:
            for gap in [0, 0.8]:
                rest = {
                    k: v
                    for k, v in sample.items()
                    if k.startswith("rib") or k.startswith("ring")
                }
                tf = frame(zz, j)
                for d in [0, 0.4, 1, 2, 3, 5, 7, 12, 18, 24, 30, 36]:
                    toolp = loc(model("V"), tf @ T(x=d, z=-H - 0.8 - 0.65 - gap))
                    nutp = loc(model("nut"), tf @ T(x=d, z=-gap))
                    hits = testpairs({"tool": toolp, "nut": nutp}, rest)
                    if hits:
                        print(zz, j, gap, d, hits)
