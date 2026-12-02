"""Retarget a verified shape sequence using gravity-preserving fixture placements."""

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import time

import numpy as np

from aim_windows import Probe, box_clear, optical
from aperture_motion import Clearance, Gate, body_margin, corners
from assemble_ledger import read
from crossing_steer import CrossingClearance, moving_cutout
from rod_catalog import BODY_RADIUS_MM, HEAD_COM_MM, yaw_matrix
from solve_routes import Rejected, Transitions, angles_of, encode_edge, recheck_reverse, register
from wing_scene import Wing, encode
from inspection_checks import MIN_GAP_MM


def terminal(source):
    return source["steering"][-1]["knots"][-1]


def offers(wing, probe, gates, sources, target, flags):
    result = []
    cap = np.asarray(target["center_mm"])
    for p in sources:
        final = terminal(p)
        native = np.asarray(wing.records[p["capture_owner"]]["center_mm"])
        head = np.asarray(final["nodes_mm"][-1])
        sight = np.asarray(final["head_frame"])
        attempts = []
        for angle, (along, vertical, across) in product((0., -3., 3., -7., 7.),
                ((0.,0.,0.),(-4.,0.,0.),(4.,0.,0.),(0.,-4.,0.),(0.,4.,0.),(0.,0.,-4.),(0.,0.,4.))):
            change = yaw_matrix(angle)
            frame = change @ sight
            h = cap + change @ (head-native) + frame @ [along,vertical,across]
            attempts.append((change, h-change@head, h, frame))
        saw, coil = optical(wing, probe, target["owner"], np.asarray([q[2] for q in attempts]),
                            np.asarray([q[3] for q in attempts]), flags)
        gate = gates[p["entry_label"]]
        for i, standoff in zip(saw, coil, strict=True):
            change, shift, head, frame = attempts[i]
            nodes = np.asarray(final["nodes_mm"]) @ change.T + shift
            if (not gate.keeps_inboard(head,frame) or gate.crossing_envelope(nodes)<MIN_GAP_MM
                    or not box_clear(wing,probe,head,frame,np.zeros(3)) or body_margin(wing,nodes)<MIN_GAP_MM):
                flags["transferred_terminal_guard"] += 1
                continue
            weight = np.linalg.norm(shift + change @ native - native) + i * .04
            result.append((float(weight),p,change,shift,standoff))
    return sorted(result,key=lambda x:x[0])


def entering_with_pose(wing, gate, checks, model, index, base, end):
    """Park a loaded shape fully outside and certify its advance to a straddling pose."""
    _, pose = model.get(index, index, 0.)
    nodes = end + pose.nodes @ base.T
    head = corners(gate.probe, nodes[-1], base @ pose.frames[-1])
    nearest = min((nodes @ gate.normal).min() - BODY_RADIUS_MM, (head @ gate.normal).min())
    rate = -(checks.axis @ gate.normal)
    if rate <= 0.:
        raise Rejected("transfer_axis_points_outside")
    travel = max(1., (gate.x + 30. - nearest) / rate)
    start = end - travel * checks.axis
    return model.certify(wing, index, index, base, start, end, fine=True)


def certify(wing, gate, source, rotation, shift, coil, target, *, crossing_aware=False):
    source_base = np.asarray(source["root_frame"])
    base = rotation @ source_base
    angles = angles_of(base)
    end_root = np.asarray(terminal(source)["root_mm"])
    support = source.get("support_mm", end_root - 1020. * source_base[:,0])
    clearance = CrossingClearance if crossing_aware else Clearance
    checks = clearance(gate,base[:,0],rotation@support+shift)
    bank = {k:[] for k in ("pitch","roll","z","rest","stiffness")}
    bank["com_mm"] = HEAD_COM_MM
    model = Transitions(bank,pose_clearance=checks.static,feed_clearance=checks.feed)
    indices = {}

    def lookup(knot):
        z, rest = np.asarray(knot["z"]),np.asarray(knot["commands_mm"])
        key = (z.tobytes(),rest.tobytes())
        if key not in indices:
            indices[key] = register(model,angles,z,rest.reshape(3,4)/1000.,knot["scaled_tangent"])
        return indices[key],rotation@knot["root_mm"]+shift

    opening = source["entry"]["knots"]
    if len(opening)!=2 or opening[0]["commands_mm"]!=opening[1]["commands_mm"]:
        raise Rejected("transfer_requires_axial_entry")
    index, end = lookup(opening[-1])
    entry = (entering_with_pose(wing, gate, checks, model, index, base, end)
             if crossing_aware else checks.entry(model,index,base,end))
    steering = []
    crossing_motion = 0.
    for edge in source["steering"]:
        a,root0 = lookup(edge["knots"][0])
        b,root1 = lookup(edge["knots"][-1])
        path = model.certify(wing,a,b,base,root0,root1,fine=True)
        phase = edge["phase"]
        if crossing_aware and a != b and np.linalg.norm(root1 - root0) > 1e-6:
            try:
                change = moving_cutout(gate, base, [("articulate_through_aperture", path)])
            except Rejected:
                pass
            else:
                phase = "articulate_through_aperture"
                crossing_motion = max(crossing_motion, change)
        recheck_reverse(wing,model,base,a,b,[(phase,path)])
        steering.append(dict(phase=phase,**encode_edge(path,base)))
    last=steering[-1]["knots"][-1]
    head = np.asarray(last["nodes_mm"][-1]); frame=np.asarray(last["head_frame"])
    matched, exact=optical(wing,gate.probe,target["owner"],head[None],frame[None],Counter())
    if not len(matched) or not np.allclose(exact[0],coil,atol=1e-6,rtol=0.):
        raise Rejected("transferred_final_optics")
    if not gate.keeps_inboard(head, frame):
        raise Rejected("transferred_final_head_outside_source_port")
    return {**source,"target_id":target["id"],"capture_owner":target["owner"],"area":target["area"],
            "source_anchor_id":source["target_id"],"root_frame":base.tolist(),"pose_angles_deg":angles,
            "support_mm":checks.support.tolist(),"entry":encode_edge(entry,base),"steering":steering,"coil_mm":exact[0].tolist(),
            "concurrent_cutout_command_change_mm":crossing_motion}


def run(a):
    start=time.monotonic()
    wing=Wing(a.cad)
    probe=Probe(24.,32.)
    ports={"oval":wing.evidence["aperture"],**json.loads(a.apertures.read_text(encoding="utf-8"))}
    gates={name:Gate(wing,probe,port) for name,port in ports.items()}
    seeds=[p for f in a.from_paths for p in read(f) if p["area"] in a.areas]
    if not seeds:
        raise ValueError("No complete source-panel path exists in the selected areas")
    completed={p["target_id"] for p in seeds}
    attempts, paths=[],[]
    a.out.mkdir(exist_ok=False,parents=True)
    targets=[r for r in wing.records if r["area"] in a.areas and r["id"] not in completed
             and (not a.only or r["id"] in a.only)]
    anchors=np.asarray([wing.records[p["capture_owner"]]["center_mm"] for p in seeds])
    targets.sort(key=lambda r:np.min(np.linalg.norm(anchors-r["center_mm"],axis=1)))
    for row in targets:
        flags=Counter()
        candidates=offers(wing,probe,gates,seeds,row,flags)
        for _,reference,rotation,shift,coil in candidates[:a.candidates]:
            flags["transferred_path_trials"]+=1
            try:
                pass_=certify(wing,gates[reference["entry_label"]],reference,rotation,shift,coil,row)
            except (Rejected,RuntimeError,ValueError,np.linalg.LinAlgError) as error:
                flags[str(error)]+=1
                continue
            pass_["pass_id"]=len(paths)+1
            paths.append(pass_)
            encode(a.out/"passes.json.gz",paths)
            print(f"{row['id']} completed from case {reference['target_id']}",flush=True)
            break
        attempts.append(dict(id=row["id"],owner=row["owner"],area=row["area"],candidate_placements=len(candidates),checks=dict(flags)))
        encode(a.out/"route_attempts.json",attempts)
    encode(a.out/"passes.json.gz",paths)
    encode(a.out/"summary.json",dict(probe_section_mm=probe.span.tolist(),checked=len(attempts),
           source_aperture_passes=len(paths),registered_wing_tank_passes=0,elapsed_s=time.monotonic()-start))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("cad","apertures","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--from-paths",type=Path,nargs="+",required=True)
    p.add_argument("--areas",type=int,nargs="+",choices=(1,2,3),default=(3,))
    p.add_argument("--only",nargs="*")
    p.add_argument("--candidates",type=int,default=3)
    run(p.parse_args())
