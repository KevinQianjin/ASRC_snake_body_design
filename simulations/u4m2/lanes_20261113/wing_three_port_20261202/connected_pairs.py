"""Join independently replayed parent and neighbour scans into a continuous two-exposure sortie."""
from itertools import pairwise
from pathlib import Path

import numpy as np

from port_study import digest, get_baseline, read_gz
from publish_replay import timeline


def support(route):
    if "support_mm" in route:return np.asarray(route["support_mm"])
    axis=np.asarray(route["root_frame"])[:,0]
    return np.asarray(route["steering"][-1]["knots"][-1]["root_mm"])-1020.*axis


def stitch(wing,port,parent,child):
    stage=child["source_anchor_phase"]
    assert child["source_anchor_id"]==parent["target_id"] and parent["target_id"]!=child["target_id"]
    np.testing.assert_allclose(parent["root_frame"],child["root_frame"],atol=2e-6,rtol=0.)
    np.testing.assert_allclose(support(parent),support(child),atol=2e-6,rtol=0.)
    p_edges=[parent["entry"],*parent["steering"]];c_edges=[child["entry"],*child["steering"]]
    assert stage<len(p_edges) and stage<len(c_edges)
    def same(a,b):
        for key in ("nodes_mm","head_frame","root_mm","commands_mm","tensions_N","bend_deg"):
            np.testing.assert_allclose(a[key],b[key],atol=2e-6,rtol=0.)
    for i in range(stage+1):
        same(p_edges[i]["knots"][0],c_edges[i]["knots"][0])
        same(p_edges[i]["knots"][-1],c_edges[i]["knots"][-1])
    knot=p_edges[stage]["knots"][-1]
    if not port.keeps_inboard(np.array(knot["nodes_mm"][-1]),np.array(knot["head_frame"])):
        return None
    first=timeline(wing,port.probe,parent,port);second=timeline(wing,port.probe,child,port)
    nfirst=sum(len(e["knots"])-1 for e in p_edges);nsecond=sum(len(e["knots"])-1 for e in c_edges)
    joined_first=sum(len(e["knots"])-1 for e in p_edges[:stage+1])
    joined_second=sum(len(e["knots"])-1 for e in c_edges[:stage+1])
    after_first=nfirst+2
    phases=[*first["stages"][:after_first+(nfirst-joined_first)],*second["stages"][joined_second:]]
    for a,b in pairwise(phases):same(a["b"],b["a"])
    same(phases[0]["a"],phases[-1]["b"])
    clock=0.;view=[];events=[]
    for interval in phases:
        duration=interval["end_s"]-interval["start_s"]
        assert duration>=0.
        view.append({**interval,"start_s":clock,"end_s":clock+duration})
        if interval["phase"]=="Heating and imaging":
            ix=len(events);trace=(parent,child)[ix];ref=(first,second)[ix]
            assert view[-2]["phase"]=="Settling"
            np.testing.assert_allclose([duration,view[-2]["end_s"]-view[-2]["start_s"]],[10.,1.5],atol=1e-8)
            events.append(dict(id=trace["target_id"],owner=trace["capture_owner"],exposure_start_s=clock,capture_s=clock+duration,
                               coil_mm=ref["coil_mm"],turn_deg=ref["pose_turn_deg"],tip_mm=ref["tip_from_steering_mm"],
                               feed_mm=ref["feed_assist_mm"],trace_sha256=digest(trace)))
        clock+=duration
    assert len(events)==2 and sum(v["phase"]=="Withdrawal" for v in view)==1
    loads=np.array([s["a"]["tensions_N"] for s in view]);gaps=np.min([s["gaps_mm"] for s in view],axis=0)
    standalone=first["duration_s"]+second["duration_s"]
    d=dict(id=parent["target_id"]+"_"+child["target_id"],port=child["entry_label"],events=events,root_frame=parent["root_frame"],
           common_phase_index=stage,junction_head_mm=knot["nodes_mm"][-1],external_setups=1,exposures=2,
           duration_s=clock,independent_round_trip_sum_s=standalone,duplicate_travel_avoided_s=standalone-clock,
           min_gaps_mm=gaps.tolist(),force_range_N=[float(loads.min()),float(loads.max())],timed_intervals=len(view))
    replay={**second,"stages":view,"duration_s":clock,"capture_s":events[-1]["capture_s"],"gaps_mm":gaps.tolist()}
    return d,replay


def build(wing,ports,result):
    _,baseline=get_baseline();eligible={**baseline}
    items=[*read_gz(result/"route_receipts.json.gz"),*read_gz(result/"alternate_receipts.json.gz")]
    for item in items:eligible[item["trace"]["target_id"]]=item["trace"]
    pairs={}
    for item in items:
        route=item["trace"];origin=route.get("source_anchor_id");label=route["entry_label"]
        if "source_anchor_phase" not in route or origin not in eligible:continue
        target=route["target_id"]
        # A target can have several verified receipts. Use the parent with this exact fixture.
        sources=[baseline[origin]] if origin in baseline else []
        sources.extend(v["trace"] for v in items if v["trace"]["target_id"]==origin)
        for parent in sources:
            if parent["entry_label"]!=label or not np.allclose(route["root_frame"],parent["root_frame"],rtol=0.,atol=1e-8):continue
            if not np.allclose(support(route),support(parent),rtol=0.,atol=1e-7):continue
            try:pair=stitch(wing,ports[label],parent,route)
            except AssertionError:continue
            if pair:
                key=origin+"_"+target
                if key not in pairs or pair[0]["duration_s"]<pairs[key][0]["duration_s"]:pairs[key]=pair
    return pairs
