"""Connect a loaded acquisition to the exterior by choosing a different axial depth along each saved turn."""
import argparse
from collections import Counter
from pathlib import Path
import json
import time

import numpy as np

from port_study import Wing, NativeClearance, digest, gates, get_baseline, save
from active_motion import Rejected, Transitions
from aim_windows import optical
from mirrored_routes import reflected_motion
from place_routes import FAILURES, labels, preload, prepare
from publish_replay import timeline
from rod_catalog import HEAD_COM_MM,yaw_matrix
from solve_routes import angles_of,encode_edge,register,recheck_reverse
from transfer_routes import entering_with_pose


def adapt(scene,gate,target,source,offer,flags,width,divisions,max_edges):
    old=source["path"];rot=yaw_matrix(offer["angle_deg"]); shift=np.array(offer["shift_mm"])
    base=rot@source["base"];axis=base[:,0];angles=angles_of(base)
    support=rot@source["support"]+shift
    guard=NativeClearance(gate,axis,support)
    blank={k:[] for k in ("z","rest","stiffness","pitch","roll")};blank["com_mm"]=HEAD_COM_MM
    model=Transitions(blank,pose_clearance=guard.static,feed_clearance=guard.feed)
    known={}
    def put(k):
        sig=tuple(k["z"]),tuple(k["commands_mm"])
        if sig not in known:known[sig]=register(model,angles,np.array(k["z"]),np.array(k["commands_mm"]).reshape(3,4)/1000.,k["scaled_tangent"])
        return known[sig]
    seed=old["entry"]["knots"][-1]
    marks=[seed]; bridges=[]
    for ed in old["steering"]:
        knots=ed["knots"]; a,b=put(knots[0]),put(knots[-1])
        preload(model,angles,source["base"],ed,a,b)
        ends=np.unique(np.linspace(0,len(knots)-1,min(divisions+1,len(knots))).round().astype(int))
        for u,v in zip(ends,ends[1:]):
            marks.append(knots[v]);bridges.append(knots[u:v+1])
    last=marks[-1];root=rot@last["root_mm"]+shift
    depths=np.array([(np.asarray(k["root_mm"])-last["root_mm"])@source["base"][:,0] for k in marks])
    frames=[rot@np.array(k["head_frame"]) for k in marks]
    nodes=[(np.array(k["nodes_mm"])-k["root_mm"])@rot.T for k in marks]
    if not gate.keeps_inboard(root+nodes[-1][-1],frames[-1]):raise Rejected("capture_not_inboard")
    ids,coils=optical(scene,gate.probe,target["owner"],(root+nodes[-1][-1])[None],frames[-1][None],flags)
    if not len(ids):raise Rejected("native_five_point_acquisition")
    # Work backwards from the exact capture. Every retained frontier member already
    # has a certified inboard moving-body path ending at that same exposure pose.
    frontier=[(0.,[],[0.])]
    attempted=0
    for i in range(len(marks)-2,-1,-1):
        candidates=[]
        left,right=put(marks[i]),put(marks[i+1])
        nominal=depths[i]
        for h,(d1,arcs,ds) in enumerate(frontier):
            reference=nominal+(d1-depths[i+1])*.65
            test=np.unique(np.round(np.r_[nominal,reference+np.array([0,-4,4,-10,10,-22,22,-40,40,-80,60,-140,-230]),d1],3))
            for d0 in test:
                if not 0.<=((root+d0*axis)-support)@axis<=1084.:continue
                try:
                    gap=guard.static(scene,root+d0*axis+nodes[i],frames[i])
                    if min(gap[:2])<=5.25:raise Rejected("endpoint_reserve")
                    # Screen the actual stored equilibrium at the midpoint before an expensive transition.
                    samples=bridges[i]
                    if len(samples)>2:
                        k=samples[len(samples)//2]
                        orig_a=np.asarray(marks[i]["root_mm"]); orig_b=np.asarray(marks[i+1]["root_mm"])
                        diff=orig_b-orig_a
                        u=float((np.asarray(k["root_mm"])-orig_a)@diff/(diff@diff)) if diff@diff>1e-8 else .5
                        n=(np.array(k["nodes_mm"])-k["root_mm"])@rot.T
                        gap_mid=guard.static(scene,root+((1.-u)*d0+u*d1)*axis+n,rot@k["head_frame"])
                        if min(gap_mid[:2])<=5.25:raise Rejected("midpoint_reserve")
                except FAILURES as err:flags["sample_"+str(err)]+=1;continue
                score=abs(d0-reference)+.25*abs(d1-d0)-.6*min(*gap,20.)
                candidates.append((score,float(d0),h))
        retained=[]
        for _,d0,h in sorted(candidates):
            if any(abs(d0-q[0])<3.5 for q in retained):continue
            d1,previous,ds=frontier[h]
            try:
                attempted+=1
                if attempted>max_edges:raise TimeoutError("per_placement_edge_budget")
                edge=model.certify(scene,left,right,base,root+d0*axis,root+d1*axis,fine=True)
                recheck_reverse(scene,model,base,left,right,[("steer_and_feed",edge)])
            except FAILURES as err:
                flags["adaptive_"+str(err)]+=1;continue
            flags["terminal_connected_edges"]+=1
            arcs=[edge,*previous];steps=[d0,*ds]
            try:
                entry=entering_with_pose(scene,gate,guard,model,left,base,root+d0*axis)
            except FAILURES as err:flags["entry_"+str(err)]+=1
            else:
                first=marks[i];head_a=np.asarray(first["head_frame"])[:,0];head_b=np.asarray(last["head_frame"])[:,0]
                turn=np.degrees(np.arccos(np.clip(head_a@head_b,-1.,1.)))
                tip=np.linalg.norm(nodes[-1][-1]-nodes[i][-1])
                route=dict(target_id=target["id"],area=target["area"],capture_owner=target["owner"],entry_label=gate.label,
                           root_frame=base.tolist(),pose_angles_deg=angles,support_mm=support.tolist(),coil_mm=coils[0].tolist(),
                           source_anchor_id=old["target_id"],active_axis_turn_deg=float(turn),active_tip_displacement_mm=float(tip),
                           feed_assist_mm=float(np.abs(np.diff(steps)).sum()),root_depths_mm=steps,
                           geometry_scope="Three supplied panels; variable-depth reverse-connected steering",
                           entry=encode_edge(entry,base),steering=[dict(phase="steer_and_feed",**encode_edge(e,base)) for e in arcs])
                timeline(scene,gate.probe,route,gate)
                return dict(study="exterior_to_backwards_connected_capture",trace_sha256=digest(route),trace=route)
            retained.append((d0,arcs,steps))
            if len(retained)>=width:break
        if not retained:raise Rejected("terminal_frontier_open_at_layer_"+str(i))
        frontier=retained
    raise Rejected("no_connected_exterior_placement")


def run(a):
    scene=Wing(a.cad);ports=gates(scene,a.ports)
    for label,g in ports.items():g.label=label
    _,base=get_baseline();sources=prepare(scene,base)
    targets={r["id"]:r for r in scene.records}
    allcases=[]
    for f in sorted(a.proposals.glob("*.json")):
        if f.name.endswith(".offers.json"):continue
        r=json.loads(f.read_text())
        if a.only and r["id"] not in a.only:continue
        for rank,o in enumerate(r["offers"]):
            allcases.append((rank,-o["min_boundary_mm"],r["id"],o))
    a.out.mkdir(parents=True,exist_ok=True); prepared={}
    for rank,score,identifier,o in sorted(allcases,key=lambda row:row[:3]):
        found=any((p/(identifier+".receipt.json.gz")).exists() for p in [a.out,*(a.skip_results or [])])
        if found:continue
        proof=a.out/(identifier+".receipt.json.gz"); status=a.out/(identifier+"_"+str(rank)+".json")
        if status.exists():continue
        flags=Counter();result=None
        s=o["source"]
        if s not in prepared:
            if len(prepared)>=4:prepared.clear()
            prepared[s]=reflected_motion(sources[s]) if a.mirrored else sources[s]
        try:
            result=adapt(scene,ports[o["port"]],targets[identifier],prepared[s],o,flags,a.width,a.divisions,a.max_edges)
        except (*FAILURES,TimeoutError,AssertionError) as err:flags[str(err)[:160] or "path_validation"]+=1
        if result:save(proof,[result])
        save(status,dict(id=identifier,port=o["port"],offer=o,drive="adaptive depth graph",completed=bool(result),checks=flags))
        print(identifier,rank,"route" if result else "open",dict(flags),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","proposals","out"):p.add_argument(k,type=Path)
    p.add_argument("--divisions",type=int,default=1);p.add_argument("--width",type=int,default=2)
    p.add_argument("--max-edges",type=int,default=30);p.add_argument("--mirrored",action="store_true")
    p.add_argument("--skip-results",nargs="+",type=Path);p.add_argument("--only",nargs="+")
    run(p.parse_args())
