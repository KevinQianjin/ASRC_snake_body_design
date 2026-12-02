"""Add measured, separately timed exposures at saved inboard equilibria of the same verified trajectory."""
from collections import Counter, defaultdict
from itertools import pairwise
import numpy as np

from port_study import digest, get_baseline, read_gz
from aim_windows import AXIAL_MM, FRONT, GRID, optical
from connected_pairs import support
from publish_replay import timeline
from rod_catalog import LENS_PLANE_MM
from validate_turn import ReferenceClearance


def confirm_hold(scene,gate,guard,knot,owner,reported_coil):
    nodes=np.asarray(knot["nodes_mm"]);head=nodes[-1];frame=np.asarray(knot["head_frame"])
    assert gate.keeps_inboard(head,frame)
    gaps=guard.static(scene,nodes,frame)
    assert min(gaps)>=5. and knot["scaled_tangent"]>0. and knot["equilibrium_residual_Nm"]<=2e-7
    ok,coil=optical(scene,gate.probe,owner,head[None],frame[None],Counter())
    assert len(ok)==1
    np.testing.assert_allclose(coil[0],reported_coil,atol=1e-6,rtol=0.)
    axis=frame[:,0];lens=head+LENS_PLANE_MM*axis
    # Check the first native owner ray by ray and compare the nine individual coil distances.
    for point in scene.centers[5*owner:5*(owner+1)]:
        heating=point-((point-lens)@axis-AXIAL_MM)*axis
        for origin in (lens,heating):
            distances,faces=scene.first_hit(origin[None],point[None])
            assert faces[0]>=0 and scene.part_ids[faces[0]]==owner
            assert abs(distances[0]-np.linalg.norm(point-origin))<=.85
    nine=[]
    for corner in (GRID*np.r_[0.,gate.probe.span]+FRONT)@frame.T+head:
        d,_=scene.first_hit(corner[None],(corner+70.*axis)[None]);nine.append(d[0])
    np.testing.assert_allclose([min(nine),max(nine)],coil[0],atol=1e-6,rtol=0.)
    assert 3.<=min(nine)<=max(nine)<=28.
    return list(gaps),list(map(float,nine))


def make(scene,gate,motion,extras,canonical,durations):
    single=timeline(scene,gate.probe,motion,gate)
    guard=ReferenceClearance(gate,np.asarray(motion["root_frame"])[:,0],support(motion))
    origin=motion["entry"]["knots"][-1]
    relative=lambda k:np.subtract(k["nodes_mm"][-1],k["root_mm"])
    direction=lambda k:np.asarray(k["head_frame"])[:,0]
    moving={}
    after=len(motion["entry"]["knots"])-1
    travel=0.
    for ei,edge in enumerate(motion["steering"]):
        for ki,(before,end) in enumerate(pairwise(edge["knots"]),1):
            travel+=np.linalg.norm(np.subtract(end["root_mm"],before["root_mm"]))
            moving[ei,ki]=(after,travel,end)
            after+=1
    stops=defaultdict(list)
    for target,offer in extras.items():
        entry=canonical[target]
        index,distance,knot=moving[offer["steering_edge"],offer["knot"]]
        margins,nine=confirm_hold(scene,gate,guard,knot,entry["capture_owner"],offer["coil_mm"])
        event=dict(id=target,owner=entry["capture_owner"],trace_sha256=digest(entry),coil_mm=offer["coil_mm"],
                   nine_coil_distances_mm=nine,camera_and_heating_first_owner_rays=10,turn_deg=float(np.degrees(np.arccos(
                       np.clip(direction(origin)@direction(knot),-1.,1.)))),tip_mm=float(np.linalg.norm(relative(origin)-relative(knot))),
                   feed_mm=float(distance),source_steering_edge=offer["steering_edge"],source_knot=offer["knot"])
        stops[index].append((event,margins))
    if not stops:return None
    events=[];timing=[];elapsed=0.;margins=[];loads=[]
    def add(length,label,j,hold_index,gap,force):
        nonlocal elapsed
        timing.append([elapsed,elapsed+length,label,j,hold_index]);elapsed+=length
        margins.append(gap);loads.append(force)
    static=[]
    for j,s in enumerate(single["stages"]):
        start=elapsed
        add(s["end_s"]-s["start_s"],s["phase"],j,None,s["gaps_mm"],s["a"]["tensions_N"])
        if s["phase"]=="Heating and imaging":
            events.append(dict(id=motion["target_id"],owner=motion["capture_owner"],trace_sha256=digest(motion),
                               exposure_start_s=start,capture_s=elapsed,turn_deg=single["pose_turn_deg"],tip_mm=single["tip_from_steering_mm"],
                               feed_mm=single["feed_assist_mm"],coil_mm=single["coil_mm"]))
        for event,gap in sorted(stops.get(j,[]),key=lambda item:item[0]["id"]):
            ix=len(static);static.append(gap)
            add(1.5,"Settling",j,ix,gap,s["b"]["tensions_N"]);event["exposure_start_s"]=elapsed
            add(10.,"Heating and imaging",j,ix,gap,s["b"]["tensions_N"]);event["capture_s"]=elapsed
            events.append(event)
    assert events[-1]["id"]==motion["target_id"] and len(stops)<=len(events)-1
    assert len({e["id"] for e in events})==len(events)
    np.testing.assert_allclose(elapsed,single["duration_s"]+11.5*(len(events)-1),atol=1e-7,rtol=0.)
    lo,hi=float(np.min(loads)),float(np.max(loads))
    assert lo>=2.5 and hi<=30.
    total=sum(durations[e["id"]] for e in events)
    ident="_".join(e["id"] for e in events)
    summary=dict(id=ident,port=motion["entry_label"],events=events,external_setups=1,exposures=len(events),
                 method="Additional thermal exposures on one verified motion",motion_sha256=digest(motion),motion_target=motion["target_id"],
                 duration_s=elapsed,independent_round_trip_sum_s=total,duplicate_travel_avoided_s=total-elapsed,
                 min_gaps_mm=np.min(margins,axis=0).tolist(),force_range_N=[lo,hi],timed_intervals=len(timing))
    plan=dict(owner=motion["capture_owner"],motion_sha256=digest(motion),intervals=timing,hold_margins_mm=static)
    return summary,dict(source_replay=plan,duration_s=elapsed,capture_s=events[-1]["capture_s"],gaps_mm=summary["min_gaps_mm"])


def build(scene,ports,out):
    _,known=get_baseline()
    candidates=read_gz(out/"route_receipts.json.gz")
    canonical={**known,**{v["trace"]["target_id"]:v["trace"] for v in candidates}}
    selected={digest(v):v for v in canonical.values()}
    cases=read_gz(out/"search_records.json.gz")
    records=[r for label,rows in cases.items() if label.startswith("enroute") for r in rows if "loaded_knot_target_pairs" in r.get("checks",{})]
    options=defaultdict(dict)
    for row in records:
        if row["id"] not in canonical:continue
        for offer in row["offers"]:
            h=offer["parent_sha256"]
            if h in selected:options[h][row["id"]]=offer
    durations={}
    for h,extras in options.items():
        for target in [*extras,selected[h]["target_id"]]:
            if target not in durations:
                r=canonical[target];g=ports[r["entry_label"]]
                durations[target]=timeline(scene,g.probe,r,g)["duration_s"]
    result={}
    for h,extras in options.items():
        r=selected[h]
        item=make(scene,ports[r["entry_label"]],r,extras,canonical,durations)
        if item and (item[0]["id"] not in result or result[item[0]["id"]][0]["duration_s"]>item[0]["duration_s"]):
            result[item[0]["id"]]=item
    return result
