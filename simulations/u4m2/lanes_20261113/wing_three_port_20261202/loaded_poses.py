"""Resolve the selected CAD placements at the actual fixture inclination and 500 g load."""
import argparse
from collections import Counter
from pathlib import Path
import time
import numpy as np

from port_study import Wing, NativeClearance, gates, read_gz, save
from active_motion import Rejected
from gravity_turn import reorient, holds
from rod_catalog import HEAD_COM_MM, InspectionPlant
from solve_routes import fit
import json


def run(a):
    scene=Wing(a.cad)
    ports=gates(scene,a.ports)
    targets={r["id"]:r for r in scene.records}
    windows={r["id"]:r["poses"] for r in read_gz(a.windows)}
    with np.load(a.bank) as f:
        bank=dict(f)
    records=[]
    for f in sorted(a.matrix.glob("*.json")):
        row=json.loads(f.read_text())
        if a.only and row["id"] not in a.only:
            continue
        if a.area and row["area"] not in a.area:
            continue
        if a.port and row["port"] not in a.port:
            continue
        ranked=sorted(row["offers"],key=lambda x:x["gravity_change_deg"]-.18*min(x["gaps_mm"]))
        for rank,candidate in enumerate(ranked[:a.per_pair]):
            records.append((rank,row["port"],candidate))
    # Preserve access diversity in each sweep, then prioritize small gravity changes.
    records.sort(key=lambda row:(row[0],row[1]=="oval" and row[2]["id"][:2]!="A3",row[2]["gravity_change_deg"]))
    plant=InspectionPlant(HEAD_COM_MM)
    a.out.mkdir(exist_ok=True,parents=True)
    start=time.monotonic()
    for rank,label,o in records:
        key=f"{o['id']}_{label}_{o['window']}_{o['seed']}"
        output=a.out/(key+".json")
        if output.exists():continue
        gate=ports[label]; record=targets[o["id"]]; window=o.get("custom_window") or windows[o["id"]][o["window"]]
        flags=Counter(); result=None
        try:
            if a.direct_fit:
                target_frame=np.array(window["frame"])
                ix=o["seed"]
                original=target_frame@bank["frames"][ix,-1].T
                try:
                    base,z,rest,_,_,_=fit(target_frame,original,bank["z"][ix],bank["rest"][ix])
                    plant.orient(base)
                    from rod_catalog import FixedWinch
                    tension=FixedWinch(plant).drive.force(z,rest)
                    result=holds(scene,gate,bank,record,window,ix,base,z,tension.ravel(),plant,0,flags)
                except (Rejected,ValueError,RuntimeError,np.linalg.LinAlgError) as error:
                    flags["direct_"+str(error)]+=1
            if result is None:
                result,other,angles=reorient(scene,gate,bank,o,record,window,plant,rank,a.steps)
                flags.update(other)
        except (Rejected,ValueError,RuntimeError,np.linalg.LinAlgError) as error:
            flags["solve_"+str(error)]+=1
        item=dict(id=record["id"],port=label,source_offer=o,checks=dict(flags),accepted=bool(result))
        if result:
            state,hold=result
            item["hold"]=hold
            np.savez_compressed(a.out/(key+".npz"),**state)
        save(output,item)
        print(key,"loaded hold" if result else "open",flush=True)
        if time.monotonic()-start>=a.budget_seconds:break


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","bank","windows","matrix","out"):p.add_argument(k,type=Path)
    p.add_argument("--steps",type=int,default=15)
    p.add_argument("--per-pair",type=int,default=2)
    p.add_argument("--budget-seconds",type=int,default=2700)
    p.add_argument("--only",nargs="+")
    p.add_argument("--port",nargs="+")
    p.add_argument("--area",type=int,nargs="+")
    p.add_argument("--direct-fit",action="store_true")
    run(p.parse_args())
