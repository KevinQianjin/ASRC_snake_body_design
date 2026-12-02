"""Add independently checked whole-robot receipts and explicitly labelled static holds to the replay."""

import argparse
import base64
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re

import numpy as np

from native_clearance import Gate, NativeClearance, Wing
from aim_windows import Probe, optical
from collections import Counter
from scipy.spatial.transform import Rotation, Slerp
from publish_replay import timeline, ROPE_NAMES
from wing_scene import HERE, encode


def crossing_data(route, gate):
    normal=gate.normal
    final=route["steering"][-1]["knots"][-1]
    last_axis=np.array(final["head_frame"])[:,0]
    out=[]
    for phase in (route["entry"],*route["steering"]):
        points=phase["knots"]
        for a,b in zip(points,points[1:]):
            frames=np.array([a["head_frame"],b["head_frame"]])
            heads=np.array([a["nodes_mm"][-1],b["nodes_mm"][-1]])
            centers=(heads+33.*frames[:,:,0])@normal-gate.x
            if centers[0] <= 0. or centers[1] > 0.:
                continue
            u=float(centers[0]/(centers[0]-centers[1]))
            roots=np.array([a["root_mm"],b["root_mm"]])
            interp=roots[0]+u*(roots[1]-roots[0])
            f=Slerp([0.,1.],Rotation.from_matrix(frames))(u).as_matrix()
            out.append(dict(fraction_between_knots=u,
                            estimated_crossing_to_capture_turn_deg=float(np.degrees(np.arccos(np.clip(f[:,0]@last_axis,-1.,1.)))),
                            estimated_net_feed_to_capture_mm=float(np.linalg.norm(np.array(final["root_mm"])-interp)),
                            crossing_knot_command_change_mm=float(np.linalg.norm(np.subtract(a["commands_mm"],b["commands_mm"]))),
                            crossing_knot_root_change_mm=float(np.linalg.norm(roots[1]-roots[0]))))
    return out


def run(args):
    previous=args.prior_page.read_text(encoding="utf-8")
    blob=re.search(r'<script id="payload"[^>]*>([A-Za-z0-9+/=]+)</script>',previous).group(1)
    data=json.loads(gzip.decompress(base64.b64decode(blob)))
    wing=Wing(args.cad)
    gate=Gate(wing,Probe(24.,32.))
    assert data["source_hash"]==wing.evidence["inspected_assembly_sha256"]
    section=next(s for s in data["sections"] if s["section_mm"]==[24.,32.])
    assert len(data["targets"])==168 and len(section["paths"])==54 and section["local_holds"]==168
    args.out.mkdir(exist_ok=True,parents=True)
    raw={};proofs={}
    for report in args.checks:
        for r in json.loads(report.read_text()):
            proofs[r["trace_sha256"]]=r
    for archive in args.receipts:
        for item in json.load(gzip.open(archive)):
            p=item["trace"]; digest=item["trace_sha256"]
            assert hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()==digest
            if digest not in proofs:
                continue
            assert proofs[digest]["id"]==p["target_id"]
            if p["target_id"] in raw:
                continue
            view=timeline(wing,gate.probe,p,gate)
            details=crossing_data(p,gate)
            proofs[digest]["outer_rim_probe_midpoint_crossings"]=details
            tip=p["steering"][-1]["knots"][-1]
            nodes=np.array(tip["nodes_mm"]); head_axis=np.array(tip["head_frame"])[:,0]
            edges=np.diff(nodes[33:42],axis=0)
            lengths=np.linalg.norm(edges,axis=1)
            radii=lengths[:-1]*lengths[1:]*np.linalg.norm(edges[:-1]+edges[1:],axis=1)/(
                2.*np.linalg.norm(np.cross(edges[:-1],edges[1:]),axis=1))
            proofs[digest]["capture_geometry"]=dict(
                deepest_centerline_inward_mm=float((gate.x-nodes@gate.normal).max()),
                head_reference_inward_mm=float(gate.x-nodes[-1]@gate.normal),
                probe_face_center_inward_mm=float(gate.x-(nodes[-1]+66.*head_axis)@gate.normal),
                target_center_inward_mm=float(gate.x-np.array(wing.records[p["capture_owner"]]["center_mm"])@gate.normal),
                M5_sampled_centerline_radius_mm=[float(radii.min()),float(radii.max())])
            view["crossing_winch_change_mm"]=max((c["crossing_knot_command_change_mm"] for c in details
                                                  if c["crossing_knot_root_change_mm"]>.001),default=0.)
            view["trace_sha256"]=digest
            section["paths"][str(p["capture_owner"])]=view
            raw[p["target_id"]]=item
    assert set(proofs)=={i["trace_sha256"] for i in raw.values()}
    source_ids={r["id"]:r["owner"] for r in wing.records}
    poses=json.loads(args.holds.read_text())
    bank=dict(np.load(args.bank))
    section["loaded_holds"]={}
    details=[]
    for h in poses:
        i=h["seed"]
        base=np.asarray(h["root_frame"])
        head=np.asarray(h["head_mm"]); frame=base@bank["frames"][i,-1]
        nodes=head+(bank["nodes"][i]-bank["nodes"][i,-1])@base.T
        support=nodes[0]-1020.*base[:,0]
        owner=source_ids[h["id"]]
        ids,coil=optical(wing,gate.probe,owner,head[None],frame[None],Counter())
        assert len(ids)==1 and gate.keeps_inboard(head,frame)
        check=NativeClearance(gate,base[:,0],support)
        gaps=check.static(wing,nodes,frame)
        np.testing.assert_allclose(gaps,h["gaps_mm"],rtol=0.,atol=1e-6)
        np.testing.assert_allclose(coil[0],h["coil_mm"],rtol=0.,atol=2e-6)
        dto=dict(nodes_mm=nodes.tolist(),head_frame=frame.tolist(),support_mm=support.tolist(),tensions_N=bank["tension"][i].tolist(),
                 gaps_mm=list(gaps),coil_mm=h["coil_mm"],turn_deg=h["bend_deg"])
        if str(owner) not in section["paths"]:
            section["loaded_holds"][str(owner)]=dto
        selected=raw.get(h["id"])
        terminal=selected["trace"]["steering"][-1]["knots"][-1] if selected else None
        same_terminal=bool(terminal and np.allclose(nodes,terminal["nodes_mm"],rtol=0.,atol=2e-6)
                           and np.allclose(frame,terminal["head_frame"],rtol=0.,atol=2e-7))
        details.append(dict(id=h["id"],catalogue_row=i,base_to_head_deg=h["bend_deg"],module_bends_deg=bank["bend"][i].tolist(),
                            tensions_N=dto["tensions_N"],force_min_N=bank["tension"][i].min(),force_max_N=bank["tension"][i].max(),
                            static_gaps_mm=list(gaps),coil_mm=h["coil_mm"],scaled_tangent=bank["stiffness"][i],
                            target_has_verified_route=h["id"] in raw, same_terminal_as_verified_route=same_terminal))
    count=len(section["paths"])
    section["source_aperture_passes"]=count
    for stats in section["areas"]:
        stats["source_aperture_passes"]=sum(wing.records[int(k)]["area"]==stats["area"] for k in section["paths"])
    data["focus_target"]="A1-065"
    assert str(source_ids[data["focus_target"]]) in section["paths"]
    encoded=base64.b64encode(gzip.compress(json.dumps(data,separators=(",",":"),allow_nan=False).encode(),mtime=0)).decode()
    page=(HERE/"wing_replay.html").read_text().replace(
        "<h1>Wing fastener inspection</h1>","<h1>Large-turn wing inspection</h1>").replace(
        "168 annotated rivets on the three original Drive panels. Select an ID to inspect its simulated acquisition and approach.",
        "Play the 500 g robot’s return-facing approach to A1-065. Jump to capture to inspect the head direction and twelve rope tensions. Select another fastener to review its evidence.").replace(
        "__PAYLOAD__",encoded).replace("__SCRIPT__",(HERE/"wing_replay.mjs").read_text())
    (args.out/"ASRC-Wing-Large-Turn-3D.html").write_text(page)
    with args.prior_register.open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==168
    for row in rows:
        owner=str(source_ids[row["id"]]); whole=section["paths"].get(owner)
        row["loaded_whole_robot_static_pose_only"]="yes" if owner in section["loaded_holds"] else ""
        if row["id"] in raw:
            v=whole
            row.update(source_panel_full_path="passed",source_cutout=v["entry"],source_path_capture_s=v["capture_s"],
                       source_path_minimum_gaps_mm=v["gaps_mm"],source_path_force_range_N=[v["rope_min_N"],v["rope_max_N"]],
                       source_path_M6_max_deg=v["max_M6_bend_deg"],source_path_turn_deg=v["pose_turn_deg"],
                       source_path_yaw_pitch_change_deg=v["yaw_pitch_change_deg"],cross_cutout_winch_change_mm=v["crossing_winch_change_mm"],
                       source_path_sha256=v["trace_sha256"])
        if whole:
            assert row["source_path_sha256"]==whole["trace_sha256"]
    with (args.out/"ASRC-Wing-Large-Turn-Register.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,rows[0].keys(),lineterminator="\n");writer.writeheader();writer.writerows(rows)
    encode(args.out/"new_verified_routes.json",sorted(proofs.values(),key=lambda r:r["id"]))
    encode(args.out/"return_facing_holds.json", details)
    encode(args.out/"new_receipts.json.gz",list(raw.values()))
    encode(args.out/"coverage.json",dict(areas=section["areas"],source_panel_round_trips=count,
           local_probe_acquisitions=section["local_holds"],installed_round_trips=data["registered_tank_captures"],
           default_target=data["focus_target"],previous=54,new=sorted(raw),
           static_only=sorted(wing.records[int(owner)]["id"] for owner in section["loaded_holds"])))
    p=raw["A1-065"]["trace"]
    v=timeline(wing,gate.probe,p,gate)
    with (args.out/"A1-065-tension-timeline.csv").open("w",newline="") as f:
        cols=["start_s","end_s","phase","root_travel_mm","head_x_mm","head_y_mm","head_z_mm",
              *[name.replace(" ","_")+"_N" for name in ROPE_NAMES]]
        first=np.array(v["stages"][0]["a"]["root_mm"])
        writer=csv.writer(f,lineterminator="\n"); writer.writerow(cols)
        for s in v["stages"]:
            k=s["a"]
            writer.writerow([s["start_s"],s["end_s"],s["phase"],np.linalg.norm(np.array(k["root_mm"])-first),
                             *k["nodes_mm"][-1],*k["tensions_N"]])
        last=v["stages"][-1]
        k=last["b"]
        writer.writerow([last["end_s"],last["end_s"],"Returned to parking",np.linalg.norm(np.array(k["root_mm"])-first),
                         *k["nodes_mm"][-1],*k["tensions_N"]])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","prior_page","prior_register","bank","holds","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--receipts",nargs="+",type=Path,required=True)
    p.add_argument("--checks",nargs="+",type=Path,required=True)
    run(p.parse_args())
