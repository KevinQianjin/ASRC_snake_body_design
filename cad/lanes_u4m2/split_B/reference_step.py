"""Nominal solid STEP references for design work. Use the original-detail STL for printing.

Rim and hole profiles here are the design circles. The manufacturing meshes
instead retain the as-received faceted CAD and previous Boolean boundaries.
"""

import json
import math
from pathlib import Path

import cadquery as cq
import numpy as np

from geometry import (
    AXES,
    BASE,
    CARDINAL,
    OUT,
    PLATES,
    family,
    pivot,
    plan,
    section,
)
from plates import IDS, mesh, name

DIR = OUT / "STEP_reference"
DIR.mkdir(exist_ok=True)
exits = json.loads((BASE / "end_bellmouth_v1/design.json").read_text())["exits"]
O = (0, 0, 0)
Z = (0, 0, 1)


def cube(d, x, y, z):
    return cq.Workplane("XY").box(*d).val().translate((x, y, z))


def cyl(r, a, b, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(r, b - a, (x, y, a))


def rotated(obj, aa):
    return [obj.rotate(O, Z, float(a)) for a in aa]


def plate(which, d):
    f = family(which)
    is_m = f == "M"
    anchor = d > 0 and which != "U"
    depth = 7 if anchor else 3
    lanes = {"U": [21, 24, 28], "U4": [21, 24, 28], "M5": [24, 28], "M6": [28]}[which]
    add = []
    holes = []
    base = cyl(31.45, 0, 3)
    if anchor:
        if is_m:
            add += rotated(cube([12, 12, 4], 24.5, -2.5, 5), CARDINAL)
            holes += rotated(cyl(1.25, -1, 8, lanes[0], -5), CARDINAL)
            holes += rotated(cube([2.2, 5, 3.2], lanes[0], -2.5, 0.6), CARDINAL)
        else:
            add += rotated(cube([15, 7, 4], 23, 0, 5), CARDINAL)
            holes += rotated(cyl(1.25, -1, 8, 17.5, 0), CARDINAL)
            holes += rotated(cube([3.5, 2.2, 3.2], 19.25, 0, 0.6), CARDINAL)
    if is_m:
        add.append(cyl(3, 3, 15))
        holes.append(cyl(0.925, -1, 16))
        add.append(cyl(7.6, 3, 3.4).cut(cyl(4.6, 2, 4)))
    else:
        for x in (-7.5, 7.5):
            for y in (-26.405235, 26.405235):
                holes.append(
                    cube([5.2, 6.2, 5 if d == -1 else 3], x, y, 1.5 if d == -1 else 2.5)
                )
    add += rotated(cube([12.8, 5.8, 0.4], 11, 0, 3.2), AXES[f])
    holes += rotated(cube([7.6, 3.4, 2], 11, 0, 3), AXES[f])
    holes += rotated(cyl(0.95, -1, 5, 12.5), [0, 180]) + rotated(
        cyl(1.1, -1, 5, 12.5), [90, 270]
    )
    for r in lanes:
        lane = cyl(1.25, -0.5, depth + 0.2)
        lane = lane.fuse(cq.Solid.makeCone(1.5, 1.25, 0.26, (0, 0, -0.01)))
        if is_m:
            dim = exits[which + ("/proximal" if d == -1 else "/distal")]
            R = dim["wall_radius_mm"]
            a = math.radians(dim["design_wrap_deg"])
            w = R * math.sin(a)
            # One circular arc tangent to the throat.
            point = lambda t, R=R, w=w: (
                1.25 + R * (1 - math.cos(t)),
                depth - w + R * math.sin(t),
            )
            end = (
                cq.Workplane("XZ")
                .moveTo(0, depth - w)
                .lineTo(1.25, depth - w)
                .threePointArc(point(a / 2), point(a))
                .lineTo(0, depth)
                .close()
                .revolve(360, (0, 0), (0, 1))
                .val()
            )
        else:
            end = cq.Solid.makeCone(1.25, 1.5, 0.26, (0, 0, depth - 0.25))
        lane = lane.fuse(end).clean()
        holes += rotated(lane.translate((r, 0, 0)), CARDINAL)
    return base.fuse(*add).cut(*holes).clean()


def ring(f):
    base = cyl(8.5, 0, 3).cut(cyl(4.2, -1, 4))
    return base.cut(*rotated(cube([5, 3.6, 3], 7.7, 0, 2.5), AXES[f])).clean()


def rib(f, pin=False):
    outline = [(float(b), float(a)) for a, b in list(section(f).exterior.coords)[:-1]]
    solid = cq.Workplane("XY").polyline(outline).close().extrude(3).val()
    if not pin:
        return solid
    j = pivot.j
    # Revolve the same locally relieved thrust geometry as joint.py.
    # Use a single cutter for the bore and both thrust reliefs. Locate the
    # common boundary by bisection to avoid two tangent Boolean seams.
    lo, hi = 0.3, 0.75
    for _ in range(40):
        x = 0.5 * (lo + hi)
        if x < j.hole_radius(j.face_height(x)):
            lo = x
        else:
            hi = x
    rr = np.r_[np.linspace(x, j.PATCH, 15), np.linspace(j.PATCH, j.BLEND, 13)[1:]]
    face = list(zip(rr[:-1], j.face_height(rr[:-1]))) + [(j.BLEND + 0.002, 1.505)]
    yy = np.r_[np.linspace(0, 0.18, 8)]
    half = list(zip(j.hole_radius(yy), yy)) + face
    half = half[:9] + [half[i] for i in [12, 16, 19, 22, 25, 30]] + [half[-1]]
    # The nominal print thickness is 3 mm. Continue the blend to the outer face.
    pf = (
        [(0.0, -0.2), (j.BLEND + 0.002, -0.2)]
        + [(r, 1.5 - y) for r, y in reversed(half)]
        + [(r, 1.5 + y) for r, y in half[1:]]
        + [(j.BLEND + 0.002, 3.2), (0.0, 3.2)]
    )
    tool = (
        cq.Workplane("XZ")
        .polyline(pf)
        .close()
        .revolve(360, (0, 0), (0, 1))
        .val()
        .rotate(O, Z, 90)
    )
    solid = solid.cut(
        *[tool.translate((z, float(j.R_PIVOT), 0)) for z in (-12, 12)], tol=0.00001
    )
    return solid


def save_check(key, shape):
    label = Path(name(key)).stem
    fn = DIR / (label + ".step")
    assert shape.isValid() and len(shape.Solids()) == 1
    cq.exporters.export(shape, str(fn))
    q = cq.importers.importStep(str(fn)).val()
    assert q.isValid() and len(q.Solids()) == 1
    bb = q.BoundingBox()
    ref = mesh(key)
    err = np.max(np.abs(np.array([bb.xlen, bb.ylen, bb.zlen]) - ref.extents))
    dv = 100 * (q.Volume() / ref.volume - 1)
    print(label, round(dv, 4), round(err, 4), flush=True)
    assert err < 0.1 and abs(dv) < 0.3
    if key == "B11":
        import trimesh as tm

        a, b = q.tessellate(0.004, 0.1)
        t = tm.Trimesh(vertices=[p.toTuple() for p in a], faces=b)
        assert t.is_volume and t.body_count == 1 and abs(t.volume - ref.volume) < 0.1
        assert all(not q.Solids()[0].isInside((z, 19.229, 1.5)) for z in [-12, 12])
    return {
        "solid_count": 1,
        "volume_delta_percent": round(dv, 6),
        "max_extent_delta_mm": round(err, 6),
    }


def assemble(v, solids):
    from OCP.gp import gp_Trsf

    a = cq.Assembly(name=v + "_Split_B")
    for i, (key, T, _) in enumerate(plan(v)):
        number = IDS[key]
        xf = gp_Trsf()
        xf.SetValues(*T[:3].ravel().tolist())
        c = (
            (0.28, 0.52, 0.66)
            if i < 2
            else (0.98, 0.64, 0.14)
            if key.endswith("ring")
            else (0.64, 0.35, 0.73)
            if "pin" in key
            else (0.04, 0.63, 0.54)
        )
        a.add(
            solids[number],
            loc=cq.Location(xf),
            name=f"{number}_{key}_{i + 1:02d}",
            color=cq.Color(*c),
        )
    fn = DIR / (v + "_B_Assembly.step")
    a.export(str(fn), mode="default")
    q = cq.importers.importStep(str(fn)).val()
    assert q.isValid() and len(q.Solids()) == len(plan(v)), v
    assert abs(q.BoundingBox().zlen - 96) < 0.002
    return len(q.Solids())


def main():
    solids = {}
    info = {}
    for v in ["U", "U4", "M5", "M6"]:
        print("Working on", v, flush=True)
        for k, d in zip(PLATES[v], [-1, 1]):
            if IDS[k] not in solids:
                solids[IDS[k]] = plate(v, d)
    for f in ["U", "M"]:
        print("Making", f, flush=True)
        solids[IDS[f + "_rib"]] = rib(f)
        solids[IDS[f + "_ring"]] = ring(f)
    print("Making pivot", flush=True)
    solids["B11"] = rib("M", True)
    for k, v in solids.items():
        info[k] = save_check(k, v)
    for v in ["U", "U4", "M5", "M6"]:
        print("Working on", v, flush=True)
        info[v] = assemble(v, solids)
        print(v, info[v], flush=True)
    (OUT / "step_check.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    main()
