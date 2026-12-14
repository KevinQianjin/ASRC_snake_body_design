"""Pose parts from the printed meshes. The same definitions drive checks and illustrations."""

from common_c6 import *

ST = (-12, 12)


def pieces(sel=2):
    reg = {}

    def add(label, k, P):
        reg[label] = (k, P)

    for i, (key, P, u) in enumerate(plan("M5")):
        k = old.IDS[key] if key != "M5_pin_rib" else "F" + str(sel)
        name = (
            k if i < 2 else ("blade%02d" % (i - 1)) if i < 10 else ("ring" + str(i - 9))
        )
        add(name, k, P)
    add("rod", "rod", np.eye(4))
    for a in ANG:
        for r, typ in zip(LANES, "BC"):
            add("line" + typ + str(a), "rope", Rot(a) @ T(x=r))
    for z, code in zip(ST, "NP"):
        for k in "AB":
            add(code + k, k, guidepose(k, z))
        for n, a in enumerate(HINGES):
            add(code + "p" + str(n), "pin", pin_pose(z, a))
            for lev, side in enumerate([-1, 1]):
                P = fast_pose(z, a, side)
                add(code + "s" + str(2 * n + lev), "screw", P)
                add(code + "n" + str(2 * n + lev), "nut", P)
    return reg


@lru_cache(None)
def standard(k):
    if k == "pin":
        return tang_pin()
    if k == "screw":
        return fast()[0]
    if k == "nut":
        return fast()[1]
    if k == "rod":
        return cylinder(0.90, -48, 48)
    if k == "rope":
        return cylinder(1.0, -48, 48)
    return m(k)


def objs(sel=2):
    return {key: loc(standard(k), P) for key, (k, P) in pieces(sel).items()}


def W_pose(z, a, side, d=0.0, advance=0):
    # Keep the holder entirely within the 1.60 mm nut thickness.
    return fast_pose(z, a, side) @ T(x=d, z=-H - 0.80 - 0.65 - advance)


def interval(m):
    return np.array(m.bounding_box()).reshape(2, 3)


def bounds(p, q):
    a, b = interval(p), interval(q)
    return max(np.max(a[0] - b[1]), np.max(b[0] - a[1]))


def touch(p, q, eps=1.0e-6):
    if bounds(p, q) >= -eps:
        return 0.0
    return abs((p ^ q).volume())


def quality(p, q, r=0.35):
    if bounds(p, q) > r:
        return r, 0.0
    gap = p.min_gap(q, r)
    return gap, touch(p, q) if gap < 1e-6 else 0.0
