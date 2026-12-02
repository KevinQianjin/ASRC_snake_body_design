"""Read the exact placed Drive wing solids and retain all 168 native cap owners."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import fcl
import numpy as np
from scipy.spatial import cKDTree
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.BRepTools import BRepTools, BRepTools_WireExplorer
from OCP.GeomAbs import GeomAbs_Plane
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID, TopAbs_WIRE
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_DocumentTool

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fastener_inspection_20261129"))
from scan_each_fastener import LocalScene, placed_reference, sampled_mesh_error
from source_local_screen import elements, native_region
from tank_geometry import TankGeometry, mesh_model
from tour_results import encode

MARKS = (80, 63, 25)
DRIVE_HASH = "3b0527310f8b2b59a82e15ebe614c2b98c4709e98875aba43884eab9177f6d46"
CAD_TO_WORLD = np.array(((1.,0.,0.),(0.,0.,1.),(0.,-1.,0.)))


def root_shape(path):
    reader = STEPCAFControl_Reader()
    doc = TDocStd_Document(TCollection_ExtendedString("inspection"))
    reader.ReadFile(str(path))
    if not reader.Transfer(doc):
        raise ValueError("The source STEP could not be transferred")
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    roots = TDF_LabelSequence()
    tool.GetFreeShapes(roots)
    if roots.Length() != 1:
        raise ValueError("Expected one root assembly")
    return doc, reader, tool.GetShape_s(roots.Value(1))


def wire_polygon(wire):
    """Sample edges in native wire order and follow each topological start vertex."""
    edge = BRepTools_WireExplorer(wire)
    pieces = []
    while edge.More():
        curve = BRepAdaptor_Curve(edge.Current())
        samples = np.linspace(curve.FirstParameter(), curve.LastParameter(), 65)
        points = np.array([[p.X(), p.Y(), p.Z()] for p in (curve.Value(float(u)) for u in samples)])
        vertex = BRep_Tool.Pnt_s(edge.CurrentVertex())
        start = np.array([vertex.X(), vertex.Y(), vertex.Z()])
        if np.linalg.norm(points[-1] - start) < np.linalg.norm(points[0] - start):
            points = points[::-1]
        pieces.append(points)
        edge.Next()
    if not pieces:
        return np.empty((0, 3))
    joins = [np.linalg.norm(previous[-1] - current[0])
             for previous, current in zip([pieces[-1], *pieces[:-1]], pieces, strict=True)]
    if max(joins) > .002:
        raise ValueError(f"Native aperture wire is discontinuous by {max(joins):.6g} mm")
    # A polygon closes its last segment implicitly; keep just one point at each vertex.
    return np.vstack([points[:-1] for points in pieces])


def aperture(path, place):
    """Extract the outer opening and the aligned inner rims of the stepped Area 1 cutout."""
    doc, reader, shape = root_shape(path)
    limits = []
    for item in elements(shape, TopAbs_FACE):
        face = TopoDS.Face_s(item)
        surface = BRepAdaptor_Surface(face)
        if surface.GetType()!=GeomAbs_Plane or abs(surface.Plane().Axis().Direction().X()) < .999:
            continue
        outside = BRepTools.OuterWire_s(face)
        for part in elements(face,TopAbs_WIRE):
            if part.IsSame(outside):
                continue
            points = wire_polygon(TopoDS.Wire_s(part))
            if len(points) and np.ptp(points[:,1]) > 120. and np.ptp(points[:,2]) > 100.:
                limits.append(points)
    rotation, offset = place
    if not limits:
        return None
    rims = []
    for boundary in limits:
        world = (boundary @ rotation.T + offset) @ CAD_TO_WORLD.T
        lo, hi = world.min(axis=0), world.max(axis=0)
        rims.append(dict(center_mm=((lo + hi) / 2.).tolist(), world_lo_mm=lo.tolist(),
                         world_hi_mm=hi.tolist(), normal_world=[1., 0., 0.], outline_mm=world.tolist()))
    outer = max(rims, key=lambda rim: np.prod(np.subtract(rim["world_hi_mm"], rim["world_lo_mm"])[1:]))
    center = np.asarray(outer["center_mm"])
    inner = [rim for rim in rims if 0. < center[0] - rim["center_mm"][0] <= 30.
             and np.linalg.norm(center[1:] - rim["center_mm"][1:]) < 2.]
    return dict(**outer, candidate_wire_count=len(rims),
                inner_rims=sorted(inner, key=lambda rim: rim["center_mm"][0], reverse=True),
                provenance="Physical stepped oval cutout in Area 1 STEP; installed entry permission and wing enclosure unverified")


def assemble(inventory, combined, panels, out):
    if hashlib.sha256(combined.read_bytes()).hexdigest()!=DRIVE_HASH:
        raise ValueError("The combined STEP revision differs from the recorded Drive inspection file")
    places = placed_reference(combined)
    raw = json.loads(inventory.read_text(encoding="utf-8"))["areas"]
    if tuple(len(g["targets"]) for g in raw)!=MARKS:
        raise ValueError("The marked target inventory differs from the supplied CAD")
    xyz,faces,parts,points,normals,parents,records = [],[],[],[],[],[],[]
    for area,(file,(rotation,offset),book) in enumerate(zip(panels,places,raw,strict=True),1):
        ids = book["targets"]
        source = LocalScene(file,ids)
        transform = CAD_TO_WORLD @ rotation
        motion = CAD_TO_WORLD @ offset
        face0 = sum(map(len,faces))
        partmap = np.full(len(ids)+1,-1,dtype=int)
        partmap[source.id_to_owner+1] = np.arange(len(records),len(records)+len(ids))
        faces.append(source.faces+sum(map(len,xyz)))
        xyz.append(source.vertices@transform.T+motion)
        parts.append(partmap[source.part_ids+1])
        for record,owner in zip(ids,source.id_to_owner,strict=True):
            slots = np.arange(5*owner,5*owner+5)
            cap = source.cap_xyz[owner]@transform.T+motion
            normal = source.cap_normal[owner]@transform.T
            points.append(source.centers[slots]@transform.T+motion)
            normals.append(source.normals[slots]@transform.T)
            parents.append(source.sources[slots]+face0)
            records.append(dict(id=record["id"],area=area,step_faces=record["faces"], owner=len(records),
                                center_mm=cap.tolist(), normal=normal.tolist(), diameter_mm=record["diameter_mm"],
                                world_rotation=transform.tolist(), world_translation=motion.tolist()))
    vertices, triangles, owner = np.vstack(xyz),np.vstack(faces),np.concatenate(parts)
    from_drive_v,from_drive_f,_,_ = native_region(combined)
    placed = trimesh.Trimesh(vertices,triangles,process=False)
    reference = trimesh.Trimesh(from_drive_v@CAD_TO_WORLD.T,from_drive_f,process=False)
    mesh_error = [sampled_mesh_error(placed,reference),sampled_mesh_error(reference,placed)]
    if max(mesh_error) > .36:
        raise ValueError("The target and combined STEP placements do not agree")
    doc, reader, solid = root_shape(combined)
    opening = aperture(panels[0],places[0])
    summary = dict(inspected_assembly_sha256=DRIVE_HASH,source_native_solids=sum(1 for _ in elements(solid,TopAbs_SOLID)),
                   source_panel_hashes=[hashlib.sha256(f.read_bytes()).hexdigest() for f in panels],
                   points_per_target=5,target_counts=list(MARKS),total_targets=len(records),triangle_count=len(triangles),
                   bidirectional_mesh_error_mm=mesh_error, aperture=opening,
                   datum="World XYZ = Drive X, Drive Z, negative Drive Y; gravity down world Y for bench scenario",
                   complete_registered_cavity=False)
    out.mkdir(parents=True,exist_ok=False)
    np.savez_compressed(out/"scene.npz",vertices=vertices,faces=triangles,part_ids=owner,
                        centers=np.vstack(points),normals=np.vstack(normals),sources=np.concatenate(parents))
    encode(out/"targets.json",records)
    encode(out/"source_evidence.json",summary)
    metadata = {key: value for key, value in opening.items() if key not in ("outline_mm", "inner_rims")} if opening else None
    print(json.dumps({**summary, "aperture": metadata}), flush=True)


class Wing:
    first_hit = TankGeometry.first_hit
    solid_gap = TankGeometry.solid_gap
    point_gap = TankGeometry.point_gap

    def __init__(self, folder):
        with np.load(folder/"scene.npz") as dataset:
            self.__dict__.update(dict(dataset))
        self.records = json.loads((folder/"targets.json").read_text(encoding="utf-8"))
        self.evidence = json.loads((folder/"source_evidence.json").read_text(encoding="utf-8"))
        self.mesh = trimesh.Trimesh(self.vertices,self.faces,process=False)
        self.rays = RayMeshIntersector(self.mesh)
        self.tile_index = cKDTree(self.centers)
        verts = vtk.vtkPoints()
        verts.SetData(numpy_to_vtk(self.vertices,deep=True))
        cells = vtk.vtkCellArray()
        cells.SetCells(len(self.faces),numpy_to_vtkIdTypeArray(
            np.c_[np.full(len(self.faces),3),self.faces].astype(np.int64).ravel(),deep=True))
        self.poly = vtk.vtkPolyData()
        self.poly.SetPoints(verts)
        self.poly.SetPolys(cells)
        self.locator = vtk.vtkStaticCellLocator()
        self.locator.SetDataSet(self.poly)
        self.locator.BuildLocator()
        self.fcl = fcl
        self.distance_request = fcl.DistanceRequest()
        self.wall = fcl.CollisionObject(mesh_model(self.vertices,self.faces))
        self.bounds = self.vertices.min(axis=0), self.vertices.max(axis=0)
        self.tri = np.ascontiguousarray(self.mesh.triangles)
        self.low_tri = self.tri.min(axis=1)
        self.high_tri = self.tri.max(axis=1)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory",type=Path)
    p.add_argument("combined",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("panels",type=Path,nargs=3)
    a = p.parse_args()
    assemble(a.inventory,a.combined,a.panels,a.out)
