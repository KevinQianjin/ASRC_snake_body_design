"""Use connected inboard snake states as starts and servo the fastener directly into the probe window."""
import argparse
from collections import Counter
from pathlib import Path
import time

import numpy as np

from port_study import Wing, gates, get_baseline, read_gz, save
from aim_windows import COSINE
from connected_pairs import support
from follow_rivets import follow
from place_routes import FAILURES


def approaches(paths,target,limit):
    center=np.asarray(target["center_mm"]);normal=np.asarray(target["normal"])
    proposals=[]
    for key,path in paths.items():
        phase=path["steering"]
        if path["area"]!=target["area"]:continue
        for e,section in enumerate(phase):
            knots=section["knots"]
            for k in set([len(knots)-1,len(knots)//2]):
                if k<1:continue
                node=knots[k];head=np.asarray(node["nodes_mm"][-1]);b=np.asarray(node["head_frame"])
                local=b.T@(center-head);approach=-normal@b[:,0]
                err=np.linalg.norm(local-[81.,0.,0.])+75.*max(0.,COSINE+.035-approach)
                if err<170.:proposals.append((float(err),key,e,k,head,b))
    best=[];seen=set();per_parent=Counter()
    for item in sorted(proposals,key=lambda q:q[:4]):
        score,key,e,k,head,frame=item
        sig=tuple(np.round(head/12.))+tuple(np.round(frame[:,0]*5.))
        if sig in seen or per_parent[key]>=2:continue
        best.append(item);seen.add(sig);per_parent[key]+=1
        if len(best)>=limit:break
    return best


def run(a):
    scene=Wing(a.cad);ports=gates(scene,a.ports)
    for label,g in ports.items():g.label=label
    _,paths=get_baseline()
    for f in a.parents:
        for item in read_gz(f):paths[item["trace"]["target_id"]]=item["trace"]
    targets=[t for t in scene.records if t["id"] not in paths and (not a.only or t["id"] in a.only)]
    a.out.mkdir(parents=True,exist_ok=True)
    starts={k:v for k,v in paths.items() if not a.parent_only or k in a.parent_only}
    if not starts:raise ValueError("No requested connected parent was supplied")
    proposals={t["id"]:approaches(starts,t,a.starts) for t in targets}
    targets.sort(key=lambda t:(a.priority.index(t["id"]) if t["id"] in a.priority else len(a.priority),
                               proposals[t["id"]][0][0] if proposals[t["id"]] else 1e7))
    for target in targets:
        id_=target["id"];report=a.out/(id_+".json")
        if report.exists() or any((d/(id_+".receipt.json.gz")).exists() for d in a.skip_results):continue
        flags=Counter();trials=[];result=None;until=time.monotonic()+a.per_target
        options=proposals[id_]
        # Try a centre acquisition from each independent inboard parent before using offset camera windows.
        for aim,assist in (([82.,0.,0.],True),([83.,0.,0.],False),([76.,-3.,3.],True),([87.,3.,-3.],True)):
            for score,key,e,k,h,b in options:
                original=paths[key];kept=[*original["steering"][:e],{**original["steering"][e],"knots":original["steering"][e]["knots"][:k+1]}]
                source={**original,"support_mm":support(original).tolist(),"steering":kept}
                try:result=follow(scene,ports[source["entry_label"]],target,source,len(kept),(h,b),0.,assist,a.steps,flags,aim,a.setback)
                except FAILURES as err:message=str(err)
                else:result["study"]="inboard_cap_visual_servo";message="complete"
                trials.append(dict(source=key,port=source["entry_label"],phase=e,knot=k,initial_score=score,probe_coordinates_mm=aim,setback_mm=a.setback,assist=assist,status=message))
                visited={x["port"] for x in trials}
                save(a.out/(id_+".progress.json"),dict(id=id_,port=next(iter(visited)) if len(visited)==1 else None,attempts=trials,checks=flags))
                if result or time.monotonic()>until:break
            if result or time.monotonic()>until:break
        if result:save(a.out/(id_+".receipt.json.gz"),[result])
        seen={x["port"] for x in trials}
        save(report,dict(id=id_,port=next(iter(seen)) if len(seen)==1 else None,attempts=trials,completed=bool(result),checks=flags,
                         scope="Control directly in the moving camera frame",time_limit_reached=time.monotonic()>until))
        print(id_,len(trials),"route" if result else "open",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","out"):p.add_argument(k,type=Path)
    p.add_argument("--parents",type=Path,nargs="*",default=[]);p.add_argument("--only",nargs="+")
    p.add_argument("--priority",nargs="*",default=[]);p.add_argument("--skip-results",type=Path,nargs="*",default=[])
    p.add_argument("--parent-only",nargs="*",default=[])
    p.add_argument("--setback",type=float,default=0.)
    p.add_argument("--starts",type=int,default=4);p.add_argument("--steps",type=int,default=12)
    p.add_argument("--per-target",type=int,default=480)
    run(p.parse_args())
