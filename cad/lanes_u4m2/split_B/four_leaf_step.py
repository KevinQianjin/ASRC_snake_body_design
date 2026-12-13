"""Reference STEP solids for the M2 option and verified recovery of four NiTi leaves.
Use the paired STL / 3MF for printing. Native leaves remain in source coordinates.
"""

import math

import cadquery as cq
import numpy as np
from OCP.gp import gp_Trsf

import four_leaf as core
from geometry import hfile
from reference_step import plate

STEP = core.OUT / "STEP_reference"
METAL = core.OUT / "NiTi"
STEP.mkdir(exist_ok=True)
METAL.mkdir(exist_ok=True)


def box(x0, x1, y0, y1, a, b):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, b - a, (x0, y0, a))


def cyl(x, y, a, b, r):
    return cq.Solid.makeCylinder(r, b - a, (x, y, a))


def disk():
    d = plate("U", 1)
    parts = [
        box(3.25, 10.35, 16.20, 22.98, 2.84, 3.20),
        box(2.25, 3.25, 16.20, 22.98, 2.84, 4.70),
        box(10.35, 11.35, 16.20, 22.98, 2.84, 4.70),
    ]
    tool = cyl(core.X, core.Y, -0.10, 6, 1.2).fuse(
        cq.Solid.makeCone(2.3, 1.20, 1.10, (core.X, core.Y, -0.10))
    )
    for sx, sy in core.CORNERS.values():

        def mirrored(m, sx=sx, sy=sy):
            if sx < 0:
                m = m.mirror("YZ")
            if sy < 0:
                m = m.mirror("XZ")
            return m

        d = d.fuse(*[mirrored(p) for p in parts]).cut(mirrored(tool)).clean()
    return d


def tab():
    base = box(-3.30, 3.30, -3.40, 3.40, 0, 3.20)
    tongue = box(-1.5, 1.5, 3.39, 9.65, 0, 3.20)
    pts = [
        (4.4 / math.sqrt(3) * math.cos(a), 4.4 / math.sqrt(3) * math.sin(a))
        for a in np.deg2rad(np.arange(30, 390, 60))
    ]
    pocket = (
        cq.Workplane("XY", origin=(0, 0, 1.9)).polyline(pts).close().extrude(1.7).val()
    )
    return base.fuse(tongue).cut(cyl(0, 0, -1, 4, 1.2), pocket).clean()


def coupon(d):
    grip = box(-1.9, 14.6, 9.5, 15.0, 0, 5.8)
    grip = grip.cut(cyl(1.2, 12.5, -1, 7, 1.6), cyl(11.5, 12.5, -1, 7, 1.6))
    return d.intersect(box(-1.9, 14.6, 14, 34, -0.02, 9)).fuse(grip).clean()


def step(p, t, n=1):
    assert len(t.Solids()) == n and t.isValid(), p
    t.exportStep(str(p))
    q = cq.importers.importStep(str(p)).val()
    assert q.isValid() and len(q.Solids()) == n, p
    return q


def build():
    d = disk()
    near = coupon(d)
    results = {}
    shapes = {}
    for k, t in [("B19", d), ("B20", tab()), ("B21", near), ("B22", near.mirror("XZ"))]:
        stem = k + "_" + core.LABELS[k]
        q = step(STEP / (stem + ".step"), t)
        ref = core.load(core.STORE / (stem + ".stl"))
        dims = q.BoundingBox()
        dd = float(
            np.max(np.abs(np.array([dims.xlen, dims.ylen, dims.zlen]) - ref.extents))
        )
        dv = float(100 * (q.Volume() / ref.volume - 1))
        print(stem, dv, dd, flush=True)
        assert abs(dv) < 0.45 and dd < 0.1
        results[k] = {
            "closed_solids": 1,
            "max_extent_delta_mm": dd,
            "volume_delta_percent": dv,
        }
        shapes[k] = q
    for k, n in [("B04", "U_rib"), ("B05", "U_ring")]:
        shapes[k] = cq.importers.importStep(
            str(core.KIT / "06_CAD/STEP_reference" / (k + "_" + n + ".step"))
        ).val()
    placed = []
    import json

    for row in json.loads((core.OUT / "assembly.json").read_text()):
        mat = gp_Trsf()
        mat.SetValues(*np.asarray(row["assembly_from_stl"])[:3].ravel().tolist())
        placed.append(shapes[row["part"]].moved(cq.Location(mat)))
    step(STEP / "U1_T08_M2_18_Assembly.step", cq.Compound.makeCompound(placed), 18)
    original = core.HERE.parents[1] / "modules/UniDirectional_96.step"
    solids = cq.importers.importStep(str(original)).solids().vals()
    assert len(solids) == 5
    results["NiTi_source_sha256"] = hfile(original)
    for i, t in enumerate(solids[1:], 1):
        key = str(i).zfill(2)
        p = METAL / ("U_leaf_spring_" + key + ".step")
        q = step(p, t)
        diff = max(
            sum(abs(k.Volume()) for k in a.cut(b).Solids()) for a, b in [(t, q), (q, t)]
        )
        assert diff < 1e-5
        z = q.rotate((0, 0, 0), (1, 0, 0), 90).rotate((0, 0, 0), (0, 0, 1), -45)
        assert tuple(np.sign(z.Center().toTuple()[:2])) == core.CORNERS[key]
        results["leaf" + key] = {
            "source_solid_1_based": i + 1,
            "step_valid": True,
            "sha256": hfile(p),
            "symmetric_max_residual_mm3": diff,
            "clocked_XY_signs": core.CORNERS[key],
        }
    core.save("step_check.json", results)


if __name__ == "__main__":
    build()
