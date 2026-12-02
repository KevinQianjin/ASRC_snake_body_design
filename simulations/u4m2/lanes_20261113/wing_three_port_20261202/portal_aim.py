"""Solve the cap-to-throat geometry first to sample the narrow side ports systematically."""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from port_study import Wing, NativeClearance, gates, get_baseline, save
from active_motion import Rejected
from aim_windows import optical, COSINE
from native_clearance import BODY_RADIUS_MM, REAR_RADIUS_MM, centerline_segments, for_rims
from screen_ports import order, passes_bounds


def ray_sphere(path, origin, radius):
    rel=path[:,:-1]-origin[:,None]
    diff=np.diff(path,axis=1)
    length=np.einsum("nsi,nsi->ns",diff,diff)
    dot=np.einsum("nsi,nsi->ns",rel,diff)
    residual=np.einsum("nsi,nsi->ns",rel,rel)-radius*radius
    disc=dot*dot-length*residual
    hits=[]
    for sign in (-1.,1.):
        frac=(-dot+sign*np.sqrt(np.maximum(0.,disc)))/length
        idx,seg=np.nonzero((disc>=0.)&(frac>=0.)&(frac<1.))
        if len(idx):
            vec=rel[idx,seg]+frac[idx,seg,None]*diff[idx,seg]
            hits.append((idx,seg,vec/radius))
    return hits


def basis(axis, preferred):
    vertical=preferred-axis*np.sum(axis*preferred,axis=-1,keepdims=True)
    len_=np.linalg.norm(vertical,axis=-1)
    bad=len_<1e-9
    if np.any(bad):
        fallback=np.eye(3)[np.argmin(abs(axis[bad]),axis=1)]
        vertical[bad]=fallback-axis[bad]*np.sum(fallback*axis[bad],axis=1)[:,None]
    vertical/=np.linalg.norm(vertical,axis=-1,keepdims=True)
    return np.stack((axis,vertical,np.cross(axis,vertical)),axis=-1)


def aligned(scene,gate,target,bank,point,aim,flags,retain):
    pos=np.asarray(target["center_mm"]);norm=np.asarray(target["normal"]); up=np.array([0.,1.,0.])
    tip=bank["frames"][:,-1];d_tip=tip[:,:,0]
    cap=bank["nodes"][:,-1]+tip@aim
    n=len(tip);rear=np.broadcast_to(np.array([-1020.,0.,0.]),(n,1,3))
    path=np.concatenate((rear,bank["nodes"]),axis=1)
    length=np.linalg.norm(point-pos); direction=(point-pos)/length
    candidates=[]
    for ii,seg,local_axis in ray_sphere(path,cap,length):
        count=len(ii)
        long=np.broadcast_to(direction,(count,3))
        world=basis(long,np.broadcast_to(-norm,(count,3)))
        ref=world@basis(local_axis,d_tip[ii]).transpose(0,2,1)
        g=np.einsum("nij,nj->ni",ref,bank["root_frame"][ii,1])
        match=np.degrees(np.arctan2(np.cross(g,up)@direction,g@up-(g@direction)*(up@direction)))
        twists=[np.broadcast_to(v,count) for v in (0.,-12.,12.,-25.,25.,-45.,45.,-90.,90.,180.)]+[match]
        for deg in twists:
            b=Rotation.from_rotvec(long*np.radians(deg)[:,None]).as_matrix()@ref
            axes=b[:,:,0];frames=b@tip[ii]; heads=pos-frames@aim
            roots=pos-np.einsum("nij,nj->ni",b,cap[ii]);support=roots-1020.*axes
            eligible=(axes@gate.normal<-.02)&(support@gate.normal>gate.x+10.)&(frames[:,:,0]@-norm>COSINE-.035)
            flags["two_point_placements"]+=count
            ids=np.flatnonzero(eligible)
            if not len(ids):continue
            pts=bank["nodes"][ii[ids]]@b[ids].transpose(0,2,1)+roots[ids,None]
            shafts=np.stack((support[ids],roots[ids]),axis=1)
            for rim in (gate,*gate.inner_rims):
                mask=passes_bounds(pts,rim,BODY_RADIUS_MM)&passes_bounds(shafts,rim,REAR_RADIUS_MM)
                ids,pts,shafts=ids[mask],pts[mask],shafts[mask]
            flags["through_all_rectangles"]+=len(ids)
            # Closest-to-actual gravity first, with multiple distinct geometric families.
            tilt=np.degrees(np.arccos(np.clip(np.einsum("ni,ni->n",b[ids,1],bank["root_frame"][ii[ids],1]),-1.,1.)))
            for j in np.argsort(tilt)[:retain]:
                i=ids[j];seed=ii[i]
                gap=for_rims(gate,centerline_segments(pts[j]),BODY_RADIUS_MM)
                if gap<5.:continue
                shaft=for_rims(gate,shafts[j:j+1],REAR_RADIUS_MM)
                if shaft<5.:continue
                score=float(tilt[j]-.5*min(gap,shaft,24.))
                candidates.append((score,int(seed),b[i],heads[i],frames[i],support[i],float(tilt[j])))
    return candidates


def run(a):
    wing=Wing(a.cad); ports=gates(wing,a.ports)
    arch,valid=get_baseline()
    with np.load(a.bank) as file:bank=dict(file)
    targets=order([t for t in wing.records if t["id"] not in valid and (not a.only or t["id"] in a.only)])
    a.out.mkdir(parents=True,exist_ok=True)
    for target in targets:
        for name,gate in ports.items():
            if name not in a.labels:continue
            dest=a.out/(target["id"]+"_"+name+".json")
            if dest.exists():continue
            counts=Counter();choices=[]
            inner=gate.inner_rims[-1]
            center=np.asarray(inner.center)@inner.basis.T
            # The shaft may cross any sampled point within the selected native opening.
            offsets=[(0,0),(0,-3),(0,3)] if name!="oval" else [(0,0),(0,-130),(0,130),(-64,0),(64,0)]
            for dy,dz in offsets:
                point=center+inner.basis[:,1:3]@[dy,dz]
                for depth,y,z in ((82.,0,0),(88.,0,0),(76.,0,0),(83.,-5,1),(83.,5,-1)):
                    choices+=aligned(wing,gate,target,bank,point,np.array([depth,y,z]),counts,a.retain)
            choices.sort(key=lambda v:v[0])
            filtered=[]; seen=set()
            for score,seed,b,head,f,support,tilt in choices:
                key=(seed,tuple(np.round(b.ravel(),2)),tuple(np.round(head,0)))
                if key in seen:continue
                seen.add(key)
                if gate.keeps_inboard(head,f):filtered.append((score,seed,b,head,f,support,tilt))
                if len(filtered)>=a.optical_limit:break
            counts["optical_submissions"]=len(filtered)
            accepted=[]; families=set()
            if filtered:
                idx,coils=optical(wing,gate.probe,target["owner"],np.array([v[3] for v in filtered]),
                                  np.array([v[4] for v in filtered]),counts)
                for i,coil in zip(idx,coils,strict=True):
                    score,seed,b,head,f,support,tilt=filtered[i]
                    group=(seed,tuple(np.round(b.ravel(),1)))
                    if group in families:continue
                    try:
                        nodes=head+(bank["nodes"][seed]-bank["nodes"][seed,-1])@b.T
                        gaps=NativeClearance(gate,b[:,0],support).static(wing,nodes,f)
                    except Rejected as err:counts[str(err)]+=1;continue
                    families.add(group)
                    accepted.append(dict(id=target["id"],seed=seed,window=100000+len(accepted),gravity_change_deg=tilt,
                                         gaps_mm=list(gaps),score=float(min(gaps)-.15*tilt),
                                         custom_window=dict(head_mm=head.tolist(),frame=f.tolist(),coil_mm=coil.tolist())))
                    if len(accepted)>=a.keep:break
            save(dest,dict(id=target["id"],area=target["area"],port=name,checks=counts,offers=accepted,
                           validity="Two-point native cap-to-throat solution; actual gravity and motion remain to be verified"))
            print(target["id"],name,len(accepted),"static placements",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","bank","out"):p.add_argument(k,type=Path)
    p.add_argument("--labels",nargs="+",default=["rib-1","rib-2"])
    p.add_argument("--only",nargs="+");p.add_argument("--retain",type=int,default=10)
    p.add_argument("--optical-limit",type=int,default=180);p.add_argument("--keep",type=int,default=5)
    run(p.parse_args())
