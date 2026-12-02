"""Move admissible straight insertion ahead of the first bend without changing the other seven phases."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

from native_clearance import Gate, NativeClearance, Wing
from aim_windows import Probe
from active_motion import Rejected, Transitions
from publish_replay import timeline
from rod_catalog import HEAD_COM_MM
from solve_routes import angles_of, encode_edge, recheck_reverse, register
from transfer_routes import entering_with_pose
from wing_scene import encode


def run(a):
    wing=Wing(a.cad);gate=Gate(wing,Probe(24.,32.))
    route=json.load(gzip.open(a.source))[0]["trace"]
    base=np.array(route["root_frame"]);axis=base[:,0];angles=angles_of(base)
    support=np.array(route["support_mm"]); origin=np.array(route["steering"][-1]["knots"][-1]["root_mm"])
    check=NativeClearance(gate,axis,support)
    bank={k:[] for k in ("z","rest","stiffness","pitch","roll")};bank["com_mm"]=HEAD_COM_MM
    model=Transitions(bank,pose_clearance=check.static,feed_clearance=check.feed)
    src=route["entry"]["knots"][-1];dst=route["steering"][0]["knots"][-1]
    def put(k):
        return register(model,angles,np.array(k["z"]),np.array(k["commands_mm"]).reshape(3,4)/1000.,k["scaled_tangent"])
    first,second=put(src),put(dst)
    d1=route["root_depths_mm"][1]
    ledger=[]; output=[]
    a.out.mkdir(exist_ok=False,parents=True)
    # The shortest first active stroke is zero at the depth of the old bend waypoint.
    for delta in (0.,8.,-8.,16.,-16.,32.,-32.,64.,-64.,-96.,-128.,-160.,-200.,-250.):
        d0=d1+delta
        x, y=origin+d0*axis, np.array(dst["root_mm"])
        try:
            entry=entering_with_pose(wing,gate,check,model,first,base,x)
            for u in (.5,.25,.75):
                _,middle=model.get(first,second,u)
                check.static(wing,(1.-u)*x+u*y+middle.nodes@base.T,base@middle.frames[-1])
            edge=model.certify(wing,first,second,base,x,y,fine=True)
            recheck_reverse(wing,model,base,first,second,[("steer_and_feed",edge)])
            depths=[d0,*route["root_depths_mm"][1:]]
            new={**route,"root_depths_mm":depths,"entry":encode_edge(entry,base),
                 "steering":[dict(phase="steer_and_feed",**encode_edge(edge,base)),*route["steering"][1:]],
                 "feed_assist_mm":float(np.abs(np.diff(depths)).sum())}
            view=timeline(wing,gate.probe,new,gate)
            text=json.dumps(new,sort_keys=True,separators=(",",":"),allow_nan=False)
            output=[dict(study="compact_large_turn_entry",trace_sha256=hashlib.sha256(text.encode()).hexdigest(),trace=new)]
            ledger.append(dict(start_depth_mm=d0,status="certified",active_feed_mm=new["feed_assist_mm"],gaps_mm=view["gaps_mm"]))
            break
        except (Rejected,RuntimeError,ValueError,np.linalg.LinAlgError) as e:
            ledger.append(dict(start_depth_mm=d0,status=str(e)))
        encode(a.out/"attempts.json",ledger)
    encode(a.out/"attempts.json",ledger)
    encode(a.out/"receipts.json.gz",output)
    print(ledger[-1],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","source","out"):
        p.add_argument(k,type=Path)
    run(p.parse_args())
