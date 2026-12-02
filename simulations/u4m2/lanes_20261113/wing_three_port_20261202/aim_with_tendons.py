"""Steer a loaded catalogue shape under its real gravity to put both the probe and the body at a native aperture."""
import argparse
from collections import Counter
from pathlib import Path
import time

import numpy as np
from scipy.linalg import solve
from scipy.optimize import lsq_linear

from port_study import Wing, gates, save
from aim_windows import COSINE
from control_turn import correct
from place_routes import FAILURES
from native_clearance import BODY_RADIUS_MM, REAR_RADIUS_MM
from rod_catalog import HEAD_COM_MM, InspectionPlant, yaw_matrix
from throat_gravity import path_geometry, try_static


def geometry(plant,z):
    local,tip=path_geometry(plant,z)
    return local,tip


def locate(nodes,tip,gravity_base,target,gate,q,offset):
    cap=np.asarray(target["center_mm"]);normal=np.asarray(target["normal"])
    original=gravity_base@tip[:,0]
    hdg=np.degrees(np.arctan2(-normal[2],-normal[0])-np.arctan2(original[2],original[0]))
    base=yaw_matrix(hdg+offset)@gravity_base;f=base@tip;head=cap-f@q
    root=head-base@nodes[-1]
    world=root+nodes@base.T;axis=base[:,0]
    residual=[100.*max(0.,axis@gate.normal+.06),max(0.,gate.x+35.-world[0]@gate.normal),
              67.*max(0.,COSINE+.055+f[:,0]@normal)]
    inner=gate.inner_rims[-1];local=world@inner.basis
    # The ellipse supplies a smooth objective. Finish with measured polygonal rims, solids and owner rays.
    for segment,rad in ((local[:2],REAR_RADIUS_MM),(local[1:],BODY_RADIUS_MM)):
        xx=segment[:,0]-inner.x;edges=np.flatnonzero(xx[:-1]*xx[1:]<=0.)
        if not len(edges):
            residual.extend((0.,0.));continue
        frac=xx[edges]/(xx[edges]-xx[edges+1]+1e-15)
        uv=segment[edges,1:]+frac[:,None]*(segment[edges+1,1:]-segment[edges,1:])
        radii=.5*(inner.bounds[1]-inner.bounds[0])-rad-7.
        centered=(uv-inner.center[1:])/radii
        far=centered[np.argmax(np.linalg.norm(centered,axis=1))]
        norm=np.linalg.norm(far)
        residual.extend(88.*far*max(0.,norm-.87)/max(1e-8,norm))
    # Keep inboard body stations on the inner side of the target panel where the probe views the cap.
    height=(world[1:]-cap)@normal
    front=(world[1:]@gate.normal<gate.x-1.)
    residual.append(.8*max(0.,38.-min(height[front],default=99.)))
    residual.append(.11*max(0.,-axis@gate.normal-.93)*35.)
    return np.asarray(residual),base


def run(a):
    wing=Wing(a.cad);gate=gates(wing,a.ports)[a.label]
    with np.load(a.bank) as f:bank=dict(f)
    native={r["id"]:r for r in wing.records};plant=InspectionPlant(HEAD_COM_MM)
    a.out.mkdir(parents=True,exist_ok=True);start=time.monotonic()
    for name in a.only:
        tar=native[name];flags=Counter();scores=[];by_seed={}
        for seed,gravity_base in enumerate(bank["root_frame"]):
            base_nodes=np.vstack(([-1020.,0.,0.],bank["nodes"][seed]));tip=bank["frames"][seed,-1]
            for offset in (0.,-14.,14.,-27.,27.):
                for q in ([80.,0.,0.],[86.,-4.,2.],[75.,4.,-2.]):
                    val,base=locate(base_nodes,tip,gravity_base,tar,gate,np.array(q),offset)
                    candidate=(float(val@val),seed,offset,q)
                    if seed not in by_seed or candidate[0]<by_seed[seed][0]:by_seed[seed]=candidate
        scores=sorted(by_seed.values())
        # Start several distinct force families, including alternatives with nearby objective values.
        kept=[];shapes=[]
        for score,seed,offset,q in scores:
            signature=np.r_[bank["root_frame"][seed,1],bank["frames"][seed,4:7,:,0].ravel()]
            if any(np.linalg.norm(signature-v)<.19 for v in shapes):continue
            kept.append((score,seed,offset,np.array(q)));shapes.append(signature)
            if len(kept)>=a.seeds:break
        for rank,(score,seed,offset,q) in enumerate(kept):
            key=name+"_"+a.label+"_servo_"+str(seed);file=a.out/(key+".json")
            if file.exists():continue
            plant.orient(bank["root_frame"][seed]);z=bank["z"][seed].copy();f=bank["tension"][seed].copy();local_flags=Counter();history=[]
            def value(state):
                nodes,tip=geometry(plant,state)
                return locate(nodes,tip,bank["root_frame"][seed],tar,gate,q,offset)
            result=None
            for it in range(a.steps+1):
                err,b=value(z);history.append(float(np.linalg.norm(err)))
                if history[-1]<35.:
                    try:result=try_static(wing,gate,tar,plant,z,f,b,q,None,local_flags)
                    except FAILURES as exc:local_flags[str(exc)]+=1
                    if result:break
                if it==a.steps:break
                H=plant.hessian(z,f.reshape(3,4));resp=solve(H,-plant.control_jacobian(z).T,assume_a="sym")
                e=.004
                J=np.column_stack([(value(z+e*v)[0]-value(z-e*v)[0])/(2.*e) for v in resp.T])
                lo=np.maximum(-3.7,2.505-f);hi=np.minimum(3.7,29.985-f)
                step=lsq_linear(np.vstack((J,.12*np.eye(12))),np.r_[-err,np.zeros(12)],bounds=(lo,hi),method="bvls").x
                moved=False
                for level in (1.,.5,.22):
                    nx=f+level*step;nextz=correct(plant,z+level*resp@step,nx,H)
                    if nextz is not None and np.linalg.norm(value(nextz)[0])<history[-1]-.006:
                        f,z=nx,nextz;moved=True;break
                if not moved:local_flags["bounded_tangent_stalled"]+=1;break
            record=dict(id=name,port=a.label,source_offer=dict(seed=seed,rank=rank),checks=local_flags,
                        loaded_objective_mm=history,fixture_heading_offset_deg=offset,accepted=bool(result))
            if result:
                state,hold=result;record["hold"]=hold;np.savez_compressed(a.out/(key+".npz"),**state)
            save(file,record);print(key,"loaded" if result else "open",round(history[-1],2),flush=True)
            if result:break
            if time.monotonic()-start>a.budget:return


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","bank","out"):p.add_argument(k,type=Path)
    p.add_argument("--only",nargs="+",required=True);p.add_argument("--label",default="oval")
    p.add_argument("--seeds",type=int,default=4);p.add_argument("--steps",type=int,default=12);p.add_argument("--budget",type=int,default=3300)
    run(p.parse_args())
