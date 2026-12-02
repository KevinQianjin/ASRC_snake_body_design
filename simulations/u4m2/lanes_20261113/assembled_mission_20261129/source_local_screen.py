"""Check all 168 tagged targets on the supplied STEP fragments with the nominal probe."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

import fcl
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree, distance
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector

from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.GeomAbs import GeomAbs_Plane
from OCP.Quantity import Quantity_Color
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopTools import TopTools_IndexedMapOfShape
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_ColorSurf, XCAFDoc_DocumentTool

from assemble_ledger import write
from expand_mission import HERE
from inspection_checks import MIN_GAP_MM, frame_coverage, guard_box_gap
from tank_geometry import TankGeometry, mesh_model, subdivide
sys.path.append(str(HERE.parent / "tank_combined_inspection_20261129"))
from bench_scan import candidate_heads, coil_screen
from refine_detached import poses as dense_attitudes


def elements(shape, kind):
    x=TopExp_Explorer(shape,kind)
    while x.More():
        yield x.Current()
        x.Next()


def native_region(path):
    doc=TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    reader=STEPCAFControl_Reader()
    reader.SetColorMode(True)
    reader.ReadFile(str(path))
    if not reader.Transfer(doc):
        raise ValueError(f"STEP transfer failed {path.name}")
    tool=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    color=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    roots=TDF_LabelSequence()
    tool.GetFreeShapes(roots)
    assert roots.Length()==1
    shape=tool.GetShape_s(roots.Value(1))
    BRepMesh_IncrementalMesh(shape,.18,False,.35,False)
    faces=[TopoDS.Face_s(x) for x in elements(shape,TopAbs_FACE)]
    red=[]
    for i,face in enumerate(faces):
        rgb=Quantity_Color()
        if color.GetColor(face,XCAFDoc_ColorSurf,rgb) and rgb.Red()>.9 and max(rgb.Green(),rgb.Blue())<.04:
            red.append(i)
    edge_index=TopTools_IndexedMapOfShape()
    owners=defaultdict(list)
    for i in red:
        for edge in elements(faces[i],TopAbs_EDGE):
            owners[edge_index.Add(edge)].append(i)
    neighbours={i:set() for i in red}
    for ids in owners.values():
        for i in ids:
            neighbours[i].update(set(ids)-{i})
    remaining=set(red)
    groups=[]
    while remaining:
        queue=[remaining.pop()]
        items=[]
        while queue:
            i=queue.pop()
            items.append(i)
            add=neighbours[i]&remaining
            remaining-=add
            queue.extend(add)
        groups.append(items)
    assert all(len(g)==5 for g in groups)
    points,triangles,owners=[],[],[]
    cap_faces=[]
    for group in groups:
        planar=[i for i in group if BRepAdaptor_Surface(faces[i]).GetType()==GeomAbs_Plane]
        assert len(planar)==1
        cap_faces.append(planar[0])
    owners_by_face={i:g for g,faces_in_group in enumerate(groups) for i in faces_in_group}
    cap_index={i:g for g,i in enumerate(cap_faces)}
    cap_tri=defaultdict(list)
    vertex_offset=face_offset=0
    for i,face in enumerate(faces):
        loc=TopLoc_Location()
        mesh=BRep_Tool.Triangulation_s(face,loc)
        if mesh is None:
            continue
        transform=loc.Transformation()
        xyz=np.array([mesh.Node(j).Transformed(transform).Coord() for j in range(1,mesh.NbNodes()+1)])
        tris=np.array([mesh.Triangle(j).Get() for j in range(1,mesh.NbTriangles()+1)])-1
        if face.Orientation()==TopAbs_REVERSED:
            tris=tris[:,::-1]
        points.append(xyz)
        triangles.append(tris+vertex_offset)
        owners.extend([owners_by_face.get(i,-1)]*len(tris))
        if i in cap_index:
            cap_tri[cap_index[i]]=np.arange(face_offset,face_offset+len(tris))
        vertex_offset+=len(xyz)
        face_offset+=len(tris)
    return np.vstack(points),np.vstack(triangles),np.array(owners),cap_tri


class LocalScene:
    first_hit=TankGeometry.first_hit
    solid_gap=TankGeometry.solid_gap

    def __init__(self, path, annotated):
        self.vertices, self.faces, self.part_ids, indices=native_region(path)
        self.mesh=trimesh.Trimesh(self.vertices,self.faces,process=False)
        self.rays=RayMeshIntersector(self.mesh)
        self.fcl=fcl
        self.distance_request=fcl.DistanceRequest()
        self.wall=fcl.CollisionObject(mesh_model(self.vertices,self.faces))
        caps=[]
        for i,ids in sorted(indices.items()):
            valid=ids[self.mesh.area_faces[ids]>1e-5]
            weights=self.mesh.area_faces[valid]
            xyz=np.average(self.mesh.triangles_center[valid],axis=0,weights=weights)
            n=np.average(self.mesh.face_normals[valid],axis=0,weights=weights)
            pieces,normals,_,parent=subdivide(self.mesh.triangles[valid],self.mesh.face_normals[valid],
                                             np.zeros(len(valid),int),valid,1.)
            pp=pieces.mean(1)
            radius=float(np.sqrt(weights.sum()/np.pi))
            basis=np.eye(3)[int(np.argmin(abs(n)))]
            e=np.cross(n,basis);e/=np.linalg.norm(e)
            k=np.cross(n,e)
            aim=xyz+.55*radius*np.array([np.zeros(3),e,k,-e,-k])
            idx=np.argsort(distance.cdist(aim,pp),axis=1)
            picked=[]
            for choices in idx:
                picked.append(next(int(j) for j in choices if j not in picked))
            caps.append((i,xyz,n,pp[picked],normals[picked],parent[picked]))
        assert len(caps)==len(annotated) and all(c[0]==i for i,c in enumerate(caps))
        raw=np.asarray([r["centre_mm"] for r in annotated])
        loss=distance.cdist(raw,np.array([r[1] for r in caps]))
        ix, jx=linear_sum_assignment(loss)
        assert np.array_equal(ix,np.arange(len(annotated))) and loss[ix,jx].max()<12.
        self.id_to_owner=jx
        self.cap_xyz=[r[1] for r in caps]
        self.cap_normal=[r[2] for r in caps]
        self.centers=np.vstack([r[3] for r in caps])
        self.normals=np.vstack([r[4] for r in caps])
        self.sources=np.concatenate([r[5] for r in caps])
        self.tile_index=cKDTree(self.centers)
        self.max_match_mm=float(loss[ix,jx].max())

    def find(self, owner, alternate=False):
        counts=Counter()
        point,normal=self.cap_xyz[owner],self.cap_normal[owner]
        families=[candidate_heads(point,normal,70.,x) for x in (False,True)]
        if alternate:
            families.append(dense_attitudes(point,normal,70.,True))
        for heads,frames in families:
            counts["stationary_attempts"]+=len(heads)
            possible,_=coil_screen(self,heads,frames,70.)
            counts["coil_geometry_passes"]+=int(possible.sum())
            for i in np.flatnonzero(possible):
                h,f=heads[i],frames[i]
                _,mask,standoff=frame_coverage(self,h,f,require_target_part=True)
                if len(mask[mask//5==owner])!=5:
                    continue
                counts["visible_target_and_coil"]+=1
                if guard_box_gap(self,h,f,np.zeros(3))<MIN_GAP_MM:
                    counts["static_probe_interference"]+=1
                    continue
                vectors=[("axial",25.*f[:,0])]
                if alternate:
                    for k in (1,2):
                        for sign in (-1.,1.):
                            vectors.append(("tangential",25.*sign*f[:,k]))
                            vectors.append(("oblique",18.*(f[:,0]+sign*f[:,k])))
                for label,approach in vectors:
                    swept=guard_box_gap(self,h-approach,f,approach)
                    counts["approach_tests"]+=1
                    if swept>=MIN_GAP_MM:
                        return dict(local_status="passed",head_mm=h.tolist(),frame=f.tolist(),
                                    start_mm=(h-approach).tolist(),min_gap_mm=swept,
                                    coil_distance_mm=standoff,approach=label,checks=dict(counts))
        return dict(local_status="open",checks=dict(counts))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("panels",type=Path,nargs=3)
    p.add_argument("--earlier",type=Path,help="preserve passing local poses and search failures with additional angles and approaches")
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    private=json.loads(a.inventory.read_text(encoding="utf-8"))
    report=[]
    for n,(path,rows) in enumerate(zip(a.panels,private["areas"],strict=True),1):
        targets=rows["targets"]
        scene=LocalScene(path,targets)
        records=[]
        earlier={}
        if a.earlier:
            from assemble_ledger import read
            earlier={r["id"]:r for r in read(a.earlier/f"area-{n}.json.gz") if r["local_status"]=="passed"}
        colour=np.full(len(scene.faces),-1,dtype=int)
        for i,target in enumerate(targets):
            owner=int(scene.id_to_owner[i])
            colour[scene.part_ids==owner]=i
            prior=earlier.get(target["id"])
            if prior is not None:
                records.append(prior)
            else:
                records.append({**target,**scene.find(owner,a.earlier is not None),"native_cap_mm":scene.cap_xyz[owner].tolist(),
                                "mission_status":"awaiting_assembled_cavity_registration"})
        checks=Counter(r["local_status"] for r in records)
        report.append(dict(area=n,targets=len(records),local_probe_cap_and_stroke_passed=checks["passed"],
                           local_open=checks["open"],maximum_cap_axis_registration_mm=scene.max_match_mm))
        write(a.output/f"area-{n}.json.gz",records)
        np.savez_compressed(a.output/f"area-{n}-mesh.npz",vertices=scene.vertices,faces=scene.faces,red_target=colour)
        print(report[-1],flush=True)
    data=dict(areas=report,complete_local_targets=168,certified_assembled_robot_captures=0,
              scope="Supplied wing CAD fragments, five tagged cap samples and nominal 70 mm probe with local swept approach",
              expanded_approaches=a.earlier is not None)
    (a.output/"summary.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
