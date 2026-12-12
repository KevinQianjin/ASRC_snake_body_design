"""Build and check the registered STEP assembly, including an independent temporary closure test."""

import os, json, glob, hashlib, sys
from pathlib import Path
import cadquery as cq
from OCP.gp import gp_Trsf
import numpy as np
from shapely.geometry import Polygon, box

OUT = Path(__file__).resolve().parent / "results"


def locate(name, key):
    base = Path(os.environ.get("STEP_DIR", "/workspace/attachments"))
    for f in base.rglob(name + "*"):
        if f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == key:
            return f
    raise RuntimeError("Missing original " + name)


def one(path):
    obj = cq.importers.importStep(str(path)).val()
    assert len(obj.Solids()) == 1
    return obj.Solids()[0]


def place(obj, R, v):
    mat = gp_Trsf()
    mat.SetValues(*np.c_[R, v].ravel().tolist())
    return obj.moved(cq.Location(mat))


def slab(pts, y, h):
    def wire(p):
        return cq.Wire.makePolygon([cq.Vector(x, y, z) for x, z in list(p.coords)[:-1]], close=True)

    return cq.Solid.extrudeLinear(wire(pts.exterior), [wire(p) for p in pts.interiors], (0, h, 0))


def accurate(shape):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    pr = GProp_GProps()
    BRepGProp.VolumePropertiesGK_s(shape.wrapped, pr, 1.0e-8, True, True, False, False, False)
    return pr.Mass()


def build():
    m = json.loads((OUT / "registration.json").read_text())
    t = json.loads((OUT / "bay/targets.json").read_text())
    pieces = {}
    st = []
    for i, b in enumerate(m["panels"]):
        obj = one(locate(f"Area {i + 1}.stp", m["source_panel_hashes"][i]))
        first = t[[0, 80, 143][i]]
        placed = place(obj, np.array(first["world_rotation"]), np.array(first["world_translation"]))
        bb = placed.BoundingBox()
        error = np.max(
            np.abs(np.array([[bb.xmin, bb.ymin, bb.zmin], [bb.xmax, bb.ymax, bb.zmax]]) - b["bounds_mm"])
        )
        assert error < 0.25 and placed.isValid()
        pieces[f"Area {i + 1}"] = placed
        st.append(
            dict(
                area=i + 1,
                bounds_max_delta_to_mesh_mm=error,
                solid_valid=True,
                volume_mm3=accurate(placed),
            )
        )
    x0, z0, x1, z1 = m["envelope_xz_mm"]
    xc, zc = m["center_xz_mm"]
    s = m["assumed_closure_thickness_mm"]
    y1 = m["width_depth_height_mm"][-1]
    parts = {
        "left": [[x0 - s, 0, z0], [x0, y1, z1]],
        "right": [[x1, 0, z0], [x1 + s, y1, z1]],
        "near_backing": [[x0 - s, 0, z0 - s], [x1 + s, y1, z0]],
        "far": [[x0 - s, 0, z1], [x1 + s, y1, z1 + s]],
    }
    for label, (a, b) in parts.items():
        pieces[label] = cq.Solid.makeBox(*list(np.subtract(b, a)), pnt=cq.Vector(*a))
    p = box(x0, z0, x1, z1)
    for k, v in enumerate(p.difference(Polygon(m["floor_outline_xz_mm"])).geoms):
        if v.area > 1e-5:
            pieces[f"lower_trim_{k}"] = slab(v, 0, s)
    pieces["upper_frame"] = slab(
        p.difference(box(xc - 167.5, zc - 275, xc + 167.5, zc + 275)), y1 - s, s
    )
    parts = list(pieces.values())
    total = sum(accurate(q) for q in parts)
    for entry in m["simulation_only_fills"]:
        assert abs(pieces[entry["name"]].Volume() - entry["volume_mm3"]) < 0.01
    print("All pieces", st, len(parts), total, flush=True)
    assy = cq.Assembly(name="Single oval bay - simulation fixture")
    for i, (name, part) in enumerate(pieces.items()):
        col = [
            (0.08, 0.57, 0.53, 1),
            (0.21, 0.41, 0.67, 1),
            (0.93, 0.57, 0.20, 1),
            (0.55, 0.65, 0.72, 0.22),
        ][min(i, 3)]
        assy.add(part, name=name, color=cq.Color(*col))
    file = OUT / "ASRC-single-oval-bay.step"
    assy.export(str(file))
    reloaded = cq.importers.importStep(str(file)).val()
    assert len(reloaded.Solids()) == len(parts) and all(s.isValid() for s in reloaded.Solids())
    print("Roundtrip", len(reloaded.Solids()), flush=True)
    merged = parts[0].fuse(*parts[1:], tol=1.0e-5)
    from itertools import combinations

    overlap = []
    for (u, part), (v, q) in combinations(pieces.items(), 2):
        if not u.startswith("Area"):
            continue
        a = part.BoundingBox()
        b = q.BoundingBox()
        if (
            min(
                min(getattr(a, k + "max"), getattr(b, k + "max"))
                - max(getattr(a, k + "min"), getattr(b, k + "min"))
                for k in "xyz"
            )
            < 1.0e-6
        ):
            continue
        common = part.intersect(q)
        vol = abs(accurate(common))
        print("pair", u, v, vol, flush=True)
        overlap.append([u, v, vol])
    print(
        "Union",
        merged.isValid(),
        len(merged.Solids()),
        len(merged.Shells()),
        accurate(merged),
        total - accurate(merged),
        flush=True,
    )
    # Place a diagnostic cap *outside* the entrance to test the void. It is never
    # included in the assembly export, planning, collision or ray casting.
    cap = cq.Solid.makeBox(330, 2, 535, pnt=cq.Vector(-165, -2, -267.5))
    sealed = merged.fuse(cap, tol=1.0e-5)
    print("Closed", sealed.isValid(), len(sealed.Solids()), len(sealed.Shells()), flush=True)
    sizes = sorted(abs(accurate(cq.Solid.makeSolid(v))) for v in sealed.Shells())
    print(sizes)
    audit = dict(
        intersection_volumes_mm3=overlap,
        source_step=st,
        named_components=list(pieces),
        exported_solids=len(reloaded.Solids()),
        export_valid=bool(reloaded.isValid()),
        union_valid=merged.isValid(),
        union_solids=len(merged.Solids()),
        uncapped_shells=len(merged.Shells()),
        absolute_volume_discrepancy_mm3=abs(total - accurate(merged)),
        cad_fuzzy_tolerance_mm=0.00001,
        temporary_cap_valid=sealed.isValid(),
        temporarily_capped_shells=len(sealed.Shells()),
        temporarily_capped_shell_volumes_mm3=sizes,
        cap_in_output_or_simulation=False,
        sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
    )
    (OUT / "cad_check.json").write_text(json.dumps(audit, indent=2) + "\n")
    assert audit["union_valid"] and audit["union_solids"] == 1 and abs(total - accurate(merged)) < 1
    assert audit["uncapped_shells"] == 1 and sealed.isValid() and len(sizes) == 2


if __name__ == "__main__":
    build()
