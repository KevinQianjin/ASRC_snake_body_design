"""Use actual five-point camera errors and nine local surface planes to steer from stored motion knots."""
import argparse
from collections import Counter
import json
from pathlib import Path
import time

import numpy as np

from port_study import Wing,gates,save
from aim_windows import AXIAL_MM,COSINE,FOCUS_MM,FRONT,GRID,LENS_PLANE_MM,STANDOFF_MM,TANGENTS
from connected_pairs import support
from enroute_windows import donors
from follow_rivets import follow
from place_routes import FAILURES


def make_residual(wing,probe,target,head,frame,clearance_aware=False):
    slots=slice(5*target["owner"],5*(target["owner"]+1))
    points,normals=wing.centers[slots],wing.normals[slots]
    offsets=GRID*np.r_[0.,probe.span]+FRONT
    starts=offsets@frame.T+head
    distance,tri=wing.first_hit(starts,starts+110.*frame[:,0])
    origin=[];planes=[]
    for ray,face in enumerate(tri):
        if face<0 or not np.isfinite(distance[ray]):
            origin.append(target["center_mm"]);planes.append(target["normal"]);continue
        triangle=wing.tri[face];v=np.cross(triangle[1]-triangle[0],triangle[2]-triangle[0])
        origin.append(triangle[0]);planes.append(v/max(np.linalg.norm(v),1e-12))
    origin=np.asarray(origin);planes=np.asarray(planes)
    sample=np.array([[x,y,z] for x in (0.,33.,66.) for y in (-probe.span[0]/2,0.,probe.span[0]/2)
                     for z in (-probe.span[1]/2,0.,probe.span[1]/2) if x!=33. or y!=0. or z!=0.])
    def clearance_loss(h,f):return []
    if clearance_aware:
        first=sample@frame.T+head
        distances=wing.point_gap(first)
        use=np.argsort(distances)[:10]
        first=first[use];distance=distances[use];sensors=sample[use]
        gradient=np.column_stack([(wing.point_gap(first+d)-wing.point_gap(first-d))/.6 for d in .3*np.eye(3)])
        def clearance_loss(h,f):
            predicted=distance+np.sum(gradient*(sensors@f.T+h-first),axis=1)
            return 2.4*np.maximum(0.,10.-predicted)
    def residual(h,f):
        axis=f[:,0];v=points-(h+LENS_PLANE_MM*axis)
        q=v@f;depth=q[:,0];off=q[:,1:];gap=depth-AXIAL_MM
        align=-np.sum(v*normals,axis=1)/np.maximum(np.linalg.norm(v,axis=1),1e-6)
        # Aim inside the permitted field, allowing roll and a non-centred fastener.
        bounds=np.minimum(np.minimum(probe.effective-.7,depth[:,None]*probe.aperture/AXIAL_MM-.7),
                          depth[:,None]*TANGENTS[::-1]-.7)
        field=np.sign(off)*np.maximum(0.,abs(off)-bounds)
        den=planes@axis
        den=np.where(abs(den)<.08,np.where(den>=0.,.08,-.08),den)
        coil=np.clip(np.sum((origin-(offsets@f.T+h))*planes,axis=1)/den,-60.,140.)
        return np.r_[field.ravel(),np.maximum(0.,FOCUS_MM[0]+.8-depth),np.maximum(0.,depth-FOCUS_MM[1]+.8),
                     np.maximum(0.,4.1-gap),np.maximum(0.,gap-26.9),47.*np.maximum(0.,COSINE+.015-align),
                     1.3*np.maximum(0.,STANDOFF_MM[0]+1.1-coil),1.3*np.maximum(0.,coil-STANDOFF_MM[1]+1.1),
                     .065*off.mean(axis=0),.055*(gap.mean()-16.),clearance_loss(h,f)]
    return residual


def run(args):
    scene=Wing(args.cad);ports=gates(scene,args.ports)
    for label,p in ports.items():p.label=label
    routes=donors(args.work);known={r["target_id"] for r in routes.values()}
    knots=[]
    for h,r in routes.items():
        for ei,e in enumerate(r["steering"]):
            knots.extend((h,ei,ki,k["nodes_mm"][-1],k["head_frame"]) for ki,k in enumerate(e["knots"]) if ki>0)
    p=np.asarray([v[3] for v in knots]);f=np.asarray([v[4] for v in knots]);native={t["id"]:t for t in scene.records}
    args.out.mkdir(parents=True,exist_ok=True)
    for ident in args.only:
        output=args.out/(ident+".json")
        if ident in known or output.exists():continue
        target=native[ident];delta=np.asarray(target["center_mm"])-p;local=np.einsum("ni,nij->nj",delta,f)
        incidence=-(f[:,:,0]@target["normal"])
        crude=np.linalg.norm(local-[82.,0.,0.],axis=1)+65.*np.maximum(0.,COSINE+.015-incidence)
        if args.revisit:
            previous=json.loads((args.revisit/(ident+".json")).read_text())
            offered={(v["source"],v["phase"],v["knot"]) for v in previous["attempts"]}
            region=[i for i,(h,ei,ki,_,_) in enumerate(knots) if (routes[h]["target_id"],ei,ki) in offered]
        else:
            region=[i for i in np.argsort(crude) if crude[i]<95.][:550]
        shortlist=[];used=set()
        for i in region:
            h,ei,ki,_,_=knots[i];key=tuple(np.round(p[i]/4.))+tuple(np.round(f[i,:,0]*12.))
            if key in used:continue
            used.add(key);gate=ports[routes[h]["entry_label"]]
            if not gate.keeps_inboard(p[i],f[i]):continue
            loss=np.linalg.norm(make_residual(scene,gate.probe,target,p[i],f[i])(p[i],f[i]))
            shortlist.append((float(loss),int(i)))
        trials=[];flags=Counter();result=None;seen=Counter();until=time.monotonic()+args.per_target
        for loss,i in sorted(shortlist):
            h,ei,ki,_,_=knots[i];r=routes[h];gate=ports[r["entry_label"]]
            if seen[h]>=2:continue
            seen[h]+=1
            truncated=[*r["steering"][:ei],{**r["steering"][ei],"knots":r["steering"][ei]["knots"][:ki+1]}]
            source={**r,"support_mm":support(r).tolist(),"steering":truncated}
            def save_hold(state,hold):
                name=ident+"_"+gate.label+"_"+r["target_id"]+"_"+str(ei)+"_"+str(ki)
                np.savez_compressed(args.out/(name+".npz"),**state)
                save(args.out/(name+".json"),dict(id=ident,port=gate.label,source_offer=dict(donor=r["target_id"],edge=ei,knot=ki),
                                                  accepted=True,hold=hold,checks={"native_window_accepted":1}))
            try:result=follow(scene,gate,target,source,len(truncated),(p[i],f[i]),0.,True,args.steps,flags,
                              native_window=True,repair=args.repair,on_capture=save_hold,clearance_aware=args.clearance_aware)
            except FAILURES as err:reason=str(err);flags[reason]+=1
            else:result["study"]="native_window_and_nine_plane_servo";reason="complete"
            trials.append(dict(source=r["target_id"],port=gate.label,phase=ei,knot=ki,initial_residual=float(loss),status=reason))
            save(args.out/(ident+".progress.json"),dict(id=ident,port=gate.label,attempts=trials,checks=flags))
            if result or len(trials)>=args.starts or time.monotonic()>=until:break
        if result:save(args.out/(ident+".receipt.json.gz"),[result])
        lots={t["port"] for t in trials}
        save(output,dict(id=ident,port=next(iter(lots)) if len(lots)==1 else None,window_starts=len(shortlist),
                         attempts=trials,completed=bool(result),checks=flags))
        print(ident,len(shortlist),len(trials),"route" if result else "open",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("cad","ports","work","out"):p.add_argument(key,type=Path)
    p.add_argument("--only",nargs="+",required=True);p.add_argument("--steps",type=int,default=12)
    p.add_argument("--starts",type=int,default=4);p.add_argument("--per-target",type=int,default=340)
    p.add_argument("--revisit",type=Path,help="Reuse the recorded donor knots of an earlier native-window case.")
    p.add_argument("--repair",action="store_true",help="Recheck midpoint winch and axial waypoints on unresolved sweeps.")
    p.add_argument("--clearance-aware",action="store_true",help="Penalize nearby CAD surfaces and seek additional probe reserve before the exposure.")
    run(p.parse_args())
