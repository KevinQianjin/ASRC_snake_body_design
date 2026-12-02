"""Plan through loaded intermediate shapes and independently selectable insertion depths."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

from native_clearance import Gate, NativeClearance, Wing
from aim_windows import Probe
from active_motion import Rejected, Transitions
from publish_replay import timeline
from roundtrip import registered, starts
from rod_catalog import HEAD_COM_MM, equilibrium
from solve_routes import angles_of, encode_edge, ordered_paths, recheck_reverse, register, retuned_rest
from transfer_routes import entering_with_pose
from wing_scene import encode

ERRORS = (Rejected, ValueError, RuntimeError, np.linalg.LinAlgError)


def waypoint(model, angles, left, right, u, flags):
    try:
        key, sample = model.get(left,right,u)
        return register(model,angles,sample.z,sample.rest.reshape(3,4)/1000.,model.check_tangent(key,sample))
    except ERRORS as e:
        flags["interpolation_"+str(e)] += 1
    _,a=model.get(left,left,0.); _,b=model.get(right,right,0.)
    guess=(1.-u)*a.z+u*b.z
    force=((1.-u)*a.force+u*b.force).reshape(3,4)
    plant=model.plant
    rest=retuned_rest(plant,model.winch,guess,force)
    for _ in range(6):
        guess,_,_=model.winch.solve(guess,rest)
        actual=model.winch.drive.force(guess,rest)
        if actual.min()>=2.51 and actual.max()<=29.97:
            break
        rest=model.winch.drive.inverse(guess,np.clip(actual,3.15,28.95))
    candidate, status=equilibrium(plant,guess,rest)
    if candidate is None:
        raise Rejected("waypoint_"+status)
    view=register(model,angles,candidate["z"],candidate["rest"].reshape(3,4)/1000.,candidate["stiffness"])
    model.get(view,view,0.)
    flags["new_bounded_waypoints"] += 1
    return view


def schedule(layers, blocked, reference):
    """Find the least-cost motion starting at any separately certified entry stroke."""
    choices=[(0.,[j]) for j in range(len(layers[0]))]
    for k in range(1,len(layers)):
        next_choices=[]
        for j,(feed,gap) in enumerate(layers[k]):
            bids=[(cost+abs(feed-layers[k-1][i][0])+.14*abs(feed-reference[k])+.8*max(0.,11.-gap), prior+[j])
                  for i,(cost,prior) in enumerate(choices) if prior is not None and (k,i,j) not in blocked]
            next_choices.append(min(bids,key=lambda item:item[0],default=(np.inf,None)))
        choices=next_choices
    return min(choices,key=lambda item:item[0])[1]


def layer_search(wing,gate,checks,model,angles,first,cap,base,root,flags,divisions,any_entry):
    axis=base[:,0]
    views=[first]+[waypoint(model,angles,first,cap,u/divisions,flags) for u in range(1,divisions)]+[cap]
    layers=[]; entries={}
    for i, view in enumerate(views):
        _,pose=model.get(view,view,0.)
        nodes=root+pose.nodes@base.T
        frame=base@pose.frames[-1]
        feasible=[]
        depths = np.unique(np.r_[np.arange(-680.,61.,20.), -10.,10.,30.,50.,60.]) if i<divisions else [0.]
        for feed in depths:
            location=root+feed*axis
            try:
                if i==0:
                    entry=entering_with_pose(wing,gate,checks,model,first,base,location)
                    entries[feed]=entry
                    gap=min(entry.lower_gaps)
                else:
                    gap=min(checks.static(wing,nodes+feed*axis,frame))
                feasible.append((float(feed),float(gap)))
            except ERRORS as e:
                flags["layer_"+str(e)] += 1
        if not feasible:
            raise Rejected(f"empty_depth_layer_{i}")
        layers.append(feasible)
    # Avoid needless feed motion and return to the prescribed exposure depth.
    planned=np.linspace(min(0.,max(entries)),0.,divisions+1)
    failed=set(); edges={}
    for _ in range(42):
        best=(schedule if any_entry else ordered_paths)(layers,failed,planned)
        if best is None:
            break
        for j,(left,right) in enumerate(zip(best,best[1:]),1):
            key=(j,left,right)
            if key in edges:
                continue
            d0=layers[j-1][left][0]; d1=layers[j][right][0]
            v0,v1=views[j-1:j+1]
            try:
                for u in (.5,.25,.75):
                    _,middle=model.get(v0,v1,u)
                    pos=root+((1.-u)*d0+u*d1)*axis
                    checks.static(wing,pos+middle.nodes@base.T,base@middle.frames[-1])
                edge=model.certify(wing,v0,v1,base,root+d0*axis,root+d1*axis,fine=True)
                recheck_reverse(wing,model,base,v0,v1,[("large_turn",edge)])
            except ERRORS as e:
                flags["edge_"+str(e)] += 1
                failed.add(key)
                break
            edges[key]=edge
        else:
            depth=[layers[j][ix][0] for j,ix in enumerate(best)]
            return entries[depth[0]], [edges[j,i,k] for j,(i,k) in enumerate(zip(best,best[1:]),1)],depth
    raise Rejected("no_certified_feed_and_bend_schedule")


def run(args):
    bank=dict(np.load(args.bank))
    wing=Wing(args.cad);gate=Gate(wing,Probe(24.,32.))
    holds=json.loads(args.holds.read_text())
    if args.only:
        holds=[h for h in holds if h["id"] in args.only]
    args.out.mkdir(parents=True,exist_ok=False)
    audit=[];verified=[]
    for h in holds:
        base=np.asarray(h["root_frame"]); angles=angles_of(base)
        idx=h["seed"]; axis=base[:,0]
        root=np.asarray(h["head_mm"])-base@bank["nodes"][idx,-1]
        check=NativeClearance(gate,axis,root-1020.*axis)
        blank={k:[] for k in ("z","rest","stiffness","pitch","roll")};blank["com_mm"]=HEAD_COM_MM
        model=Transitions(blank,pose_clearance=check.static,feed_clearance=check.feed)
        cap=registered(model,angles,bank,idx)
        _,destination=model.get(cap,cap,0.)
        flags=Counter(); route=None
        for i, first in enumerate(starts(model,angles,bank,cap,flags),1):
            try:
                _, start=model.get(first,first,0.)
                turn=float(np.degrees(np.arccos(np.clip(start.frames[-1,:,0]@destination.frames[-1,:,0],-1.,1.))))
                if turn<90.:
                    raise Rejected("startup_to_capture_under_90_deg")
                entry, arcs, depths=layer_search(wing,gate,check,model,angles,first,cap,base,root,flags,args.layers,args.any_entry)
                target=next(r for r in wing.records if r["id"]==h["id"])
                route=dict(target_id=h["id"],area=target["area"],capture_owner=target["owner"],entry_label="oval",
                           root_frame=base.tolist(),pose_angles_deg=angles,support_mm=check.support.tolist(),
                           local_shape_seed=int(idx),coil_mm=h["coil_mm"],active_axis_turn_deg=turn,
                           active_tip_displacement_mm=float(np.linalg.norm(start.nodes[-1]-destination.nodes[-1])),
                           feed_assist_mm=float(np.abs(np.diff(depths)).sum()),root_depths_mm=depths,
                           geometry_scope="Three source panels, spatial native rim sections",
                           entry=encode_edge(entry,base),steering=[dict(phase="steer_and_feed",**encode_edge(e,base)) for e in arcs])
                timeline(wing,gate.probe,route,gate)
            except ERRORS as e:
                flags[str(e)] += 1
                print(f"{h['id']} startup {i}: {e}",flush=True)
            else:
                payload=json.dumps(route,sort_keys=True,separators=(",",":"),allow_nan=False)
                verified.append(dict(study="large_turn_depth_search",trace_sha256=hashlib.sha256(payload.encode()).hexdigest(),trace=route))
                encode(args.out/"receipts.json.gz",verified)
                print(f"{h['id']}: full round trip with {turn:.1f} deg turn",flush=True)
                break
            if i>=args.starts:
                break
        audit.append(dict(id=h["id"],checks=dict(flags),full_path=bool(route) and any(v["trace"]["target_id"]==h["id"] for v in verified)))
        encode(args.out/"attempts.json",audit)
    encode(args.out/"receipts.json.gz",verified)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("cad","bank","holds","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--only",nargs="+")
    p.add_argument("--any-entry", action="store_true")
    p.add_argument("--layers",type=int,default=8)
    p.add_argument("--starts",type=int,default=2)
    run(p.parse_args())
