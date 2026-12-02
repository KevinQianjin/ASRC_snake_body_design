"""Track a candidate bend as fixture inclination changes and recheck actual optical windows."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

import numpy as np
from scipy.linalg import solve
from scipy.optimize import lsq_linear
from scipy.spatial.transform import Rotation

from control_turn import correct
from native_clearance import Gate, NativeClearance, Wing
from aim_windows import Probe, optical
from active_motion import Rejected
from rod_catalog import HEAD_COM_MM, FixedWinch, InspectionPlant, equilibrium, make_record, root_frame
from solve_routes import angles_of
from turn_bank import save
from wing_scene import encode


def keeping_gravity(ideal, up):
    normal = ideal[1].copy()
    cross = np.cross(up, normal)
    size = np.linalg.norm(cross)
    if size < 1e-12:
        if normal@up < 0.:
            raise ValueError("antipodal gravity")
        return ideal
    local = Rotation.from_rotvec(cross/size*np.arctan2(size, up@normal)).as_matrix()
    out = ideal @ local
    np.testing.assert_allclose(out[1],up,atol=1e-8)
    return out


def features(plant, z):
    # Shape features depend on the spatial rod kinematics only. Every force balance and
    # accepted state still evaluates the routed-bore model at the actual loaded geometry.
    _, _, shape = plant.base.evaluate(z, detail=True)
    frames = shape["frames"]
    nodes = np.vstack((np.zeros((1,3)), 1000.*shape["points"]+[20.,0.,0.]))
    return np.r_[nodes[[17,33,41,49]].ravel()/120.,
                 frames[[32,40],:,0].ravel(), 1.5*frames[-1].ravel()]


def holds(wing, gate, bank, row, window, ix, base, state, forces, plant, checked, flags):
    nodes, frames, bends, data = make_record(plant,state)
    if bends[-1]>27. or plant.geometry_constraints(state,data).min() < -1e-7 or np.abs(data["q"][:,3]).max()>.05:
        flags["mechanical_gate"] += 1
        return None
    actual = base@frames[-1]
    reference=np.array(window["frame"])
    cap=np.array(row["center_mm"])
    original=reference.T@(cap-np.array(window["head_mm"]))
    shifts=np.array([[a,b,c] for a in (0., 3.,-3.) for b,c in ((0,0),(3,0),(-3,0),(0,3),(0,-3))])
    candidates=cap-(original+shifts)@actual.T
    ok, coils=optical(wing,gate.probe,row["owner"],candidates,np.repeat(actual[None],len(candidates),axis=0),flags)
    for i, coil in zip(ok, coils, strict=True):
        head=candidates[i]
        if not gate.keeps_inboard(head,actual):
            continue
        world=head+(nodes-nodes[-1])@base.T
        support=world[0]-1020.*base[:,0]
        if base[:,0]@gate.normal>=-.14 or support@gate.normal<=gate.x+35.:
            continue
        try:
            gaps=NativeClearance(gate,base[:,0],support).static(wing,world,actual)
        except Rejected as e:
            flags[str(e)]+=1
            continue
        command=FixedWinch(plant).drive.inverse(state,forces.reshape(3,4))
        exact,status=equilibrium(plant,state,command)
        if exact is None:
            flags[status]+=1
            continue
        np.testing.assert_allclose(exact["nodes"],nodes,atol=2e-6,rtol=0.)
        np.testing.assert_allclose(exact["tension"],forces,atol=3e-6,rtol=0.)
        pitch,_,roll=angles_of(base)
        exact.update(root_frame=root_frame(pitch,roll),pitch=pitch,roll=roll,seed=-800000-checked)
        return exact, dict(id=row["id"],root_frame=base.tolist(),head_mm=head.tolist(),coil_mm=coil.tolist(),
                           gaps_mm=list(gaps),bend_deg=float(np.degrees(np.arccos(np.clip(frames[-1,0,0],-1.,1.)))))
    return None


def reorient(wing,gate,bank,offer,row,window,plant,checked,steps):
    ix=offer["seed"]
    z,forces,up=bank["z"][ix].copy(),bank["tension"][ix].copy(),bank["root_frame"][ix,1].copy()
    plant.orient(bank["root_frame"][ix])
    aim=features(plant,z)
    flags=Counter()
    distance=[]
    for step in range(steps):
        local=make_record(plant,z)[1][-1]
        ideal=np.array(window["frame"])@local.T
        current=keeping_gravity(ideal,up)
        angle=float(np.degrees(np.arccos(np.clip(ideal[1]@up,-1.,1.))))
        distance.append(angle)
        answer=holds(wing,gate,bank,row,window,ix,current,z,forces,plant,checked,flags)
        if answer:
            return answer, flags, distance
        if angle < .30:
            break
        feasible=False
        for increment in (12.,5.,2.,.7):
            frac=min(1.,increment/max(angle,1e-9))
            next_up=(1.-frac)*up+frac*ideal[1]
            next_up/=np.linalg.norm(next_up)
            plant.orient(keeping_gravity(ideal,next_up))
            old=forces.reshape(3,4)
            gradient=plant.evaluate(z,old)[1]
            H=plant.hessian(z,old)
            D=solve(H,-np.column_stack((plant.control_jacobian(z).T, gradient)),assume_a="sym")
            eps=.003
            jac=np.column_stack([(features(plant,z+eps*d)-features(plant,z-eps*d))/(2.*eps)
                                 for d in D.T])
            residual=aim-features(plant,z)-jac[:,-1]
            mat=np.vstack((jac[:,:12],.003*np.eye(12)))
            delta=lsq_linear(mat,np.r_[residual,np.zeros(12)],
                             bounds=(np.maximum(-5.,2.515-forces),np.minimum(5.,29.95-forces)),
                             method="bvls",tol=1e-8).x
            next_forces=forces+delta
            try:
                new=correct(plant,z+D@np.r_[delta,1.],next_forces,H)
            except (RuntimeError, ValueError, np.linalg.LinAlgError) as e:
                flags["reduced_step_"+str(e)] += 1
                new=None
            if new is not None:
                z, forces, up = new, next_forces, next_up
                feasible=True
                break
        if not feasible:
            flags["gravity_continuation_stalled"]+=1
            break
    return None, flags, distance


def run(args):
    with np.load(args.bank) as f:
        bank={k:f[k] for k in f if k!="com_mm"}
    wing=Wing(args.cad)
    gate=Gate(wing,Probe(24.,32.))
    poses={r["id"]:r["poses"] for r in json.load(gzip.open(args.windows))}
    rows={r["id"]:r for r in wing.records}
    offers=json.loads(args.offers.read_text())
    offers.sort(key=lambda o:o["gravity_change_deg"]-.2*min(o["gaps_mm"]))
    if args.only:
        offers=[o for o in offers if o["id"] in args.only]
    else:
        offers=[o for o in offers if o["id"] not in ("A1-001","A1-002")]
    args.out.mkdir(exist_ok=False,parents=True)
    plant=InspectionPlant(HEAD_COM_MM)
    saved,views,log,counts=[],[],[],Counter()
    for o in offers:
        name=o["id"]
        if counts[name]>=args.per_target or any(h["id"]==name for h in views):
            continue
        counts[name]+=1
        try:
            answer, flags, angles=reorient(wing,gate,bank,o,rows[name],poses[name][o["window"]],plant,len(saved),args.steps)
        except (ValueError, RuntimeError, np.linalg.LinAlgError) as e:
            answer,flags,angles=None,Counter({str(e):1}),[]
        if answer:
            state,hold=answer
            hold["seed"]=len(bank["seed"])+len(saved)
            views.append(hold)
            saved.append(state)
            save(args.out/"exact_states.npz",bank,saved)
            encode(args.out/"holds.json",views)
        log.append(dict(**o,success=bool(answer),frame_gravity_error_deg=angles,checks=dict(flags)))
        encode(args.out/"continuation.json",log)
        print(f"{len(log)} {name} row {o['seed']}: hold={bool(answer)}; {dict(flags)}",flush=True)
        if len(log)>=args.attempts:
            break
    save(args.out/"exact_states.npz",bank,saved)
    encode(args.out/"holds.json",views)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","bank","windows","offers","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--attempts",type=int,default=12)
    p.add_argument("--per-target",type=int,default=2)
    p.add_argument("--steps",type=int,default=14)
    p.add_argument("--only",nargs="+")
    run(p.parse_args())
