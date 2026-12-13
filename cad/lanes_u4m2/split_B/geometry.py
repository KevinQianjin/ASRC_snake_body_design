"""Split-B prototype CAD. All dimensions in mm, right-handed, +Z distal.

The published mesh is the source of the seat/anchor details. The plate masks
pick up the entire non-planar anchor block, sleeve and optional U1 trial seat.
No clipping operation touches the original files.
"""

import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path

import manifold3d as md
import numpy as np
import shapely as sh
import trimesh as tm
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
OUT = HERE / "release"
sys.path.insert(0, str(BASE / "retained_seat_20261118"))
import build as pivot

REFS = {
    "U": "guides_v2/U_lane_pass.stl",
    "U4": "guides_v2/U4_lane_anchorA.stl",
    "M5": "retained_seat_20261118/parts/M5_machined_body.stl",
    "M6": "end_bellmouth_v1/M6_lane_anchorC.stl",
    "J": "u_leaf_mechanical_joint/recessed_backstop/results/U1_one_leaf_trial_body.stl",
}
VARIANTS = ["U", "U4", "M5", "M6", "J"]
STATIONS = {
    "U": [-18.87031, -4.77631, 4.77631, 18.47031],
    "M": [-18.47031, -4.97631, 4.97631, 18.47031],
}
OPEN = [-1, 1, -1, 1]
M = md.Manifold
CARDINAL = [0, 90, 180, 270]
AXES = {"U": [45 + a for a in CARDINAL], "M": [-22.5 + 45 * k for k in range(8)]}
PLATES = {
    "U": ("U_P", "U_D"),
    "U4": ("U_P", "U4_D_A"),
    "M5": ("M5_P", "M5_D_B"),
    "M6": ("M6_P", "M6_D_C"),
    "J": ("J_P", "J_D"),
}


# id, source stem. These identifiers must also appear in the printed map.
NAMES = {
    "B01": "U_P",
    "B02": "U_D",
    "B03": "U4_D_A",
    "B04": "U_rib",
    "B05": "U_ring",
    "B06": "M5_P",
    "B07": "M5_D_B",
    "B08": "M6_P",
    "B09": "M6_D_C",
    "B10": "M_rib",
    "B11": "M5_pin_rib",
    "B12": "M_ring",
    "B13": "J_P",
    "B14": "J_D",
    "B15": "U_test_seat",
    "B16": "M_test_seat",
    "B17": "M_rod_gauge",
    "B18": "U_lane_gauge",
}
IDS = {name: id for id, name in NAMES.items()}


def stl_path(key):
    return OUT / "STL" / (IDS[key] + "_" + key + ".stl")


def family(variant):
    return "M" if variant.startswith("M") else "U"


def hfile(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@lru_cache(None)
def source(key):
    return tm.load_mesh(BASE / REFS[key], process=True)


def box(size, x=0, y=0, z=0):
    return M.cube(size, center=True).translate((x, y, z))


def rot(o, a):
    return o.rotate((0, 0, a))


def join(seq):
    return M.batch_boolean(list(seq), md.OpType.Add)


def poly_parts(xyz):
    return sh.get_parts(sh.polygonize(sh.linestrings(np.round(xyz, 6))))


@lru_cache(None)
def section(f):
    """Recover the continuous return at each folded node from a radial slice.

    Preserve measured, unequal ring datums. Keeping all material inside an
    8.5 mm cylinder with the rings would sever the two end branches.
    """
    t = source("U" if f == "U" else "M6").copy()
    a = 45 if f == "U" else 22.5
    t.apply_transform(tm.transformations.rotation_matrix(np.deg2rad(-a), [0, 0, 1]))
    xyz = tm.intersections.mesh_plane(t, [0, 1, 0], [0, 0.04, 0])[:, :, [0, 2]]
    g = next(i for i in poly_parts(xyz) if i.bounds[3] > 47 and i.bounds[2] > 31)
    q = g.intersection(sh.box(5.5, -43.55, 33, 43.55))
    # Remove only the axial 1 mm bottom land, not the inward flexure.
    for z, d in zip(STATIONS[f], OPEN):
        k = z - d
        q = q.difference(sh.box(0, k - 0.5, 8.505, k + 0.5))
    q = max(sh.get_parts(q), key=lambda x: x.area).simplify(0.003).buffer(0)
    assert 350 < q.area < 405 and q.is_valid
    for v in [-1, 1]:
        q = q.union(
            Polygon(
                [
                    (x, z * v)
                    for x, z in [
                        (5, 44.6),
                        (5, 43.6),
                        (5.4, 43.2),
                        (16.6, 43.2),
                        (17, 43.6),
                        (17, 44.6),
                    ]
                ]
            )
        )
    # Round just the re-entrant transition to the flexible member, R1.
    blend = q.buffer(1, quad_segs=48).buffer(-1, quad_segs=48)
    for v in [-1, 1]:
        q = q.union(
            blend.intersection(
                sh.box(6, min(v * 41.4, v * 43.4), 15, max(v * 41.4, v * 43.4))
            )
        )
        q = q.union(
            Polygon(
                [
                    (x, z * v)
                    for x, z in [
                        (7.4, 44.6),
                        (7.4, 45.7),
                        (7.6, 45.9),
                        (14.4, 45.9),
                        (14.6, 45.7),
                        (14.6, 44.6),
                    ]
                ]
            )
        )
    q = q.simplify(0.0001)
    assert q.is_valid and q.geom_type == "Polygon" and not q.interiors
    return q


def rib(f, machined=False):
    """Local X radial, Y through thickness, Z longitudinal."""
    w = tm.creation.extrude_polygon(section(f), 3.0, engine="earcut")
    solid = md.Manifold(md.Mesh64(np.array(w.vertices), np.array(w.faces, np.uint64)))
    solid = solid.translate((0, 0, -1.5)).rotate((90, 0, 0))
    if machined:
        assert f == "M"
        for z in (-12, 12):
            solid = solid - pivot.web_cut().translate((0, 0, z))
    return solid


def ring(f):
    """One common ring per family. Print intact land down and open side up."""
    a = M.cylinder(3, 8.5, 8.5, 144) - M.cylinder(3, 4.2, 4.2, 144)
    return a - join(rot(box([5, 3.6, 3], 7.7, 0, 2.5), g) for g in AXES[f])


@lru_cache(None)
def body(key):
    return pivot.load(BASE / REFS[key])


def end_mask(key, d):
    layers = [box([80, 80, 3], z=46.5 * d)]
    if family(key) == "M":
        layers.append(box([7, 7, 13], z=39.5 * d))
    if d == 1 and key in ("U4", "M5", "M6"):
        if key == "U4":
            mask = box([16, 8, 5], 22.8, 0, 43.2)
        else:
            mask = box([13, 13, 5], 24.5, 2.5, 43.2)
        layers.extend(rot(mask, a) for a in CARDINAL)
    if key == "J":
        layers.append(box([9, 15, 7], 8.2, 24.1, 42.5 * d))
    return join(layers)


def seat_volumes(f, d):
    raised = [rot(box([12.8, 5.8, 0.4], 11, 0, d * 44.8), a) for a in AXES[f]]
    # Merge the overlapping inner ends of the eight M pads into one low
    # annulus. The central hub, rod bore and the 3 mm sleeve radius stay clear.
    if f == "M":
        collar = M.cylinder(0.4, 7.6, 7.6, 144, center=True) - M.cylinder(
            1, 4.6, 4.6, 144, center=True
        )
        raised.append(collar.translate((0, 0, d * 44.8)))
    holes = [rot(box([7.6, 3.4, 2.0], 11, 0, 45 * d), a) for a in AXES[f]]
    return join(raised), join(holes)


def plate(key, d):
    f = family(key)
    ref = body(key) ^ end_mask(key, d)
    raised, holes = seat_volumes(f, d)
    # The slot removes exactly 1 mm below the old face, plus the .4 mm pad.
    assert abs((ref ^ holes).volume() - 7.6 * 3.4 * len(AXES[f])) < 1e-4
    assert abs((ref ^ raised).volume()) < 1e-5
    result = (ref + raised) - holes
    assert (
        abs(
            result.volume()
            - ref.volume()
            - raised.volume()
            + 7.6 * 3.4 * 1.4 * len(AXES[f])
        )
        < 0.001
    )
    return result


def rotation(x=0.0, z=0.0):
    return tm.transformations.rotation_matrix(
        np.radians(z), [0, 0, 1]
    ) @ tm.transformations.rotation_matrix(np.radians(x), [1, 0, 0])


def offset(x=0, y=0, z=0):
    return tm.transformations.translation_matrix([x, y, z])


# Maps local rib coordinates (r, tangential, z) to flat print (z, r, tangential).
FLAT = np.array(
    [
        [0.0, 0.0, 1.0, 0.0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 1.5],
        [0.0, 0.0, 0.0, 1.0],
    ]
)


def plate_transform(d):
    return offset(z=48) @ rotation(x=180 if d > 0 else 0)


def plan(which):
    """Transforms from print pose to the original rod coordinate frame."""
    f = family(which)
    ret = []
    for k, d in zip(PLATES[which], [-1, 1]):
        ret.append((k, np.linalg.inv(plate_transform(d)), [0, 0, d]))
    for n, angle in enumerate(AXES[f]):
        key = "M5_pin_rib" if which == "M5" and n % 2 == 0 else f + "_rib"
        t = rotation(z=angle)
        ret.append((key, t @ np.linalg.inv(FLAT), t[:3, 0].tolist()))
    for z, sg in zip(STATIONS[f], OPEN):
        ret.append(
            (
                f + "_ring",
                offset(z=z) @ rotation(x=180 if sg < 0 else 0) @ offset(z=-1.5),
                [0, 0, 0],
            )
        )
    return ret


def models():
    emitted = set()
    for v in VARIANTS:
        for name, d in zip(PLATES[v], [-1, 1]):
            if name in emitted:
                continue
            solid = plate(v, d).transform(plate_transform(d)[:3])
            yield name, solid
            if name in ("U_P", "M5_P"):
                # A sacrificial coupon for the first dry fit, never installed.
                a = AXES[family(v)][0]
                cut = rot(box([15.5, 7.8, 5], 11, 0, 2.25), a)
                sample = rot(solid ^ cut, -a)
                yield family(v) + "_test_seat", sample
            if name == "M5_P":
                # Capture the full 15 mm support path for the 1.8 mm rod.
                yield "M_rod_gauge", solid ^ M.cylinder(17, 4.5, 4.5, 144)
            if name == "U_P":
                # One real A/B/C lane chain, including both mouth chamfers.
                yield "U_lane_gauge", solid ^ box([11.8, 8, 5], 24.5, 0, 2)
            emitted.add(name)
    for f in ("U", "M"):
        yield f + "_rib", rib(f).transform(FLAT[:3])
        yield f + "_ring", ring(f)
    yield "M5_pin_rib", rib("M", True).transform(FLAT[:3])


def make():
    root = OUT / "STL"
    root.mkdir(parents=True, exist_ok=True)
    info = {}
    for name, solid in models():
        path = stl_path(name)
        # Avoid changes in topology after the STL float32 conversion.
        rec = pivot.export(solid, path)
        m = tm.load_mesh(path)
        assert abs(m.bounds[0, 2]) < 1e-5 and np.isfinite(m.vertices).all()
        assert m.is_volume and m.is_winding_consistent and m.body_count == 1
        assert not (m.area_faces <= 0).any()
        rec.update(
            id=IDS[name],
            file=path.name,
            extent_mm=m.extents.round(6).tolist(),
            sha256=hfile(path),
        )
        info[name] = rec
        print(name, rec["extent_mm"], round(m.volume, 3), len(m.faces), flush=True)
    (OUT / "parts.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    make()
