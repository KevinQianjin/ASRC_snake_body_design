"""Save auditable pose, command, image and coverage records from the active survey."""

from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
from itertools import pairwise
import json
from pathlib import Path
import subprocess
from zoneinfo import ZoneInfo

import numpy as np
from scipy.spatial.transform import Rotation

from active_motion import BASELINE, BODY_RADIUS_MM, HEAD_GUARD_CORNERS, MIN_GAP_MM, matrix
from export_mission import ROPE_NAMES
from inspection_checks import frame_coverage
from tank_geometry import GROUP_NAMES, source_digest

WINCH_MM_S = 12.  # planning assumption, pending actuator and drive measurements
FEED_MM_S = 30.
EXPOSURE_S = 10.
SETTLE_S = 1.5
SETUP_S = 12.
TRANSFER_S = 60.


def encode(path, value):
    temp = path.with_suffix(".partial")
    if path.suffix in (".gz", ".bin"):
        with gzip.open(temp, "wt", encoding="utf-8") as s:
            json.dump(value, s, separators=(",", ":"), allow_nan=False)
    else:
        temp.write_text(json.dumps(value, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    temp.replace(path)


def csv_file(path, rows):
    handle = gzip.open if path.suffix == ".gz" else open
    with handle(path, "wt", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def write_motion(path, chronology, states):
    measurements = []
    for r in chronology:
        state = states[r["view_start"]]
        point = np.array(state["nodes_mm"][-1])+r["root_start_mm"]
        quaternion = Rotation.from_matrix(state["module_frames"][-1]).as_quat()
        row = dict(time_s=r["start_s"], period_end_s=r["end_s"], port=r["port"], pass_id=r["pass_id"],
                   phase=r["phase"], start_pose=r["view_start"], end_pose=r["view_end"], image=r["scan"],
                   x_mm=point[0],y_mm=point[1],z_mm=point[2],
                   quat_x=quaternion[0],quat_y=quaternion[1],quat_z=quaternion[2],quat_w=quaternion[3],
                   body_gap_mm=r["gaps_mm"][0],head_gap_mm=r["gaps_mm"][1],rear_gap_mm=r["gaps_mm"][2],
                   tangent_sample=r["tangent_start"], equilibrium_residual_Nm=state["residual_Nm"],
                   m5_bend_deg=state["bends_deg"][-2], m6_bend_deg=state["bends_deg"][-1])
        row.update({f"{a}_N":b for a,b in zip(ROPE_NAMES,state["loads_N"])})
        row.update({f"{a}_command_mm":b for a,b in zip(ROPE_NAMES,state["commands_mm"])})
        measurements.append(row)
    csv_file(path,measurements)


class Bundle:
    def __init__(self, tank, target, proposals, args):
        self.tank = tank
        self.target = Path(target)
        self.target.mkdir(exist_ok=False, parents=True)
        self.proposals = proposals
        self.args = args
        self.covered = np.zeros(len(tank.centers), bool)
        self.passes = []
        self.stats = {}
        self.last_saved_count = 0

    def add(self, port, angles, entry, route, name):
        self.passes.append((port, angles, entry, route, name))
        for photo, _ in route:
            self.covered[photo.covered] = True

    def checkpoint(self, stats):
        self.stats.update(stats)
        encode(self.target/"progress.json", dict(**self.stats,
               passes=len(self.passes), provisional_covered_m2=float(self.tank.areas[self.covered].sum()/1e6)))
        if len(self.passes) > self.last_saved_count:
            self.write(final=False)
            self.last_saved_count = len(self.passes)

    def finalize(self):
        self.write(final=True)

    def write(self, final):
        tank = self.tank
        time = 0.
        chronology, shots, states, zdata, pass_stats = [], [], [], [], []
        shape_ids = {}
        camera = np.zeros(len(tank.centers), bool)
        first = np.full(len(tank.centers), -1, dtype=int)
        shot_cells = []
        phases = Counter()
        previous_port, previous_out = None, None
        travel, deformation = 0., 0.
        motion_groups = []
        rejects = []

        def view(knot, angles):
            key = (*angles, id(knot.sample))
            if key not in shape_ids:
                shape_ids[key] = len(states)
                data = knot.sample
                orientation = matrix(*angles)
                states.append(dict(pitch_deg=angles[0], yaw_deg=angles[1], roll_deg=angles[2],
                    nodes_mm=(data.nodes @ orientation.T).round(5).tolist(),
                    module_frames=(orientation @ data.frames[::8]).round(8).tolist(),
                    commands_mm=data.rest.tolist(), loads_N=data.force.tolist(), bends_deg=data.bend.tolist(),
                    residual_Nm=data.residual, self_gap_mm=data.self_gap))
                zdata.append(data.z)
            return shape_ids[key]

        def interval(phase, left, right, bound, seconds, frame=-1):
            nonlocal time
            if phase != "exterior_port_change":
                ls, rs = view(left, angles), view(right, angles)
            else:
                ls = rs = chronology[-1]["view_end"]
            event = dict(phase=phase, pass_id=pid, port=port, start_s=time, end_s=time+seconds,
                         view_start=ls, view_end=rs, root_start_mm=left.root.tolist(), root_end_mm=right.root.tolist(),
                         gaps_mm=bound, tangent_start=left.tangent, tangent_end=right.tangent, scan=frame)
            chronology.append(event)
            phases[phase] += seconds
            time += seconds

        def movement(phase, edge, backwards=False):
            nonlocal travel, deformation
            nodes = edge.pieces[::-1] if backwards else edge.pieces
            for l, r in pairwise(nodes):
                feed_length = float(np.linalg.norm(r.root-l.root))
                actuator = float(np.max(abs(r.sample.rest-l.sample.rest)))
                duration = max(feed_length / FEED_MM_S, actuator / WINCH_MM_S)
                if phase not in ("insertion", "withdrawal"):
                    travel += feed_length
                    deformation += float(np.linalg.norm(r.sample.nodes[-1]-l.sample.nodes[-1]))
                interval(phase, l, r, edge.lower_gaps, duration)

        ordered = sorted(self.passes, key=lambda p: p[0] != "B")
        for pid,(port, angles, entry, route, name) in enumerate(ordered, 1):
            begin, start_frame = time, len(shots)
            if port != previous_port and previous_out is not None:
                interval("exterior_port_change", previous_out, previous_out, (None,None,None), TRANSFER_S)
            exterior, here = entry.pieces
            interval("exterior_setup", exterior, exterior, (None,None,None), SETUP_S)
            movement("insertion", entry)
            returning = []
            inserted = 0
            for photo_index,(photo, forward) in enumerate(route):
                for phase,edge in forward:
                    movement(phase, edge)
                    here = edge.pieces[-1]
                    returning.append((phase,edge))
                    if phase.startswith("articulate"):
                        distance = np.linalg.norm(here.root-edge.pieces[0].root)
                        bend = edge.pieces[0].sample.frames[-1, :, 0] @ here.sample.frames[-1, :, 0]
                        motion_groups.append(dict(pass_id=pid, port=port, phase=phase,
                            root_motion_mm=float(distance), samples=edge.checks,
                            head_axis_change_deg=float(np.degrees(np.arccos(np.clip(bend,-1,1)))),
                            head_displacement_from_shape_mm=float(np.linalg.norm(here.sample.nodes[-1]-edge.pieces[0].sample.nodes[-1])),
                            maximum_single_winch_change_mm=float(abs(here.sample.rest-edge.pieces[0].sample.rest).max()),
                            clearance_lower_mm=edge.lower_gaps, midpoint_node_disagreement_mm=edge.node_error_mm,
                            midpoint_head_rotation_disagreement_deg=edge.axis_error_deg))
                        inserted += 1
                    if name == "fixed_base_turn" and photo_index == 1 and phase == "articulate":
                        stance = matrix(*angles)
                        _, valid, gap = frame_coverage(tank, here.root+stance @ here.sample.nodes[-1],
                                                       stance @ here.sample.frames[-1])
                        if not len(valid):
                            interval("capture_inhibited", here, here, here.gaps, SETTLE_S)
                            rejects.append(dict(port=port, pass_id=pid, reason="out_of_window_after_turn",
                                                last_valid_mask_count=0, coil_face_gap_mm=gap))
                k = len(shots)
                interval("settle", here, here, here.gaps, SETTLE_S, k)
                interval("heat_and_capture", here, here, here.gaps, EXPOSURE_S, k)
                seen, valid = photo.seen, photo.covered
                camera[seen] = True
                fresh = valid[first[valid]<0]
                first[fresh] = k
                shot_cells.append(valid)
                f = view(here,angles)
                pos = np.array(states[f]["nodes_mm"][-1])+here.root
                names = ", ".join(GROUP_NAMES[v] for v in sorted(set(tank.kinds[valid])))
                shots.append(dict(frame=k, complete_s=time, pass_id=pid, port=port, view=f, surfaces=names,
                                  root_x_mm=float(here.root[0]), root_y_mm=float(here.root[1]), root_z_mm=float(here.root[2]),
                                  head_x_mm=float(pos[0]), head_y_mm=float(pos[1]), head_z_mm=float(pos[2]),
                                  coil_min_gap_mm=photo.coil[0], coil_max_gap_mm=photo.coil[1], optical_cm2=float(tank.areas[seen].sum()/100),
                                  joint_coverage_cm2=float(tank.areas[valid].sum()/100), incremental_cm2=float(tank.areas[fresh].sum()/100),
                                  active_transitions_since_entry=inserted))
            for phase,edge in reversed(returning):
                movement(phase+"_return",edge,backwards=True)
            movement("withdrawal",entry,backwards=True)
            interval("tool_outside",exterior,exterior,entry.lower_gaps,0.)
            assert max((exterior.root+exterior.sample.nodes @ matrix(*angles).T)[:,1].max()+BODY_RADIUS_MM,
                       (HEAD_GUARD_CORNERS @ (matrix(*angles) @ exterior.sample.frames[-1]).T
                        + exterior.root + matrix(*angles) @ exterior.sample.nodes[-1])[:,1].max()) < -29.99
            pass_stats.append(dict(pass_id=pid, mode=name, port=port, pitch_deg=angles[0], yaw_deg=angles[1], roll_deg=angles[2],
                                   scan_frames=len(shots)-start_frame, active_change_count=inserted, seconds=time-begin,
                                   entry_stroke_mm=float(np.linalg.norm(entry.pieces[1].root - exterior.root))))
            previous_port, previous_out = port, exterior

        active = first >= 0
        np.testing.assert_array_equal(active,self.covered)
        baseline = np.load(BASELINE/"results/surface_coverage.npz")
        np.testing.assert_allclose(baseline["points_mm"],tank.centers)
        prior = baseline["first_frame"] >= 0
        baseline.close()
        static = np.zeros(len(tank.centers), bool)
        for proposal in self.proposals["stations"]:
            static[proposal["cells"]] = True
        groups = []
        for select,name in enumerate(GROUP_NAMES):
            mask = tank.kinds == select
            total = float(tank.areas[mask].sum()/1e6)
            val = float(tank.areas[mask & active].sum()/1e6)
            groups.append(dict(surface=name, mask_area_m2=total, usable_m2=val, usable_percent=100*val/total,
                               fixed_shape_reviewed_m2=float(tank.areas[mask & prior].sum()/1e6),
                               active_new_m2=float(tank.areas[mask & active & ~prior].sum()/1e6),
                               stationary_candidates_m2=float(tank.areas[mask & static].sum()/1e6),
                               camera_m2=float(tank.areas[mask & camera].sum()/1e6)))
        all_m2 = float(tank.areas.sum()/1e6)
        m2 = float(tank.areas[active].sum()/1e6)
        now = datetime.now(timezone.utc)
        summary = dict(head_payload_g=500., base_coverage_m2=float(tank.areas[prior].sum()/1e6),
            area_m2=all_m2, covered_m2=m2, usable_area_percent=100*m2/all_m2,
            extra_area_over_fixed_shape_m2=float(tank.areas[active & ~prior].sum()/1e6),
            combined_separate_surveys_m2=float(tank.areas[active | prior].sum()/1e6),
            stationary_proposal_union_m2=float(tank.areas[static].sum()/1e6),
            passes=len(ordered), photos=len(shots), phases_s=dict(phases), estimated_duration_s=time,
            shots_by_port=dict(Counter(s["port"] for s in shots)), active_transitions=len(motion_groups),
            fixed_feed_active_transitions=sum(g["root_motion_mm"]<1e-7 for g in motion_groups),
            interval_count=len(chronology), poses=len(states),
            modeled_head_travel_from_bending_mm=deformation, internal_feed_distance_mm=travel,
            min_swept_clearance_mm=np.min([r["gaps_mm"] for r in chronology if r["gaps_mm"][0] is not None],axis=0).tolist(),
            min_rope_N=min(min(d["loads_N"]) for d in states),max_rope_N=max(max(d["loads_N"]) for d in states),
            min_sampled_scaled_tangent=float(min(r["tangent_start"] for r in chronology if r["tangent_start"] is not None)),
            max_bend_deg=np.max([d["bends_deg"] for d in states],axis=0).tolist(),
            max_equilibrium_residual_Nm=max(d["residual_Nm"] for d in states),
            capture_inhibition=rejects, scan_scope="Geometric thermography mask, provisional head, quasi-static fixed-winch sweep",
            tank_cache_sha256=source_digest(self.args.tank), catalogue_sha256=source_digest(self.args.catalogue),
            generated_eastern=now.astimezone(ZoneInfo("America/New_York")).isoformat(timespec="seconds"),
            generated_utc=now.isoformat(timespec="seconds"), final=final, planner=self.stats)
        assert min(summary["min_swept_clearance_mm"]) >= MIN_GAP_MM
        path = self.target
        samples = np.where(active | camera | (np.arange(len(active))%4==0))[0]
        replay = dict(summary=summary, frames=shots, groups=groups, intervals=chronology, shapes=states,
                      samples=np.c_[tank.centers[samples].round(1),tank.kinds[samples],first[samples],camera[samples].astype(int)].tolist(),
                      ports_mm=tank.ports.tolist(), rope_names=ROPE_NAMES, passes=pass_stats)
        encode(path/"replay.bin", replay)
        encode(path/"summary.json", summary)
        np.savez_compressed(path/"equilibria.npz", z=np.asarray(zdata))
        if not final:
            return
        encode(path/"search_by_surface.json", {k:v for k,v in self.proposals.items() if k != "stations"})
        csv_file(path/"scan_frames.csv",shots)
        csv_file(path/"coverage_by_surface.csv",groups)
        csv_file(path/"passes.csv",pass_stats)
        encode(path/"articulation.json",motion_groups)
        write_motion(path/"motion.csv.gz",chronology,states)
        np.savez_compressed(path/"surface_coverage.npz",points_mm=tank.centers,normal=tank.normals,area_mm2=tank.areas,
                            kind=tank.kinds,first_frame=first,fixed_shape=prior,optically_seen=camera,static_proposals=static,
                            frame_offsets=np.r_[0,np.cumsum([len(c) for c in shot_cells])],frame_surface_cells=np.concatenate(shot_cells))
        print("Exported",len(shots),"photos across",len(ordered),"complete passes",len(chronology),
              "intervals",round(m2,6),"m2",flush=True)
