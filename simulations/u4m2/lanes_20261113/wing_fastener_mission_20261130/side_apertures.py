"""Measure the actual inner through-cutouts in the Drive end rib."""

import argparse
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon

from wing_scene import (BRepAdaptor_Surface,BRepTools,CAD_TO_WORLD,GeomAbs_Plane,TopAbs_FACE,TopAbs_WIRE,
                        TopoDS,elements,encode,placed_reference,root_shape,wire_polygon)


def measure(panel,combined,*,layered=False):
    doc,reader,solid=root_shape(panel)
    rotation,offset=placed_reference(combined)[2]
    transform=CAD_TO_WORLD@rotation
    shift=CAD_TO_WORLD@offset
    detected=[]
    for native in elements(solid,TopAbs_FACE):
        face=TopoDS.Face_s(native)
        surface=BRepAdaptor_Surface(face)
        if surface.GetType()!=GeomAbs_Plane:
            continue
        raw=surface.Plane().Axis().Direction()
        normal=transform@[raw.X(),raw.Y(),raw.Z()]
        if abs(normal[2])<.95:
            continue
        if normal[2]>0.:
            normal=-normal
        vertical=np.array([0.,1.,0.])-normal*normal[1]
        vertical/=np.linalg.norm(vertical)
        basis=np.column_stack((normal,vertical,np.cross(normal,vertical)))
        outer=BRepTools.OuterWire_s(face)
        for item in elements(face,TopAbs_WIRE):
            if item.IsSame(outer):
                continue
            xyz=wire_polygon(TopoDS.Wire_s(item))@transform.T+shift
            if not len(xyz):
                continue
            u=xyz@basis
            region=Polygon(u[:,1:])
            if not region.is_valid:
                region=region.buffer(0.)
            if region.geom_type!="Polygon":
                continue
            size=np.ptp(u[:,1:],axis=0)
            if min(size)<66. or region.area<3200.:
                continue
            at=region.centroid
            center=basis@np.array([u[:,0].mean(),at.x,at.y])
            detected.append(dict(center_mm=center.tolist(),normal_world=normal.tolist(),outline_mm=xyz.tolist(),
                                 width_height_mm=size.tolist(),area_mm2=float(region.area)))
    groups=[]
    for rim in sorted(detected,key=lambda r:r["center_mm"][1]):
        candidate=np.array(rim["center_mm"])
        if groups and np.linalg.norm(candidate-groups[-1][0]["center_mm"])<30.:
            groups[-1].append(rim)
        else:
            groups.append([rim])
    output={}
    for i,rims in enumerate(groups,1):
        if layered:
            normal = np.asarray(rims[0]["normal_world"])
            rims = sorted(rims, key=lambda r: np.dot(r["center_mm"], normal), reverse=True)
            entry = {**rims[0], "inner_rims": rims[1:]}
        else:
            entry=min(rims,key=lambda r:r["area_mm2"])
        output[f"rib-{i}"]=dict(**entry,source_rim_count=len(rims),
             provenance="Physical closed cutout through the original Area 3 rib; installed entry unverified")
    return output


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("panel","combined","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--layered", action="store_true", help="Keep every measured rim, ordered from the exterior.")
    args=p.parse_args()
    ports=measure(args.panel,args.combined,layered=args.layered)
    encode(args.out,ports)
    print({k:{a:v for a,v in x.items() if a!="outline_mm"} for k,x in ports.items()},flush=True)
