"""Read the final print meshes back, pose them and audit the straight fit."""

import itertools
import json
from functools import lru_cache

import numpy as np

from geometry import (
    AXES,
    BASE,
    CARDINAL,
    OUT,
    REFS,
    VARIANTS,
    M,
    body,
    family,
    hfile,
    pivot,
    plan,
    rot,
    stl_path,
)

SAMPLES = [
    34.0,
    28.0,
    22.0,
    16.0,
    12.0,
    8.0,
    6.0,
    4.0,
    3.0,
    2.0,
    1.3,
    0.8,
    0.4,
    0.2,
    0.1,
    0.05,
    0.0,
]
LIMIT = 1e-4  # mm3, numerical overlap threshold for float32 STL round trips


@lru_cache(None)
def part(k):
    return pivot.load(stl_path(k))


def common(f):
    if f == "U":
        return [("leaves", pivot.load(BASE / "guides_v2/U_leaf_springs.stl"))]
    return [("rod", M.cylinder(99, 0.9, 0.9, 96, center=True))]


@lru_cache(None)
def station(name):
    return pivot.load(BASE / "retained_seat_20261118/parts" / (name + ".stl"))


def guides(which):
    if which not in ("M5", "M6"):
        return
    for z in [-24, -12, 12, 24]:
        if which == "M5" and abs(z) == 12:
            for i in range(8):
                a = 45 * i
                yield (
                    f"{z}_sector{i}",
                    rot(
                        station("hub_lower_sector" if i % 2 else "hub_upper_sector"), a
                    ).translate((0, 0, z)),
                )
                yield (
                    f"{z}_lap{i}",
                    rot(station("lap_screw").translate((9.6, 0, z)), a + 22.5),
                )
            for a in AXES["M"][::2]:
                for k in [
                    f"fork_{z:+d}",
                    f"gate_{z:+d}",
                    "shoulder_pin",
                    "threaded_cap",
                ]:
                    yield f"{k}_{z}_{a}", rot(station(k), a).translate((0, 0, z))
                yield (
                    f"forkS_{z}_{a}",
                    rot(station("hub_screw").translate((9.68, -2.73, z)), a),
                )
            for a in CARDINAL:
                yield f"arm_{z}_{a}", rot(station("rope_arm"), a).translate((0, 0, z))
                yield (
                    f"armS_{z}_{a}",
                    rot(station("hub_screw").translate((9.68, 0, z)), a),
                )
        else:
            folder = "guides_v3" if abs(z) == 24 else "m6_bond_gap_20261119"
            for tail in ("guide", "caps"):
                name = f"{which}_z{z:+d}_{tail}"
                yield name, pivot.load(BASE / folder / (name + ".stl"))


def contact(a, b):
    ca = a.bounding_box()
    cb = b.bounding_box()
    if any(ca[i + 3] <= cb[i] or cb[i + 3] <= ca[i] for i in range(3)):
        return 0.0
    return abs((a ^ b).volume())


def worst(pairs):
    return max((contact(a, b) for a, b in pairs), default=0.0)


def grade(v):
    f = family(v)
    seq = plan(v)
    a = [part(k).transform(T[:3]) for k, T, _ in seq]
    caps = a[:2]
    folded, rings = a[2:-4], a[-4:]
    r = {"components": len(a), "static_pairs": len(a) * (len(a) - 1) // 2}
    r["static"] = worst(itertools.combinations(a, 2))
    print(v, "static", r["static"], flush=True)
    # Check the inward stroke one blade at a time with previous blades present.
    # Fit the two end plates after all blades. This checks parts only, no jig.
    r["radial"] = max(
        worst(
            (p.translate(np.multiply(s, d).tolist()), q)
            for s in SAMPLES
            for q in rings + folded[:i]
        )
        for i, (p, (_, _, d)) in enumerate(zip(folded, seq[2:-4]))
    )
    r["axial"] = max(
        worst(
            (p.translate((0, 0, sign * s)), q) for s in SAMPLES for q in folded + rings
        )
        for p, sign in zip(caps, [-1, 1])
    )
    r["insertions"] = (len(a) - 4) * len(SAMPLES)
    r["leaves_or_rod"] = worst((p, q) for k, q in common(f) for p in a)
    radii = {"M5": [24, 28], "M6": [28]}.get(v, [21, 24, 28])
    ropes = [
        rot(M.cylinder(99, 1, 1, 96, center=True).translate((rad, 0, 0)), angle)
        for rad in radii
        for angle in CARDINAL
    ]
    r["straight_rope_count"] = len(ropes)
    r["straight_ropes"] = worst(itertools.product(a, ropes))
    # Nominal 1.9 mm pilots and 2.2 mm screw paths. Use a slightly smaller
    # gauge than each faceted design cylinder, over the existing end layer.
    joint = [
        rot(
            M.cylinder(
                3,
                0.93 if angle % 180 == 0 else 1.08,
                0.93 if angle % 180 == 0 else 1.08,
                64,
                center=True,
            ).translate((12.5, 0, z)),
            angle,
        )
        for angle in CARDINAL
        for z in [-46.5, 46.5]
    ]
    r["joint_gauges"] = worst(itertools.product(a, joint))
    print(v, r, flush=True)
    r["guide_groups"] = 0
    r["guides"] = 0.0
    r["guide_failures"] = {}
    for name, o in guides(v):
        c = worst((p, o) for p in a)
        r["guide_groups"] += 1
        r["guides"] = max(r["guides"], c)
        if c > LIMIT:
            r["guide_failures"][name] = {"split": c, "previous": contact(o, body(v))}
    r["nominal_shoulders_mm2"] = len(folded) * 2 * 13.2
    r["ring_seats"] = len(folded) * len(rings)
    r["plate_seats"] = len(folded) * 2
    r["previous_mm3"] = body(v).volume()
    r["split_mm3"] = sum(p.volume() for p in a)
    r["delta_mm3"] = r["split_mm3"] - r["previous_mm3"]
    r["overall_z_mm"] = [
        round(min(p.bounding_box()[2] for p in a), 5),
        round(max(p.bounding_box()[5] for p in a), 5),
    ]
    assert r["overall_z_mm"] == [-48.0, 48.0]
    r["geometry_screen"] = all(
        r[k] <= LIMIT
        for k in [
            "static",
            "radial",
            "axial",
            "leaves_or_rod",
            "straight_ropes",
            "joint_gauges",
            "guides",
        ]
    )
    print(
        v,
        "guide overlap",
        r["guides"],
        "groups",
        r["guide_groups"],
        "failures",
        list(r["guide_failures"])[:6],
        flush=True,
    )
    return r


def main():
    report = {
        "input_sha256": {s: hfile(BASE / s) for s in REFS.values()},
        "screen": "Straight geometry only. Pairwise maximum overlap volumes in mm3 unless otherwise named.",
        "threshold_mm3": LIMIT,
        "translations_mm": SAMPLES,
        "variants": {},
    }
    for v in VARIANTS:
        report["variants"][v] = grade(v)
        (OUT / "fit.json").write_text(json.dumps(report, indent=2) + "\n")
    assert all(r["geometry_screen"] for r in report["variants"].values())


if __name__ == "__main__":
    main()
