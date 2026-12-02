"""Try a deep insertion, active large turn and reverse approach with a fixed exterior attitude."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from native_clearance import Gate, NativeClearance, Wing
from aim_windows import Probe
from active_motion import Rejected, Transitions
from publish_replay import timeline
from solve_routes import angles_of, encode_edge, recheck_reverse, register, retuned_rest
from transfer_routes import entering_with_pose
from rod_catalog import HEAD_COM_MM, equilibrium
from wing_scene import encode


def registered(model, angles, bank, idx):
    return register(model, angles, bank["z"][idx], bank["rest"][idx].reshape(3,4)/1000., bank["stiffness"][idx])


def starts(model, angles, bank, capture, flags):
    _, final = model.get(capture,capture,0.)
    basis = model.plant.base.R0[1].copy()
    same_gravity = np.linalg.norm(bank["root_frame"][:,1]-basis, axis=1)<1e-7
    candidates = np.flatnonzero(same_gravity)
    change = bank["frames"][candidates,-1,:,0] @ final.frames[-1,:,0]
    earlier = []
    for seed in candidates[np.argsort(change)]:
        if bank["frames"][seed,-1,:,0] @ final.frames[-1,:,0] > -.025:
            continue
        if all(np.linalg.norm(bank["frames"][seed,-1,:,0]-bank["frames"][other,-1,:,0])>.20 for other in earlier):
            earlier.append(seed)
            yield registered(model,angles,bank,seed)
            if len(earlier)>=3:
                break
    # Generate parked states at the actual fixture gravity. An archived straightening
    # command may leave a rope out of bounds when the fixture is tilted or rolled.
    ground = np.array([1.,0.,0.])
    near = np.flatnonzero(bank["frames"][:,-1,0,0] > np.cos(np.radians(55.)))
    merit = np.linalg.norm(bank["root_frame"][near,1]-basis,axis=1) + .42*np.linalg.norm(bank["frames"][near,-1,:,0]-ground,axis=1)
    unique = set()
    produced = 0
    for idx in near[np.argsort(merit)]:
        signature = (int(bank["seed"][idx]), tuple(np.round(bank["root_frame"][idx,1],1)))
        if signature in unique:
            continue
        unique.add(signature)
        try:
            plant, drive = model.plant, model.winch.drive
            z = bank["z"][idx].copy()
            cmd = retuned_rest(plant,model.winch,z,bank["tension"][idx])
            for it in range(7):
                z, _, _ = model.winch.solve(z,cmd)
                forces = drive.force(z,cmd)
                if forces.min()>=2.52 and forces.max()<=29.95:
                    break
                cmd = drive.inverse(z,np.clip(forces,3.15,28.9))
            state, why = equilibrium(plant,z,cmd)
            if state is None:
                raise Rejected(why)
            if state["frames"][-1,:,0]@final.frames[-1,:,0] > -.002:
                raise Rejected("startup_to_capture_under_90_deg")
            view = register(model,angles,state["z"],state["rest"].reshape(3,4)/1000.,state["stiffness"])
            model.get(view,view,0.)
        except (Rejected,RuntimeError,ValueError,np.linalg.LinAlgError) as e:
            flags["startup_"+str(e)] += 1
        else:
            produced += 1
            yield view
        if len(unique)>=12 or produced>=4:
            break


def solve_hold(wing, gate, bank, hold, flags):
    base = np.array(hold["root_frame"])
    terminal = hold["seed"]
    root = np.array(hold["head_mm"])-base@bank["nodes"][terminal,-1]
    axis = base[:,0]
    angles = angles_of(base)
    checks = NativeClearance(gate,axis,root-1020.*axis)
    blank = {k:[] for k in ("z","rest","stiffness","pitch","roll")}
    blank["com_mm"] = HEAD_COM_MM
    model = Transitions(blank,pose_clearance=checks.static,feed_clearance=checks.feed)
    cap = registered(model,angles,bank,terminal)
    _, final = model.get(cap,cap,0.)
    index = next(r["owner"] for r in wing.records if r["id"]==hold["id"])
    # Start from capture, with the rear fixed and sufficient room to advance and turn.
    offsets = [0., 32., 58., 15., -22., -50., -84., -124., -175., -240.]
    valid = []
    for offset in offsets:
        try:
            if offset:
                feed = model.certify(wing,cap,cap,base,root+offset*axis,root,fine=True)
            else:
                feed = None
            valid.append((offset,feed))
        except Rejected as e:
            flags["terminal_feed_"+str(e)] += 1
    for first in starts(model,angles,bank,cap,flags):
        try:
            _, start = model.get(first,first,0.)
        except (Rejected, RuntimeError, ValueError, np.linalg.LinAlgError) as e:
            flags["invalid_start_"+str(e)] += 1
            continue
        turn = float(np.degrees(np.arccos(np.clip(final.frames[-1,:,0]@start.frames[-1,:,0],-1.,1.))))
        if turn < 90.:
            flags["startup_to_capture_under_90_deg"] += 1
            continue
        for offset, final_feed in valid:
            position = root+offset*axis
            try:
                entry = entering_with_pose(wing,gate,checks,model,first,base,position)
                flags["entered_large_turn_start"] += 1
                for u in (.50,.25,.75,.125,.375,.625,.875):
                    _, pose = model.get(first,cap,u)
                    world = position + pose.nodes@base.T
                    checks.static(wing,world,base@pose.frames[-1])
                flags["seven_intermediate_poses_clear"] += 1
                arc = model.certify(wing,first,cap,base,position,position,fine=True)
                recheck_reverse(wing,model,base,first,cap,[("large_turn",arc)])
                phases=[dict(phase="large_turn",**encode_edge(arc,base))]
                if final_feed is not None:
                    reverse = model.certify(wing,cap,cap,base,root,position,fine=True)
                    np.testing.assert_allclose(final_feed.lower_gaps,reverse.lower_gaps,atol=.002,rtol=0.)
                    phases.append(dict(phase="feed_assist",**encode_edge(final_feed,base)))
                route=dict(target_id=hold["id"],capture_owner=index,area=wing.records[index]["area"],
                           root_frame=base.tolist(), pose_angles_deg=angles,support_mm=checks.support.tolist(),
                           geometry_scope="Three source panels, spatial native rim sections",entry_label="oval",
                           local_shape_seed=int(terminal),coil_mm=hold["coil_mm"],active_axis_turn_deg=turn,
                           active_tip_displacement_mm=float(np.linalg.norm(final.nodes[-1]-start.nodes[-1])),
                           feed_assist_mm=abs(offset),entry=encode_edge(entry,base),steering=phases)
                timeline(wing,gate.probe,route,gate)
                return route
            except (Rejected,RuntimeError,ValueError,np.linalg.LinAlgError) as e:
                flags[str(e)] += 1
    return None


def run(args):
    with np.load(args.bank) as f:
        bank=dict(f)
    wing=Wing(args.cad)
    gate=Gate(wing,Probe(24.,32.))
    tasks=json.loads(args.holds.read_text())
    tasks=sorted(tasks,key=lambda h:(h["id"] in ("A1-001","A1-002"),-min(h["gaps_mm"])))
    args.out.mkdir(exist_ok=False,parents=True)
    saved=[]; ledger=[]
    for h in tasks[:args.attempts]:
        if any(r["trace"]["target_id"]==h["id"] for r in saved):
            continue
        flags=Counter()
        try:
            route=solve_hold(wing,gate,bank,h,flags)
        except (Rejected, RuntimeError, ValueError,np.linalg.LinAlgError) as e:
            route=None
            flags[str(e)] += 1
        if route:
            raw=json.dumps(route,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
            saved.append(dict(study="large_turn_20261202",trace_sha256=hashlib.sha256(raw).hexdigest(),trace=route))
            encode(args.out/"receipts.json.gz",saved)
        ledger.append(dict(id=h["id"],seed=h["seed"],capture_bend_deg=h["bend_deg"],
                           full_path=bool(route),checks=dict(flags)))
        encode(args.out/"attempts.json",ledger)
        print(f"{h['id']} row {h['seed']}: {'round trip' if route else 'open'} {dict(flags)}",flush=True)
    encode(args.out/"receipts.json.gz",saved)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","bank","holds","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--attempts",type=int,default=20)
    run(p.parse_args())
