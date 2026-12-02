"""Join exact target identities, independent route receipts and port-specific search outcomes."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from itertools import pairwise
from pathlib import Path
import platform

import numpy as np

from port_study import BASELINE, REGISTER, Wing, NativeClearance, digest, gates, get_baseline, read_gz, save
from active_motion import Rejected, Transitions
from aim_windows import optical
from rod_catalog import HEAD_COM_MM
from solve_routes import angles_of, register

PORTS=("oval","rib-1","rib-2")


def rows(folder,pattern="*.json"):
    if not folder.is_dir():return []
    return [json.loads(f.read_text()) for f in sorted(folder.glob(pattern)) if not f.name.endswith((".offers.json",".progress.json"))]


def checkpoint_rows(folder):
    result=[]
    for suffix in (".offers.json",".progress.json"):
        for f in sorted(folder.glob("*"+suffix)):
            if not f.with_name(f.name.removesuffix(suffix)+".json").exists():
                result.append({"checkpoint_file":f.name,**json.loads(f.read_text())})
    return result


def write_csv(path,records):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator="\n")
        w.writeheader();w.writerows(records)


def static_view(wing,gate,source,state,owner):
    base=np.array(source["root_frame"]);angle=angles_of(base)
    blank={k:[] for k in ("z","rest","stiffness","pitch","roll")};blank["com_mm"]=HEAD_COM_MM
    model=Transitions(blank)
    i=register(model,angle,state["z"],state["rest"].reshape(3,4)/1000.,state["stiffness"].item())
    _,s=model.get(i,i,0.)
    frame=base@s.frames[-1];head=np.array(source["head_mm"])
    world=head+(s.nodes-s.nodes[-1])@base.T
    support=np.asarray(source.get("support_mm",world[0]-1020.*base[:,0]))
    ok,coil=optical(wing,gate.probe,owner,head[None],frame[None],Counter())
    if not len(ok) or not gate.keeps_inboard(head,frame):raise ValueError("Reloaded static optics failed")
    gaps=NativeClearance(gate,base[:,0],support).static(wing,world,frame)
    np.testing.assert_allclose(gaps,source["gaps_mm"],atol=1e-6,rtol=0.)
    np.testing.assert_allclose(s.force,state["tension"],atol=3e-6,rtol=0.)
    np.testing.assert_allclose(coil[0],source["coil_mm"],atol=2e-6,rtol=0.)
    return dict(nodes_mm=world.tolist(),head_frame=frame.tolist(),support_mm=support.tolist(),entry=gate.label,
                tensions_N=s.force.tolist(),gaps_mm=list(gaps),coil_mm=coil[0].tolist(),turn_deg=source["bend_deg"],
                bend_deg=s.bend.tolist(),scaled_tangent=state["stiffness"].item(),equilibrium_residual_Nm=s.residual)


def reason(checks):
    groups=Counter()
    for k,v in checks.items():
        if k.startswith("disconnected") or "interval_margin" in k:groups["Sweep margin inconclusive"]+=v
        elif "head" in k and ("guard" in k or "rim" in k) or "probe_guard" in k:groups["Probe clearance"]+=v
        elif "body" in k and ("guard" in k or "rim" in k):groups["Body clearance"]+=v
        elif "rear" in k and ("guard" in k or "rim" in k or "access" in k):groups["Rear shaft clearance or reach"]+=v
        elif "rope_force" in k or "force_bound" in k:groups["Tendon-force constraint"]+=v
        elif any(s in k.lower() for s in ("residual","stationarity did not","equilibrium_failed","gravity_failed","gravity_solve_failed")):groups["Gravity or equilibrium solve"]+=v
        elif "sweep_reserve" in k:groups["Endpoint clearance reserve"]+=v
        elif "mechanical_gate" in k or "M6" in k:groups["Rod or M6 constraint"]+=v
    return groups.most_common(1)[0][0] if groups else ""


def check_movement(route):
    first=route["entry"]["knots"][-1]
    last=route["steering"][-1]["knots"][-1]
    axis=lambda k:np.array(k["head_frame"])[:,0]
    relative_tip=lambda k:np.subtract(k["nodes_mm"][-1],k["root_mm"])
    turn=np.degrees(np.arccos(np.clip(axis(first)@axis(last),-1.,1.)))
    body=np.linalg.norm(relative_tip(last)-relative_tip(first))
    feed=sum(np.linalg.norm(np.subtract(a["root_mm"],b["root_mm"]))
             for e in route["steering"] for a,b in pairwise(e["knots"]))
    np.testing.assert_allclose([turn,body,feed],[route["active_axis_turn_deg"],
            route["active_tip_displacement_mm"],route["feed_assist_mm"]],atol=3e-6,rtol=0.)


def collect(a):
    out=a.out;out.mkdir(parents=True,exist_ok=True)
    wing=Wing(a.cad);ports=gates(wing,a.ports)
    for name,gate in ports.items():gate.label=name
    reg,baseline=get_baseline(); scratch=a.work
    accepted={}
    for file in sorted(scratch.glob("verified-*.json")):
        for proof in json.loads(file.read_text()):
            accepted[proof["trace_sha256"]]=proof
    for file in sorted((scratch/"proofs").glob("*.json")):
        for proof in json.loads(file.read_text()):
            accepted[proof["trace_sha256"]]=proof
    candidates={}
    for file in sorted(scratch.glob("*/*.receipt.json.gz")):
        for v in read_gz(file):
            h=v["trace_sha256"]
            if digest(v["trace"])!=h:raise ValueError("Outgoing receipt hash mismatch")
            if h in accepted:
                check_movement(v["trace"])
                candidates[h]=v
    missing=set(accepted)-set(candidates)
    if missing:raise ValueError("Independent reports without trace: "+str(missing))
    new={};per_port={}
    def key(v):
        p=accepted[v["trace_sha256"]]
        return (min(p["minimum_recorded_swept_gaps_mm"]),p["turn_deg"]>=3.,-p["feed_assist_mm"],-p["end_after_s"])
    for h,v in candidates.items():
        target=v["trace"]["target_id"]
        cell=target,v["trace"]["entry_label"]
        if cell not in per_port or key(v)>key(per_port[cell]):per_port[cell]=v
        if target in baseline:continue
        if target not in new or key(v)>key(new[target]):new[target]=v
    owners={r["id"]:r["owner"] for r in wing.records}
    # A successful endpoint is recorded even when a later route search failed.
    static={};loaded_paths={};attempts={};checks={};geos={};fulltrials={};withdrawals={}
    known_ports={key:trace["entry_label"] for key,trace in baseline.items()}
    for v in candidates.values():
        tr=v["trace"]
        if tr["target_id"] in known_ports and known_ports[tr["target_id"]]!=tr["entry_label"]:
            known_ports[tr["target_id"]]=None
        else:known_ports[tr["target_id"]]=tr["entry_label"]
    evidence={};partials={};family_trials={}
    for folder in sorted(scratch.iterdir()):
        if not folder.is_dir() or folder.name in ("proofs","verification-errors","control-cache","checkpoints") or folder.name.startswith("preview"):continue
        raw=rows(folder)
        values=[r for r in raw if isinstance(r,dict) and r.get("id") in owners]
        family=[r for r in raw if isinstance(r,dict) and "reason" in r and "mode" in r and not r.get("id")]
        if family:family_trials[folder.name]=family
        pending=[r for r in checkpoint_rows(folder) if r.get("id") in owners]
        if pending:partials[folder.name]=pending
        if values:evidence[folder.name]=values
        for r in values+pending:
            target=r["id"];label=r.get("port") or (r.get("offer") or {}).get("port")
            for offer in r.get("offers",[]):
                where=offer.get("port",label)
                if where in PORTS:
                    cell=target,where
                    geos[cell]=geos.get(cell,0)+1
            if label is None and folder.name in ("neighbors","second-neighbors"):
                visited={x.get("port") or known_ports.get(x.get("source")) for x in r.get("attempts",[])}
                if len(visited)==1 and None not in visited:label=visited.pop()
            if not label:continue
            cell=target,label
            counts=checks.setdefault(cell,Counter())
            counts.update(r.get("checks",{}))
            segments=[r.get("progress",[]),*[v.get("withdrawal",[]) for v in r.get("attempts",[]) if isinstance(v,dict)]]
            for segment in segments:
                for step in segment:
                    if "withdrawn_mm" in step and "lower_gaps_mm" in step:
                        assert min(step["lower_gaps_mm"])>=5.
                        distance=float(step["withdrawn_mm"])
                        if cell not in withdrawals or distance>withdrawals[cell][0]:
                            withdrawals[cell]=(distance,folder.name)
            if "source_offer" in r:
                attempts[cell]=attempts.get(cell,0)+1
            if "control_trials" in r or "drive" in r or r.get("attempts"):
                ft=r.get("control_trials",len(r.get("attempts",[])) if "attempts" in r else 1)
                fulltrials[cell]=fulltrials.get(cell,0)+ft
            elif r.get("progress"):
                fulltrials[cell]=fulltrials.get(cell,0)+1
        for file in sorted(folder.glob("*.npz")):
            info=file.with_suffix(".json")
            if not info.exists():continue
            item=json.loads(info.read_text())
            if not item.get("accepted") or "hold" not in item:continue
            tar,port,hold=item["id"],item["port"],item["hold"]
            with np.load(file) as packed:state=dict(packed)
            dto=static_view(wing,ports[port],hold,state,owners[tar])
            static.setdefault((tar,port),[]).append(dto)
            # These small NPZ states permit a future run to reproduce the exact static endpoint.
            loaded_paths[str(file.relative_to(scratch))]=file
    focused=[]
    for row in wing.records:
        id_=row["id"]
        for port in PORTS:
            cell=id_,port
            carried=baseline.get(id_)
            matching=per_port.get(cell)
            rec=matching["trace"] if matching else carried
            full=bool(rec and rec["entry_label"]==port)
            mat=scratch/"matrix"/(id_+"_"+port+".json");seed=None
            if mat.exists():seed=json.loads(mat.read_text())
            hold_count=len(static.get(cell,[]))
            if id_ in ("A1-055","A1-063") and port=="oval" and not hold_count:hold_count=1
            geometry=geos.get(cell,0);count=fulltrials.get(cell,0)
            if full:status="Verified round trip"
            elif hold_count:status="Loaded hold only"
            elif geometry:status="Geometric candidate"
            elif seed:status="No qualifying sampled placement"
            else:status="Alternative not sampled this run"
            focus_reason=reason(checks.get(cell,{}))
            if not full and not focus_reason and seed:
                focus_reason=("No sampled body/rear throat fit" if not seed["checks"].get("spatial_body_and_rear_rims",0)
                              else "No sampled complete route")
            distance,method=withdrawals.get(cell,(None,None))
            focused.append(dict(id=id_,area=row["area"],port=port,status=status,
                                archived_shape_window_pairs=seed["checks"]["shape_window_pairs"] if seed else 0,
                                geometric_offers=geometry,gravity_refit_trials=attempts.get(cell,0),loaded_holds=hold_count,
                                logged_motion_trials=count,frequent_rejection=focus_reason if not full else "",
                                longest_tested_withdrawal_mm=distance,withdrawal_study=method,
                                receipt_sha256=digest(rec) if full else ""))
    write_csv(out/"target_port_status.csv",focused)
    lookup={(r["id"],r["port"]):r for r in focused}
    selected_static={}
    for (tar,port),s in static.items():
        if tar in baseline or tar in new:continue
        best=max(s,key=lambda k:min(k["gaps_mm"]))
        old=selected_static.get(tar)
        if old is None or min(best["gaps_mm"])>min(old["gaps_mm"]):selected_static[tar]=best
    # Retain the earlier measured static annotations even if a later search selected different seeds.
    old_static=set(json.loads((BASELINE/"coverage.json").read_text())["static_only"])-set(new)
    if not old_static.issubset(selected_static):
        initial_static=old_static-set(selected_static)
    else:initial_static=set()
    with REGISTER.open(newline="") as f:csvrows=list(csv.DictReader(f))
    areas=Counter();entries=Counter()
    finder=[]
    for i,row in enumerate(csvrows):
        tar=row["id"];rec=(new[tar]["trace"] if tar in new else baseline.get(tar))
        pur=accepted[new[tar]["trace_sha256"]] if tar in new else None
        if pur:
            row.update(source_panel_full_path="passed",source_cutout=pur["port"],source_path_capture_s=pur["capture_after_s"],
                       source_path_minimum_gaps_mm=json.dumps(pur["minimum_recorded_swept_gaps_mm"]),source_path_force_range_N=json.dumps([pur["force_min_N"],pur["force_max_N"]]),
                       source_path_M6_max_deg=pur["max_M6_deg"],source_path_turn_deg=pur["turn_deg"],
                       source_path_yaw_pitch_change_deg=json.dumps(pur["yaw_pitch_change_deg"]),source_path_sha256=pur["trace_sha256"])
            # Crossing-specific metrics require measurement at the actual portal plane.
            from deliver_turn import crossing_data
            crossing=crossing_data(rec,ports[pur["port"]])
            row["cross_cutout_winch_change_mm"]=max((k["crossing_knot_command_change_mm"] for k in crossing if k["crossing_knot_root_change_mm"]>.001),default=0.)
        is_static=tar in selected_static or tar in initial_static
        row["loaded_whole_robot_static_pose_only"]="yes" if is_static else "no"
        row["study_status"]="new verified route" if pur else "previously verified" if rec else "loaded hold only" if is_static else "route open"
        sampled={m["port"] for label,records in evidence.items() if label.startswith("enroute") for m in records if m["id"]==tar}
        row["ports_screened_this_run"]=3 if tar not in baseline else len(sampled)
        row["registered_wing_capture"]=reg[tar]["registered_wing_capture"]
        for port in PORTS:row[port.replace("-","_")+"_result"]=lookup[tar,port]["status"]
        row["latest_route_trace_sha256"]=digest(rec) if rec else ""
        item=dict(id=tar,area=int(row["area"]),status="full" if rec else "static" if is_static else "local",csv_row=i+2,
                  ports=[lookup[tar,n] for n in PORTS])
        if rec:
            area=int(row["area"]);areas[area]+=1;entries[rec["entry_label"]]+=1
            item["entry"]=rec["entry_label"]
            if pur:
                item.update(turn_deg=pur["turn_deg"],force_max_N=pur["force_max_N"],end_after_s=pur["end_after_s"],
                            active_feed_mm=pur["feed_assist_mm"],steering_tip_mm=pur["tip_from_steering_mm"])
        finder.append(item)
    write_csv(out/"target_register.csv",csvrows)
    save(out/"finder.json",finder)
    save(out/"route_receipts.json.gz",list(new.values()))
    save(out/"route_checks.json",[accepted[v["trace_sha256"]] for v in new.values()])
    selected={x["trace_sha256"] for x in new.values()}
    save(out/"alternate_checks.json",[v for h,v in accepted.items() if h not in selected])
    save(out/"alternate_receipts.json.gz",[v for h,v in candidates.items() if h not in selected])
    unreviewed={};rejected={}
    for file in sorted(scratch.glob("*/*.receipt.json.gz")):
        for v in read_gz(file):
            h=v["trace_sha256"]
            if h not in accepted:
                if (scratch/"verification-errors"/(h+".json")).exists():rejected[h]=v
                else:unreviewed[h]=v
    save(out/"pending_receipts.json.gz",list(unreviewed.values()))
    save(out/"rejected_receipts.json.gz",list(rejected.values()))
    save(out/"selected_static.json",selected_static)
    save(out/"search_records.json.gz",evidence)
    save(out/"partial_search_records.json.gz",partials)
    save(out/"family_trials.json",family_trials)
    coverage=dict(marked_fasteners=168,local_probe_acquisitions=168,previous=60,source_panel_round_trips=sum(areas.values()),installed_round_trips=0,
                  new=sorted(new),static_only=sorted(set(selected_static)|initial_static),entry_counts=dict(entries),
                  verified_targets_by_entry=dict(Counter(r["port"] for r in focused if r["status"]=="Verified round trip")),
                  areas=[dict(area=i,local_holds=sum(r["area"]==i for r in wing.records),source_aperture_passes=areas[i]) for i in (1,2,3)],
                  reviewed_target_port_pairs=sum(r["archived_shape_window_pairs"]>0 for r in focused),
                  independently_checked_new_trajectories=len(accepted),pending_replay_receipts=len(unreviewed),
                  verified_target_port_pairs=sum(r["status"]=="Verified round trip" for r in focused),
                  shape_window_port_trials=sum(r["archived_shape_window_pairs"] for r in focused),
                  registered_surface_coverage=None)
    save(out/"coverage.json",coverage)
    return coverage,loaded_paths


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","work","out"):p.add_argument(k,type=Path)
    coverage,loaded=collect(p.parse_args())
    print(json.dumps(coverage,indent=2),len(loaded),"archived endpoints",flush=True)
