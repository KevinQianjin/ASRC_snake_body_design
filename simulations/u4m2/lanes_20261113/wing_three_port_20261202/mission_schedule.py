"""Select the fewest certified source-panel round trips that cover the current verified subset."""
from itertools import pairwise
import csv
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix

from port_study import digest,get_baseline,read_gz,save
from publish_replay import EXPOSURE_S,ROPE_NAMES,SETTLE_S,moving_time


def standalone(route):
    travel=sum(moving_time(a,b) for e in (route["entry"],*route["steering"]) for a,b in pairwise(e["knots"]))
    return 2.*travel+SETTLE_S+EXPOSURE_S


def margins(out,records):
    by_id={};rows=[]
    for ident,checksum,route in records:
        segments=[route["entry"],*route["steering"]]
        knots=[k for s in segments for k in s["knots"]]
        f=np.asarray([v["tensions_N"] for v in knots])
        low=float(f.min());high=float(f.max())
        gap=np.min([s["gaps_mm"] for s in segments]+[knots[-1]["gaps_mm"]],axis=0)
        bend=max(k["bend_deg"][-1] for k in knots)
        assert low>=2.5 and high<=30. and min(gap)>=5. and bend<=27.
        row=dict(id=ident,port=route["entry_label"],trace_sha256=checksum,min_N=low,max_N=high,
                 least_loaded_rope=ROPE_NAMES[np.unravel_index(np.argmin(f),f.shape)[1]],
                 most_loaded_rope=ROPE_NAMES[np.unravel_index(np.argmax(f),f.shape)[1]],
                 lower_tension_reserve_N=low-2.5,upper_tension_reserve_N=30.-high,
                 M6_max_deg=bend,M6_reserve_deg=27.-bend,body_bound_mm=gap[0],probe_bound_mm=gap[1],rear_bound_mm=gap[2])
        rows.append(row);by_id.setdefault(ident,[]).append(row)
    with (out/"operating_margins.csv").open("w",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    thresholds=[]
    for floor,ceiling in ((2.5,30.),(2.5,29.5),(2.75,29.75),(3.,29.)):
        ids=sorted(i for i,group in by_id.items() if any(r["min_N"]>=floor and r["max_N"]<=ceiling for r in group))
        thresholds.append(dict(floor_N=floor,ceiling_N=ceiling,fasteners=len(ids),ids=ids))
    save(out/"tension_reserve.json",dict(scope="Numerical reserves from the archived rope loads. Each cap counts once if any verified trace meets both limits. Friction, sensor error and available actuator torque require separate evidence.",
                              tested_receipts=len(rows),fasteners=len(by_id),thresholds=thresholds))


def build(out,shared):
    _,canonical=get_baseline()
    for item in read_gz(out/"route_receipts.json.gz"):
        r=item["trace"];canonical[r["target_id"]]=r
    targets=sorted(canonical);cols=[];durations={};by_hash={}
    for ident in targets:
        r=canonical[ident]
        durations[ident]=standalone(r);checksum=digest(r);by_hash[checksum]=durations[ident]
        cols.append(dict(id=ident,kind="individual",targets=[ident],duration_s=durations[ident],port=r["entry_label"],trace_sha256=checksum))
    alternatives=read_gz(out/"alternate_receipts.json.gz")
    for entry in alternatives:by_hash[entry["trace_sha256"]]=standalone(entry["trace"])
    margins(out,[(c["id"],c["trace_sha256"],canonical[c["id"]]) for c in cols]+
            [(e["trace"]["target_id"],e["trace_sha256"],e["trace"]) for e in alternatives])
    for name,(s,_) in sorted(shared.items()):
        ids=[v["id"] for v in s["events"]]
        np.testing.assert_allclose(sum(by_hash[e["trace_sha256"]] for e in s["events"]),s["independent_round_trip_sum_s"],atol=1e-6,rtol=0.)
        cols.append(dict(id=name,kind="shared",targets=ids,duration_s=s["duration_s"],port=s["port"]))
    hits=csc_matrix([[int(t in c["targets"]) for c in cols] for t in targets])
    cover=LinearConstraint(hits,np.ones(len(targets)),np.inf)
    size=len(cols);ones=np.ones(size)
    settings=dict(bounds=Bounds(np.zeros(size),ones),integrality=ones,options={"time_limit":20.,"mip_rel_gap":0.})
    fewest=milp(ones,constraints=[cover],**settings)
    if not fewest.success:raise ValueError("Unresolved minimum-entry schedule: "+fewest.message)
    count=int(round(fewest.fun))
    by_time=milp([c["duration_s"] for c in cols],constraints=[cover,LinearConstraint(ones,count,count)],**settings)
    if not by_time.success:raise ValueError("Unresolved secondary schedule time: "+by_time.message)
    selected=[v for v,x in zip(cols,by_time.x,strict=True) if x>.5]
    selected.sort(key=lambda c:(min(c["targets"]),c["id"]))
    visited=set();captures=0
    for c in selected:
        c["new_fasteners_in_display_order"]=[x for x in c["targets"] if x not in visited]
        captures+=len(c["targets"]);visited.update(c["targets"])
    assert len(selected)==count and visited==set(targets)
    separate=sum(durations.values());nominal=sum(c["duration_s"] for c in selected)
    np.testing.assert_allclose(nominal,by_time.fun,atol=1e-6)
    return dict(scope="Verified native-panel targets and supplied candidate routes. Exterior fixture changes, installed access and physical detection are outside this schedule.",
                objective=["Minimum number of outside-to-outside entries","Minimum modeled motion and exposure time at that entry count"],
                fasteners=len(targets),open_fasteners=168-len(targets),individual_options=len(targets),shared_options=len(shared),
                minimum_entries=count,single_entries=sum(c["kind"]=="individual" for c in selected),shared_entries=sum(c["kind"]=="shared" for c in selected),
                exposures=captures,repeated_exposures=captures-len(visited),separate_time_s=separate,selected_time_s=nominal,
                nominal_time_saved_s=separate-nominal,entry_dual_bound=float(fewest.mip_dual_bound),entry_gap=float(fewest.mip_gap),
                time_dual_bound_s=float(by_time.mip_dual_bound),time_gap=float(by_time.mip_gap),runs=selected)
