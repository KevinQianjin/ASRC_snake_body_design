"""Cross-check the published timelines, trials, captures and carriage certificates."""
from collections import Counter
from motion_store import load_records
from csv import DictReader
from pathlib import Path
import sys, json
import numpy as np

R=Path(__file__).resolve().parent/"results"
D=R/"upward"
def read(file):
    return json.loads(file.read_text())

def csv_rows(file):
    with file.open(newline="") as f: return list(DictReader(f))

def axis_check(runs):
    from underside import scene
    from train import precise
    from refined import Refined
    from validate_turn import ReferenceClearance
    w,ports,_=scene()
    audit=[]
    for run in runs:
        gate=ports[run["access"]]
        s=np.array(run["support_mm"])
        axis=np.array(run["root_frame"])[:,0]
        assert axis[1]>0 and s@gate.normal>gate.x+5
        np.testing.assert_allclose(gate.normal,[0,-1,0],atol=1e-12)
        far=s+run["support_range_mm"][1]*axis
        if far@gate.normal-gate.x>36.5: continue
        rec=dict(run=run["run"],support_mm=s.tolist(),axis=axis.tolist())
        with precise():
            for cls in Refined,ReferenceClearance:
                guard=cls(gate,axis,s)
                value=guard.rear_gap(w,far)
                rec[cls.__name__]=guard._vertical_audit
                assert guard._vertical_bound>=5.
                assert value==guard._vertical_bound
        assert abs(rec["Refined"]["lower_mm"]-rec["ReferenceClearance"]["lower_mm"])<1e-7
        audit.append(rec)
    dest=D/"carriage.json"
    if "--record" in sys.argv:dest.write_text(json.dumps(audit,indent=2)+"\n")
    else:assert read(dest)==audit
    print("Approach certificates",[(r["run"],r["Refined"]["lower_mm"]) for r in audit])

def check(complete):
    meta,coverage=read(D/"continuous.json"),read(D/"coverage.json")
    targets=csv_rows(D/"fasteners.csv")
    shots=csv_rows(D/"stops.csv")
    exposed=csv_rows(D/"exposures.csv")
    all_samples=csv_rows(D/"continuous_tensions.csv")
    segments=csv_rows(D/"segments.csv")
    alternate=csv_rows(R/"bench/exposures.csv")
    assert len(targets)==len({t["id"] for t in targets})==168
    assert coverage["unique_by_deepest_level"]==Counter(x["status"] for x in targets)
    assert coverage["rigid_pose_tests"]==sum(int(x["rigid_tests"]) for x in targets)==10162144
    assert all(v["access"]=="oval" and v["scenario"]=="Previous bench" for v in alternate)
    assert all(v["access"].startswith("rib") and v["scenario"]=="Underside" for v in exposed)
    if complete:
        assert coverage["ranked_uncapped_trials"]==168 and all(x["ranked_result"]!="pending" for x in targets)
    assert coverage["M6_limit_deg"] is None
    if complete:
        pairs=csv_rows(D/"bend_comparison.csv")
        assert len(pairs)==168 and coverage["paired_trials"]==168
        assert all(v["free_result"]!="pending" and v["prior_result"]!="pending" for v in pairs)
        assert sum(v["prior_result"]=="loaded" for v in pairs)==48
        assert Counter(v["free_result"] for v in pairs)==coverage["free_results"]
        assert sum(v["free_result"]=="loaded" and float(v["free_M6_deg"])>27. for v in pairs)==coverage["free_loaded_above_27"]
    assert coverage["upper_tension_limit_N"] is None and coverage["mass_g"]==500
    assert len(shots)==len(exposed)==len(set(x["id"] for x in shots))==meta["unique_targets"]
    assert sorted(x["id"] for x in shots)==sorted(x["id"] for x in targets if x["status"]=="verified")
    receipts=load_records(D/"receipts.json.gz")
    hashes={v["trace"]["target_id"]:v["trace_sha256"] for v in receipts}
    assert hashes=={x["id"]:x["trace_sha256"] for x in shots}=={x["id"]:x["trace_sha256"] for x in exposed}
    for row in targets:
        if row["status"]!="verified":
            assert row["run"]==row["capture_s"]==""
        else:
            stop=next(s for s in shots if s["id"]==row["id"])
            assert row["capture_s"]==stop["capture_s"] and row["run"]==stop["run"]
    for e in exposed:
        assert all(3<=float(e[f"standoff_{i}_mm"])<=28 for i in range(1,10))
        assert e["camera_first_hits"]==e["heating_first_hits"]=="5"
        assert float(e["insertion_rise_mm"])>0 and float(e["axis_y"])>0
        assert float(e["min_tangent"])>1e-7 and float(e["residual_Nm"])<=2e-7
    assert len(meta["runs"])==meta["entries"]
    ropes=[k for k in all_samples[0] if k.endswith("_N")]
    cmd=[k for k in all_samples[0] if k.endswith("_command_mm")]
    assert len(ropes)==len(cmd)==12
    for run in meta["runs"]:
        tag=str(run["run"])
        ptr=[x for x in all_samples if x["id"]=="Run "+tag]
        stops=[x for x in shots if x["run"]==tag]
        seq=[x for x in segments if x["run"]==tag]
        assert [x["id"] for x in stops]==run["ids"]
        assert seq[0]["depth"]==seq[-1]["depth"]=="1"
        stack=[]
        for e in seq:
            if e["direction"]=="forward":stack.append(e["edge"])
            else:assert stack.pop()==e["edge"]
        assert not stack and all(x["depth"]!="1" for x in seq[1:-1])
        assert len(seq)==run["unique_edges"]*2
        assert ptr[0]["phase"]=="Insertion" and ptr[-1]["phase"]=="Returned outside"
        def column(key):return np.array([float(v[key]) for v in ptr])
        times=column("time_s")
        assert times[0]==0 and np.min(np.diff(times))>0
        assert min(column(k).min() for k in ["rear_bound_mm","head_bound_mm","body_bound_mm"])>=5.
        assert np.isfinite(column("M6_deg")).all()
        assert abs(column("M6_deg").max()-run["max_M6_deg"])<1e-7
        assert run["above_27_deg"]==bool(column("M6_deg").max()>27.)
        forces=np.column_stack([column(k) for k in ropes])
        assert forces.min()>=2.5 and abs(forces.max()-run["tension_max_N"])<1e-7
        assert abs(times[-1]-run["return_s"])<1.e-7
        for key in ropes+cmd+["head_x_mm","head_y_mm","head_z_mm","axis_x","axis_y","axis_z"]:
            a=column(key)
            assert np.isfinite(a).all() and abs(a[0]-a[-1])<1.e-6
        indices=[i for i,x in enumerate(ptr) if x["phase"]=="Heating and imaging"]
        assert len(indices)==len(stops)
        for i,stop in zip(indices,stops):
            assert ptr[i-1]["phase"]=="Settling"
            np.testing.assert_allclose(times[i-1:i+2],[float(stop[k]) for k in ["settle_start_s","heat_start_s","capture_s"]],rtol=0,atol=1.e-7)
            np.testing.assert_allclose(np.diff(times[i-1:i+2]),[1.5,10.],rtol=0,atol=1.e-7)
            assert abs(float(stop["peak_hold_N"])-forces[i].max())<1e-7
        print("Timing and return verified",tag,len(ptr),len(stops),round(times[-1],4))
    assert abs(sum(float(v["return_s"]) for v in exposed)-meta["separate_s"])<1e-6
    assert abs(meta["separate_s"]-meta["combined_s"]-meta["saved_s"])<1e-6
    if "--axis" in sys.argv:axis_check(meta["runs"])
if __name__=="__main__":check("--partial" not in sys.argv)
