"""Straight and unloaded assembly sequence checks in the common module frame."""

from modm import *
from collections import Counter

results = {}


def test(key, mov, rest=None):
    rec = results.setdefault(
        key, dict(pairs=0, positions=0, hits=0, first_hits=[], max_mm3=0.0)
    )
    rec["positions"] += 1
    moving = (
        itertools.combinations(mov, 2) if rest is None else itertools.product(mov, rest)
    )
    if rest is None:
        rest = mov
    for i, j in moving:
        rec["pairs"] += 1
        v = touch(mov[i], rest[j])
        rec["max_mm3"] = max(rec["max_mm3"], v)
        if v > 0.0001:
            rec["hits"] += 1
            if len(rec["first_hits"]) < 6:
                rec["first_hits"].append((i, j, v))


def snap():
    save("sequence", results)
    print({k: (v["pairs"], v["hits"]) for k, v in results.items()}, flush=True)


def assembly(gap):
    group = {}
    for z in UNITS:
        pre = str(z) + "/"
        for s, (label, k) in enumerate((OKEY if abs(z) == 24 else IKEY).items()):
            group[pre + label] = loc(model(k), guidepose(label, z + (2 * s - 1) * gap))
        for j in range(8):
            group[pre + "s" + str(j)] = loc(model("screw"), frame(z, j) @ T(z=gap))
            group[pre + "n" + str(j)] = loc(model("nut"), frame(z, j) @ T(z=-gap))
    return group


def spacers(d):
    return {
        str(z) + "/S" + str(a): loc(model("S"), T(z=z - 0.80) @ Rot(a) @ T(x=d))
        for z in UNITS
        for a in ANG
    }


def run():
    steps = (
        41,
        33,
        27,
        22,
        18,
        15,
        12,
        10,
        8,
        7,
        6,
        5,
        4,
        3,
        2,
        1.5,
        1,
        0.75,
        0.50,
        0.25,
        0.10,
        0,
    )
    for mod in ("M5", "M6"):
        ob = objs(mod, 2)
        test(mod + "_K2", ob)
        big = objs(mod, 3)
        test(mod + "_K3", big)
        snap()
    # Test both seats with the same coupons. The shaft passes through the coupon first.
    for z in [12, 24]:
        for k in ["Q2", "Q3"]:
            a = HINGES[0]
            q = loc(model(k), Rot(a) @ T(x=pinpos(z), z=z) @ np.linalg.inv(FLAT))
            test(
                "coupon_" + str(z) + "_" + k,
                {"q": q},
                {s: v for s, v in ob.items() if s.startswith(str(z) + "/")},
            )
    rings = {k: v for k, v in ob.items() if k.startswith("ring")}
    blades = {k: v for k, v in ob.items() if k.startswith("rib") or "/p" in k}
    opened = assembly(0.80)
    test("open_and_spaced", rings | opened | spacers(0))
    fixed = rings | opened | spacers(0)
    for n in [0, 4, 2, 6, 1, 5, 3, 7]:
        a = old.AXES["M"][n]
        mov = {"rib" + str(n): blades["rib" + str(n)]}
        if n % 2 == 0:
            for z in UNITS:
                key = str(z) + "/p" + str(n // 2)
                mov[key] = blades[key]
        for d in steps:
            shift = Rot(a)[:3, 0] * d
            test(
                "radial_insert", {k: v.translate(shift) for k, v in mov.items()}, fixed
            )
        fixed.update(mov)
    snap()
    for d in steps:
        test("remove_spacers", spacers(d), rings | blades | opened)
    for gap in np.arange(0.1, 0.8, 0.1):
        test("close", assembly(gap), rings | blades)
    snap()
    for gap in [0, 0.80]:
        fixed = assembly(gap) | rings | blades
        if gap:
            fixed |= spacers(0)
        for z in UNITS:
            for i in range(8):
                pre = str(z) + "/"
                bolt = pre + "s" + str(i)
                nut = pre + "n" + str(i)
                rest = {k: v for k, v in fixed.items() if k not in (bolt, nut)}
                tf = frame(z, i)
                # Full socket-head approach, before insertion of the end disks or ropes.
                head = loc(cylinder(1.91, H + gap, 55), tf)
                shaft = loc(cylinder(1.0, H + gap - 6, H + gap + 0.01), tf)
                test("axial_access", {bolt: head, bolt + "body": shaft}, rest)
                for d in (0, 0.5, 1, 2, 3, 4, 6, 8, 10, 12, 15, 18, 21, 25, 30, 36):
                    nt = loc(model("nut"), tf @ T(x=d, z=-gap))
                    tool = loc(model("V"), tf @ T(x=d, z=-H - 0.80 - 0.65 - gap))
                    test("nut_access", {nut: nt, bolt + "V": tool}, rest)
                    test(
                        "tool_exit",
                        {bolt + "V": tool},
                        {nut: fixed[nut], bolt: fixed[bolt]},
                    )
        snap()
    for mod, keys in [("M5", ["B06", "B07"]), ("M6", ["B08", "B09"])]:
        ob = objs(mod)
        for d in steps:
            test(
                "disk_" + mod,
                {k: ob[k].translate((0, 0, di * d)) for di, k in zip([-1, 1], keys)},
                rings | blades | assembly(0),
            )
    snap()
    print([k for k, r in results.items() if r["hits"]])


if __name__ == "__main__":
    run()
