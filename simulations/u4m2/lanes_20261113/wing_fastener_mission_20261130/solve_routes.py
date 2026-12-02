"""Solve complete 500 g winch-driven paths on the placed three-panel Drive assembly."""

import argparse
from collections import Counter
from itertools import pairwise
import json
from pathlib import Path
import time

import numpy as np
from scipy.optimize import lsq_linear
from scipy.spatial.transform import Rotation

from aim_windows import Probe,optical
from aperture_motion import Clearance,Gate,corners
from wing_scene import MARKS,Wing,encode
from active_motion import Rejected,Transitions,matrix
from assemble_ledger import read
from inspection_checks import MIN_GAP_MM
from plan_tour import steer
from rod_catalog import (FixedWinch,HEAD_COM_MM,InspectionPlant,ROPE_FLOOR_N,ROPE_PLANNER_CEILING_N,
                         make_record)


def angles_of(base):
    axis=base[:,0]
    pitch=np.degrees(np.arctan2(axis[1],np.hypot(axis[0],axis[2])))
    yaw=np.degrees(np.arctan2(axis[2],axis[0]))
    roll_factor=matrix(pitch,yaw,0.).T@base
    roll=np.degrees(np.arctan2(roll_factor[2,1],roll_factor[1,1]))
    return float(pitch),float(yaw),float(roll)


def rank(gate,bank,poses,maximum):
    root_rotations=np.asarray(bank["root_frame"])
    local_tip=bank["frames"][:,-1]
    local_end=bank["nodes"][:,-1]
    offers=[]
    for j,pose in enumerate(poses):
        head,frame=np.asarray(pose["head_mm"]),np.asarray(pose["frame"])
        if not gate.keeps_inboard(head,frame):
            continue
        bases=frame@local_tip.transpose(0,2,1)
        axes=bases[:,:,0]
        roots=head-np.einsum("nij,nj->ni",bases,local_end)
        rail=axes@gate.basis
        outside=roots@gate.basis
        keep=(rail[:,0]<-.14)&(outside[:,0]-1020.*rail[:,0]>gate.x+35.)
        ids=np.flatnonzero(keep)
        section=outside[ids]+((gate.x-outside[ids,0])/rail[ids,0])[:,None]*rail[ids]
        pad=(gate.bounds[1]-gate.bounds[0])/2
        displacement=np.linalg.norm((section[:,1:]-gate.center[1:])/pad,axis=1)
        tilt=np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i",bases[ids,1],root_rotations[ids,1]),-1.,1.)))
        score=displacement*36.+tilt*.24+11.*(1.+rail[ids,0])+.012*np.maximum(gate.x-outside[ids,0],0.)
        have=displacement<1.3
        for cost,i in zip(score[have],ids[have],strict=True):
            body=roots[i]+bank["nodes"][i]@bases[i].T
            crossing=gate.crossing_envelope(body)
            actual_path=gate.crossing_envelope(body,axes[i])
            # These shapes are only warm starts. The new gravity solve performs the checked geometry.
            cost+=2.0*max(0.,8.-crossing)+.12*max(0.,7.-actual_path)
            offers.append((float(cost),int(i),j,bases[i]))
    by_seed=Counter()
    chosen=[]
    for _, case,j,base in sorted(offers,key=lambda q:q[0]):
        key=int(bank["seed"][case]),tuple(np.floor(base[:,0]*6.).astype(int))
        if by_seed[key]>=3:
            continue
        by_seed[key]+=1
        chosen.append((case,j,base))
        if len(chosen)>=maximum:
            break
    return chosen,len(offers)


def retuned_rest(plant,winch,z,prior):
    """Warm-start the real winch solve with tensions adapted to the new gravity vector."""
    influence=plant.control_jacobian(z).T
    residual=plant.evaluate(z,np.zeros((3,4)))[1]
    weight=.018*max(np.linalg.norm(influence,axis=0).max(),1e-7)
    demand=np.r_[-residual,weight*np.clip(prior.ravel(),2.8,29.3)]
    solved=lsq_linear(np.vstack((influence,weight*np.eye(12))),demand,
                      bounds=(2.85,29.2),method="bvls",tol=1e-9)
    return winch.drive.inverse(z,solved.x.reshape(3,4))


def fit(frame,base,z,command):
    """Adjust exterior fixture angles to recover the selected acquisition under gravity."""
    plant=InspectionPlant(HEAD_COM_MM)
    rest=command.reshape(3,4)/1000.
    for attempt in range(6):
        plant.orient(base)
        winch=FixedWinch(plant)
        force=winch.drive.force(z,rest)
        if attempt==0 or force.min()<ROPE_FLOOR_N or force.max()>ROPE_PLANNER_CEILING_N:
            rest=retuned_rest(plant,winch,z,force)
        for _ in range(3):
            z,_,_=winch.solve(z,rest)
            tension=winch.drive.force(z,rest)
            if tension.min()>=ROPE_FLOOR_N and tension.max()<=ROPE_PLANNER_CEILING_N:
                break
            rest=winch.drive.inverse(z,np.clip(tension,2.95,29.15))
        if tension.min()<ROPE_FLOOR_N or tension.max()>ROPE_PLANNER_CEILING_N:
            raise Rejected("fixture_reorientation_force")
        points,frames,bend,_=make_record(plant,z)
        actual=base@frames[-1]
        delta=Rotation.from_matrix(frame@actual.T)
        if delta.magnitude()<=np.radians(1.1):
            stability=winch.drive.stability(z,rest,tension)
            return base,z,rest,points,bend,stability
        base=Rotation.from_rotvec(.78*delta.as_rotvec()).as_matrix()@base
    raise Rejected("fixture_alignment_residual")


def register(model,angles,z,rest,stiffness):
    if stiffness<=1e-7:
        raise Rejected("tangent_stiffness")
    m=model.bank
    view=len(m["z"])
    for name,value in zip(("pitch","roll","rest","z","stiffness"),
                          (angles[0],angles[2],rest.ravel()*1000.,z,float(stiffness)),strict=True):
        m[name].append(value)
    return view


def alternate(model,angles,terminal,branch,amount):
    _,hold=model.get(terminal,terminal,0.)
    azimuth=np.deg2rad(branch)
    transverse=np.array([np.cos(azimuth),np.sin(azimuth)])
    driver=np.r_[transverse,-transverse]
    delta=np.array([.25,.60,1.])[:,None]*driver[None]*amount
    rest=(hold.rest.reshape(3,4)+delta)/1000.
    z,_,_=model.winch.solve(hold.z,rest)
    force=model.winch.drive.force(z,rest)
    if force.min()<ROPE_FLOOR_N or force.max()>ROPE_PLANNER_CEILING_N:
        rest=model.winch.drive.inverse(z,np.clip(force,2.65,29.85))
        z,_,_=model.winch.solve(z,rest)
        force=model.winch.drive.force(z,rest)
    return register(model,angles,z,rest,model.winch.drive.stability(z,rest,force))


def straight_starts(model,angles,bank):
    """Re-solve archived near-straight strands at the selected exterior fixture angles."""
    order=np.flatnonzero(bank["seed"]==472)
    order=sorted(order,key=lambda i: np.linalg.norm(bank["root_frame"][i,1]-model.plant.base.R0[1]))
    for index in order[:3]:
        guess=bank["z"][index]
        rest=bank["rest"][index].reshape(3,4)/1000.
        for _ in range(4):
            guess,_,_=model.winch.solve(guess,rest)
            load=model.winch.drive.force(guess,rest)
            if load.min()>=ROPE_FLOOR_N and load.max()<=ROPE_PLANNER_CEILING_N:
                break
            rest=model.winch.drive.inverse(guess,np.clip(load,2.85,29.1))
        yield register(model,angles,guess,rest,model.winch.drive.stability(guess,rest,load))


def recheck_reverse(wing,model,base,approach,capture,route):
    _,a=model.get(approach,approach,0.)
    for label,edge in reversed(route):
        end,start=edge.pieces[-1],edge.pieces[0]
        src=approach if end.sample is a else capture
        dst=approach if start.sample is a else capture
        checked=model.certify(wing,src,dst,base,end.root,start.root,fine=True)
        if len(checked.pieces)!=len(edge.pieces):
            raise Rejected("reverse_sampling")
        for p,q in zip(checked.pieces,reversed(edge.pieces),strict=True):
            if not (np.allclose(p.root,q.root,atol=2e-7,rtol=0.) and
                    np.allclose(p.sample.z,q.sample.z,atol=2e-7,rtol=0.)):
                raise Rejected("reverse_equilibrium")


def joined(wing,model,base,root,start,goal):
    edges=steer(wing,model,base,root,start,goal,fine=True)
    recheck_reverse(wing,model,base,start[0],goal[0],edges)
    return edges


def ordered_paths(layers,exclude,reference=None):
    """Minimize axial travel with a margin preference through tested equilibrium layers."""
    choices={(0,0):(0.,[0])}
    for k in range(1,len(layers)):
        new={}
        for i,(feed,gap) in enumerate(layers[k]):
            scores=[]
            for (_,j),(distance,route) in choices.items():
                if (k,j,i) not in exclude:
                    movement=abs(feed-layers[k-1][j][0])
                    tracking=.14*abs(feed-reference[k]) if reference is not None else 0.
                    scores.append((distance+movement+.8*max(0.,11.-gap)+tracking,route+[i]))
            if scores:
                new[(k,i)]=min(scores,key=lambda x:x[0])
        choices=new
    return min(choices.values(),default=(np.inf,None),key=lambda x:x[0])[1]


def bridge(wing,checks,model,base,angles,root,start,capture,offset,flags):
    """Search simultaneous feed and winch motion through intermediate equilibria."""
    states=[start]
    layers=[[(offset,8.)]]
    for u in np.arange(1,7)/7.:
        key,sample=model.get(start,capture,float(u))
        view=register(model,angles,sample.z,sample.rest.reshape(3,4)/1000.,model.check_tangent(key,sample))
        head=base@sample.frames[-1]
        responses=[]
        for slide in (0.,-20.,20.,-45.,45.,-75.,75.):
            total=(1.-u)*offset+slide
            nodes=root+total*checks.axis+sample.nodes@base.T
            try:
                gaps=checks.static(wing,nodes,head)
            except Rejected:
                continue
            responses.append((float(total),min(gaps)))
        if not responses:
            raise Rejected("intermediate_feed_layer_empty")
        states.append(view)
        layers.append(responses)
    states.append(capture)
    layers.append([(0.,8.)])
    bad,accepted=set(),{}
    # Each validation traces independently in both directions.
    for _ in range(8):
        connection=ordered_paths(layers,bad)
        if connection is None:
            break
        for k in range(1,len(layers)):
            a,b=connection[k-1:k+1]
            key=k,a,b
            if key in accepted:
                continue
            left=states[k-1],layers[k-1][a][0]
            right=states[k],layers[k][b][0]
            try:
                accepted[key]=joined(wing,model,base,root,left,right)
            except (Rejected, RuntimeError, ValueError, np.linalg.LinAlgError) as error:
                flags[str(error)]+=1
                bad.add(key)
                break
        else:
            return [e for k in range(1,len(layers)) for e in accepted[k,connection[k-1],connection[k]]]
    raise Rejected("no_verified_feed_layer_connection")


def linked_start(wing,gate,checks,model,base,angles,root,capture,gaps,owner,seed,first,
                 offsets,flags,command_direction,adaptive=False):
    _,hold=model.get(capture,capture,0.)
    _,start=model.get(first,first,0.)
    changed=float(np.degrees(np.arccos(np.clip(start.frames[-1,:,0]@hold.frames[-1,:,0],-1.,1.))))
    delta=float(np.linalg.norm(start.nodes[-1]-hold.nodes[-1]))
    if changed<.35 and delta<1.:
        return None
    for offset in offsets:
        if not -420.<=offset<=60.:
            continue
        try:
            entry=checks.entry(model,first,base,root+offset*checks.axis)
            flags["loaded_entries"]+=1
            try:
                edges=joined(wing,model,base,root,(first,offset),(capture,0.))
            except Rejected as error:
                if not adaptive:
                    raise
                flags[str(error)]+=1
                edges=bridge(wing,checks,model,base,angles,root,first,capture,offset,flags)
            return dict(capture_owner=owner,root_frame=base.tolist(),pose_angles_deg=angles,
                        local_shape_seed=int(seed),coil_mm=gaps.tolist(),
                        active_axis_turn_deg=changed,active_tip_displacement_mm=delta,feed_assist_mm=abs(offset),
                        input_command_direction_deg=command_direction,entry=encode_edge(entry,base),
                        steering=[dict(phase=name,**encode_edge(edge,base)) for name,edge in edges])
        except (Rejected,RuntimeError,ValueError,np.linalg.LinAlgError) as error:
            flags[str(error)]+=1
    return None


def route(wing,gate,bank,owner,pose,seed,base,flags):
    h,F=np.asarray(pose["head_mm"]),np.asarray(pose["frame"])
    base,z,rest,points,bend,stiffness=fit(F,base,bank["z"][seed],bank["rest"][seed])
    return trace_capture(wing,gate,bank,owner,h,seed,base,z,rest,points,stiffness,flags)


def local_steering(wing,gate,checks,model,base,angles,root,capture,coil,owner,seed,flags,compact):
    amounts=(.25,.60) if compact else (.25,.60,1.35)
    azimuths=(0.,90.,180.,270.) if compact else (0.,90.,180.,270.,45.,135.,225.,315.)
    for amount in amounts:
        for branch in azimuths:
            try:
                first=alternate(model,angles,capture,branch,amount)
                result=linked_start(wing,gate,checks,model,base,angles,root,capture,coil,owner,seed,first,
                                    (0.,) if compact else (0.,-20.,20.),flags,branch)
                if result:
                    return result
            except (Rejected,RuntimeError,ValueError,np.linalg.LinAlgError) as error:
                flags[str(error)]+=1
    return None


def trace_capture(wing,gate,bank,owner,h,seed,base,z,rest,points,stiffness,flags,*, compact=False):
    angles=angles_of(base)
    np.testing.assert_allclose(matrix(*angles),base,atol=3e-8,rtol=0.)
    axis=base[:,0]
    root=h-base@points[-1]
    if axis@gate.normal>=-.14 or (root-1020.*axis)@gate.normal<=gate.x+35.:
        raise Rejected("fixture_root_outside_access")
    support=root-1020.*axis
    checks=Clearance(gate,axis,support)
    catalogue={k:[] for k in ("pitch","roll","z","rest","stiffness")}
    catalogue["com_mm"]=HEAD_COM_MM
    model=Transitions(catalogue,pose_clearance=checks.static,feed_clearance=checks.feed)
    capture=register(model,angles,z,rest,stiffness)
    _,hold=model.get(capture,capture,0.)
    world=root+hold.nodes@base.T
    facing=base@hold.frames[-1]
    ids,gaps=optical(wing,gate.probe,owner,world[-1,None],facing[None],Counter())
    if not len(ids):
        raise Rejected("fitted_optical_window")
    checks.static(wing,world,facing)
    flags["fitted_acquisition_with_body"]+=1
    short_entry=gate.crossing_envelope(world,axis)>=MIN_GAP_MM and gate.head_ray(world,facing,axis)
    if short_entry:
        result=local_steering(wing,gate,checks,model,base,angles,root,capture,gaps[0],owner,seed,flags,compact)
        if result:
            return result
    # Fold inside after a lean entry, then seek shorter fixed-feed approaches where possible.
    try:
        for first in straight_starts(model,angles,bank):
            _,start=model.get(first,first,0.)
            tip=root+base@start.nodes[-1]
            guard=corners(gate.probe,tip,base@start.frames[-1])
            near=(gate.x-28.-(guard@gate.normal).max())/(axis@gate.normal)
            offsets=(near,near+40.) if compact else (near,near-25.,near+25.,near+55.)
            result=linked_start(wing,gate,checks,model,base,angles,root,capture,gaps[0],owner,seed,
                                first,offsets,flags,None,adaptive=not compact)
            if result:
                return result
            if compact:
                break
    except (Rejected,RuntimeError,ValueError,np.linalg.LinAlgError) as error:
        flags[str(error)]+=1
    if not short_entry:
        result=local_steering(wing,gate,checks,model,base,angles,root,capture,gaps[0],owner,seed,flags,compact)
        if result:
            return result
    raise Rejected("no_linked_active_motion")


def encode_edge(edge,base):
    chosen=[]
    for k in edge.pieces:
        d=k.sample
        chosen.append(dict(root_mm=k.root.tolist(),nodes_mm=(d.nodes@base.T+k.root).tolist(),
                           head_frame=(base@d.frames[-1]).tolist(),commands_mm=d.rest.tolist(),
                           tensions_N=d.force.tolist(),bend_deg=d.bend.tolist(),scaled_tangent=float(k.tangent),
                           gaps_mm=list(k.gaps),equilibrium_residual_Nm=d.residual,z=d.z.tolist()))
    return dict(knots=chosen,gaps_mm=list(edge.lower_gaps),adaptive_checks=edge.checks,
                midpoint_error_mm=edge.node_error_mm,midpoint_error_deg=edge.axis_error_deg)


def run(a):
    wing=Wing(a.cad)
    shape=np.load(a.catalogue)
    bank=dict(shape)
    shape.close()
    probes=json.loads((a.windows/"summary.json").read_text(encoding="utf-8"))["probe_section_mm"]
    apertures={"oval":None}
    if a.apertures:
        apertures.update(json.loads(a.apertures.read_text(encoding="utf-8")))
    available=list(apertures) if a.entry=="all" else [a.entry]
    gates={name:Gate(wing,Probe(*probes),apertures[name]) for name in available}
    windows=read(a.windows/"target_poses.json.gz")
    a.out.mkdir(parents=True,exist_ok=False)
    table,passes=[],[]
    t=time.monotonic()
    for row in sorted(windows,key=lambda r:(r["area"]!=2,r["owner"])):
        if (a.only and row["id"] not in a.only) or row["id"] in a.skip:
            continue
        owner=row["owner"]
        entries={}
        counts=Counter()
        for name,gate in gates.items():
            candidates,raw=rank(gate,bank,row["poses"],a.candidates)
            entries[name]=candidates
            counts["coarse_root_placements"]+=raw
        accepted=None
        for n in range(a.candidates):
            for name,options in entries.items():
                if n>=len(options):
                    continue
                seed,j,base=options[n]
                counts["fixture_and_winch_cases"]+=1
                counts[f"tested_{name}"]+=1
                try:
                    accepted=route(wing,gates[name],bank,owner,row["poses"][j],seed,base,counts)
                except (Rejected,RuntimeError,ValueError,np.linalg.LinAlgError) as error:
                    counts[str(error)]+=1
                if accepted:
                    accepted.update(target_id=row["id"],area=row["area"],pass_id=len(passes)+1,entry_label=name,
                                    geometry_scope="Source three-panel aperture scenario")
                    passes.append(accepted)
                    encode(a.out/"passes.json.gz",passes)
                    print(f"{row['id']} completed through {name}. View turn {accepted['active_axis_turn_deg']:.2f} deg.",flush=True)
                    break
            if accepted:
                break
        table.append(dict(id=row["id"],owner=owner,area=row["area"],static_candidates=len(row["poses"]),
                          path_verified=bool(accepted),checks=dict(counts)))
        encode(a.out/"route_attempts.json",table)
        if len(table)%8==0:
            print(f"{len(table)}/168 routed, {len(passes)} completed on the three panels",flush=True)
    encode(a.out/"passes.json.gz",passes)
    stats=Counter()
    for r in table:
        stats.update(r["checks"])
    encode(a.out/"summary.json",dict(total_records=len(table),probe_section_mm=probes,
           source_aperture_passes=len(passes),registered_wing_tank_passes=0,checks=dict(stats),entry_label=a.entry,
           matched_areas=[sum(p["area"]==n for p in passes) for n in range(1,4)],
           elapsed_s=time.monotonic()-t,case_limit_per_target=a.candidates,
           scope="Actual three placed Drive panels; legal installed entry and enclosing assembly unverified"))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","catalogue","windows","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--candidates",type=int,default=9)
    p.add_argument("--apertures",type=Path)
    p.add_argument("--entry",default="oval")
    p.add_argument("--only",nargs="*")
    p.add_argument("--skip",nargs="*",default=[])
    run(p.parse_args())
