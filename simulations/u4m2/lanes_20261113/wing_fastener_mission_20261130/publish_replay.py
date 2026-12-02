"""Retrace acquisitions and publish a standalone replay of the source wing panels."""

import argparse
from base64 import b64encode
from collections import Counter,defaultdict
import csv
import gzip
import hashlib
from itertools import pairwise
import json
from pathlib import Path

import numpy as np

from aim_windows import Probe,box_clear,optical
from aperture_motion import Gate,corners
from assemble_ledger import read
from inspection_checks import MIN_GAP_MM,guard_box_gap
from rod_catalog import BODY_RADIUS_MM,ROPE_FLOOR_N,ROPE_PLANNER_CEILING_N
from wing_scene import HERE,Wing,encode

ROPE_NAMES = [f"{bundle} {direction}" for bundle in "ABC" for direction in ("up","right","down","left")]
FEED_RATE = 30.
WINCH_RATE = 12.
EXPOSURE_S = 10.
SETTLE_S = 1.5


def array(x):
    return b64encode(np.ascontiguousarray(x,dtype="<f4").tobytes()).decode("ascii")


def moving_time(a,b):
    feed = np.linalg.norm(np.asarray(a["root_mm"])-b["root_mm"])/FEED_RATE
    winches = np.max(abs(np.asarray(a["commands_mm"])-b["commands_mm"]))/WINCH_RATE
    return max(float(feed),float(winches),.001)


def heading(frame):
    x,y,z=np.asarray(frame)[:,0]
    return np.degrees((np.arctan2(z,x),np.arctan2(y,np.hypot(x,z))))


def timeline(wing,probe,p,gate):
    entry,edges=p["entry"],p["steering"]
    opening="Exterior positioning" if p.get("concurrent_cutout_command_change_mm",0.) else "Insertion"
    sequence=[(opening,entry)]+[(e["phase"].replace("_"," ").capitalize(),e) for e in edges]
    h=sequence[-1][1]["knots"][-1]
    frame=np.asarray(h["head_frame"])
    head=np.asarray(h["nodes_mm"][-1])
    assert len(edges) and gate.keeps_inboard(head,frame)
    found,window=optical(wing,probe,p["capture_owner"],head[None],frame[None],Counter())
    assert len(found) and np.allclose(window[0],p["coil_mm"],atol=5e-5,rtol=0.)
    assert box_clear(wing,probe,head,frame,np.zeros(3))
    stages=[]
    time=0.

    def saved(k):
        load=np.asarray(k["tensions_N"])
        assert len(load)==12 and load.min()>=ROPE_FLOOR_N and load.max()<=ROPE_PLANNER_CEILING_N
        assert float(k["scaled_tangent"])>0. and k["equilibrium_residual_Nm"]<=2e-7
        output={name:k[name] for name in ("nodes_mm","head_frame","tensions_N","root_mm","commands_mm","bend_deg")}
        return output

    def add(a,b,duration,label,gaps):
        nonlocal time
        assert min(gaps)>=MIN_GAP_MM
        stages.append(dict(start_s=time,end_s=time+duration,phase=label,a=saved(a),b=saved(b),gaps_mm=gaps))
        time+=duration

    for label,e in sequence:
        gap=e["gaps_mm"]
        for a,b in pairwise(e["knots"]):
            add(a,b,moving_time(a,b),label,gap)
    add(h,h,SETTLE_S,"Settling",h["gaps_mm"])
    add(h,h,EXPOSURE_S,"Heating and imaging",h["gaps_mm"])
    acquired=time
    returning={"Insertion":"Withdrawal","Articulate through aperture":"Withdrawal with steering",
               "Steer and feed":"Reverse steering and feed",
               "Feed assist":"Reverse feed","Exterior positioning":"Exterior positioning"}
    for label,e in reversed(sequence):
        for a,b in pairwise(list(reversed(e["knots"]))):
            add(a,b,moving_time(a,b),returning.get(label,"Reverse steering"),e["gaps_mm"])
    exterior=np.asarray(stages[-1]["b"]["nodes_mm"])
    endframe=np.asarray(stages[-1]["b"]["head_frame"])
    np.testing.assert_equal(stages[0]["a"]["nodes_mm"],stages[-1]["b"]["nodes_mm"])
    assert (corners(probe,exterior[-1],endframe)@gate.normal).min()>=gate.x+29.9
    assert (exterior@gate.normal).min()-BODY_RADIUS_MM>=gate.x+29.9
    for a,b in pairwise(stages):
        assert a["end_s"]==b["start_s"]
        for key in ("nodes_mm","root_mm","head_frame","commands_mm"):
            np.testing.assert_allclose(a["b"][key],b["a"][key],atol=2e-6,rtol=0.)
    initial=np.asarray(stages[0]["a"]["commands_mm"])
    assert max(np.linalg.norm(initial-np.asarray(s["b"]["commands_mm"])) for s in stages)>1e-3
    ranges=np.array([k["a"]["tensions_N"] for k in stages])
    bends=np.array([k["a"]["bend_deg"] for k in stages])
    deltas=heading(frame)-heading(stages[0]["a"]["head_frame"])
    deltas[0]=(deltas[0]+180.)%360.-180.
    support=p.get("support_mm",(np.asarray(h["root_mm"])-1020.*np.asarray(p["root_frame"])[:,0]).tolist())
    return dict(entry=p["entry_label"],section_mm=probe.span.tolist(),stages=stages,capture_s=acquired,duration_s=time,
                rope_min_N=float(ranges.min()),rope_max_N=float(ranges.max()),coil_mm=window[0].tolist(),support_mm=support,
                max_M6_bend_deg=float(bends[:,-1].max()),yaw_pitch_change_deg=deltas.tolist(),
                crossing_winch_change_mm=p.get("concurrent_cutout_command_change_mm",0.),
                pose_turn_deg=p["active_axis_turn_deg"],tip_from_steering_mm=p["active_tip_displacement_mm"],
                feed_assist_mm=p["feed_assist_mm"],gaps_mm=np.min([s["gaps_mm"] for s in stages],axis=0).tolist())


def local_hold(wing,probe,row):
    for pose in row["poses"]:
        a=pose["approach"]
        if a is None:
            continue
        f=np.asarray(pose["frame"])
        h,start=np.asarray(pose["head_mm"]),np.asarray(a["start_mm"])
        verified,coil=optical(wing,probe,row["owner"],h[None],f[None],Counter())
        if not len(verified):
            continue
        direction=h-start
        safe=box_clear(wing,probe,start,f,direction)
        if not safe and probe==Probe(70.,70.):
            safe=guard_box_gap(wing,start,f,direction)>=MIN_GAP_MM
        if not safe:
            continue
        return dict(head_mm=h.tolist(),frame=f.tolist(),start_mm=start.tolist(),coil_mm=coil[0].tolist(),
                    lower_gap_mm=a["lower_gap_mm"],support="local_probe_sweep",
                    duration_s=float(2*np.linalg.norm(direction)/FEED_RATE+SETTLE_S+EXPOSURE_S))
    return None


def route_rank(receipt):
    both_axes=min(abs(angle) for angle in receipt["yaw_pitch_change_deg"])
    return receipt["crossing_winch_change_mm"]>0., min(receipt["gaps_mm"]), both_axes, receipt["pose_turn_deg"]


def build(args):
    wing=Wing(args.cad)
    ports={"oval":wing.evidence["aperture"],**json.loads(args.apertures.read_text(encoding="utf-8"))}
    raw=defaultdict(list)
    attempted=defaultdict(Counter)
    for f in args.routes:
        if not (f/"summary.json").is_file():
            continue
        summary=json.loads((f/"summary.json").read_text(encoding="utf-8"))
        dims=tuple(summary["probe_section_mm"])
        if (f/"passes.json.gz").is_file():
            raw[dims].extend((f.name,p) for p in read(f/"passes.json.gz"))
        if (f/"route_attempts.json").is_file():
            for p in json.loads((f/"route_attempts.json").read_text(encoding="utf-8")):
                attempted[dims,p["owner"]].update(p["checks"])
    offline = dict(sections=[],targets=[{k:r[k] for k in ("id","area","center_mm","normal","step_faces")} for r in wing.records],
        ports=ports, ropes=ROPE_NAMES,bounds_mm=[wing.vertices.min(axis=0).tolist(),wing.vertices.max(axis=0).tolist()],
        geometry=dict(vertex_data=array(np.c_[wing.tri.reshape(-1,3),np.repeat(wing.mesh.face_normals,3,axis=0)])),
        source_hash=wing.evidence["inspected_assembly_sha256"],registered_tank_captures=0)
    for r,p in zip(offline["targets"],wing.centers.reshape(-1,5,3),strict=True):
        r["verification_points_mm"]=p.tolist()
    args.output.mkdir(exist_ok=False,parents=True)
    rows=[]
    all_summaries,exact_receipts=[],[]
    for directory in args.windows:
        data=json.loads((directory/"summary.json").read_text(encoding="utf-8"))
        dims=tuple(data["probe_section_mm"])
        probe=Probe(*dims)
        gates={name:Gate(wing,probe,marker) for name,marker in ports.items()}
        geometry,provenance={},{}
        for study,recorded in raw[dims]:
            owner=recorded["capture_owner"]
            assert wing.records[owner]["id"]==recorded["target_id"]
            receipt=timeline(wing,probe,recorded,gates[recorded["entry_label"]])
            if owner in geometry and route_rank(receipt)<=route_rank(geometry[owner]):
                continue
            serial=json.dumps(recorded,sort_keys=True,separators=(",",":"),allow_nan=False)
            receipt["trace_sha256"]=hashlib.sha256(serial.encode()).hexdigest()
            provenance[owner]=dict(study=study,trace_sha256=receipt["trace_sha256"],trace=recorded)
            geometry[owner]=receipt
        exact_receipts.extend(provenance.values())
        windows=read(directory/"target_poses.json.gz")
        assert len(windows)==168 and len({r["owner"] for r in windows})==168
        confirmed={}
        for row in windows:
            owner=row["owner"]
            assert wing.records[owner]["id"]==row["id"]
            hold=local_hold(wing,probe,row)
            path=geometry.get(owner)
            if hold:
                confirmed[owner]=hold
            if row["local_clear_stroke"] and hold is None:
                raise ValueError(f"Cannot revalidate local evidence for {row['id']} under {dims}")
            rows.append(dict(id=row["id"],area=row["area"],section_height_mm=dims[0],section_width_mm=dims[1],
                 annotated_face_ids=" ".join(map(str,wing.records[owner]["step_faces"])),
                 local_probe_sweep="passed" if hold else "open",local_coil_mm=hold["coil_mm"] if hold else "",
                 local_clearance_mm=hold["lower_gap_mm"] if hold else "",source_panel_full_path="passed" if path else "open",
                 source_cutout=path["entry"] if path else "",source_path_capture_s=path["capture_s"] if path else "",
                 source_path_minimum_gaps_mm=path["gaps_mm"] if path else "",
                 source_path_force_range_N=[path["rope_min_N"],path["rope_max_N"]] if path else "",
                 source_path_M6_max_deg=path["max_M6_bend_deg"] if path else "",
                 source_path_turn_deg=path["pose_turn_deg"] if path else "",
                 source_path_yaw_pitch_change_deg=path["yaw_pitch_change_deg"] if path else "",
                 cross_cutout_winch_change_mm=path["crossing_winch_change_mm"] if path else "",
                 source_path_sha256=path["trace_sha256"] if path else "",
                 routing_diagnostics=json.dumps(attempted[dims,owner],sort_keys=True),
                 registered_wing_capture="open"))
        metrics=[dict(area=a,local_holds=sum(wing.records[i]["area"]==a for i in confirmed),
                      source_aperture_passes=sum(wing.records[i]["area"]==a for i in geometry)) for a in range(1,4)]
        summary=dict(section_mm=dims,areas=metrics,local_holds=len(confirmed),source_aperture_passes=len(geometry),
                     registered_wing_captures=0,expected_fasteners=168)
        all_summaries.append(summary)
        offline["sections"].append(dict(**summary,paths=geometry,local=confirmed))
    offline["sections"].sort(key=lambda x:(-x["local_holds"],-x["source_aperture_passes"],x["section_mm"]))
    primary=tuple(offline["sections"][0]["section_mm"])
    main=[row for row in rows if (row["section_height_mm"],row["section_width_mm"])==primary]
    assert len(main)==168
    for filename,records in (("ASRC-Wing-168-Inspection-Register.csv",main),("ASRC-Wing-Probe-Comparison.csv",rows)):
        with (args.output/filename).open("w",encoding="utf-8",newline="") as stream:
            table=csv.DictWriter(stream,list(records[0]),lineterminator="\n")
            table.writeheader()
            table.writerows(records)
    folded=dict(total_targets=168,sections=all_summaries,drive_revision=offline["source_hash"],registered_progress=0,
                scoped_fixture_assumption="Exterior fixed carriage and the three measured physical source cutouts",
                enclosing_cavity_and_installed_access_verified=False)
    encode(args.output/"summary.json",folded)
    encode(args.output/"ASRC-Wing-168-Path-Receipts.json.gz",exact_receipts)
    payload=b64encode(gzip.compress(json.dumps(offline,separators=(",",":"),allow_nan=False).encode(),mtime=0)).decode()
    page=(HERE/"wing_replay.html").read_text(encoding="utf-8")
    js=(HERE/"wing_replay.mjs").read_text(encoding="utf-8")
    page=page.replace("__PAYLOAD__",payload).replace("__SCRIPT__",js)
    (args.output/"ASRC-Wing-168-Inspection-3D.html").write_text(page,encoding="utf-8")
    print(folded,flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("cad","apertures","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--windows",type=Path,nargs="+",required=True)
    cli.add_argument("--routes",type=Path,nargs="*",default=[])
    build(cli.parse_args())
