"""Move from an already connected inboard pose toward a neighbouring CAD fastener using 12 tendon forces."""
import argparse
from collections import Counter
from pathlib import Path
import json
import time

import numpy as np
from scipy.linalg import solve
from scipy.optimize import lsq_linear

from port_study import Wing, NativeClearance, digest, gates, get_baseline, read_gz, save
from active_motion import Rejected, Transitions
from aim_windows import optical
from control_turn import correct
from place_routes import FAILURES, preload
from publish_replay import timeline
from rod_catalog import HEAD_COM_MM, equilibrium
from solve_routes import angles_of, encode_edge, recheck_reverse, register
from transfer_routes import entering_with_pose


def kinematic(plant,z,b,root):
    _,_,shape=plant.base.evaluate(z,detail=True)
    p=root+b@(1000.*shape["points"][-1]+[20.,0.,0.])
    return p,b@shape["frames"][-1]


def feature(plant,z,b,root):
    p,f=kinematic(plant,z,b,root)
    # Roll is free in the main task; a low secondary term retains the rectangular probe orientation.
    return np.r_[p,52.*f[:,0],5.*f[:,1]]


def models(gate,source,knots):
    b=np.array(source["root_frame"]);axis=b[:,0]
    final=np.array(source["steering"][-1]["knots"][-1]["root_mm"])
    support=np.asarray(source.get("support_mm",final-1020.*axis))
    guard=NativeClearance(gate,axis,support)
    blank={name:[] for name in ("z","rest","stiffness","pitch","roll")};blank["com_mm"]=HEAD_COM_MM
    model=Transitions(blank,pose_clearance=guard.static,feed_clearance=guard.feed)
    k=knots[-1]
    idx=register(model,angles_of(b),np.array(k["z"]),np.array(k["commands_mm"]).reshape(3,4)/1000.,k["scaled_tangent"])
    model.get(idx,idx,0.)
    return model,idx,b,guard


def certified_parts(wing,model,basis,a,b,start,end,flags,allow_repair,depth=0):
    try:
        e=model.certify(wing,a,b,basis,start,end,fine=True)
        recheck_reverse(wing,model,basis,a,b,[("steer_and_feed",e)])
        return [e]
    except FAILURES as err:
        if not allow_repair or depth>=2 or a==b:raise
        flags["direct_interval_"+str(err)]+=1
    key,mid=model.get(a,b,.5)
    tangent=model.check_tangent(key,mid)
    middle=register(model,angles_of(basis),mid.z,mid.rest.reshape(3,4)/1000.,tangent)
    centre=(np.asarray(start)+end)/2.
    for shift in (0.,-1.5,1.5,-3.5,3.5,-6.,6.):
        location=centre+shift*basis[:,0]
        try:
            gaps=model.pose_clearance(wing,location+mid.nodes@basis.T,basis@mid.frames[-1])
            if min(gaps[:2])<=5.25:continue
            # Try each pair of conservative half-sweeps before adding more independent waypoints.
            first=certified_parts(wing,model,basis,a,middle,start,location,flags,False)
            last=certified_parts(wing,model,basis,middle,b,location,end,flags,False)
        except FAILURES as err:flags["waypoint_"+str(err)]+=1;continue
        flags["repaired_interval"]+=1
        return first+last
    if depth==0:
        for shift in (-2.,2.,0.):
            location=centre+shift*basis[:,0]
            try:
                first=certified_parts(wing,model,basis,a,middle,start,location,flags,True,1)
                last=certified_parts(wing,model,basis,middle,b,location,end,flags,True,1)
            except FAILURES as err:flags["quarter_interval_"+str(err)]+=1;continue
            flags["repaired_two_level_interval"]+=1
            return first+last
    raise Rejected("bounded_midpoint_repair_open")


def prefix(wing,gate,source,until,guard,model,b,repair=False,flags=None):
    phase=[source["entry"],*source["steering"][:until]];known={}
    def put(k):
        sig=tuple(k["z"]),tuple(k["commands_mm"])
        if sig not in known:known[sig]=register(model,angles_of(b),np.array(k["z"]),np.array(k["commands_mm"]).reshape(3,4)/1000.,k["scaled_tangent"])
        return known[sig],np.array(k["root_mm"])
    entry_k=phase[0]["knots"]
    if len(entry_k)!=2 or entry_k[0]["z"]!=entry_k[-1]["z"]:raise Rejected("requires_fixed_entry")
    start,r=put(entry_k[-1])
    e=entering_with_pose(wing,gate,guard,model,start,b,r)
    arcs=[]
    for old in phase[1:]:
        i,r0=put(old["knots"][0]);j,r1=put(old["knots"][-1])
        preload(model,angles_of(b),b,old,i,j)
        for edge in certified_parts(wing,model,b,i,j,r0,r1,flags,repair):
            arcs.append(dict(phase=old["phase"],**encode_edge(edge,b)))
    return encode_edge(e,b),arcs


def follow(wing,gate,target,src,stage,goal,degrees,allow_feed,steps,flags,aperture_objective=None,setback_mm=0.,native_window=False,repair=False,on_capture=None,clearance_aware=False):
    edges=[src["entry"],*src["steering"]]
    initial=edges[stage]["knots"][-1]
    model,idx,b,guard=models(gate,src,[initial])
    root=np.array(initial["root_mm"]);axis=b[:,0];plant=model.plant
    z=np.array(initial["z"]);f=np.array(initial["tensions_N"])
    angles=angles_of(b);command=model.winch.drive
    path=[];dep=0.;coil=None
    gpos,gframe=goal
    desired=np.r_[gpos,52.*gframe[:,0],5.*gframe[:,1]]
    observe=feature
    if aperture_objective is not None:
        from aim_windows import COSINE
        center=np.asarray(target["center_mm"]);normal=np.asarray(target["normal"])
        aim=np.asarray(aperture_objective)
        def sensor_error(body,state,base,origin):
            p,cam=kinematic(body,state,base,origin)
            local=cam.T@(center-p)
            alignment=-cam[:,0]@normal
            # The controller is free to roll and to choose any permitted angle of incidence.
            return np.r_[local-aim,65.*max(0.,COSINE+.035-alignment)]
        observe=sensor_error;desired=np.zeros(4)
    if native_window:
        from native_window_servo import make_residual
        head,frame=kinematic(plant,z,b,root)
        losses=make_residual(wing,gate.probe,target,head,frame,clearance_aware)
        def sensor_window(body,state,base,origin):
            return losses(*kinematic(body,state,base,origin))
        observe=sensor_window
        desired=np.zeros_like(losses(head,frame))
    tasks=[]
    if setback_mm>0:
        p0,frame0=kinematic(plant,z,b,root)
        # Back away from the presently viewed surface before traversing to the next fastener.
        back=p0-setback_mm*frame0[:,0]
        tasks=[(feature,np.r_[back,52.*frame0[:,0],5.*frame0[:,1]],4.5),
               (sensor_error,np.r_[setback_mm,0.,0.,0.],7.5)]
    tasks.append((observe,desired,0.))
    current_task=0
    for counter in range(steps+(10 if setback_mm else 0)):
        observe,desired,tolerance=tasks[current_task]
        current=observe(plant,z,b,root);err=desired-current
        if tolerance and np.linalg.norm(err)<tolerance:
            flags["setback_waypoints_reached"]+=1;current_task+=1;continue
        H=plant.hessian(z,f.reshape(3,4))
        D=solve(H,-plant.control_jacobian(z).T,assume_a="sym");eps=.004
        jac=np.column_stack([(observe(plant,z+eps*d,b,root)-observe(plant,z-eps*d,b,root))/(2.*eps) for d in D.T])
        variables=12+int(allow_feed)
        if allow_feed:
            feed_gradient=(observe(plant,z,b,root+eps*axis)-observe(plant,z,b,root-eps*axis))/(2.*eps)
            jac=np.column_stack((jac,feed_gradient))
        lo=np.maximum(-3.2,2.505-f);hi=np.minimum(3.2,29.992-f)
        if allow_feed:
            lo=np.r_[lo,max(-6.,-70.-dep)];hi=np.r_[hi,min(6.,60.-dep)]
        # Bound solved changes in simultaneous force and feed; retain a soft preference for body motion.
        penalty=np.r_[np.full(12,.22),.62][:variables]
        mat=np.vstack((jac,np.diag(penalty)))
        step=lsq_linear(mat,np.r_[err,np.zeros(variables)],bounds=(lo,hi),method="bvls",tol=2e-8).x
        advanced=False
        for alpha in (1.,.55,.29,.14):
            nextf=f+alpha*step[:12]; d=alpha*step[12] if allow_feed else 0.
            nr=root+d*axis
            try:
                nz=correct(plant,z+alpha*(D@step[:12]),nextf,H)
                if nz is None:raise Rejected("winch_force_stationarity")
                newfeat=observe(plant,nz,b,nr)
                if np.linalg.norm(desired-newfeat)>=np.linalg.norm(err)-.01:raise Rejected("no_improving_step")
                rest=command.inverse(nz,nextf.reshape(3,4))
                full,reason=equilibrium(plant,nz,rest)
                if full is None:raise Rejected(reason)
                nxt=register(model,angles,full["z"],full["rest"].reshape(3,4)/1000.,full["stiffness"])
                _,s=model.get(nxt,nxt,0.);head=nr+b@s.nodes[-1];frame=b@s.frames[-1]
                gaps=guard.static(wing,nr+s.nodes@b.T,frame)
                if min(gaps[:2])<=5.25:raise Rejected("motion_reserve_at_endpoint")
                # Delayed exact edge checking allows failed optical objectives to stop cheaply.
                path.append((idx,nxt,root,nr))
            except FAILURES as e:
                flags[str(e)]+=1;continue
            idx=nxt;root=nr;dep+=d;z=full["z"];f=full["tension"];advanced=True
            good,win=optical(wing,gate.probe,target["owner"],head[None],frame[None],flags)
            if len(good) and gate.keeps_inboard(head,frame):
                if not clearance_aware or gaps[1]>=5.8:coil=win[0]
                else:flags["seeking_additional_probe_reserve"]+=1
            break
        if not advanced:raise Rejected("stalled_directional_path")
        if coil is not None:break
    if coil is None:raise Rejected("inboard_optical_goal_open")
    if on_capture is not None:
        angle=float(np.degrees(np.arccos(np.clip(axis@frame[:,0],-1.,1.))))
        on_capture(full,dict(id=target["id"],root_frame=b.tolist(),head_mm=head.tolist(),coil_mm=coil.tolist(),
                             gaps_mm=list(gaps),support_mm=guard.support.tolist(),bend_deg=angle))
    newly=[]
    for prev,nxt,r0,r1 in path:
        for edge in certified_parts(wing,model,b,prev,nxt,r0,r1,flags,repair):
            newly.append(dict(phase="neighbor_steer",**encode_edge(edge,b)))
    entry,arcs=prefix(wing,gate,src,stage,guard,model,b,repair,flags)
    arcs.extend(newly)
    parked=entry["knots"][-1];final=arcs[-1]["knots"][-1]
    turn=np.degrees(np.arccos(np.clip(np.array(parked["head_frame"])[:,0]@np.array(final["head_frame"])[:,0],-1.,1.)))
    pa=np.array(parked["nodes_mm"][-1])-parked["root_mm"];pb=np.array(final["nodes_mm"][-1])-final["root_mm"]
    travel=sum(np.linalg.norm(np.subtract(e["knots"][-1]["root_mm"],e["knots"][0]["root_mm"])) for e in arcs)
    route=dict(target_id=target["id"],area=target["area"],capture_owner=target["owner"],entry_label=gate.label,
               root_frame=b.tolist(),pose_angles_deg=angles,support_mm=guard.support.tolist(),coil_mm=coil.tolist(),
               source_anchor_id=src["target_id"],source_anchor_phase=stage,active_axis_turn_deg=float(turn),
               active_tip_displacement_mm=float(np.linalg.norm(pb-pa)),feed_assist_mm=float(travel),
               geometry_scope="Three source panels; connected inboard neighbour acquisition",
               entry=entry,steering=arcs)
    timeline(wing,gate.probe,route,gate)
    return dict(study="inboard_neighbor_controller",trace_sha256=digest(route),trace=route)


def run(a):
    scene=Wing(a.cad);ports=gates(scene,a.ports)
    for k,g in ports.items():g.label=k
    _,routes=get_baseline()
    for file in a.extra or []:
        for v in read_gz(file):routes[v["trace"]["target_id"]]=v["trace"]
    windows={r["id"]:r["poses"] for r in read_gz(a.windows)}
    targets=[t for t in scene.records if t["id"] not in routes and (not a.only or t["id"] in a.only)]
    a.out.mkdir(parents=True,exist_ok=True)
    def offers(target):
        keys=[]
        for orig,src in routes.items():
            start=scene.records[src["capture_owner"]];sensor=np.array(target["center_mm"])
            final=src["steering"][-1]["knots"][-1]
            delta=sensor-np.asarray(start["center_mm"])
            homolog=(np.array(final["nodes_mm"][-1])+delta,np.array(final["head_frame"]))
            goals=[homolog,*[(np.asarray(w["head_mm"]),np.asarray(w["frame"])) for w in windows[target["id"]]]]
            for index,e in enumerate([src["entry"],*src["steering"]]):
                tip=e["knots"][-1];pos=tip["nodes_mm"][-1];frame=np.array(tip["head_frame"])
                for j,(p,f) in enumerate(goals):
                    score=np.linalg.norm(p-pos)+55.*np.linalg.norm(f[:,0]-frame[:,0])
                    if score < a.radius:
                        keys.append((float(score),orig,index,j,(p,f)))
        selected=[];seen=set()
        for k in sorted(keys,key=lambda v:v[0]):
            signature=(k[1],k[2])
            if signature not in seen:selected.append(k);seen.add(signature)
            if len(selected)>=a.anchors:break
        return selected
    queue=[(t,offers(t)) for t in targets]
    queue.sort(key=lambda x:x[1][0][0] if x[1] else 1e9)
    for target,candidates in queue:
        name=target["id"];status=a.out/(name+".json")
        if status.exists():continue
        flags=Counter();audit=[];item=None
        for score,origin,index,gid,goal in candidates:
            src=routes[origin];gate=ports[src["entry_label"]]
            for assist in (False,True):
                try:item=follow(scene,gate,target,src,index,goal,gid,assist,a.steps,flags)
                except FAILURES as e: reason=str(e);flags[reason]+=1
                else:reason="complete"
                audit.append(dict(source=origin,port=gate.label,stage=index,goal_index=gid,goal_distance_score=score,axial_feed=assist,status=reason))
                save(a.out/(name+".progress.json"),dict(id=name,checks=flags,attempts=audit))
                if item:break
            if item:break
        if item:save(a.out/(name+".receipt.json.gz"),[item])
        save(status,dict(id=name,checks=flags,attempts=audit,whole_route=bool(item)))
        print(name,len(audit),"route" if item else "open",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","windows","out"):p.add_argument(k,type=Path)
    p.add_argument("--only",nargs="+");p.add_argument("--extra",type=Path,nargs="+")
    p.add_argument("--anchors",type=int,default=2);p.add_argument("--steps",type=int,default=10)
    p.add_argument("--radius",type=float,default=150.)
    run(p.parse_args())
