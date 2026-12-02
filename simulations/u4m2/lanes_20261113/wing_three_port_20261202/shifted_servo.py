"""Share the lateral reach between a new exterior setup and an inboard tendon-driven final approach."""
import argparse
from collections import Counter
from pathlib import Path
import time
import numpy as np

from port_study import Wing,NativeClearance,gates,get_baseline,read_gz,save
from follow_rivets import follow
from place_routes import FAILURES
from rod_catalog import yaw_matrix


def transform_knot(k,rot,shift):
    return {**k,"root_mm":(rot@k["root_mm"]+shift).tolist(),
            "nodes_mm":(np.asarray(k["nodes_mm"])@rot.T+shift).tolist(),
            "head_frame":(rot@k["head_frame"]).tolist()}


def transformed(src,rot,shift):
    def edge(e):return {**e,"knots":[transform_knot(k,rot,shift) for k in e["knots"]]}
    base=rot@src["root_frame"]
    original=np.asarray(src.get("support_mm",np.asarray(src["steering"][-1]["knots"][-1]["root_mm"])-1020.*np.asarray(src["root_frame"])[:,0]))
    return {**src,"root_frame":base.tolist(),"support_mm":(rot@original+shift).tolist(),"entry":edge(src["entry"]),
            "steering":[edge(e) for e in src["steering"]]}


def offers(wing,ports,paths,target,flags):
    cap=np.asarray(target["center_mm"]);normal=np.asarray(target["normal"])
    same=[p for p in paths.values() if p["area"]==target["area"]]
    same.sort(key=lambda p:np.linalg.norm(cap-wing.records[p["capture_owner"]]["center_mm"]))
    kept=[]
    for src in same[:4]:
        gate=ports[src["entry_label"]];old_cap=np.asarray(wing.records[src["capture_owner"]]["center_mm"])
        shift_target=cap-old_cap;shift_target-=normal*(shift_target@normal)
        phases=[src["entry"],*src["steering"]]
        for e in reversed(list(range(max(1,len(phases)-3),len(phases)))):
            end=phases[e]["knots"][-1];pivot=np.asarray(end["nodes_mm"][-1])
            points=np.asarray(end["nodes_mm"]);frame=np.asarray(end["head_frame"]);base=np.asarray(src["root_frame"])
            support=np.asarray(src.get("support_mm",np.asarray(src["steering"][-1]["knots"][-1]["root_mm"])-1020.*base[:,0]))
            for fraction in (.24,.5,.75,.9):
                for lift in (3.,9.,17.):
                    for yaw in (0.,-3.,3.):
                        rot=yaw_matrix(yaw);shift=pivot-rot@pivot+fraction*shift_target+lift*normal
                        b=rot@base;new_support=rot@support+shift
                        if b[:,0]@gate.normal>=0. or new_support@gate.normal<=gate.x+5.:continue
                        guard=NativeClearance(gate,b[:,0],new_support)
                        try:
                            gaps=guard.static(wing,points@rot.T+shift,rot@frame)
                            if min(gaps[:2])<5.4:continue
                            # Reject partial fixture transfers that already hit the CAD at a retained phase boundary.
                            for earlier in phases[:e]:
                                k=earlier["knots"][-1]
                                guard.static(wing,np.asarray(k["nodes_mm"])@rot.T+shift,rot@k["head_frame"])
                        except FAILURES as err:flags[str(err)]+=1;continue
                        wanted=cap-(rot@frame)@[82.,0.,0.]
                        expected=np.linalg.norm(wanted-(rot@pivot+shift))
                        score=expected-.35*min(20.,*gaps)
                        kept.append((score,src,e,rot,shift,fraction,lift,yaw))
    return sorted(kept,key=lambda x:x[0])


def run(a):
    wing=Wing(a.cad);ports=gates(wing,a.ports)
    for k,gate in ports.items():gate.label=k
    _,paths=get_baseline()
    for f in a.parents:
        for v in read_gz(f):paths[v["trace"]["target_id"]]=v["trace"]
    targets={r["id"]:r for r in wing.records};a.out.mkdir(parents=True,exist_ok=True)
    for id_ in a.only:
        final=a.out/(id_+".json")
        if final.exists() or any((d/(id_+".receipt.json.gz")).exists() for d in a.skip_results):continue
        target=targets[id_];flags=Counter();trials=[];result=None;seen=set()
        candidates=offers(wing,ports,paths,target,flags);deadline=time.monotonic()+a.per_target
        for score,src,e,rot,shift,fraction,lift,yaw in candidates:
            sig=src["target_id"],e,fraction,lift
            if sig in seen:continue
            seen.add(sig);p=transformed(src,rot,shift);gate=ports[src["entry_label"]]
            k=([p["entry"],*p["steering"]][e])["knots"][-1]
            goal=(np.asarray(k["nodes_mm"][-1]),np.asarray(k["head_frame"]))
            try:result=follow(wing,gate,target,p,e,goal,0.,True,a.steps,flags,[82.,0.,0.])
            except FAILURES as err:message=str(err)
            else:result["study"]="partial_fixture_shift_then_tendon_servo";message="complete"
            trials.append(dict(source=src["target_id"],phase=e,port=gate.label,shift_fraction=fraction,
                               perpendicular_lift_mm=lift,yaw_deg=yaw,initial_score=score,status=message))
            save(a.out/(id_+".progress.json"),dict(id=id_,port=gate.label,attempts=trials,checks=flags))
            if result or time.monotonic()>deadline or len(trials)>=a.starts:break
        if result:save(a.out/(id_+".receipt.json.gz"),[result])
        evaluated_ports={p["entry_label"] for p in paths.values() if p["area"]==target["area"]}
        tried_ports={trial["port"] for trial in trials} or evaluated_ports
        label=next(iter(tried_ports)) if len(tried_ports)==1 else None
        save(final,dict(id=id_,port=label,phase_clear_placements=len(candidates),attempts=trials,checks=flags,completed=bool(result)))
        print(id_,len(candidates),"phase-clear placements",len(trials),"route" if result else "open",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","out"):p.add_argument(k,type=Path)
    p.add_argument("--parents",nargs="*",type=Path,default=[]);p.add_argument("--skip-results",nargs="*",type=Path,default=[])
    p.add_argument("--only",nargs="+",required=True);p.add_argument("--steps",type=int,default=13)
    p.add_argument("--starts",type=int,default=6);p.add_argument("--per-target",type=int,default=450)
    run(p.parse_args())
