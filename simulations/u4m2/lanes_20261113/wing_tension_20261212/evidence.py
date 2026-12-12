"""Package verified motion separately from static starts and numerical rejections."""
import argparse
from motion_store import load_records,pack
import csv
from limits import J,OUT,PRE,limit,np,save,read_gz,digest,scene as old_scene
from underside import read,scene,incidence
from prove_up import validation
from withdraw import ceiling
from assemble import stress_and_trace,table
from enroute_sorties import confirm_hold
from validate_turn import ReferenceClearance
from publish_replay import ROPE_NAMES
from verify_route import verify

def rows(p):
    with p.open(newline="") as f:return list(csv.DictReader(f))

def audit(w,ports,item,check,name,up,events,series,full=False):
    p=item["trace"]
    key=p["target_id"]
    assert check["id"]==key==w.records[p["capture_owner"]]["id"]
    assert digest(p)==item["trace_sha256"]==check["trace_sha256"]
    assert len(check["checked_edges"])==1+len(p["steering"])
    assert all(e["forward_knots"]==e["reverse_knots"] for e in check["checked_edges"])
    assert min(check["lowest_spatial_rim_gaps_mm"])>=5 and check["sections_checked"]==3
    assert min(check["minimum_recorded_swept_gaps_mm"])>=5
    assert np.isfinite(check["max_M6_deg"]) and check["force_min_N"]>=2.5
    assert check["max_M6_deg"]<=27 or (up and item.get("released_bend"))
    assert check["residual_Nm"]<=2e-7 and check["minimum_boundary_scaled_tangent"]>1e-7
    assert np.isfinite(check["force_max_N"])
    b=np.array(p["root_frame"])
    a=b[:,0]
    g=ports[p["entry_label"]]
    s=np.array(p["support_mm"])
    start,end=(np.asarray(v["root_mm"]) for v in (p["entry"]["knots"][0],p["entry"]["knots"][-1]))
    if up:
        assert g.label.startswith("rib") and g.normal[1]<-.999999 and s[1]<-g.x-5.
        assert a[1]>0 and end[1]>start[1]
        np.testing.assert_allclose(np.cross(end-start,a),0.,atol=2.e-7)
    else:
        assert g.label=="oval"
    if full:
        rerun=verify(w,ports,item)
        assert check["trace_sha256"]==rerun["trace_sha256"]
        for k in ("force_min_N","force_max_N","max_M6_deg","minimum_recorded_swept_gaps_mm","end_after_s","residual_Nm"):
            np.testing.assert_allclose(rerun[k],check[k],rtol=1.e-8,atol=1.e-7)
    c=p["steering"][-1]["knots"][-1]
    gaps,nine=confirm_hold(w,g,ReferenceClearance(g,a,s),c,p["capture_owner"],p["coil_mm"])
    assert len(nine)==9 and len(c["tensions_N"])==12
    snaps=[]
    view=stress_and_trace(w,ports,item,check,events,snaps)
    start_hold=view["capture_s"]-10.
    heating=[x for x in view["stages"] if x["phase"]=="Heating and imaging"]
    assert len(heating)==1 and abs(heating[0]["start_s"]-start_hold)<1.e-8
    assert np.isfinite([r["time_s"] for r in snaps]).all()
    series.extend(snaps)
    f=np.array([x["a"]["tensions_N"] for x in view["stages"]])
    assert f.shape[1]==12
    assert np.isfinite(f).all() and abs(f.max()-check["force_max_N"])<1e-7
    j,k=np.unravel_index(f.argmax(),f.shape)
    peak=view["stages"][j]
    events[-1].update(scenario="Underside" if up else "Previous bench",case=name,
        without_M6_screen=bool(item.get("released_bend")),exceeds_prior_M6_deg=max(0.,check["max_M6_deg"]-27.),tilt_from_vertical_deg=incidence(a),axis_x=a[0],axis_y=a[1],axis_z=a[2],
        insertion_rise_mm=end[1]-start[1],head_peak_at_exposure_N=max(c["tensions_N"]),
        peak_rope=ROPE_NAMES[k],first_peak_s=peak["start_s"],peak_phase=peak["phase"],
        sweep_min_mm=min(check["minimum_recorded_swept_gaps_mm"]),heat_start_s=start_hold,
        cad_owner=p["capture_owner"],camera_first_hits=5,heating_first_hits=5,
        residual_Nm=check["residual_Nm"],**{f"standoff_{q+1}_mm":v for q,v in enumerate(nine)},
        **{r.replace(" ","_")+"_peak_N":f[:,l].max() for l,r in enumerate(ROPE_NAMES)})
    return view

def certified(up,replay=False,full=False):
    d=OUT/("upward" if up else "bench")
    d.mkdir(exist_ok=True)
    w,ports,t=scene() if up else old_scene()
    if replay:
        bundle=load_records(d/"receipts.json.gz")
        checks=read(d/"verified.json")
    else:
        bundle=[]
        checks=[]
        for fp in sorted((J/"verified").glob("*.json")):
            c=read(fp)
            if (c["port"]!="oval")!=up:continue
            item=read_gz(J/"receipts"/(fp.stem+".json.gz"))[0]
            bundle.append(item)
            checks.append(dict(c,case=fp.stem))
    events=[];series=[];views={}
    from train import precise
    chain={}
    for item,c in zip(bundle,checks,strict=True):
        name=c["case"]
        assert c["id"] not in views
        chain[name]=(item,c)
        child=bool(item.get("parent"))
        free=bool(item.get("released_bend"))
        context=precise(free) if child or item.get("precise_anchor") else validation(np.inf,free) if up else limit(ceiling(name))
        with context:
            views[c["id"]]=audit(w,ports,item,c,name,up,events,series,full and not child)
        print("Audited",name,c["force_max_N"],c["recorded_knots"])
    if full and up:
        from confirm_train import validate
        validate(w,ports,t,[name for name,(item,_) in chain.items() if item.get("parent")],replay=chain)
    if not replay:
        save(d/"receipts.json.gz",pack(bundle) if up else bundle)
        save(d/"verified.json",checks)
        if events:
            table(d/"exposures.csv",events)
            table(d/"tensions.csv",series)
    else:
        prior=rows(d/"exposures.csv")
        assert [q["trace_sha256"] for q in events]==[q["trace_sha256"] for q in prior]
        actual=rows(d/"tensions.csv")
        assert len(actual)==len(series)
        for a,b in zip(actual,series):
            for k,v in b.items():
                if type(v)==str:assert a[k]==v
                else: assert abs(float(a[k])-v)<1.e-8
    return w,ports,t,views,events

def controls():
    from fixed import seeds
    cases=[]
    for i,row in sorted(seeds().items()):
        for cap in (30,35,40):
            raw=read(PRE/row["trial"] if cap==30 else OUT/"fixed"/f"{i}_{cap}N.json")
            assert raw["source"]==row["seed"] and raw["id"]==i
            history=raw["history"]
            end=history[-1]
            lo,hi=end["force"]
            cases.append(dict(id=i,seed=row["seed"],cap_N=cap,iterations=len(history),last_status=end["status"],
                last_min_N=lo,last_max_N=hi,last_M6_deg=end["bend"],below_floor=lo<2.5,above_ceiling=hi>cap,
                above_angle=end["bend"]>27.,camera_margin=end["worst_camera_margin"],eligible=len(raw["options"]),
                trial=(("../"+PRE.parent.name+"/results/"+row["trial"]) if cap==30 else f"results/fixed/{i}_{cap}N.json")))
    assert len(cases)==72
    table(OUT/"matched_fixtures.csv",cases)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--bench",action="store_true")
    p.add_argument("--check",action="store_true")
    p.add_argument("--resolve",action="store_true")
    a=p.parse_args()
    if a.bench and not a.check:controls()
    certified(not a.bench,a.check or a.resolve,a.resolve)
