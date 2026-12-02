"""Withdraw a loaded snake through the real throat by steering the section that is currently crossing it."""
import argparse
from collections import Counter
from pathlib import Path
import json
import time

import numpy as np
from scipy.linalg import solve as solve_linear
from scipy.optimize import lsq_linear

from port_study import Wing,NativeClearance,digest,gates,save
from active_motion import Rejected,Transitions
from aperture_motion import corners
from control_turn import correct
from place_routes import FAILURES
from publish_replay import timeline
from rod_catalog import HEAD_COM_MM
from solve_routes import angles_of,encode_edge,recheck_reverse,register
from steer_from_hold import Placement,placements
from throat_gravity import path_geometry
from transfer_routes import entering_with_pose


def crossing(nodes,normal,at,center):
    d=nodes@normal-at
    candidates=np.flatnonzero(d[:-1]*d[1:]<=0.)
    if len(candidates):
        frac=-d[candidates]/np.where(abs(d[candidates+1]-d[candidates])>1e-9,d[candidates+1]-d[candidates],1.)
        pts=nodes[candidates]+frac[:,None]*(nodes[candidates+1]-nodes[candidates])
        return pts[np.argmin(np.linalg.norm(pts-center,axis=1))],1.
    nearest=np.argmin(abs(d))
    return nodes[nearest],max(0.,1.-abs(d[nearest])/36.)


def sampled_body_and_head(plant,z,base,root,gate):
    local,frame=path_geometry(plant,z)
    world=root+local[1:]@base.T
    cube=corners(gate.probe,world[-1],base@frame)
    mid=.5*(world[1:]+world[:-1])
    points=np.vstack((world,mid,cube))
    lower=np.r_[np.full(len(world)+len(mid),31.5+0.5+5.),np.full(len(cube),5.5)]
    return points,lower


def obstacle_field(wing,plant,z,base,root,gate):
    world,lower=sampled_body_and_head(plant,z,base,root,gate)
    distances=wing.point_gap(world)
    ranks=np.argsort(distances-lower)[:10]
    active=ranks[distances[ranks]-lower[ranks]<35.]
    points=world[active];delta=.35*np.eye(3)
    gradients=np.column_stack([(wing.point_gap(points+shift)-wing.point_gap(points-shift))/.7 for shift in delta]) if len(points) else np.empty((0,3))
    def residual(state):
        node,_=sampled_body_and_head(plant,state,base,root,gate)
        predicted=distances[active]+np.sum((node[active]-points)*gradients,axis=1)
        return 2.5*np.maximum(0.,lower[active]+6.-predicted)
    return residual


def penalty(plant,z,base,root,axis,gate,target,anticipate,branch,straighten=False,corridor=None):
    local,f=path_geometry(plant,z);n=root+local[1:]@base.T;frame=base@f
    inner=gate.inner_rims[-1];normal=inner.normal;uv=inner.basis[:,1:]
    center=inner.center@inner.basis.T if corridor is None else corridor
    forward=-normal
    values=[]
    for advance,weight in ((0.,1.),(anticipate,.70),(-7.5,.8),(2.*anticipate,.25)):
        # Point on the straight fixture axis at this station.
        station=center+advance*axis; point,w=crossing(n,normal,station@normal,station)
        values.extend(weight*w*((point-station)@uv))
    tip=n[-1]; cap=np.array(target["center_mm"]);face=np.asarray(target["normal"])
    box=corners(gate.probe,tip,frame)
    face_gap=(box-cap)@face
    values.append(1.1*max(0.,22.-face_gap.min()))
    near=float(np.clip(1.-abs((tip-center)@normal)/165.,0.,1.))
    mid=tip+33.*frame[:,0]
    line=mid-np.dot(mid-center,axis)*axis-center
    values.extend(near*.6*line@uv)
    values.extend(near*22.*(frame[:,0]-axis))
    # Permit alternate early straightening/counter-bend timing during withdrawal.
    values.extend(.035*(1.+branch)*((n[-1]-root)-axis*((n[-1]-root)@axis)))
    if straighten:
        segments=np.diff(n,axis=0)
        tangents=segments/np.maximum(np.linalg.norm(segments,axis=1,keepdims=True),1e-9)
        mids=.5*(n[:-1]+n[1:])
        weight=np.clip(1.-abs((mids-center)@normal)/220.,0.,1.)
        values.extend((21.*weight[:,None]*(tangents-axis)).ravel())
        values.extend(13.*near*(frame[:,0]-axis))
    return np.asarray(values)


def controlled(wing,gate,target,model,b,guard,idx,oldroot,newroot,anticipate,branch,flags,obstacles,straighten=False,corridor=None):
    _,s=model.get(idx,idx,0.);plant=model.plant
    z=s.z.copy();force=s.force.copy();axis=b[:,0];angles=angles_of(b)
    field=obstacle_field(wing,plant,z,b,newroot,gate) if obstacles else None
    def objective(q):
        basic=penalty(plant,q,b,newroot,axis,gate,target,anticipate,branch,straighten,corridor)
        return np.r_[basic,field(q)] if field is not None else basic
    for _ in range(5):
        val=objective(z)
        H=plant.hessian(z,force.reshape(3,4))
        response=solve_linear(H,-plant.control_jacobian(z).T,assume_a="sym")
        eps=.006
        J=np.column_stack([(objective(z+eps*d)-objective(z-eps*d))/(2.*eps) for d in response.T])
        delta=lsq_linear(np.vstack((J,.32*np.eye(12))),np.r_[-val,np.zeros(12)],
                         bounds=(np.maximum(-2.8,2.505-force),np.minimum(2.8,29.985-force)),method="bvls",tol=1e-8).x
        improved=False
        for mult in (1.,.5,.22):
            F=force+mult*delta
            guess=correct(plant,z+response@(mult*delta),F,H)
            if guess is None:continue
            gapcost=np.linalg.norm(objective(guess))
            if gapcost>=np.linalg.norm(val)-.015:continue
            z,force=guess,F;improved=True
            try:
                cmd=model.winch.drive.inverse(z,force.reshape(3,4))
                stiffness=model.winch.drive.stability(z,cmd,force.reshape(3,4))
                nxt=register(model,angles,z,cmd,stiffness)
                _,pose=model.get(nxt,nxt,0.)
                margins=guard.static(wing,newroot+pose.nodes@b.T,b@pose.frames[-1])
                if min(margins[:2])<=5.25:raise Rejected("endpoint_sweep_reserve")
                e=model.certify(wing,nxt,idx,b,newroot,oldroot,fine=True)
                recheck_reverse(wing,model,b,nxt,idx,[("steer_and_feed",e)])
                return nxt,e
            except FAILURES as err:flags["steer_"+str(err)]+=1
            break
        if not improved:break
    raise Rejected("no_bounded_throat_steer")


def solve(wing,gate,target,state,pl,flags,log,checkpoint,limit,obstacles,steer_first,follow_crossing=False):
    b,root,guard=pl.base,pl.root,pl.guard;axis=b[:,0];angle=angles_of(b)
    blank={k:[] for k in ("z","rest","stiffness","pitch","roll")};blank["com_mm"]=HEAD_COM_MM
    model=Transitions(blank,pose_clearance=guard.static,feed_clearance=guard.feed)
    cap=register(model,angle,state["z"],state["rest"].reshape(3,4)/1000.,state["stiffness"].item())
    ix=cap;d=0.;arcs=[];depths=[0.];zero_steps=0
    _,last=model.get(cap,cap,0.)
    corridor=None
    if follow_crossing:
        inner=gate.inner_rims[-1]
        center=inner.center@inner.basis.T
        body=root+last.nodes@b.T
        axis_hit=root+axis*((center-root)@inner.normal)/(axis@inner.normal)
        current,weight=crossing(body,inner.normal,inner.x,axis_hit)
        # Begin at the actual inboard crossing when one exists. Smoothly blend
        # toward the fixture line so the narrower rear shaft can follow.
        corridor=.75*current+.25*axis_hit if weight==1. else axis_hit
    for j in range(85):
        if time.monotonic()>limit:raise TimeoutError("target_time_limit")
        if arcs:
            try:entry=entering_with_pose(wing,gate,guard,model,ix,b,root+d*axis)
            except FAILURES as err:flags["full_exterior_stroke_"+str(err)]+=1
            else:
                _,first=model.get(ix,ix,0.)
                turn=np.degrees(np.arccos(np.clip(first.frames[-1,:,0]@last.frames[-1,:,0],-1.,1.)))
                if np.max(abs(first.rest-last.rest))>1e-3:
                    route=dict(target_id=target["id"],capture_owner=target["owner"],area=target["area"],entry_label=gate.label,
                               root_frame=b.tolist(),pose_angles_deg=angle,support_mm=guard.support.tolist(),coil_mm=pl.coil.tolist(),
                               active_axis_turn_deg=float(turn),active_tip_displacement_mm=float(np.linalg.norm(first.nodes[-1]-last.nodes[-1])),
                               feed_assist_mm=float(np.abs(np.diff(depths)).sum()),root_depths_mm=list(reversed(depths)),
                               geometry_scope="Three native panels; moving throat station and exact fixed-winch loads",
                               entry=encode_edge(entry,b),steering=[dict(phase="steer_and_feed",**encode_edge(e,b)) for e in reversed(arcs)])
                    timeline(wing,gate.probe,route,gate)
                    return dict(study="force_steered_round_throat",trace_sha256=digest(route),trace=route)
        oldroot=root+d*axis;advanced=False
        if steer_first and (j<3 or j%3==0) and zero_steps<2:
            for length in (0.,6.,12.):
                try:newix,e=controlled(wing,gate,target,model,b,guard,ix,oldroot,oldroot-length*axis,60.,1.,flags,obstacles,True,corridor)
                except FAILURES as err:flags["proactive_"+str(err)]+=1;continue
                advanced=True;step=length;flags["prewithdrawal_steering_steps"]+=1;break
        # Retract immediately when a complete fixed-shape sweep satisfies all solid/rim checks.
        for length in (50.,30.,16.,8.,4.):
            if advanced:break
            nr=oldroot-length*axis
            try:e=model.certify(wing,ix,ix,b,nr,oldroot,fine=True)
            except FAILURES as err:flags["withdraw_"+str(err)]+=1;continue
            advanced=True;newix=ix;step=length;break
        if not advanced:
            for length,lead,branch in ((14.,35.,0.),(7.,45.,1.),(0.,50.,1.),(3.,20.,0.)):
                if length==0. and zero_steps>=3:continue
                try:newix,e=controlled(wing,gate,target,model,b,guard,ix,oldroot,oldroot-length*axis,lead,branch,flags,obstacles,steer_first,corridor)
                except FAILURES as err:flags[str(err)]+=1;continue
                advanced=True;step=length;break
        if not advanced:raise Rejected("withdrawal_frontier_stalled")
        zero_steps=zero_steps+1 if step==0. else 0
        arcs.append(e);ix=newix;d-=step;depths.append(d)
        log.append(dict(withdrawn_mm=-d,active=newix!=cap,interval_knots=len(e.pieces),lower_gaps_mm=list(e.lower_gaps)))
        save(checkpoint,dict(id=target["id"],port=gate.label,checks=flags,progress=log))
    raise Rejected("withdrawal_layer_budget")


def run(a):
    scene=Wing(a.cad);ports=gates(scene,a.ports)
    for label,g in ports.items():g.label=label
    targets={r["id"]:r for r in scene.records};a.out.mkdir(parents=True,exist_ok=True)
    files=sorted(a.loaded.glob("*.npz"))
    if a.only:files.sort(key=lambda f:a.only.index(f.name.split("_")[0]) if f.name.split("_")[0] in a.only else len(a.only))
    for f in files:
        item=json.loads(f.with_suffix(".json").read_text());h=item["hold"];name=item["id"];gate=ports[item["port"]]
        if a.only and name not in a.only:continue
        output=a.out/(f.stem+".json");receipt=a.out/(name+".receipt.json.gz")
        if output.exists() or receipt.exists():continue
        with np.load(f) as file:state=dict(file)
        flags=Counter();b=np.array(h["root_frame"]);axis=b[:,0];root=np.array(h["head_mm"])-b@state["nodes"][-1]
        original=Placement(min(h["gaps_mm"]),b,root,np.array(h["coil_mm"]),NativeClearance(gate,axis,root-1020.*axis))
        target=targets[name];alternates=placements(scene,gate,target,h,state,flags,7)
        rim=gate.inner_rims[-1];center=rim.center@rim.basis.T
        def miss(pl):
            axis=pl.base[:,0]
            hit=pl.root+axis*((center-pl.root)@rim.normal)/(axis@rim.normal)
            return np.linalg.norm(hit-center)
        options=[original]
        for option in sorted(alternates,key=miss):
            if len(options)>a.positions:break
            if any(np.linalg.norm(option.root-v.root)<1. and np.max(abs(option.base-v.base))<.004 for v in options):continue
            options.append(option)
        result=None;all_trials=[]
        for pl in options:
            log=[];limit=time.monotonic()+a.per_setup
            try:result=solve(scene,gate,target,state,pl,flags,log,a.out/(f.stem+".progress.json"),limit,a.obstacle_aware,a.steer_first,a.follow_hold_crossing)
            except (*FAILURES,TimeoutError) as err:flags[str(err)]+=1
            all_trials.append(dict(axis_offset_mm=miss(pl),root_mm=pl.root.tolist(),root_frame=pl.base.tolist(),withdrawal=log))
            if result:save(receipt,[result]);break
        mode="loaded-pose crossing" if a.follow_hold_crossing else "opening centre"
        save(output,dict(id=name,port=gate.label,drive="moving throat station",corridor=mode,completed=bool(result),attempts=all_trials,checks=flags))
        print(name,gate.label,"route" if result else "open",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","loaded","out"):p.add_argument(k,type=Path)
    p.add_argument("--only",nargs="+");p.add_argument("--positions",type=int,default=2);p.add_argument("--per-setup",type=int,default=1050)
    p.add_argument("--obstacle-aware",action="store_true")
    p.add_argument("--follow-hold-crossing",action="store_true",help="Track the loaded pose's offset intersection at a broad opening.")
    p.add_argument("--steer-first",action="store_true")
    run(p.parse_args())
