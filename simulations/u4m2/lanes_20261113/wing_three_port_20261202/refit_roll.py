"""Re-equilibrate a rotated whole-body route under its new gravity, then certify its actual motion."""
import argparse
from collections import Counter
from pathlib import Path
import json
import time

import numpy as np
from scipy.linalg import solve
from scipy.optimize import lsq_linear
from scipy.spatial.transform import Rotation
from scipy.stats import qmc

from port_study import Wing, NativeClearance, digest, gates, get_baseline, save
from active_motion import Rejected, Transitions
from aim_windows import optical
from gravity_turn import features, keeping_gravity
from control_turn import correct
from place_routes import FAILURES, labels, prepare
from publish_replay import timeline
from rod_catalog import HEAD_COM_MM, FixedWinch, InspectionPlant, equilibrium, make_record, yaw_matrix
from solve_routes import angles_of, encode_edge, recheck_reverse, register
from transfer_routes import entering_with_pose


def resolve(plant,old,new,z,force,original_rest,mode):
    """Two independent drives: retain locked lengths, or track the original shape with bounded force."""
    total=float(np.degrees(np.arccos(np.clip(old[1]@new[1],-1.,1.))))
    if mode=="locked":
        plant.orient(new); winch=FixedWinch(plant)
        rest=original_rest.copy()
        for _ in range(8):
            z,_,_=winch.solve(z,rest)
            force=winch.drive.force(z,rest)
            if force.min()>=2.508 and force.max()<=29.985:break
            rest=winch.drive.inverse(z,np.clip(force,2.85,29.45))
    else:
        plant.orient(old); goal=features(plant,z); force=np.clip(force.ravel(),2.52,29.94)
        steps=max(1,int(np.ceil(total/8.)))
        # The interpolation follows the shortest tilt of the gravity direction.
        old_up=old[1];new_up=new[1]
        axis=np.cross(old_up,new_up);norm=np.linalg.norm(axis)
        if norm<1e-9 and total>90.:
            direction=np.eye(3)[np.argmin(abs(old_up))]
            axis=np.cross(old_up,direction);norm=np.linalg.norm(axis)
        for t in np.linspace(1./steps,1.,steps):
            up=Rotation.from_rotvec((axis/max(norm,1e-14))*np.radians(total)*t).apply(old_up)
            orientation=keeping_gravity(new,up);plant.orient(orientation)
            current=force.reshape(3,4)
            gradient=plant.evaluate(z,current)[1];H=plant.hessian(z,current)
            D=solve(H,-np.column_stack((plant.control_jacobian(z).T,gradient)),assume_a="sym")
            eps=.003
            J=np.column_stack([(features(plant,z+eps*d)-features(plant,z-eps*d))/(2.*eps) for d in D.T])
            mat=np.vstack((J[:,:12],.003*np.eye(12)))
            error=goal-features(plant,z)-J[:,-1]
            adjust=lsq_linear(mat,np.r_[error,np.zeros(12)],
                              bounds=(np.maximum(-5.,2.505-force),np.minimum(5.,29.985-force)),
                              method="bvls",tol=2e-8).x
            force=force+adjust
            z=correct(plant,z+D@np.r_[adjust,1.],force,H)
            if z is None:raise Rejected("new_gravity_equilibrium")
        plant.orient(new);rest=FixedWinch(plant).drive.inverse(z,force.reshape(3,4))
    physical,status=equilibrium(plant,z,rest)
    if physical is None:raise Rejected("new_gravity_"+status)
    return physical


def poses(scene,gate,target,offer,old,base,states,ends,flags,maximum):
    center=np.asarray(target["center_mm"]); rotation=np.array(offer["rotation"])
    target_head=rotation@old["pos"]+offer["shift_mm"]
    desired_frame=rotation@old["frame"]
    cap_coord=desired_frame.T@(center-target_head)
    final=states[-1]; original_axis=base[:,0]
    data=np.vstack([np.zeros(4), (qmc.Sobol(4,scramble=True,seed=target["owner"]+961).random_base2(8)*2.-1.)*[15.,9.,9.,11.]])
    yaws=np.array([yaw_matrix(k) for k in data[:,0]])
    bases=yaws@base
    frames=bases@final["frames"][-1]
    heads=center-np.einsum("nij,nj->ni",frames,cap_coord+data[:,1:])
    ok,coils=optical(scene,gate.probe,target["owner"],heads,frames,flags)
    candidates=[]
    for i,coil in zip(ok,coils,strict=True):
        b=bases[i];axis=b[:,0]; head=heads[i];f=frames[i]
        if axis@gate.normal>=-.01 or not gate.keeps_inboard(head,f):continue
        root=head-b@final["nodes"][-1]
        support=root+float((old["support"]-old["nodes"][-1][0])@old["base"][:,0])*axis
        if support@gate.normal<=gate.x+5.:continue
        check=NativeClearance(gate,axis,support)
        mn=42.
        try:
            for state,dep in reversed(list(zip(states,ends))):
                gaps=check.static(scene,root+dep*axis+state["nodes"]@b.T,b@state["frames"][-1])
                if min(gaps[:2])<=5.25:raise Rejected("phase_end_sweep_reserve")
                mn=min(mn,*gaps)
        except FAILURES as err:
            flags["pose_"+str(err)]+=1;continue
        candidates.append((mn,root,b,check,coil))
    candidates.sort(key=lambda k:-k[0])
    return candidates[:maximum]


def test(scene,gate,target,offer,old,mode,flags,max_positions):
    rot=np.array(offer["rotation"]);source=old["path"];base=rot@old["base"]
    phases=labels(source);old_knots=[e["knots"][-1] for e in phases]
    plant=InspectionPlant(HEAD_COM_MM);states=[];cached={}
    for k in old_knots:
        sig=tuple(k["z"]),tuple(k["commands_mm"])
        if sig not in cached:
            state=resolve(plant,old["base"],base,np.asarray(k["z"]),np.asarray(k["tensions_N"]),
                          np.array(k["commands_mm"]).reshape(3,4)/1000.,mode)
            cached[sig]=state
        states.append(cached[sig])
    depths=[float((np.asarray(k["root_mm"])-old_knots[-1]["root_mm"])@old["base"][:,0]) for k in old_knots]
    flags["new_gravity_states"]+=len(cached)
    options=poses(scene,gate,target,offer,old,base,states,depths,flags,max_positions)
    flags["full_clear_phase_placements"]+=len(options)
    for gap,root,b,check,coil in options:
        blank={k:[] for k in ("z","rest","stiffness","pitch","roll")};blank["com_mm"]=HEAD_COM_MM
        model=Transitions(blank,pose_clearance=check.static,feed_clearance=check.feed)
        angles=angles_of(b);axis=b[:,0]
        indices=[];unique={}
        for state in states:
            key=id(state)
            if key not in unique: unique[key]=register(model,angles,state["z"],state["rest"].reshape(3,4)/1000.,state["stiffness"])
            indices.append(unique[key])
        try:
            entry=entering_with_pose(scene,gate,check,model,indices[0],b,root+depths[0]*axis)
            phases_new=[]
            for j in range(1,len(states)):
                left,right=indices[j-1:j+1]
                e=model.certify(scene,left,right,b,root+depths[j-1]*axis,root+depths[j]*axis,fine=True)
                recheck_reverse(scene,model,b,left,right,[("steer_and_feed",e)])
                phases_new.append(dict(phase=phases[j]["phase"],**encode_edge(e,b)))
            first,final=states[0],states[-1]
            turn=float(np.degrees(np.arccos(np.clip(first["frames"][-1,:,0]@final["frames"][-1,:,0],-1.,1.))))
            tip=float(np.linalg.norm(final["nodes"][-1]-first["nodes"][-1]))
            route=dict(target_id=target["id"],area=target["area"],entry_label=gate.label,capture_owner=target["owner"],
                       root_frame=b.tolist(),pose_angles_deg=angles,support_mm=check.support.tolist(),
                       source_anchor_id=source["target_id"],coil_mm=coil.tolist(),active_axis_turn_deg=turn,
                       active_tip_displacement_mm=tip,root_depths_mm=depths,feed_assist_mm=float(np.abs(np.diff(depths)).sum()),
                       geometry_scope="Three supplied native panels; rotated trajectory re-equilibrated under actual gravity",
                       entry=encode_edge(entry,b),steering=phases_new)
            timeline(scene,gate.probe,route,gate)
        except FAILURES as err:
            flags["motion_"+str(err)]+=1; continue
        return dict(study="gravity_refitted_roll_"+mode,trace_sha256=digest(route),trace=route)
    return None


def run(a):
    scene=Wing(a.cad);ports=gates(scene,a.ports)
    for k,g in ports.items():g.label=k
    _,archive=get_baseline();templates=prepare(scene,archive)
    targets={r["id"]:r for r in scene.records}
    cases=[(offer["gravity_change_deg"]-.15*offer["min_boundary_mm"],offer,i) for f in a.candidates.glob("*.json")
           for i,offer in enumerate(json.loads(f.read_text())["offers"]) if not a.only or offer["target"] in a.only]
    a.out.mkdir(parents=True,exist_ok=True)
    for cost,o,i in sorted(cases,key=lambda k:k[0]):
        target=targets[o["target"]];key=target["id"]
        file=a.out/(key+".receipt.json.gz")
        for mode in a.modes:
            status=a.out/(key+"_"+str(i)+"_"+mode+".json")
            if status.exists() or file.exists():continue
            flags=Counter()
            try: new=test(scene,ports[o["port"]],target,o,templates[o["source"]],mode,flags,a.positions)
            except FAILURES as err:
                flags[str(err)]+=1;new=None
            if new:save(file,[new])
            save(status,dict(id=key,offer=o,drive=mode,full=bool(new),checks=flags))
            print(key,mode,"route" if new else "open",dict(flags),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","candidates","out"):p.add_argument(k,type=Path)
    p.add_argument("--modes",nargs="+",default=["locked","tracked"],choices=["locked","tracked"])
    p.add_argument("--only",nargs="+");p.add_argument("--positions",type=int,default=4)
    run(p.parse_args())
