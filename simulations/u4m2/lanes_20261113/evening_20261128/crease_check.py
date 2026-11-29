"""Measure the tangent discontinuity across B-Rep edges near the crown patches (native STEP)."""
import json, sys
from pathlib import Path
import cadquery as cq
import numpy as np
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepLProp import BRepLProp_SLProps
from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
from OCP.TopExp import TopExp
from OCP.TopTools import TopTools_IndexedDataMapOfShapeListOfShape
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_REVERSED
from OCP.gp import gp_Pnt


def normal(face, p):
    surf = BRep_Tool.Surface_s(face.wrapped)
    proj = GeomAPI_ProjectPointOnSurf(gp_Pnt(*p), surf)
    u, v = proj.LowerDistanceParameters()
    props = BRepLProp_SLProps(BRepAdaptor_Surface(face.wrapped), u, v, 1, 1e-6)
    n = np.array(props.Normal().Coord())
    return -n if face.wrapped.Orientation() == TopAbs_REVERSED else n


def creases(path, center, radius=1.2):
    solid = cq.importers.importStep(str(path)).val()
    emap = TopTools_IndexedDataMapOfShapeListOfShape()
    TopExp.MapShapesAndAncestors_s(solid.wrapped, TopAbs_EDGE, TopAbs_FACE, emap)
    rows = []
    for i in range(1, emap.Extent() + 1):
        edge = cq.Edge(emap.FindKey(i))
        faces = [cq.Face(f) for f in emap.FindFromIndex(i)]
        if len(faces) != 2:
            continue
        worst = 0.0
        for t in np.linspace(0.05, 0.95, 7):
            p = np.array(edge.positionAt(t).toTuple())
            if np.linalg.norm(p - center) > radius:
                continue
            a, b = (normal(f, p) for f in faces)
            worst = max(worst, np.degrees(np.arccos(np.clip(a @ b, -1, 1))))
        if worst > 0:
            rows.append(dict(edge_mid=np.round(edge.positionAt(0.5).toTuple(), 3).tolist(),
                             faces=[f.geomType() for f in faces], max_normal_turn_deg=float(worst)))
    return sorted(rows, key=lambda r: -r["max_normal_turn_deg"])


if __name__ == "__main__":
    # Element-peak location of the deepened variants at step 1884 in the FE frame.
    center = np.array([-5.12, -8.44, -20.46])
    out = {}
    for name, path in [("native", Path(sys.argv[1])), *[(Path(p).stem, Path(p)) for p in sys.argv[2:]]]:
        if name == "native":
            shape = cq.importers.importStep(str(path)).val().rotate((0, 0, 0), (0, 0, 1), -22.5)
            tmp = Path("results/crown_cad/_native_rotated.step"); cq.exporters.export(shape, str(tmp))
            out[name] = creases(tmp, center); tmp.unlink()
        else:
            out[name] = creases(path, center)
        print(name, out[name][:4], flush=True)
    Path("results/crease_check.json").write_text(json.dumps(out, indent=2) + "\n")
