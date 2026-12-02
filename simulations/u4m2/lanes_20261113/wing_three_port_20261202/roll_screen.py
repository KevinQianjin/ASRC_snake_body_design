"""Find rotated full-motion templates geometrically before spending time on new gravity solutions."""
import argparse
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.stats import qmc
from port_study import Wing, gates, get_baseline, save
from place_routes import placement, prepare


def run(a):
    wing=Wing(a.cad); ports=gates(wing,a.ports)
    for key,g in ports.items():g.label=key
    rows,archive=get_baseline()
    sources=prepare(wing,archive)
    targets=[r for r in wing.records if r["id"] not in archive and (not a.only or r["id"] in a.only)]
    focus=("A1-063","A1-055","A3-022","A3-001","A3-023")
    targets.sort(key=lambda t:(focus.index(t["id"]) if t["id"] in focus else 5,int(t["id"][3:]),t["area"]))
    a.out.mkdir(parents=True,exist_ok=True)
    for target in targets:
        report=a.out/(target["id"]+".json")
        if report.exists():continue
        data=(qmc.Sobol(5,scramble=True,seed=target["owner"]+1905).random_base2(a.power)*2.-1.)
        draws=data*np.array([20.,9.,9.,11.,180.])
        ranked=sorted((s for s in sources.values() if s["native"]["area"]==target["area"]),
                      key=lambda s:np.linalg.norm(np.subtract(target["center_mm"],s["native"]["center_mm"])))
        # Distinct paths include multiple placements of a shared tendon motion.
        selected=[]; signatures=set()
        for s in ranked:
            knots=s["path"]["steering"]
            signature=(len(knots),tuple(np.round(knots[-1]["knots"][-1]["commands_mm"],1)),
                       tuple(np.round(s["base"][:,0],1)))
            if signature not in signatures:
                selected.append(s);signatures.add(signature)
            if len(selected)>=a.templates:break
        counts=Counter();offers=[]
        for source in selected:
            for g in ports.values():
                offers+=placement(wing,g,source,target,draws,counts,3,rolled=True,exact_trials=a.exact_trials)
        offers.sort(key=lambda r:r["gravity_change_deg"]-.85*min(r["min_boundary_mm"],15.))
        save(report,dict(id=target["id"],checks=counts,offers=offers,templates=[s["path"]["target_id"] for s in selected],
                         scope="Geometry only until all phase states are re-equilibrated at the new gravity"))
        print(target["id"],len(offers),"rotated placements",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","out"):p.add_argument(k,type=Path)
    p.add_argument("--power",type=int,default=8);p.add_argument("--templates",type=int,default=5)
    p.add_argument("--exact-trials",type=int,default=10);p.add_argument("--only",nargs="+")
    run(p.parse_args())
