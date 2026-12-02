"""Search in both directions from a 500 g capture hold and a fully exterior snake."""
import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import time

import numpy as np
from scipy.stats import qmc

from port_study import Wing, NativeClearance, digest, gates, save
from active_motion import Rejected, Transitions
from aim_windows import optical
from native_clearance import BODY_RADIUS_MM, REAR_RADIUS_MM, centerline_segments, for_rims
from aperture_motion import corners
from place_routes import FAILURES
from publish_replay import timeline
from rod_catalog import HEAD_COM_MM, yaw_matrix
from solve_routes import angles_of, alternate, encode_edge, register, recheck_reverse
from thread_turn import waypoint
from transfer_routes import entering_with_pose


@dataclass
class Placement:
    score: float
    base: np.ndarray
    root: np.ndarray
    coil: np.ndarray
    guard: NativeClearance


def placements(wing,gate,target,hold,state,flags,power):
    origin=np.asarray(target["center_mm"]); old=np.array(hold["root_frame"])
    frame=old@state["frames"][-1];head=np.array(hold["head_mm"])
    draws=qmc.Sobol(4,scramble=True,seed=target["owner"]+715).random_base2(power)
    draws=np.vstack((np.zeros((1,4)),(draws*2.-1.)*[22.,10.,9.,11.]))
    rot=np.array([yaw_matrix(v) for v in draws[:,0]])
    frames=rot@frame; bases=rot@old
    heads=origin+rot@(head-origin)+np.einsum("nij,nj->ni",frames,draws[:,1:])
    ok,coils=optical(wing,gate.probe,target["owner"],heads,frames,flags)
    accepted=[]
    for i,coil in zip(ok,coils,strict=True):
        base=bases[i];axis=base[:,0];root=heads[i]-base@state["nodes"][-1]
        if axis@gate.normal>=-.01 or not gate.keeps_inboard(heads[i],frames[i]):continue
        support=root-1020.*axis
        if support@gate.normal<=gate.x+5.: continue
        guard=NativeClearance(gate,axis,support)
        try:
            nodes=root+state["nodes"]@base.T
            margins=guard.static(wing,nodes,frames[i])
            if min(margins)<=5.25 or margins[2]<=5.0:
                flags["insufficient_endpoint_sweep_reserve"]+=1
                continue
        except FAILURES as err:
            flags["capture_"+str(err)]+=1
            continue
        # Prefer usable clearance of the illuminated head; include a small body/throat tie-breaker.
        score=min(margins)+.07*min(margins[0],24.)+.025*min(margins[2],20.)
        accepted.append(Placement(float(score),base,root,coil,guard))
    flags["qualified_loaded_windows"]+=len(accepted)
    accepted.sort(key=lambda p:-p.score)
    diverse=[]
    for s in accepted:
        if all(np.linalg.norm(s.root-p.root)>3. or np.linalg.norm(s.base-p.base)>.06 for p in diverse):
            diverse.append(s)
    return diverse


def control_families(model,angles,cap,flags,full):
    # Terminal eccentricity can require an S-shaped approach. Actuate proximal and
    # distal bundles in opposite directions as well as the standard same-sense tendon drive.
    yield from generate_controls(model,angles,cap,flags,full)


def generate_controls(model,angles,cap,flags,full):
    _,pose=model.get(cap,cap,0.)
    accepted=[]
    for amt in (5.,12.,2.,22.) if full else (7.,2.5):
        for direction in range(0,360,45 if full else 90):
            modes=(0,1,2) if full and amt>=5. else (0,)
            for mode in modes:
                try:
                    if mode==0:
                        ix=alternate(model,angles,cap,direction,amt)
                    else:
                        d=np.radians(direction)
                        driver=np.array([np.cos(d),np.sin(d),-np.cos(d),-np.sin(d)])
                        profile=np.array([1.,-.42,-.75]) if mode==1 else np.array([-.15,1.,-.25])
                        cmd=(pose.rest.reshape(3,4)+profile[:,None]*driver*amt)/1000.
                        z=pose.z
                        for k in range(5):
                            z,_,_=model.winch.solve(z,cmd)
                            forces=model.winch.drive.force(z,cmd)
                            if forces.min()>=2.505 and forces.max()<=29.99:break
                            cmd=model.winch.drive.inverse(z,np.clip(forces,2.85,29.5))
                        stiffness=model.winch.drive.stability(z,cmd,forces)
                        ix=register(model,angles,z,cmd,stiffness)
                    _,park=model.get(ix,ix,0.)
                    disp=np.linalg.norm(park.nodes[-1]-pose.nodes[-1])
                    if disp<1. or any(np.linalg.norm(park.nodes[-1]-p)<1. for p in accepted):continue
                    accepted.append(park.nodes[-1])
                    yield ix
                except FAILURES as err:
                    flags["control_"+str(err)]+=1


def check_edge(wing,model,base,a,b,root0,root1,flags):
    for u in (.5,.25,.75):
        _,s=model.get(a,b,u)
        loc=(1.-u)*root0+u*root1
        margins=model.pose_clearance(wing,loc+s.nodes@base.T,base@s.frames[-1])
        if min(margins)<5.:
            raise Rejected("midpoint_guard")
    edge=model.certify(wing,a,b,base,root0,root1,fine=True)
    recheck_reverse(wing,model,base,a,b,[("steer_and_feed",edge)])
    flags["certified_edges"]+=1
    return edge


def complete(wing,gate,target,pl,model,start,finish,entry,arcs,depths):
    _,p=model.get(start,start,0.);_,q=model.get(finish,finish,0.)
    angle=float(np.degrees(np.arccos(np.clip(p.frames[-1,:,0]@q.frames[-1,:,0],-1.,1.))))
    displacement=float(np.linalg.norm(p.nodes[-1]-q.nodes[-1]))
    base=pl.base
    route=dict(target_id=target["id"],capture_owner=target["owner"],area=target["area"],entry_label=gate.label,
               root_frame=base.tolist(),pose_angles_deg=angles_of(base),support_mm=pl.guard.support.tolist(),
               coil_mm=pl.coil.tolist(),active_axis_turn_deg=angle,active_tip_displacement_mm=displacement,
               feed_assist_mm=float(np.abs(np.diff(depths)).sum()),root_depths_mm=depths,
               geometry_scope="Three supplied native panels; measured three-plane cutout",
               entry=encode_edge(entry,base),
               steering=[dict(phase="steer_and_feed",**encode_edge(e,base)) for e in arcs])
    timeline(wing,gate.probe,route,gate)
    return dict(study="whole_body_backwards_and_forwards_search",trace_sha256=digest(route),trace=route)


def entry_possible(wing,gate,model,view,pl,depths,flags):
    base,axis,origin=pl.base,pl.base[:,0],pl.root
    _,s=model.get(view,view,0.)
    ns=origin+s.nodes@base.T; frame=base@s.frames[-1]
    nearest=min((ns@gate.normal).min()-BODY_RADIUS_MM,(corners(gate.probe,ns[-1],frame)@gate.normal).min())
    for dep in depths:
        grid=ns+dep*axis
        needed=max(1.,(gate.x+30.-nearest-dep*(axis@gate.normal))/(-axis@gate.normal))
        if for_rims(gate,centerline_segments(grid,-needed*axis),BODY_RADIUS_MM) <5.:
            flags["exterior_swept_body_rim"]+=1
            continue
        try:
            entry=entering_with_pose(wing,gate,pl.guard,model,view,base,origin+dep*axis)
            yield float(dep),entry
        except FAILURES as err:
            flags["entry_"+str(err)]+=1


def short_path(wing,gate,target,pl,model,cap,approach,flags):
    base,axis,root=pl.base,pl.base[:,0],pl.root
    for depth,entry in entry_possible(wing,gate,model,approach,pl,[0.,-12.,12.,-36.,-70.,-125.,-210.,-340.,-500.],flags):
        try:
            edge=check_edge(wing,model,base,approach,cap,root+depth*axis,root,flags)
            return complete(wing,gate,target,pl,model,approach,cap,entry,[edge],[depth,0.])
        except FAILURES as err:
            flags["direct_"+str(err)]+=1
    return None


def depth_graph(wing,gate,target,pl,model,cap,first,flags,steps,width):
    """Expand the terminal-connected frontier backwards; join to certified exterior feeds."""
    root,base,axis=pl.root,pl.base,pl.base[:,0]
    angles=angles_of(base)
    views=[first]+[waypoint(model,angles,first,cap,k/steps,flags) for k in range(1,steps)]+[cap]
    # Each frontier member is connected to the final capture by a stored list of certified edges.
    frontier=[(0.,[],[0.])]
    for layer in range(steps-1,-1,-1):
        left,right=views[layer:layer+2]
        _,shape=model.get(left,left,0.)
        nodes=root+shape.nodes@base.T;frame=base@shape.frames[-1]
        options=[]
        for index,(previous,arcs,depths) in enumerate(frontier):
            for d in sorted(set(float(np.clip(previous+h,-900.,60.)) for h in (0.,-7.,7.,-20.,20.,-45.,-85.,-145.,-230.,-360.))):
                try:
                    margins=pl.guard.static(wing,nodes+d*axis,frame)
                    if min(margins[:2])<=5.25:continue
                    cost=abs(d-previous)-.35*min(margins)+.05*d
                    options.append((cost,d,index))
                except FAILURES as err:
                    flags["depth_"+str(err)]+=1
        accepted=[]
        for _,d,index in sorted(options):
            if any(abs(d-v[0])<3. for v in accepted):continue
            previous,arcs,depths=frontier[index]
            try:
                edge=check_edge(wing,model,base,left,right,root+d*axis,root+previous*axis,flags)
            except FAILURES as err:
                flags["backward_"+str(err)]+=1
                continue
            path=[edge,*arcs];dep=[d,*depths]
            for _,entry in entry_possible(wing,gate,model,left,pl,[d],flags):
                return complete(wing,gate,target,pl,model,left,cap,entry,path,dep)
            accepted.append((d,path,dep))
            if len(accepted)>=width:break
        if not accepted:
            flags["disconnected_reverse_layer_"+str(layer)]+=1
            return None
        frontier=accepted
    return None


def run(a):
    scene=Wing(a.cad);ports=gates(scene,a.ports)
    for label,gate in ports.items():gate.label=label
    native={r["id"]:r for r in scene.records}
    a.out.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    for f in sorted(a.loaded.glob("*.npz"),key=lambda x:(x.name.startswith("A1") if not a.deep else not x.name.startswith("A1"),x.name)):
        item=json.loads(f.with_suffix(".json").read_text()); hold=item["hold"];identifier=item["id"]
        if a.only and identifier not in a.only:continue
        summary=a.out/(f.stem+".json");file=a.out/(identifier+".receipt.json.gz")
        if summary.exists() or file.exists():continue
        target=native[identifier];gate=ports[item["port"]]
        flags=Counter()
        with np.load(f) as data:state=dict(data)
        offers=placements(scene,gate,target,hold,state,flags,a.power)
        route=None; attempts=0
        for pl in offers[:a.positions]:
            blank={k:[] for k in ("z","rest","stiffness","pitch","roll")};blank["com_mm"]=HEAD_COM_MM
            model=Transitions(blank,pose_clearance=pl.guard.static,feed_clearance=pl.guard.feed)
            angles=angles_of(pl.base)
            cap=register(model,angles,state["z"],state["rest"].reshape(3,4)/1000.,state["stiffness"])
            try: model.get(cap,cap,0.)
            except FAILURES as err:
                flags[str(err)]+=1;continue
            for approach in control_families(model,angles,cap,flags,a.deep):
                attempts+=1
                route=short_path(scene,gate,target,pl,model,cap,approach,flags)
                if route:break
                if a.deep and attempts<=a.graph_controls:
                    try:route=depth_graph(scene,gate,target,pl,model,cap,approach,flags,a.layers,a.width)
                    except FAILURES as err:flags["graph_"+str(err)]+=1
                    if route:break
                if time.monotonic()-start>=a.budget_seconds:break
            if route or time.monotonic()-start>=a.budget_seconds:break
        if route:save(file,[route])
        save(summary,dict(id=identifier,port=gate.label,hold_file=f.name,loaded_windows=len(offers),control_trials=attempts,
                          scope="deep" if a.deep else "direct",completed=bool(route),checks=flags,
                          budget_interrupted=time.monotonic()-start>=a.budget_seconds))
        print(f.stem,attempts,"route" if route else "open",flush=True)
        if time.monotonic()-start>=a.budget_seconds:break


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","loaded","out"):p.add_argument(k,type=Path)
    p.add_argument("--power",type=int,default=7);p.add_argument("--positions",type=int,default=3)
    p.add_argument("--deep",action="store_true");p.add_argument("--only",nargs="+")
    p.add_argument("--graph-controls",type=int,default=5);p.add_argument("--layers",type=int,default=5)
    p.add_argument("--width",type=int,default=3);p.add_argument("--budget-seconds",type=int,default=3600)
    run(p.parse_args())
