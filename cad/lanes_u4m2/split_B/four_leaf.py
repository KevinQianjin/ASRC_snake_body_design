"""U1 dry-fit option B. Two identical blind disks and eight printed M2 tabs.

Uses the existing U2/U1 split parts, the original NiTi geometry and the joint
coupons' fixture datum. No one-leaf metal key or proprietary hardware required.
"""

import argparse
import json
import subprocess
import tempfile
from itertools import combinations
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh as tm

import plates as pl
import preflight as pf

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[2] / "Physical Test Suzhou" / "Archive" / "2026-12-14_prior"
OUT = HERE / "release/m2"
STORE = OUT / "STL"
STORE.mkdir(exist_ok=True, parents=True)
M = md.Manifold
LABELS = {
    "B19": "U1_M2_disk",
    "B20": "U1_M2_tab",
    "B21": "U1_M2_P_coupon",
    "B22": "U1_M2_D_coupon",
}
CORNERS = {"01": (1, -1), "02": (1, 1), "03": (-1, -1), "04": (-1, 1)}
X = 6.8
Y = 19.60
LIMIT = 1e-4


def save(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def read(s):
    return json.loads((KIT / "05_Records" / s).read_text())


def load(p):
    t = tm.load_mesh(p)
    assert t.is_volume and t.is_watertight
    return t


def solid(t):
    m = M(
        md.Mesh(np.asarray(t.vertices, dtype="f"), np.asarray(t.faces, dtype=np.uint32))
    )
    assert m.status() == md.Error.NoError and m.volume() > 0
    return m


def mesh(m):
    t = m.to_mesh()
    return tm.Trimesh(t.vert_properties[:, :3], t.tri_verts, process=True)


def box(x0, x1, y0, y1, a, b):
    return M.cube((x1 - x0, y1 - y0, b - a)).translate((x0, y0, a))


def cyl(x, y, a, b, r, r1=None, n=96):
    return M.cylinder(b - a, r, r if r1 is None else r1, n).translate((x, y, a))


def hexagon(af, a, b):
    return cyl(0, 0, a, b, af / np.sqrt(3), n=6).rotate((0, 0, 30))


def union(v):
    return M.batch_boolean(list(v), md.OpType.Add)


def mirror(m, sx, sy):
    if sx < 0:
        m = m.mirror([1, 0, 0])
    if sy < 0:
        m = m.mirror([0, 1, 0])
    return m


def disk():
    # Reuse the blind B02 in the same local print frame at both ends.
    d = solid(load(KIT / "02_STL/B02_U_D.stl"))
    pad = box(3.25, 10.35, 16.20, 22.98, 2.84, 3.20)
    rails = box(2.25, 3.25, 16.20, 22.98, 2.84, 4.70) + box(
        10.35, 11.35, 16.20, 22.98, 2.84, 4.70
    )
    tool = cyl(X, Y, -0.10, 6, 1.20) + cyl(X, Y, -0.10, 1, 2.30, 1.20)
    for sx, sy in CORNERS.values():
        d = (d + mirror(pad + rails, sx, sy)) - mirror(tool, sx, sy)
    return d


def tab():
    # All eight tabs face the same way relative to the local outside face.
    base = box(-3.30, 3.30, -3.40, 3.40, 0, 3.20)
    tongue = box(-1.5, 1.5, 3.39, 9.65, 0, 3.20)
    return base + tongue - cyl(0, 0, -1, 4.5, 1.20) - hexagon(4.40, 1.90, 3.6)


def coupon(d):
    grip = box(-1.9, 14.6, 9.5, 15.0, 0, 5.8)
    grip -= cyl(1.2, 12.5, -1, 7, 1.6) + cyl(11.5, 12.5, -1, 7, 1.6)
    return (d ^ box(-1.9, 14.6, 14, 34, -0.02, 9)) + grip


def create():
    d = disk()
    for k, obj in [
        ("B19", d),
        ("B20", tab()),
        ("B21", coupon(d)),
        ("B22", coupon(d).mirror([0, 1, 0])),
    ]:
        n = LABELS[k]
        p = STORE / (k + "_" + n + ".stl")
        t = mesh(obj)
        assert t.body_count == 1 and t.is_volume
        t.export(p)
        q = load(p)
        assert q.body_count == 1 and abs(q.volume - obj.volume()) < 0.01
        pl.NAMES[k] = n
        pl.STL[k] = p
    for k, n in [("B04", "B04_U_rib.stl"), ("B05", "B05_U_ring.stl")]:
        pl.STL[k] = KIT / "02_STL" / n
    pl.OUT = OUT
    beds = {
        "T01": pl.make(
            "T01_U1_M2_Fit_4",
            [("B21", 67, 90), ("B22", 94, 90, 180), ("B20", 115, 90), ("B20", 130, 90)],
        )
    }
    u = pl.u_set("B19", "B19")
    u[:2] = [("B19", 40, 40), ("B19", 40, 140)]
    u.extend([("B20", 15.4 + 17.6 * i, y, 90) for y in [83, 97] for i in range(4)])
    beds["T08"] = pl.make("T08_U1_M2_Four_18", u, min_gap_mm=4.0)
    save("beds.json", beds)
    return beds


def rot(t=0, x=0, y=0, z=0, far=False):
    T = tm.transformations.euler_matrix(np.pi if far else 0, 0, t)
    T[:3, :3] = T[:3, :3].round(10)
    T[:3, 3] = [x, y, z]
    return T


def mount(sx, sy, far):
    return rot(
        np.pi if (sy < 0) != far else 0, sx * X, sy * Y, 44.80 if far else -44.80, far
    )


def hw():
    # Plain smooth purchasing envelopes, screw length includes the head.
    screw = cyl(0, 0, -2.90, -2.00, 1.90, 1.00) + cyl(0, 0, -2.00, 5.10, 1.0)
    nut = hexagon(4, 1.90, 3.50) - cyl(0, 0, 1.8, 3.6, 1.01)
    driver = cyl(0, 0, -18, -2.96, 1.55)
    return {"screw": screw, "nut": nut, "bit": driver}


def pose(beds):
    regs = read("assembly.json")["U1"][:10]
    for a in regs[:2]:
        a["feature"] += " blind disk"
    for end in ["N", "F"]:
        for ln, (sx, sy) in CORNERS.items():
            T = mount(sx, sy, end == "F")
            regs.append(
                {
                    "feature": ("proximal" if end == "N" else "distal")
                    + " tab for leaf "
                    + ln,
                    "blade_deg": None,
                    "slot_open_towards": None,
                    "assembly_from_stl": T.tolist(),
                    "explode": [0, sy, 0],
                }
            )
    model = {}
    for row, item in zip(regs, beds["T08"]["items"], strict=True):
        k = item["part"]
        row.update(stl=item["file"], position=item["id"], part=k)
        model[item["id"]] = solid(pl.mesh(k)).transform(
            np.array(row["assembly_from_stl"])[:3]
        )
    save("assembly.json", regs)
    leaves = load(HERE.parent / "guides_v2/U_leaf_springs.stl").split()
    for ln, (sx, sy) in CORNERS.items():
        spring = next(q for q in leaves if tuple(np.sign(q.centroid[:2])) == (sx, sy))
        model["leaf" + ln] = solid(spring)
        for end in ["N", "F"]:
            for k, obj in hw().items():
                if k != "bit":
                    model[k + end + ln] = obj.transform(mount(sx, sy, end == "F")[:3])
    return model


def volume(a, b):
    x = a.bounding_box()
    y = b.bounding_box()
    if any(x[i] >= y[i + 3] or y[i] >= x[i + 3] for i in range(3)):
        return 0.0
    return abs((a ^ b).volume())


def check(tag, pairs):
    results = [(volume(a, b), u, v) for u, a, v, b in pairs]
    worst = max(results)
    count = sum(v > LIMIT for v, _, _ in results)
    print(tag, len(results), worst, "failed", count, flush=True)
    if count:
        print("failures", sorted(results, reverse=True)[:6])
    return {
        "count": len(results),
        "worst_overlapping_pair": worst[1:],
        "max_overlap_mm3": worst[0],
        "above_threshold": count,
    }


def travel(part, d):
    # Sweeping the solid hull intentionally closes holes in moving parts.
    return M.batch_hull([part, part.translate(d)])


def tabsweep(parts, delta):
    return union(travel(m, delta) for m in parts)


def access(parts, ropes):
    for far in [False, True]:
        side = "F" if far else "N"
        for j, (ln, (sx, sy)) in enumerate(CORNERS.items()):
            if "leaf" + ln not in parts:
                continue
            tag = "T08-" + str(11 + j + 4 * far)
            screw = "screw" + side + ln
            nut = "nut" + side + ln
            dz = (-1 if far else 1) * 1.9
            T = mount(sx, sy, far)
            # Approach through the gap between the pair, slide outward, lower to pad.
            others = {
                k: v
                for k, v in {**parts, **ropes}.items()
                if k not in (tag, screw, nut)
            }
            for item in [tag, nut]:
                # Keep the stepped outline. A single convex hull would fill the two
                # open sides of the tongue and report fictitious contact with the leaf.
                pieces = (
                    [
                        box(-3.30, 3.30, -3.40, 3.40, 0, 3.20),
                        box(-1.5, 1.5, 3.39, 9.65, 0, 3.20),
                    ]
                    if item == tag
                    else [hw()["nut"]]
                )
                p = [m.transform(T[:3]) for m in pieces]
                start = [m.translate([-sx * X, 0, dz]) for m in p]
                path = [
                    tabsweep(start, [0, 24 * sy, 0]),
                    tabsweep(start, [sx * X, 0, 0]),
                    tabsweep(p, [0, 0, dz]),
                ]
                for i, t in enumerate(path):
                    for k, v in others.items():
                        yield item + "/" + str(i), t, k, v
            others.update({nut: parts[nut], tag: parts[tag]})
            for obj, t in [
                (
                    "screw",
                    tabsweep(
                        [
                            part.transform(T[:3])
                            for part in (
                                cyl(0, 0, -2.90, -2.0, 1.90, 1.0),
                                cyl(0, 0, -2.0, 5.1, 1.0),
                            )
                        ],
                        [0, 0, 15 if far else -15],
                    ),
                ),
                ("bit", hw()["bit"].transform(T[:3])),
            ]:
                for k, v in others.items():
                    yield obj + tag, t, k, v


def report(model):
    out = {
        "source": "e2958920cf932c1bb19d943811151b6300e4ca56",
        "threshold_mm3": LIMIT,
        "units": "mm",
        "leaf_xy_signs": CORNERS,
    }
    ropes = {
        f"{r}mm-{a}deg": M.cylinder(110, 1.0, 1.0, 128, center=True)
        .translate((r, 0, 0))
        .rotate((0, 0, a))
        for r in (21, 24, 28)
        for a in (0, 90, 180, 270)
    }
    out["static"] = check(
        "static", ((a, model[a], b, model[b]) for a, b in combinations(model, 2))
    )
    out["ropes"] = check(
        "ropes", ((a, p, b, q) for a, p in model.items() for b, q in ropes.items())
    )
    base = list(model)[:10]
    leafs = [k for k in model if k.startswith("leaf")]
    out["leaf_feed"] = check(
        "feed",
        (
            (a, travel(model[a], [0, 0, 102]), b, model[b])
            for i, a in enumerate(leafs)
            for b in base[0:1] + base[2:] + leafs[:i]
        ),
    )
    out["disk_approach"] = check(
        "disk",
        (
            (a + str(z), model[a].translate([0, 0, sgn * z]), b, model[b])
            for a, sgn in zip(base[:2], [-1, 1])
            for z in np.linspace(0, 16, 17)
            for b in base[2:] + (leafs if sgn == 1 else [])
        ),
    )
    out["hardware_access_before_ropes"] = check("access", access(model, {}))
    out["blocked_route_after_threading"] = check(
        "blocked", ((a, p, b, q) for a, p, b, q in access(model, ropes) if b in ropes)
    )
    out["additional_checks"] = (
        "Rigid envelope sweep with the other seven retainers occupied. Preload a nut before sliding a tab. No jig, fingers, torque, bending, fit tolerance or support removal."
    )
    out["mass_inputs_g_per_cm3"] = {"PA12": 1.01, "metal_envelopes": 7.85}
    before = sum(
        load(KIT / "02_STL" / n).volume for n in ["B01_U_P.stl", "B02_U_D.stl"]
    )
    out["added_g_vs_P04"] = (
        2 * pl.mesh("B19").volume + 8 * pl.mesh("B20").volume - before
    ) * 0.00101 + sum(
        v.volume() * 0.00785 for k, v in model.items() if k.startswith(("screw", "nut"))
    )
    print("added", out["added_g_vs_P04"])
    save("screen.json", out)
    return out


def coupon_check(model):
    # B22 mirrors the local test flange so both pads register to Leaf 02.
    sample = {
        k: v
        for k, v in model.items()
        if k
        in ["leaf02", "T08-12", "T08-16", "screwN02", "screwF02", "nutN02", "nutF02"]
    }
    for k, far in [("B21", False), ("B22", True)]:
        sample[k] = solid(pl.mesh(k)).transform(rot(z=48 if far else -48, far=far)[:3])

    def seq():
        yield from access(sample, {})

    out = check(
        "coupon", ((a, sample[a], b, sample[b]) for a, b in combinations(sample, 2))
    )
    access_result = check("coupon_access", seq())
    assert not (out["above_threshold"] or access_result["above_threshold"])
    save("T01_screen.json", {"static": out, "access": access_result, "threshold_mm3": LIMIT})


def glb(model):
    for exploded in [False, True]:
        scene = tm.Scene()
        for k, obj in model.items():
            t = mesh(obj)
            color = (97, 143, 190)
            sign = np.sign(t.centroid[2])
            shift = np.array([0.0, 0.0, 0.0])
            if k.startswith("T08"):
                idx = int(k[-2:])
                if idx <= 2:
                    shift[2] = sign * 19
                elif idx <= 6:
                    color = (12, 155, 138)
                    shift[:2] = np.sign(t.centroid[:2]) * 11
                elif idx <= 10:
                    color = (226, 166, 54)
                else:
                    color = (233, 121, 32)
                    shift[1] = np.sign(t.centroid[1]) * 19
                    shift[2] = sign * 10
            elif k.startswith("leaf"):
                color = (117, 71, 185)
            elif k.startswith("nut"):
                color = (91, 110, 123)
                shift[1] = np.sign(t.centroid[1]) * 19
                shift[2] = sign * 4
            else:
                color = (57, 75, 104)
                shift[2] = sign * 31
            if exploded:
                t.apply_translation(shift)
            t.visual.face_colors = (*color, 255)
            t.apply_transform(
                tm.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])
            ).apply_scale(0.001)
            scene.add_geometry(t, node_name=k, geom_name=k)
        f = OUT / ("T08_M2_" + ("exploded" if exploded else "assembled") + ".glb")
        scene.export(f)
        back = tm.load_scene(f)
        assert len(back.geometry) == 38
        if not exploded:
            assert abs(back.extents[1] - 0.096) < 1e-5


def slice_plates(exe, beds):
    output = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, bed in beds.items():
            for method, extra in [
                ("off", []),
                ("bed", ["--support-material-buildplate-only"]),
                ("all", []),
            ]:
                settings = pf.SETTINGS + (
                    []
                    if method == "off"
                    else [
                        "--support-material",
                        "--support-material-auto",
                        "--support-material-style",
                        "snug",
                    ]
                    + extra
                )
                g = Path(tmp) / (name + ".gcode")
                log = Path(tmp) / (name + ".log")
                with log.open("wb") as sink:
                    subprocess.run(
                        [
                            exe,
                            *settings,
                            "--output",
                            str(g),
                            str(OUT / "Plates" / bed["filename"]),
                        ],
                        stdout=sink,
                        stderr=subprocess.STDOUT,
                        timeout=180,
                        check=True,
                    )
                text = log.read_text().splitlines()
                issues = {
                    x.strip(): text[i + 1].strip()
                    for i, x in enumerate(text)
                    if x.startswith(name + "-")
                }
                if method == "off":
                    metrics = pf.check(name, bed["items"], Path(tmp))
                    metrics["warnings"] = sorted(
                        {term for v in issues.values() for term in v.split(", ")}
                    )
                else:
                    metrics = {
                        "cm3": float(
                            next(
                                x.split("=")[1]
                                for x in g.read_text().splitlines()
                                if x.startswith("; filament used [cm3]")
                            )
                        )
                    }
                output[name + "_" + method] = {
                    "settings": settings,
                    "metrics": metrics,
                    "issues": issues,
                }
                save(
                    "slicing.json",
                    {
                        "slicer": "PrusaSlicer 2.9.2",
                        "results": output,
                        "limitation": "First layer and warning screen only. Support removal and small bore fit are unverified.",
                    },
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--slicer", help="Optional PrusaSlicer 2.9.2 CLI")
    args = parser.parse_args()
    beds = create()
    model = pose(beds)
    checked = report(model)
    assert all(
        not result.get("above_threshold")
        for test, result in checked.items()
        if isinstance(result, dict) and test != "blocked_route_after_threading"
    )
    coupon_check(model)
    glb(model)
    if args.slicer:
        slice_plates(args.slicer, beds)
