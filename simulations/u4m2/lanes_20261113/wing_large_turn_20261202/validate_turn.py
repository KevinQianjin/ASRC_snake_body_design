"""Independently rebuild saved poses and rerun the adaptive bend edges with a separate rim evaluator."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

from native_clearance import CAD_DEFLECTION_MM, Gate, NativeClearance, Wing
from rim_distances import lowest_rim_distances, plane_distance
from aim_windows import Probe
from active_motion import Rejected, Transitions
from publish_replay import timeline
from rod_catalog import HEAD_COM_MM
from solve_routes import angles_of, register
from verify_receipts import trace
from wing_scene import encode


class ReferenceClearance(NativeClearance):
    def rim(self, segments, radius):
        pad = radius + CAD_DEFLECTION_MM
        return min(42., *(plane_distance(r, segments, 42.+pad)-pad for r in (self.gate, *self.gate.inner_rims)))


def recheck(wing, gate, route):
    base = np.array(route["root_frame"])
    checks = ReferenceClearance(gate, base[:,0], np.array(route["support_mm"]))
    config = {k:[] for k in ("z","rest","stiffness","pitch","roll")}
    config["com_mm"] = HEAD_COM_MM
    model = Transitions(config, pose_clearance=checks.static, feed_clearance=checks.feed)
    angles = angles_of(base)
    known = {}
    def endpoint(knot):
        state,rest = np.array(knot["z"]), np.array(knot["commands_mm"])
        key = state.tobytes(), rest.tobytes()
        if key not in known:
            known[key] = register(model,angles,state,rest.reshape(3,4)/1000.,knot["scaled_tangent"])
        return known[key], np.array(knot["root_mm"])
    audit = []
    for edge in (route["entry"], *route["steering"]):
        a, root = endpoint(edge["knots"][0])
        b, final = endpoint(edge["knots"][-1])
        fwd = model.certify(wing,a,b,base,root,final,fine=True)
        rev = model.certify(wing,b,a,base,final,root,fine=True)
        np.testing.assert_allclose(fwd.lower_gaps,edge["gaps_mm"],atol=1e-5,rtol=0.)
        np.testing.assert_allclose(rev.lower_gaps,fwd.lower_gaps,atol=1e-5,rtol=0.)
        assert len(edge["knots"])==len(fwd.pieces)==len(rev.pieces)
        for saved, one, two in zip(edge["knots"], fwd.pieces, reversed(rev.pieces), strict=True):
            for actual in (one,two):
                np.testing.assert_allclose(saved["z"],actual.sample.z,atol=2e-7,rtol=0.)
                np.testing.assert_allclose(saved["root_mm"],actual.root,atol=1e-7,rtol=0.)
        audit.append(dict(forward_knots=len(fwd.pieces),reverse_knots=len(rev.pieces),
                          lower_gaps_mm=list(fwd.lower_gaps)))
    return audit


def run(args):
    wing=Wing(args.cad)
    gate=Gate(wing,Probe(24.,32.))
    results=[]
    for path in args.receipts:
        for r in json.load(gzip.open(path)):
            p=r["trace"]
            serial=json.dumps(p,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
            assert hashlib.sha256(serial).hexdigest()==r["trace_sha256"]
            stats=trace(wing,gate,p,clearance_type=ReferenceClearance)
            stats["adaptive_forward_and_reverse"]=recheck(wing,gate,p)
            stats["independent_three_rim_gaps_mm"]=lowest_rim_distances(gate,p)
            assert min(stats["independent_three_rim_gaps_mm"])>=5.
            view=timeline(wing,gate.probe,p,gate)
            stats.update(turn_deg=view["pose_turn_deg"], capture_yaw_pitch_change_deg=view["yaw_pitch_change_deg"],
                         steering_tip_mm=view["tip_from_steering_mm"],active_feed_mm=view["feed_assist_mm"],
                         coil_mm=view["coil_mm"], source_axis_deg=float(np.degrees(np.arccos(np.clip(
                             np.array(p["root_frame"])[:,0] @ np.array(p["steering"][-1]["knots"][-1]["head_frame"])[:,0],-1,1)))))
            results.append(dict(id=p["target_id"], trace_sha256=r["trace_sha256"], **stats))
            encode(args.output,results)
            print(f"{p['target_id']} independently verified",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cad",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("receipts",type=Path,nargs="+")
    run(p.parse_args())
