"""Test the real probe against every fastener at every saved steering knot of verified motions."""
import argparse
from collections import Counter, defaultdict
from itertools import pairwise
import json
from pathlib import Path

import numpy as np

from port_study import Wing, NativeClearance, digest, gates, get_baseline, read_gz, save
from active_motion import Transitions
from aim_windows import optical
from connected_pairs import support
from place_routes import FAILURES, preload
from publish_replay import timeline
from rod_catalog import HEAD_COM_MM
from solve_routes import angles_of, encode_edge, register


def donors(work):
    _, baseline = get_baseline()
    checked = {v["trace_sha256"] for p in [*work.glob("verified-*.json"), *(work/"proofs").glob("*.json")]
               for v in json.loads(p.read_text())}
    parents = {digest(r): r for r in baseline.values()}
    for p in sorted(work.glob("*/*.receipt.json.gz")):
        for item in read_gz(p):
            h = item["trace_sha256"]
            if h in checked and h not in parents:
                assert digest(item["trace"]) == h
                parents[h] = item["trace"]
    return parents


def cut_route(wing, gate, parent, target, offer):
    base = np.asarray(parent["root_frame"])
    position = support(parent)
    guard = NativeClearance(gate, base[:, 0], position)
    edge = offer["steering_edge"]
    index = offer["knot"]
    phases = list(parent["steering"][:edge+1])
    last = phases[-1]
    if index != len(last["knots"])-1:
        blank = {k: [] for k in ("z", "rest", "stiffness", "pitch", "roll")}
        blank["com_mm"] = HEAD_COM_MM
        model = Transitions(blank, pose_clearance=guard.static, feed_clearance=guard.feed)
        first, end = last["knots"][0], last["knots"][index]
        orient = angles_of(base)
        def state(k):
            return register(model, orient, np.asarray(k["z"]), np.asarray(k["commands_mm"]).reshape(3,4)/1000., k["scaled_tangent"])
        a,b = state(first),state(end)
        part = {**last, "knots": last["knots"][:index+1]}
        preload(model, orient, base, part, a, b)
        begin, finish = np.asarray(first["root_mm"]),np.asarray(end["root_mm"])
        forward = model.certify(wing,a,b,base,begin,finish,fine=True)
        reverse = model.certify(wing,b,a,base,finish,begin,fine=True)
        np.testing.assert_allclose(forward.lower_gaps,reverse.lower_gaps,atol=1e-6,rtol=0.)
        phases[-1] = dict(phase=last["phase"], **encode_edge(forward,base))
    start = parent["entry"]["knots"][-1]
    end = phases[-1]["knots"][-1]
    direction = lambda k: np.asarray(k["head_frame"])[:,0]
    tip = lambda k: np.subtract(k["nodes_mm"][-1],k["root_mm"])
    feed = sum(np.linalg.norm(np.subtract(b["root_mm"],a["root_mm"])) for e in phases for a,b in pairwise(e["knots"]))
    route = dict(target_id=target["id"],area=target["area"],capture_owner=target["owner"],entry_label=parent["entry_label"],
                 root_frame=parent["root_frame"],pose_angles_deg=angles_of(base),support_mm=position.tolist(),coil_mm=offer["coil_mm"],
                 source_anchor_id=parent["target_id"],source_anchor_phase=edge+int(index==len(last["knots"])-1),
                 enroute_parent_sha256=offer["parent_sha256"],entry=parent["entry"],steering=phases,feed_assist_mm=float(feed),
                 active_axis_turn_deg=float(np.degrees(np.arccos(np.clip(direction(start)@direction(end),-1.,1.)))),
                 active_tip_displacement_mm=float(np.linalg.norm(tip(end)-tip(start))),
                 geometry_scope="Measured compact-probe acquisition along a certified source-panel movement")
    if parent.get("concurrent_cutout_command_change_mm"):
        route["concurrent_cutout_command_change_mm"]=parent["concurrent_cutout_command_change_mm"]
    timeline(wing,gate.probe,route,gate)
    return dict(study="native_acquisition_at_a_verified_path_knot",trace_sha256=digest(route),trace=route)


def run(args):
    wing=Wing(args.cad)
    ports=gates(wing,args.ports)
    parents=donors(args.work)
    known={r["target_id"] for r in parents.values()}
    excluded=set()
    for earlier in args.exclude_recovered:
        for p in earlier.glob("A*_*.json"):
            row=json.loads(p.read_text())
            if row.get("recovered_original_endpoints",0)>0:excluded.add((row["id"],row["port"]))
    parents={h:r for h,r in parents.items() if (r["target_id"],r["entry_label"]) not in excluded}
    if args.donor_hashes:
        chosen = set(args.donor_hashes)
        if chosen - parents.keys():
            raise ValueError("Requested donor lacks a verified trajectory in this selection")
        parents = {h: route for h, route in parents.items() if h in chosen}
    if not parents:
        print("All available independently verified donors were already screened.",flush=True)
        return
    records=defaultdict(list)
    for h,r in parents.items():
        for ei,e in enumerate(r["steering"]):
            for ki,k in enumerate(e["knots"][1:],start=1):
                records[r["entry_label"]].append((h,ei,ki,k["nodes_mm"][-1],k["head_frame"]))
    args.out.mkdir(parents=True,exist_ok=True)
    for name,rows in records.items():
        gate=ports[name]
        heads=np.asarray([r[3] for r in rows])
        frames=np.asarray([r[4] for r in rows])
        for target in wing.records:
            ident=target["id"]
            flags=Counter(loaded_knot_target_pairs=len(rows))
            indices,coils=optical(wing,gate.probe,target["owner"],heads,frames,flags)
            offers={}
            source_endpoints=0
            for ix,coil in zip(indices,coils,strict=True):
                if not gate.keeps_inboard(heads[ix],frames[ix]):continue
                h,ei,ki,_,_=rows[ix]
                parent=parents[h]
                if parent["target_id"]==ident:
                    if ei==len(parent["steering"])-1 and ki==len(parent["steering"][ei]["knots"])-1:
                        source_endpoints+=1
                    continue
                flags["other_target_inboard_native_hits"]+=1
                offer=dict(target=ident,port=name,source=parent["target_id"],parent_sha256=h,steering_edge=ei,knot=ki,coil_mm=coil.tolist())
                score=(min(coil[0]-3.,28.-coil[1]),-ei,-ki)
                if h not in offers or score>offers[h][0]:offers[h]=(score,offer)
            if any(p["target_id"]==ident and p["entry_label"]==name for p in parents.values()) and not source_endpoints:
                raise ValueError("The saved source acquisition was not recovered for "+ident)
            listed=[v[1] for v in sorted(offers.values(),key=lambda v:v[0],reverse=True)]
            result=None
            if ident not in known:
                for offer in listed[:args.certify]:
                    try:result=cut_route(wing,gate,parents[offer["parent_sha256"]],target,offer)
                    except FAILURES as exc:flags[str(exc)]+=1
                    if result:break
            if result:save(args.out/(ident+".receipt.json.gz"),[result])
            save(args.out/(ident+"_"+name+".json"),dict(id=ident,port=name,source_trajectories=len(parents),source_motion_hashes=sorted(parents),checks=flags,
                 recovered_original_endpoints=source_endpoints,offers=listed,completed=bool(result)))
            if listed:print(ident,len(listed),"different donor motions",bool(result),flush=True)
    print(len(parents),"verified donors;",sum(map(len,records.values())),"loaded steering knots",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("cad","ports","work","out"):parser.add_argument(key,type=Path)
    parser.add_argument("--certify",type=int,default=3)
    parser.add_argument("--exclude-recovered",nargs="*",type=Path,default=[],help="Use only donors absent from the earlier knot screens.")
    parser.add_argument("--donor-hashes",nargs="+",help="Screen these exact verified motion hashes, including alternative routes to the same target.")
    run(parser.parse_args())
