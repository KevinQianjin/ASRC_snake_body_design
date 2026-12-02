"""Use newly verified trajectories as connected parents for additional upright or reflected placements."""
import argparse
from collections import Counter
from pathlib import Path
import json
import numpy as np
from scipy.stats import qmc

from port_study import Wing,gates,get_baseline,read_gz,save
from active_motion import Transitions
from mirrored_routes import mirror,reflected_motion
from place_routes import FAILURES,certify,placement,prepare,samples
from rod_catalog import HEAD_COM_MM


def design_grid(owner):
    center=np.array([[angle,x,y,z] for angle in (0.,-2.,2.,-5.,5.)
                     for x in (-3.,0.,3.) for y,z in ((0.,0.),(-3.,0.),(3.,0.),(0.,-3.),(0.,3.),(-2.,2.),(2.,-2.))])
    small=(qmc.Sobol(4,seed=owner+4247,scramble=True).random_base2(8)*2.-1.)*[12.,8.,8.,9.]
    return np.vstack((np.zeros(4),center,small,samples(owner+3531,7)))


def run(a):
    scene=Wing(a.cad);ports=gates(scene,a.ports)
    for k,g in ports.items():g.label=k
    _,prior=get_baseline()
    extra={k:prior[k] for k in a.baseline_parents}
    for archive in a.receipts:
        for v in read_gz(archive):
            # Parent receipts must already have a passing independent report under their exact hash.
            if v["trace_sha256"] not in a.proofs:raise ValueError("Missing independent parent check")
            extra[v["trace"]["target_id"]]=v["trace"]
    src=prepare(scene,extra)
    goals=[r for r in scene.records if r["id"] not in prior and r["id"] not in extra and (not a.only or r["id"] in a.only)]
    if a.cross_area:goals.sort(key=lambda r:([3,2,1].index(r["area"]),r["id"]))
    target={r["id"]:r for r in goals}
    a.out.mkdir(parents=True,exist_ok=True)
    variants={}
    if a.solve:
        offers=[]
        for f in a.solve.glob("*.json"):
            row=json.loads(f.read_text())
            for i,q in enumerate(row.get("offers",[])):offers.append((i,-q["min_boundary_mm"],q["target"],q))
        for rank,score,id_,o in sorted(offers,key=lambda v:v[:3]):
            if any((d/(id_+".receipt.json.gz")).exists() for d in [a.out,*a.skip_results]):continue
            k=(o["source"],o["reflection"])
            if k not in variants:variants[k]=reflected_motion(src[k[0]]) if k[1] else src[k[0]]
            key=f"{id_}_{k[0]}_{int(k[1])}_{rank}"
            status=a.out/(key+".json")
            if status.exists():continue
            blank={name:[] for name in ("z","rest","stiffness","pitch","roll")};blank["com_mm"]=HEAD_COM_MM
            try:result=certify(scene,ports[o["port"]],variants[k],target[id_],o,Transitions(blank))
            except FAILURES as err:result=None;reason=str(err)
            else:
                result["study"]="placed_independently_verified_parent"
                save(a.out/(id_+".receipt.json.gz"),[result]);reason="complete"
            save(status,dict(id=id_,port=o["port"],offer=o,drive="verified parent",whole_route=bool(result),checks={reason:1}))
            print(key,reason,flush=True)
        return
    for id_,r in target.items():
        dest=a.out/(id_+".json")
        if dest.exists():continue
        draws=design_grid(r["owner"]);q=[];flags=Counter()
        for key,s in src.items():
            if a.cross_area and s["native"]["area"]==r["area"]:continue
            if not a.cross_area and s["native"]["area"]!=r["area"]:continue
            for reflected,geometry in ((False,s),(True,mirror(s)[0])):
                for k,g in ports.items():
                    feasible=placement(scene,g,geometry,r,draws,flags,4,exact_trials=a.trials)
                    for o in feasible:o["reflection"]=reflected
                    q+=feasible
        scope="Verified motions transferred between different native panels" if a.cross_area else "Verified-parent neighbours and mirrors"
        save(dest,dict(id=id_,offers=sorted(q,key=lambda v:-v["min_boundary_mm"]),checks=flags,scope=scope))
        print(id_,len(q),"parent placements",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","out"):p.add_argument(k,type=Path)
    p.add_argument("--receipts",type=Path,nargs="+",required=True);p.add_argument("--checks",type=Path,nargs="+",required=True)
    p.add_argument("--solve",type=Path);p.add_argument("--skip-results",nargs="*",type=Path,default=[])
    p.add_argument("--trials",type=int,default=22)
    p.add_argument("--baseline-parents",nargs="*",default=[]);p.add_argument("--only",nargs="+")
    p.add_argument("--cross-area",action="store_true")
    a=p.parse_args();a.proofs={r["trace_sha256"] for f in a.checks for r in json.loads(f.read_text())}
    run(a)
