"""Test translations of a verified return-facing route at the other inward-facing fasteners."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

from native_clearance import (BODY_RADIUS_MM, Gate, NativeClearance, Wing, centerline_segments,
                              for_rims)
from aim_windows import Probe, optical
from active_motion import Rejected, Transitions
from publish_replay import timeline
from rod_catalog import HEAD_COM_MM
from solve_routes import angles_of, encode_edge, recheck_reverse, register
from wing_scene import encode


def run(args):
    wing=Wing(args.cad); gate=Gate(wing,Probe(24.,32.))
    source=json.load(gzip.open(args.receipt))[0]["trace"]
    base=np.array(source["root_frame"]);axis=base[:,0];angles=angles_of(base)
    native=wing.records[source["capture_owner"]]
    exposed=source["steering"][-1]["knots"][-1]
    position=np.array(exposed["nodes_mm"][-1]);frame=np.array(exposed["head_frame"])
    phases=[source["entry"],*source["steering"]]
    bank={k:[] for k in ("z","rest","stiffness","pitch","roll")};bank["com_mm"]=HEAD_COM_MM
    model=Transitions(bank)
    known={}
    def endpoint(k):
        digest=tuple(k["z"]),tuple(k["commands_mm"])
        if digest not in known:
            known[digest]=register(model,angles,np.array(k["z"]),np.array(k["commands_mm"]).reshape(3,4)/1000.,
                                   k["scaled_tangent"])
        return known[digest],np.array(k["root_mm"])
    legs=[(endpoint(e["knots"][0]),endpoint(e["knots"][-1])) for e in phases]
    # Sample the same local acquisition axes around each actual native target.
    offsets=np.array([[0.,0.,0.],[3.,0.,0.],[-3.,0.,0.],[0.,3.,0.],[0.,-3.,0.],
                      [0.,0.,3.],[0.,0.,-3.]])@frame.T
    ledger,offers=[],[]
    args.out.mkdir(parents=True,exist_ok=False)
    candidates=[r for r in wing.records if r["area"]==1 and r["id"]!=native["id"] and np.dot(r["normal"],native["normal"])>.9]
    if args.only:
        candidates=[r for r in candidates if r["id"] in args.only]
    candidates.sort(key=lambda r:np.linalg.norm(np.subtract(r["center_mm"],native["center_mm"])))
    for target in candidates:
        flags=Counter()
        shifts=np.subtract(target["center_mm"],native["center_mm"])+offsets
        ok,coil=optical(wing,gate.probe,target["owner"],position+shifts,np.repeat(frame[None],len(shifts),axis=0),flags)
        accepted=[]
        for j, bounds in zip(ok,coil,strict=True):
            shift=shifts[j]
            if not gate.keeps_inboard(position+shift,frame):
                continue
            guard=NativeClearance(gate,axis,np.array(source["support_mm"])+shift)
            try:
                marks=[phases[0]["knots"][-1]]+[e["knots"][-1] for e in phases[1:]]
                rim=min(for_rims(gate,centerline_segments(np.array(s["nodes_mm"])+shift),BODY_RADIUS_MM) for s in marks)
                if rim<5.:
                    raise Rejected("body_at_native_rim")
                gaps=[]
                for s in reversed(marks):
                    gaps.extend(guard.static(wing,np.array(s["nodes_mm"])+shift,np.array(s["head_frame"])))
                # The constant-shape exterior sweep is independently checked as well.
                e=phases[0]["knots"]
                if not np.allclose(e[0]["z"],e[-1]["z"],atol=1e-10,rtol=0.):
                    raise ValueError("Source must have a fixed-shape initial feed")
                guard.feed(wing,np.array(e[0]["nodes_mm"])+shift,np.array(e[0]["head_frame"]),
                           np.subtract(e[-1]["root_mm"],e[0]["root_mm"]))
                accepted.append((float(min(gaps)),shift,bounds))
            except (Rejected,ValueError,RuntimeError) as e:
                flags[str(e)]+=1
        accepted.sort(key=lambda v:-v[0])
        ledger.append(dict(id=target["id"],terminal_and_phase_boundary_offers=len(accepted),checks=dict(flags)))
        if accepted:
            offers.append((target,accepted[0]))
    encode(args.out/"translations.json",ledger)
    print(f"{len(candidates)} other inward-facing targets, {len(offers)} with a placement clear at each phase boundary",flush=True)
    prior=set(args.skip or [])
    selected=[o for o in offers if o[0]["id"] not in prior][:args.attempts]
    results=[]; audit=[]
    for target,(gap,shift,coil) in selected:
        checks=NativeClearance(gate,axis,np.array(source["support_mm"])+shift)
        model.pose_clearance=checks.static;model.feed_clearance=checks.feed
        # Each new placement reruns the CAD sweeps. Only gravity-identical elastic states are cached.
        new=[]; status="certified"
        try:
            for old,((a,ra),(b,rb)) in zip(phases,legs,strict=True):
                edge=model.certify(wing,a,b,base,ra+shift,rb+shift,fine=True)
                recheck_reverse(wing,model,base,a,b,[("steer_and_feed",edge)])
                new.append(dict(phase=old.get("phase","insertion"),**encode_edge(edge,base)))
            update={**source,"target_id":target["id"],"capture_owner":target["owner"],"source_anchor_id":native["id"],
                    "support_mm":checks.support.tolist(),"coil_mm":coil.tolist(),"entry":new[0],"steering":new[1:]}
            timeline(wing,gate.probe,update,gate)
            serial=json.dumps(update,sort_keys=True,separators=(",",":"),allow_nan=False)
            results.append(dict(study="translated_large_turn",trace_sha256=hashlib.sha256(serial.encode()).hexdigest(),trace=update))
            encode(args.out/"receipts.json.gz",results)
        except (Rejected,RuntimeError,ValueError,np.linalg.LinAlgError) as e:
            status=str(e)
        audit.append(dict(target_id=target["id"],shift_mm=shift.tolist(),completed_phases=len(new),status=status))
        encode(args.out/"attempts.json",audit)
        print(f"{target['id']}: {status}",flush=True)
    encode(args.out/"receipts.json.gz",results)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for s in ("cad","receipt","out"):
        p.add_argument(s,type=Path)
    p.add_argument("--attempts",type=int,default=3)
    p.add_argument("--skip",nargs="+")
    p.add_argument("--only",nargs="+")
    run(p.parse_args())
