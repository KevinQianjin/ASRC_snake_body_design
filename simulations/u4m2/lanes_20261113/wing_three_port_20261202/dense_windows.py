"""Aim new optical windows at open native targets before screening the body against all three ports."""
import argparse
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.stats import qmc

from port_study import Wing,gates,get_baseline,save
from aim_windows import Probe,box_clear,optical,propose
from screen_ports import order,screen


def search_views(wing,probe,target,power,keep):
    sampler=qmc.Sobol(6,scramble=True,seed=94011+target["owner"])
    heads,frames=propose(target,probe,sampler.random_base2(power));flags=Counter()
    ids,coils=optical(wing,probe,target["owner"],heads,frames,flags)
    flags["new_six_parameter_views"]=len(heads)
    # Keep camera and coil clear; a local approach is unnecessary here because the full robot will supply it.
    valid=[];visited=set()
    for i,coil in zip(ids,coils,strict=True):
        f=frames[i];head=heads[i]
        key=tuple(np.r_[np.round(f[:,0]*9),np.round(f[:,1]*5),np.round((head-target["center_mm"])/4.)])
        if key in visited:continue
        visited.add(key)
        if not box_clear(wing,probe,head,f,np.zeros(3)):continue
        valid.append(dict(frame=f.tolist(),head_mm=head.tolist(),coil_mm=coil.tolist()))
        if len(valid)>=keep:break
    flags["retained_new_clear_windows"]=len(valid)
    return valid,dict(flags)


def run(a):
    wing=Wing(a.cad);ports=gates(wing,a.ports)
    _,prior=get_baseline()
    with np.load(a.bank) as f:bank=dict(f)
    a.out.mkdir(parents=True,exist_ok=True)
    targets=[t for t in wing.records if t["id"] not in prior and (not a.only or t["id"] in a.only)]
    goals=order(targets)
    if a.area_priority:goals.sort(key=lambda t:a.area_priority.index(t["area"]) if t["area"] in a.area_priority else 9)
    for t in goals:
        todo=[label for label in a.labels if not (a.out/(t["id"]+"_"+label+".json")).exists()]
        if not todo:continue
        views,optics=search_views(wing,Probe(24.,32.),t,a.power,a.views)
        for label in todo:
            counts,offers=screen(wing,ports[label],t,views,bank,a.offers)
            for k in offers:
                k["custom_window"]=views[k["window"]];k["window"]+=200000
            save(a.out/(t["id"]+"_"+label+".json"),dict(id=t["id"],area=t["area"],port=label,offers=offers,
                 checks={**counts,**{"optical_"+k:v for k,v in optics.items()}},validity="Fresh native optical windows; actual gravity and whole path still required"))
            print(t["id"],label,len(views),len(offers),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","bank","out"):p.add_argument(k,type=Path)
    p.add_argument("--power",type=int,default=11);p.add_argument("--views",type=int,default=40);p.add_argument("--offers",type=int,default=5)
    p.add_argument("--labels",nargs="+",default=["oval","rib-1","rib-2"]);p.add_argument("--only",nargs="+")
    p.add_argument("--area-priority",nargs="+",type=int,default=[3,2,1])
    run(p.parse_args())
