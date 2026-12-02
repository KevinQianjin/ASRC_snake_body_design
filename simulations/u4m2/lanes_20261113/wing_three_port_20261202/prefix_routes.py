"""Move a previously loaded motion prefix to a new fastener, then recertify the entire movement."""
import argparse
from collections import Counter
from itertools import pairwise
import json
from pathlib import Path

import numpy as np

from port_study import Wing, gates, get_baseline, save
from active_motion import Transitions
from mirrored_routes import mirror, reflected_motion
from place_routes import FAILURES, certify, placement, prepare, samples
from rod_catalog import HEAD_COM_MM


def cut(scene,original,edge_index,knot_index):
    path=original["path"]
    last_edge=path["steering"][edge_index]
    steering=[*path["steering"][:edge_index],{**last_edge,"knots":last_edge["knots"][:knot_index+1]}]
    first=path["entry"]["knots"][-1];last=steering[-1]["knots"][-1]
    displacement=lambda k:np.subtract(k["nodes_mm"][-1],k["root_mm"])
    turn=np.degrees(np.arccos(np.clip(np.array(first["head_frame"])[:,0]@np.array(last["head_frame"])[:,0],-1.,1.)))
    travel=sum(np.linalg.norm(np.subtract(a["root_mm"],b["root_mm"])) for e in steering for a,b in pairwise(e["knots"]))
    partial={**path,"steering":steering,"active_axis_turn_deg":turn,"feed_assist_mm":travel,
             "active_tip_displacement_mm":np.linalg.norm(displacement(first)-displacement(last))}
    key=path["target_id"];v=prepare(scene,{key:partial})[key]
    # Virtual optical centre supplies a proposal frame only. Each real target is subsequently ray-tested.
    beam=v["frame"][:,0]
    v["native"]={**v["native"],"center_mm":(v["pos"]+81.*beam).tolist(),"normal":(-beam).tolist()}
    return v


def interesting(s):
    path=s["path"];marks=[]
    for e,edge in enumerate(path["steering"]):
        knots=edge["knots"]
        for k in sorted(set([len(knots)//2,len(knots)-1])):
            node=knots[k]
            if k<1 or node["commands_mm"]==path["entry"]["knots"][-1]["commands_mm"]:continue
            marks.append((e,k))
    if len(marks)<=6:return marks
    # Span early engagement, the folded region and near-capture motions; exclude the original full endpoint.
    return [marks[j] for j in np.unique(np.linspace(max(0,len(marks)//5),len(marks)-2,6).astype(int))]


def run(a):
    wing=Wing(a.cad);ports=gates(wing,a.ports)
    for label,gate in ports.items():gate.label=label
    _,baseline=get_baseline();parents=prepare(wing,baseline);a.out.mkdir(parents=True,exist_ok=True)
    records={r["id"]:r for r in wing.records}
    variants={}
    def variant(id_,edge,k,reflected):
        key=id_,edge,k
        if key not in variants:
            if len(variants)>=16:variants.clear()
            variants[key]=cut(wing,parents[id_],edge,k)
        source=variants[key]
        return reflected_motion(source) if reflected else source
    if a.solve:
        offers=[(i,-v["min_boundary_mm"],r["id"],v) for f in sorted(a.solve.glob("*.json"))
                for r in [json.loads(f.read_text())] for i,v in enumerate(r.get("offers",[]))]
        for i,score,id_,o in sorted(offers,key=lambda x:x[:3]):
            if any((d/(id_+".receipt.json.gz")).exists() for d in [a.out,*a.skip_results]):continue
            out=a.out/(id_+"_"+o["source"]+"_"+str(i)+".json")
            if out.exists():continue
            shape=variant(o["source"],o["edge"],o["knot"],o["reflection"])
            blank={k:[] for k in ("z","rest","stiffness","pitch","roll")};blank["com_mm"]=HEAD_COM_MM
            try:v=certify(wing,ports[o["port"]],shape,records[id_],o,Transitions(blank))
            except FAILURES as err:v=None;reason=str(err)
            else:
                v["study"]="capture_along_placed_motion_prefix"
                reason="complete";save(a.out/(id_+".receipt.json.gz"),[v])
            save(out,dict(id=id_,port=o["port"],offer=o,drive="loaded motion prefix",completed=bool(v),checks={reason:1}))
            print(id_,reason,flush=True)
        return
    goals=[r for r in wing.records if r["id"] not in baseline and r["area"] in a.areas]
    goals.sort(key=lambda r:(a.areas.index(r["area"]),r["id"]))
    for target in goals:
        id_=target["id"];output=a.out/(id_+".json")
        if output.exists():continue
        if any((d/(id_+".receipt.json.gz")).exists() for d in a.skip_results):continue
        flags=Counter();found=[];signatures=set()
        draws=samples(target["owner"]+82513,a.power)
        nearest=sorted((s for s in parents.values() if s["native"]["area"]==target["area"]),
                       key=lambda s:np.linalg.norm(np.subtract(target["center_mm"],s["native"]["center_mm"])))
        used=[]
        for s in nearest:
            sig=(tuple(s["base"].round(1).flatten()),len(s["path"]["steering"]))
            if sig in signatures:continue
            signatures.add(sig);source=s["path"]["target_id"];used.append(source)
            for e,k in reversed(interesting(s)):
                prefix=variant(source,e,k,False)
                for rev,shape in ((False,prefix),(True,mirror(prefix)[0])):
                    for name,gate in ports.items():
                        for offer in placement(wing,gate,shape,target,draws,flags,1,exact_trials=a.trials):
                            offer.update(edge=e,knot=k,reflection=rev);found.append(offer)
            if len(used)>=a.parents:break
        found.sort(key=lambda x:-x["min_boundary_mm"])
        save(output,dict(id=id_,offers=found[:a.keep],parents=used,checks=flags))
        print(id_,len(found),"prefix placements",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("cad","ports","out"):p.add_argument(name,type=Path)
    p.add_argument("--areas",nargs="+",type=int,default=[3,2,1]);p.add_argument("--parents",type=int,default=3)
    p.add_argument("--power",type=int,default=6);p.add_argument("--trials",type=int,default=8)
    p.add_argument("--keep",type=int,default=10);p.add_argument("--solve",type=Path)
    p.add_argument("--skip-results",type=Path,nargs="*",default=[])
    run(p.parse_args())
