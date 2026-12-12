"""Build continuous visits from verified common prefixes and exact reverse edges.

Use each unique transition outward and back once. Each target receives
its own settle and exposure, including when imaged on the return branch.
No shift of the support or external reset is permitted inside one entry.
"""
from collections import defaultdict
from motion_store import load_records
import numpy as np
from limits import OUT,save,digest
from evidence import certified,table
from confirm_train import relocate
from underside import read,incidence
from publish_replay import ROPE_NAMES,SETTLE_S,EXPOSURE_S
from assemble import record

DEST=OUT/"upward"
def segments(route):
    return [route["entry"],*route["steering"]]

def parts(route,view):
    e=segments(route)
    n=[len(a["knots"])-1 for a in e]
    m=sum(n)
    stages=view["stages"]
    assert len(stages)==2*m+2
    i=0
    for edge,k in zip(e,n):
        front=stages[i:i+k]
        back=stages[len(stages)-i-k:len(stages)-i]
        for x,y in zip(front,reversed(back)):
            assert x["a"]==y["b"] and x["b"]==y["a"]
            assert abs(x["end_s"]-x["start_s"]-(y["end_s"]-y["start_s"]))<1e-7
        yield digest(edge),front,back
        i+=k

def schedule(w,ports,items,views,num):
    first=items[0]["trace"]
    gate=ports[first["entry_label"]]
    a=np.array(first["root_frame"])[:,0]
    s=max([np.array(q["trace"]["support_mm"]) for q in items],key=lambda v:v@a)
    children=defaultdict(dict); stops=defaultdict(list); blocks={};owners=defaultdict(set)
    all_stops={}
    for item in items:
        route=item["trace"]
        i=route["target_id"]
        assert digest(route)==item["trace_sha256"]
        assert all(route[k]==first[k] for k in ("root_frame","entry_label","entry"))
        gap=s-np.asarray(route["support_mm"])
        advance=float(gap@a)
        np.testing.assert_allclose(gap,advance*a,atol=2e-7,rtol=0.)
        if advance>1.e-6:relocate(w,gate,route,advance)
        parent=()
        for h,fw,bw in parts(route,views[i]):
            node=parent+(h,)
            children[parent][node]=True
            owners[node].add(i)
            if node not in blocks:blocks[node]=(fw,bw)
            parent=node
        stops[parent].append(i)
        all_stops[i]=item["trace_sha256"]
    assert len(children[()])==1
    name=f"Run {num}"
    stages=[];events=[];arcs=[];clock=0.;samples=[]
    def add(part,owner=None):
        nonlocal clock
        start=clock
        for x in part:
            if stages:
                b=stages[-1]["b"]
                for key in ("root_mm","nodes_mm","head_frame","commands_mm","tensions_N","bend_deg"):
                    if b[key]!=x["a"][key]:
                        np.testing.assert_allclose(b[key],x["a"][key],rtol=0.,atol=3.e-6)
            dur=x["end_s"]-x["start_s"]
            assert dur>0 and min(x["gaps_mm"])>=5.
            stages.append(dict(x,start_s=clock,end_s=clock+dur))
            clock+=dur
        return start,clock
    def capture(i):
        v=views[i]
        mid=len(v["stages"])//2
        pair=v["stages"][mid-1:mid+1]
        assert [x["phase"] for x in pair]==["Settling","Heating and imaging"]
        assert pair[0]["a"]==pair[1]["b"]
        start,end=add(pair,i)
        assert abs(end-start-SETTLE_S-EXPOSURE_S)<1.e-7
        events.append(dict(run=num,port=gate.label,id=i,settle_start_s=start,heat_start_s=start+SETTLE_S,
            capture_s=end,M6_deg=pair[0]["a"]["bend_deg"][-1],peak_hold_N=max(pair[0]["a"]["tensions_N"]),trace_sha256=all_stops[i]))
    def travel(child,back):
        start,end=add(blocks[child][int(back)])
        arcs.append(dict(run=num,edge=child[-1],direction="reverse" if back else "forward",start_s=start,end_s=end,depth=len(child)))
    def visit(node):
        order=[(min(owners[c]),c) for c in children[node]]+[(i,None) for i in stops[node]]
        for i,c in sorted(order,key=lambda x:x[0]):
            if c is None:capture(i)
            else:
                travel(c,False);visit(c);travel(c,True)
    visit(())
    assert len(events)==len(all_stops) and len(arcs)==2*len(blocks)
    assert len({e["id"] for e in events})==len(all_stops)
    assert stages[0]["phase"]=="Insertion" and stages[-1]["phase"]=="Withdrawal"
    assert stages[0]["a"]==stages[-1]["b"]
    assert sum(q["depth"]==1 for q in arcs)==2
    assert 0<events[0]["heat_start_s"] and events[-1]["capture_s"]<clock
    assert abs(clock-11.5*len(events)-2.*sum(r["end_s"]-r["start_s"] for r in arcs if r["direction"]=="forward"))<1.e-6
    previous=sum(views[i]["duration_s"] for i in all_stops)
    force=np.array([q["a"]["tensions_N"] for q in stages])
    peak,rope=np.unravel_index(force.argmax(),force.shape)
    limits=[q["a"]["bend_deg"][-1] for q in stages]
    reach=np.array([q["a"]["root_mm"] for q in stages])-s
    np.testing.assert_allclose(reach,np.outer(reach@a,a),atol=1.e-6,rtol=0.)
    assert (reach@a).min()>=0. and (reach@a).max()<=1084.+1.e-8
    assert force.min()>=2.5 and np.isfinite(force).all() and np.isfinite(limits).all()
    for q in stages:record(samples,name,q["start_s"],q["phase"],q["a"],q["gaps_mm"])
    record(samples,name,clock,"Returned outside",stages[-1]["b"],stages[-1]["gaps_mm"])
    summary=dict(run=num,access=gate.label,ids=[q["id"] for q in events],entry_count=1,return_count=1,
        tilt_from_vertical_deg=incidence(a),support_mm=s.tolist(),root_frame=first["root_frame"],support_range_mm=[(reach@a).min(),(reach@a).max()],
        unique_edges=len(blocks),separate_s=previous,return_s=clock,saved_s=previous-clock,saved_percent=100.*(1-clock/previous),
        settling_s=len(events)*SETTLE_S,imaging_s=len(events)*EXPOSURE_S,max_M6_deg=max(limits),first_M6_peak_s=stages[np.argmax(limits)]["start_s"],above_27_deg=bool(max(limits)>27.),sweep_min_mm=min(min(q["gaps_mm"]) for q in stages),
        tension_max_N=force.max(),tension_min_N=force.min(),peak_rope=ROPE_NAMES[rope],first_peak_s=stages[peak]["start_s"],
        heat_start_s=events[0]["heat_start_s"],capture_s=events[-1]["capture_s"])
    combined=dict(entry=gate.label,stages=stages,events=events,result=summary,support_mm=s.tolist(),duration_s=clock,
                  capture_s=events[-1]["capture_s"],section_mm=[24.,32.])
    return combined,arcs,samples

def assemble(w,ports,views,write=False):
    buckets=defaultdict(list)
    for q in load_records(DEST/"receipts.json.gz"):
        p=q["trace"]
        key=digest({k:p[k] for k in ("root_frame","entry_label","entry")})
        buckets[key].append(q)
    result={};window=[];segments=[];series=[]
    for num,items in enumerate(sorted(buckets.values(),key=lambda v:(-len(v),v[0]["trace"]["target_id"])),1):
        v,arcs,samples=schedule(w,ports,items,views,num)
        result[f"Run {num}"]=v;segments+=arcs;window+=v["events"];series+=samples
    assert sorted(e["id"] for e in window)==sorted(views)
    sums=[v["result"] for v in result.values()]
    out=dict(runs=sums,unique_targets=len(views),separate_s=sum(v["separate_s"] for v in sums),
             combined_s=sum(v["return_s"] for v in sums),entries=len(result),saved_s=sum(v["saved_s"] for v in sums))
    out["saved_percent"]=100.*out["saved_s"]/out["separate_s"]
    if write:
        save(DEST/"continuous.json",out)
        table(DEST/"stops.csv",window)
        table(DEST/"segments.csv",segments)
        table(DEST/"continuous_tensions.csv",series)
    else:
        assert read(DEST/"continuous.json")==out
    print("Continuous runs",len(result),len(views),out["combined_s"],out["saved_s"])
    return result
if __name__=="__main__":
    w,g,t,v,e=certified(True,replay=True)
    assemble(w,g,v,write=True)
