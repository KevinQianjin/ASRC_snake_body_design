"""Rigid assembly/disassembly checks. No bending, shrinkage, threads, glue or friction."""

from links import *
import time

start = time.time()
summary = {}


def test(tag, moving, fixed):
    hits = summary.setdefault(
        tag, dict(max_mm3=0.0, samples=0, pair_screens=0, failures=0, first_failures=[])
    )
    hits["samples"] += 1
    for x, p in moving.items():
        for y, q in fixed.items():
            hits["pair_screens"] += 1
            value = touch(p, q)
            hits["max_mm3"] = max(hits["max_mm3"], value)
            if value > 1e-4:
                hits["failures"] += 1
                if len(hits["first_failures"]) < 5:
                    hits["first_failures"].append([x, y, value])


def done():
    print(round(time.time() - start, 2), list(summary.items())[-1], flush=True)
    save("assembly", summary)


def setup(gap):
    o = {}
    for z, c in zip(ST, "NP"):
        side = np.sign(z)
        for k, s in zip("AB", [-1, 1]):
            o[c + k] = loc(m(k), guidepose(k, z + s * gap))
        for n, ang in enumerate(HINGES):
            for j, sgn in enumerate([-1, 1]):
                i = str(2 * n + j)
                tf = fast_pose(z, ang, sgn)
                o[c + "s" + i] = loc(standard("screw"), tf @ T(z=gap))
                o[c + "n" + i] = loc(standard("nut"), tf @ T(z=-gap))
    return o


def shim(d):
    return {
        c + "S" + str(i): loc(m("S"), T(z=z - 0.8) @ Rot(a) @ T(x=d))
        for c, z in zip("NP", ST)
        for i, a in enumerate(ANG)
    }


def leads():
    for z, c in zip(ST, "NP"):
        for n, ang in enumerate(HINGES):
            for j, sgn in enumerate([-1, 1]):
                i = str(2 * n + j)
                tf = fast_pose(z, ang, sgn)
                yield c, i, tf


def motion():
    ob = objs()
    rings = {n: t for n, t in ob.items() if n.startswith("ring")}
    leaves = {n: t for n, t in ob.items() if n.startswith("blade")}
    pins = {n: t for n, t in ob.items() if n[:2] in ["Pp", "Np"]}
    opened = setup(0.80)
    space = shim(0)
    test("spaced_one", space, rings | opened)
    done()
    done_parts = rings | opened | space
    # Translate each blade from the exterior. The replacement F2 or F3 blade carries both straight pins.
    walk = [
        40,
        33,
        28,
        22,
        18,
        15,
        12,
        10,
        8,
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
    ]
    for f in (0, 1):
        for n in range(f, 8, 2):
            leaf = "blade%02d" % (n + 1)
            ang = old.AXES["M"][n]
            current = {leaf: leaves[leaf]}
            if not f:
                for c in "NP":
                    k = c + "p" + str(n // 2)
                    current[k] = pins[k]
            for d in walk:
                delta = (Rot(ang) @ np.array([d, 0, 0, 0]))[:3]
                test(
                    "radial_" + ("B10" if f else "F2"),
                    {n: o.translate(delta) for n, o in current.items()},
                    done_parts,
                )
            done_parts = done_parts | current
        done()
    for ds in [0.0, 0.5, 1.0, 2.0, 3.0, 4.5, 6.0, 8.0, 10.0, 12.0, 14.0]:
        test("spacer_slide", shim(ds), opened | rings | leaves | pins)
    done()
    for dg in np.linspace(0.8, 0, 9):
        test("close_halves", setup(dg), rings | leaves | pins)
    done()
    # With stations installed and end disks off, sweep outer access for M2 assembly.
    full = setup(0) | rings | leaves | pins
    for gap in [0.0, 0.8]:
        env = setup(gap) | rings | leaves | pins
        for c, i, tf in leads():
            rest = {x: p for x, p in env.items() if x not in [c + "s" + i]}
            # continuous conservative volume, 1.9 head first surface through 42 mm;
            # plain shaft begins at seated position. Includes a slender size 1.5 key.
            shaft = loc(cylinder(1, H + gap - 6, H + gap + 0.02), tf)
            sweptHead = loc(cylinder(1.91, H + gap, 46), tf)
            test(
                "screw_key_sweep",
                {c + i + "shaft": shaft, c + i + "key": sweptHead},
                rest,
            )
        done()
        for c, i, tf in leads():
            rest = {x: p for x, p in env.items() if x not in [c + "n" + i, c + "s" + i]}
            # Slide an AF4 nut in along the fork, then admit the screw from the end.
            for d in [
                0,
                0.6,
                1.2,
                2.5,
                4.0,
                6.0,
                9.0,
                12.0,
                15.0,
                18.0,
                21.0,
                24.0,
                28.0,
                32.0,
                36.0,
            ]:
                tool = loc(m("W"), tf @ T(x=d, z=-H - 0.8 - 0.65 - gap))
                nh = loc(standard("nut"), tf @ T(x=d, z=-gap))
                test(
                    "nut_holder_access",
                    {c + i + "holder": tool, c + i + "nut": nh},
                    rest,
                )
                test(
                    "holder_exit",
                    {"holder": tool},
                    {"nut": env[c + "n" + i], "bolt": env[c + "s" + i]},
                )
        done()
    for dist in walk:
        test(
            "end_disks",
            {
                "B06": ob["B06"].translate((0, 0, -dist)),
                "B07": ob["B07"].translate((0, 0, dist)),
            },
            full,
        )
    done()
    for i in range(1, 4):
        tf = Rot(HINGES[0]) @ T(x=RP) @ np.linalg.inv(FLAT)
        q = loc(m("Q" + str(i)), tf)
        against = {
            "A": loc(m("A"), guidepose("A", 0)),
            "B": loc(m("B"), guidepose("B", 0)),
            "pin": loc(tang_pin(), Rot(HINGES[0])),
        }
        test("trial_q" + str(i), {"coupon": q}, against)
        done()
    summary["notes"] = dict(
        threshold_mm3=0.0001,
        radial_distances_mm=walk,
        order="Four loose rings, two stations held open with eight 1.60 spacers and loosely started nuts, F2 with pins through radial fork mouths, stock B10 blades, remove spacers and close, end disks. Holder checked at open and shut. All sampled translations are reversible without bonds. No angle, hand, fixtures or sequential torque guarantee. Rod, lines and optional prior outer guides omitted in motion. F3 has same envelope and larger apertures.",
    )
    save("assembly", summary)


if __name__ == "__main__":
    motion()
