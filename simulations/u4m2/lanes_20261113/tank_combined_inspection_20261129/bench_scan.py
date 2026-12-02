"""Check direct inspection geometry after removing each target STEP occurrence."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import time

import fcl
import numpy as np
from scipy.spatial import cKDTree
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector

from continue_active import ACTIVE, CLOSURE
from inspection_checks import FOCUS_MM, INCIDENCE_DEG, MIN_GAP_MM, TANGENTS, WORKING_GUARD_MM, WORKING_MM
from rod_catalog import COIL_PLANE_MM, LENS_PLANE_MM
from tank_geometry import CAD_DEFLECTION_MM, GROUP_NAMES, SOURCE_HASH, TankGeometry, mesh_model

WIDTHS=(70.,32.,16.,8.)
AIR_MM=20.
OPTICAL_GAP_MM=np.array(WORKING_MM)+WORKING_GUARD_MM*np.array([1.,-1.])
NINE=np.array([[0.,y,z] for y in (-1.,0.,1.) for z in (-1.,0.,1.)])


class DetachedPart:
    first_hit=TankGeometry.first_hit

    def __init__(self, tank, leaf, *, excluded_cover=None):
        if excluded_cover is None:
            tri=np.flatnonzero(tank.part_ids==leaf)
        else:
            if leaf == excluded_cover:
                raise ValueError("The inspected part must remain in the test scene")
            tri=np.flatnonzero(tank.part_ids!=excluded_cover)
        points,index=np.unique(tank.faces[tri],return_inverse=True)
        faces=index.reshape((-1,3))
        self.vertices=tank.vertices[points]
        self.mesh=trimesh.Trimesh(self.vertices,faces,process=False)
        self.rays=RayMeshIntersector(self.mesh)
        self.part_ids = tank.part_ids[tri]
        owned=np.flatnonzero(tank.part_ids[tank.sources]==leaf)
        self.owned=owned
        self.centers=tank.centers[owned]
        self.areas=tank.areas[owned]
        self.normals=tank.normals[owned]
        self.sources=np.searchsorted(tri,tank.sources[owned])
        self.tile_index=cKDTree(self.centers)
        wall=mesh_model(self.vertices,faces)
        self.wall=fcl.CollisionObject(wall)
        self.center=(self.vertices.min(0)+self.vertices.max(0))/2
        self.radius=float(np.linalg.norm(self.vertices-self.center,axis=1).max())

    def stroke(self,head,attitude,width,*,guard_axial_mm=COIL_PLANE_MM):
        """A fixed-frame outward straight line to a turntable staging sphere."""
        axis=attitude[:,0]
        keepout=self.radius+np.hypot(guard_axial_mm,width/np.sqrt(2))+AIR_MM
        rel=head-self.center
        projection=rel@axis
        discriminant=keepout**2+projection**2-rel@rel
        length=max(35.,projection+np.sqrt(max(0.,discriminant)))+3.
        home=head-length*axis
        assert np.linalg.norm(home-self.center) >= keepout-1e-7
        middle=home+(length+guard_axial_mm)/2*axis
        box=fcl.Box(float(length+guard_axial_mm),width,width)
        guard=fcl.CollisionObject(box,fcl.Transform(np.ascontiguousarray(attitude),np.ascontiguousarray(middle)))
        gap=fcl.distance(guard,self.wall,fcl.DistanceRequest(),fcl.DistanceResult())-CAD_DEFLECTION_MM
        return float(gap),home,float(length)


def attitude(direction, roll):
    axis=direction/np.linalg.norm(direction)
    ref=np.eye(3)[np.argmin(abs(axis))]
    y=ref-axis*(ref@axis)
    y/=np.linalg.norm(y)
    radial=np.cos(roll)*y+np.sin(roll)*np.cross(axis,y)
    return np.column_stack((axis,radial,np.cross(axis,radial)))


def candidate_heads(point,normal,width,expanded):
    """Generate a finite set of orientations and coil centering offsets."""
    frame=attitude(-normal,0.)
    orientations=[frame,attitude(-normal,np.pi/4)]
    if expanded:
        for j in (1,2):
            for sign in (-1.,1.):
                orientations.append(attitude(-normal+sign*.19*frame[:,j],0.))
        placements=[(0.,0.),(.64,0.),(-.64,0.),(0.,.64),(0.,-.64),
                    (.59,.59),(.59,-.59),(-.59,.59),(-.59,-.59)]
    else:
        placements=[(0.,0.)]
    effective=width*np.sqrt(3000)/(2*70)
    heads,frames=[],[]
    for m in orientations:
        for y,z in placements:
            for standoff in ((15.5,10.,22.) if expanded and (y,z)==(0.,0.) else (15.5,)):
                center=point-standoff*m[:,0]+effective*(y*m[:,1]+z*m[:,2])
                heads.append(center-COIL_PLANE_MM*m[:,0])
                frames.append(m)
    return np.array(heads),np.array(frames)


def coil_screen(part, heads, angles, width):
    offsets=NINE*width/2
    offsets[:,0]=COIL_PLANE_MM
    base=np.einsum("jk,nlk->njl",offsets,angles)+heads[:,None,:]
    starts=base.reshape((-1,3))
    axis=np.repeat(angles[:,:,0],9,axis=0)
    distance,_=part.first_hit(starts,starts+70.*axis)
    distance=distance.reshape((-1,9))
    return (distance.min(1)>=OPTICAL_GAP_MM[0])&(distance.max(1)<=OPTICAL_GAP_MM[1]), distance


def camera_and_coil(part,head,frame,width):
    """Use the same working-distance and optical criteria on the detached mesh."""
    coil=head+COIL_PLANE_MM*frame[:,0]
    lens=head+LENS_PLANE_MM*frame[:,0]
    delta=COIL_PLANE_MM-LENS_PLANE_MM
    effective=width*np.sqrt(3000)/(2*70)
    # All credited cells lie inside the combined axial and square lateral footprint.
    radius = np.hypot(OPTICAL_GAP_MM[1], np.sqrt(2)*effective) + 1e-6
    ids=np.asarray(part.tile_index.query_ball_point(coil,radius),dtype=int)
    v=(part.centers[ids]-lens)@frame
    axis=v[:,0]
    length=np.linalg.norm(v,axis=1)
    cone=-np.einsum("ij,ij->i",part.centers[ids]-lens,part.normals[ids])/np.maximum(length,1e-10)
    gap=axis-delta
    depth=(gap>=OPTICAL_GAP_MM[0])&(gap<=OPTICAL_GAP_MM[1])&(axis>=FOCUS_MM[0])&(axis<=FOCUS_MM[1])
    fov=np.all(abs(v[:,1:][:,::-1])<=axis[:,None]*TANGENTS,axis=1)
    aperture=np.max(abs(v[:,1:]),axis=1)*delta/np.maximum(axis,1e-10) <= width*30/70
    active=depth&fov&aperture&(cone>=np.cos(np.radians(INCIDENCE_DEG)))&(np.max(abs(v[:,1:]),axis=1)<=effective)
    ids=ids[active]
    xyz=part.centers[ids]
    hit_distance,hit_face=part.first_hit(lens,xyz)
    camera=(abs(hit_distance-length[active])<=.85)&(hit_face==part.sources[ids])
    ids=ids[camera]
    requested=gap[active][camera]
    xyz=part.centers[ids]
    d,f=part.first_hit(xyz-requested[:,None]*frame[:,0],xyz)
    return ids[(abs(d-requested)<=.85)&(f==part.sources[ids])]


def qualify_heads(part,i,width,available,diagnostics,heads,attitudes):
    tested,dist=coil_screen(part,heads,attitudes,width)
    diagnostics["head_attitudes_tested"]+=len(heads)
    diagnostics["nine_ray_windows_passed"]+=int(tested.sum())
    for j in np.flatnonzero(tested):
        h,angle=heads[j],attitudes[j]
        valid=camera_and_coil(part,h,angle,width)
        if not available[valid].any():
            continue
        gap,home,travel=part.stroke(h,angle,width)
        if gap<MIN_GAP_MM:
            diagnostics["sweep_rejected"]+=1
            continue
        return dict(head_mm=h.tolist(),frame=angle.tolist(),home_mm=home.tolist(),travel_mm=travel,
                    minimum_gap_mm=gap,coil_min_mm=float(dist[j].min()),coil_max_mm=float(dist[j].max()),
                    target_cell=int(part.owned[i]),cells=part.owned[valid].tolist())
    return None


def scan_cell(part,i,width,available,diagnostics):
    for variant in (False,True):
        poses=candidate_heads(part.centers[i],part.normals[i],width,variant)
        accepted=qualify_heads(part,i,width,available,diagnostics,*poses)
        if accepted is not None:
            return accepted
    return None


def write(path,record):
    tmp=path.with_suffix(".partial")
    with gzip.open(tmp,"wt",encoding="utf-8") as stream:
        json.dump(record,stream,separators=(",",":"),allow_nan=False)
    tmp.replace(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tank",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--widths",type=float,nargs="+",default=WIDTHS)
    parser.add_argument("--start",type=Path,help="reuse already checked detached strokes from a prior width tier")
    parser.add_argument("--active-reference-only",action="store_true",
                        help="also find detached routes for cells previously seen only by the fixed-shape survey")
    args=parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    begin=time.monotonic()
    tank=TankGeometry(args.tank)
    with np.load(CLOSURE/"results/supplemental_mask.npz") as data:
        known=data["verified"]
        used=data["new" if args.active_reference_only else "verified"].copy()
    if args.active_reference_only:
        with np.load(ACTIVE/"results/surface_coverage.npz") as data:
            used |= data["first_frame"]>=0
    eligible=known & ~used if args.active_reference_only and args.start else np.ones_like(used)
    with np.load(args.tank) as data:
        labs=json.loads(data["labels"].item())
        assert data["source_sha256"].item()==SOURCE_HASH
    shots,stats=[],[]
    if args.start:
        with gzip.open(args.start,"rt",encoding="utf-8") as f:
            old=json.load(f)
        shots,stats=old["shots"],old["stats"]
        for s in shots:
            used[s["cells"]]=True
    args.output.parent.mkdir(parents=True,exist_ok=True)
    for width in args.widths:
        for leaf in np.unique(tank.part_ids[tank.sources]):
            part=DetachedPart(tank,leaf)
            needed=(~used & eligible)[part.owned]
            order=np.flatnonzero(needed)
            area=float(part.areas[needed].sum()/1e6)
            diag=Counter()
            for i in order:
                if not needed[i]:
                    continue
                diag["target_cells_attempted"]+=1
                result=scan_cell(part,i,width,needed,diag)
                if result is None:
                    continue
                mark=np.searchsorted(part.owned,result["cells"])
                needed[mark]=False
                used[result["cells"]]=True
                diag["strokes"]+=1
                shots.append({**result,"leaf":int(leaf),"leaf_label":labs[leaf],"width_mm":width})
            stats.append(dict(leaf=int(leaf),leaf_label=labs[leaf],width_mm=width,
                              scope="former_fixed_only" if args.active_reference_only and args.start else "remaining_tank_mask",
                              starting_uncovered_m2=area,ending_uncovered_m2=float(part.areas[needed].sum()/1e6),
                              ending_uncovered_cells=int(needed.sum()),checks=dict(diag)))
            write(args.output,dict(shots=shots,stats=stats,elapsed_s=time.monotonic()-begin,
                                   simulated_combined_area_m2=float(tank.areas[used].sum()/1e6)))
            print(width,"mm",leaf,"strokes",diag["strokes"],"new m2",round(area-part.areas[needed].sum()/1e6,5),
                  "combined",round(float(tank.areas[used].sum()/1e6),5),flush=True)


if __name__=="__main__":
    main()
