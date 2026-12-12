"""Build one per-fastener ledger for the new orientation and archive search states."""
from limits import np,J,OUT,PRE,SOURCE,save
from underside import read,incidence
from evidence import rows,table
from collections import Counter,defaultdict

def snapshot():
    states={};fits={};shifts={};attempts={};walks={};failures={};seeds={}
    for f in sorted((J/"upward").glob("A*-*_rib-*.json")):seeds[f.stem]=read(f)
    for f in sorted((J/"free").glob("*.json")):fits[f.stem]=read(f)
    for f in sorted((J/"shifts").glob("*.json")):shifts[f.stem]=read(f)
    for f in sorted((J/"holds").glob("*.npz")):
        d=dict(np.load(f))
        states[f.stem]={k:d[k].tolist() for k in ("id","port","z","rest","tension","base","root","bend","stiffness","residual")}
    for f in sorted((J/"proposals").glob("*.npz")):
        d=dict(np.load(f))
        walks[f.stem]={k:x.tolist() for k,x in d.items()}
    for f in sorted((J/"logs").glob("*.json")):attempts[f.stem]=read(f)
    for f in sorted((J/"failures").glob("*.json")):failures[f.stem]=read(f)
    save(OUT/"ranked_starts.json.gz",seeds)
    save(OUT/"starts.json.gz",dict(fits=fits,shifts=shifts,states=states))
    save(OUT/"motions.json.gz",dict(proposals=walks,attempts=attempts,failures=failures))
    return states,fits,attempts,seeds,walks

def run():
    states,fits,attempts,seeds,walks=snapshot()
    d=OUT/"upward"
    targets=read(J/"upward/targets.json")
    candidates=defaultdict(list)
    for n,a in attempts.items():
        if isinstance(a,dict) and a["status"]=="proposal" and a["port"].startswith("rib"):
            assert n in walks
            candidates[a["id"]].append(n)
        elif n.endswith("_extension") and any("assembled" in m for m in a):
            candidates[n[:6]].append(n[:-10])
    screens=rows(OUT/"angle_screen.csv")
    shortlist=defaultdict(list)
    for f in screens:shortlist[f["id"]].append(f)
    events={e["id"]:e for e in rows(d/"exposures.csv")} if (d/"exposures.csv").exists() else {}
    schedule={row["id"]:row for row in rows(d/"stops.csv")}
    assert schedule.keys()==events.keys()
    failed=defaultdict(list)
    for f in (J/"failures").glob("*.json"):
        if f.stem.startswith(("A1-","A2-","A3-")):failed[f.stem[:6]].append(read(f).get("reason","verification failed"))
    for n,v in attempts.items():
        if isinstance(v,dict) and v.get("status")=="blocked" and v.get("port","").startswith("rib"):
            reasons=sorted(v.get("counts",{}))
            failed[v["id"]].append("withdrawal blocked ("+", ".join(reasons)+")")
        elif n.endswith("_extension") and isinstance(v,list):
            failed[n[:6]] += [x["rejected"] for x in v if "rejected" in x]
    verified=read(d/"verified.json") if (d/"verified.json").exists() else []
    assert {v["id"] for v in verified}==set(events)
    parent={r["id"]:r for r in rows(PRE/"fasteners.csv")}
    rank={a["id"]:a for k,a in fits.items() if "_rank0p" in k}
    uncapped={a["id"]:a for k,a in fits.items() if "_unb0p" in k}
    comparison=[]
    direct=[v for v in fits.values() if "_infN_up" in v["name"]]
    allrows=[];pos=[]
    for i,t in enumerate(targets):
        key=t["id"]
        assert i==t["owner"]
        holds=[]
        for case,h in states.items():
            if h["id"]!=key or h["port"]=="oval":continue
            assert h["base"][1][0]>0
            assert np.min(h["tension"])>=2.5 and np.isfinite(h["bend"]).all()
            assert h["bend"][-1]<=27. or "_unb" in case
            fit=fits[case]
            assert fit["result"]=="loaded" and min(fit["gaps_mm"])>=5
            e=dict(id=key,port=h["port"],case=case,tilt_deg=incidence(np.array(h["base"])[:,0]),
                static_minimum_mm=min(fit["gaps_mm"]),peak_N=max(h["tension"]),M6_deg=h["bend"][-1],
                minimum_standoff_mm=min(fit["coil_mm"]),maximum_standoff_mm=max(fit["coil_mm"]))
            pos.append(e)
            holds.append(e)
        r=rank.get(key,{})
        free=uncapped.get(key,{})
        if free:
            assert free.get("upper_N") is None and free.get("M6_limit_deg") is None
            assert r["name"].replace("_rank0","_unb0")==free["name"]
        paired=dict(id=key,port=free.get("port",r.get("port","")),
            prior_result=r.get("result","pending"),free_result=free.get("result","pending"),
            prior_M6_deg=r.get("m6_deg",""),free_M6_deg=free.get("m6_deg",""),
            prior_peak_N=r.get("force_range_N",["",""])[1],free_peak_N=free.get("force_range_N",["",""])[1],
            prior_case=r.get("name",""),free_case=free.get("name",""),
            prior_hold=r.get("result")=="loaded",free_hold=free.get("result")=="loaded")
        comparison.append(paired)
        candidates_here=candidates[key]
        ok=key in events
        state="verified" if ok else "candidate" if candidates_here else "hold" if holds else "open"
        a=events.get(key,{})
        stop=schedule.get(key,{})
        history=" | ".join(sorted(set(failed[key])))
        issue={"verified":"complete simulated round trip","candidate":"candidate without a passing bidirectional check","hold":"loaded holds without a complete motion","open":"no validated hold in the tested starts"}[state]
        starts=shortlist[key]
        assert sorted(v["port"] for v in starts)==["rib-1","rib-2"]
        rec=dict(id=key,area=t["area"],x_mm=t["center_mm"][0],y_mm=t["center_mm"][1],z_mm=t["center_mm"][2],
            status=state,run=stop.get("run",""),exposure_start_s=stop.get("heat_start_s",""),
            capture_s=stop.get("capture_s",""),hold_M6_deg=stop.get("M6_deg",""),hold_peak_N=stop.get("peak_hold_N",""),
            evidence=issue,failed_attempts=history,old_bench_only=parent[key]["evidence"],rigid_tests=sum(int(v["trials"]) for v in starts),
            uncapped_ranked_trial=r.get("name",""),ranked_result=r.get("result","pending"),
            free_trial=paired["free_case"],free_result=paired["free_result"],free_M6_deg=paired["free_M6_deg"],free_peak_N=paired["free_peak_N"],
            ranked_progress=r.get("progress",""),additional_upward_trials=sum(v["id"]==key for v in direct),
            loaded_starts=len(holds),proposed_motion=" | ".join(candidates_here),
            qualified_port=a.get("access",""),verified_tilt_deg=a.get("tilt_from_vertical_deg",""),
            verified_M6_deg=a.get("max_M6_deg",""),verified_peak_N=a.get("tension_max_N",""),verified_gap_mm=a.get("sweep_min_mm",""),
            verified_return_s=a.get("return_s",""),verified_trace=a.get("trace_sha256",""))
        allrows.append(rec)
    assert len(targets)==168 and len(screens)==336 and len(seeds)==336
    table(d/"fasteners.csv",allrows)
    table(d/"holds.csv",pos)
    table(d/"bend_comparison.csv",comparison)
    coverage=Counter(r["status"] for r in allrows)
    status=dict(source_revision=SOURCE,orientation="Both circular openings face down, gravity along negative Y",
        mass_g=500,force_floor_N=2.5,upper_tension_limit_N=None,M6_limit_deg=None,prior_M6_reference_deg=27,min_clearance_mm=5,
        targets=len(targets),rigid_pose_tests=sum(r["rigid_tests"] for r in allrows),ranked_uncapped_trials=len(rank),
        paired_trials=len(uncapped),free_results=Counter(x["result"] for x in uncapped.values()),
        free_loaded_above_27=sum(x["free_hold"] and x["free_M6_deg"]>27 for x in comparison),
        gain=sum(x["free_hold"] and not x["prior_hold"] for x in comparison),
        lost_in_new_search=sum(not x["free_hold"] and x["prior_hold"] for x in comparison if x["free_case"]),
        both=sum(x["free_hold"] and x["prior_hold"] for x in comparison),
        ranking_outcomes=Counter(v["result"] for v in rank.values()),unique_by_deepest_level=coverage,
        static_holds=len(pos),candidate_ids=sorted(k for k,v in candidates.items() if v),
        motion_above_reference=[i for i in sorted(events) if float(events[i]["max_M6_deg"])>27.],
        verified_ids=sorted(events),verified_percent=round(len(events)*100/168,4),
        open_ids=[v["id"] for v in allrows if v["status"]!="verified"],installed_verified=0)
    save(d/"coverage.json",status)
    print("Orientation ledger",dict(coverage),len(rank),status["rigid_pose_tests"])
    return allrows
if __name__=="__main__":run()
