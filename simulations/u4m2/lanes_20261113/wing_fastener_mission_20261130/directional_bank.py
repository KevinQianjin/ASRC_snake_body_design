"""Build exact 500 g equilibria for inclined entry axes and all sampled rolls."""

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import time

import numpy as np

from solve_routes import retuned_rest
from rod_catalog import HEAD_COM_MM, FixedWinch, InspectionPlant, equilibrium, root_frame
from wing_scene import encode

STEPS = (472,606,707,783,850,913,1498,1590,1702,1770,1796,2389,2819)
PITCHES = (-54.,-30.,-14.,0.,14.,30.,54.)
ROLLS = tuple(np.arange(-180.,180.,45.))


def save(filename,initial,extra):
    values={}
    for name,blank in initial.items():
        values[name]=np.concatenate((blank,np.array([r[name] for r in extra])),axis=0) if extra else blank
    values["com_mm"]=HEAD_COM_MM
    scratch=filename.with_name(filename.stem+".partial.npz")
    np.savez_compressed(scratch,**values)
    scratch.replace(filename)


def run(a):
    with np.load(a.bank) as file:
        existing={k:file[k] for k in ("z","nodes","frames","bend","tension","rest","residual","stiffness","seed","pitch","roll","root_frame")}
    with np.load(a.equilibria) as file:
        state=file["z"]
    with np.load(a.commands) as file:
        rests=file["motion_rest_m"]
    a.out.mkdir(parents=True,exist_ok=False)
    model=InspectionPlant(HEAD_COM_MM)
    values,records=[],[]
    flags=Counter()
    todo=list(product(STEPS,PITCHES,ROLLS))
    start=time.monotonic()
    for i,(step,pitch,roll) in enumerate(todo,1):
        base=root_frame(pitch,roll)
        model.orient(base)
        z,command=state[step],rests[step]
        winch=FixedWinch(model)
        command=retuned_rest(model,winch,z,winch.drive.force(z,command))
        result,status=equilibrium(model,z,command)
        flags[status]+=1
        records.append(dict(archive_step=step,pitch_deg=pitch,roll_deg=roll,status=status))
        if result:
            result.update(seed=step,pitch=pitch,roll=roll,root_frame=base)
            values.append(result)
        if i%24==0 or i==len(todo):
            save(a.out/"exact_states.npz",existing,values)
            encode(a.out/"trials.json",records)
            print(f"{i}/{len(todo)} complete; {len(values)} new exact checked equilibria",flush=True)
    encode(a.out/"summary.json",dict(initial=len(existing["seed"]),additional=len(values),checked=len(records),
                                   outcomes=dict(flags),head_com_mm=HEAD_COM_MM,elapsed_s=time.monotonic()-start,
                                   archive_heading_basis="Conditional active turns within the fixed-winch mechanical model"))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("bank","equilibria","commands","out"):
        p.add_argument(arg,type=Path)
    run(p.parse_args())
