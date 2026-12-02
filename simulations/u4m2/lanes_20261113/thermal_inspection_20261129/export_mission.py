"""Write the mission timeline, full rope telemetry and area-weighted coverage."""

import csv
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import subprocess
from zoneinfo import ZoneInfo

import numpy as np
from scipy.spatial.transform import Rotation

from tank_geometry import GROUP_NAMES, ROOT, SOURCE_HASH, source_digest
from rod_catalog import BODY_RADIUS_MM, COIL_PLANE_MM, HEAD_MASS_KG, MOTION
from inspection_checks import HEAD_GUARD_CORNERS, WORKING_MM, WORKING_GUARD_MM, frame_coverage
from run_scan import EXPOSURE_S, FEED_MM_S, PORT_NAMES, SETTLE_S

ROPE_NAMES = [f"{a}_{d}" for a in "ABC" for d in ("up", "right", "down", "left")]
SETUP_S = 12.
PORT_CHANGE_S = 60.
REPLAY_MOVEMENT_MM = 10.


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def csv_rows(path, rows):
    writer = gzip.open if path.suffix == ".gz" else open
    with writer(path, "wt", encoding="utf-8", newline="") as stream:
        out = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def interval_data(sequence, kind, duration, config, source, target, gaps, scan=-1, checkpoint=""):
    before = sequence[-1]["end_s"] if sequence else 0.
    sequence.append(dict(
        phase=kind, start_s=before, end_s=before + duration, view=config,
        root_start_mm=np.asarray(source).tolist(), root_end_mm=np.asarray(target).tolist(),
        swept_body_gap_mm=gaps[0], swept_head_gap_mm=gaps[1], swept_rear_gap_mm=gaps[2],
        scan=scan, checkpoint=checkpoint,
    ))


def export(tank, bank, views, passes, summary, args):
    # The command passed an explicit fresh dated output path.
    output = args.output
    intervals, frames, checks = [], [], []
    current, covered = np.full(len(tank.centers), -1, int), np.zeros(len(tank.centers), bool)
    optical = np.zeros(len(tank.centers), bool)
    checked_ports = set()
    old_port = None
    old_exterior = None
    old_route = None
    used = sorted({shot.orientation for route in passes for shot, _ in route})
    remap = {before: after for after, before in enumerate(used)}
    route_specs = [{
        "archive_step": int(bank["seed"][views[k].source]),
        "pitch_deg": views[k].pitch, "yaw_deg": views[k].yaw, "roll_deg": views[k].roll,
        "nodes_mm": views[k].nodes.round(4).tolist(),
        "module_frames": views[k].frames.round(7).tolist(),
        "rod_data_id": views[k].source,
        "bends_deg": views[k].bend.tolist(),
        "loads_N": bank["tension"][views[k].source].tolist(),
        "commands_mm": bank["rest"][views[k].source].tolist(),
        "residual_Nm": float(bank["residual"][views[k].source]),
        "tangent_minimum": float(bank["stiffness"][views[k].source]),
    } for k in used]
    shot_masks, view_masks = [], []
    def motion(kind, port, d, a, b, bound, scan=-1, checkpoint=""):
        duration = float(np.linalg.norm(b - a) / FEED_MM_S)
        interval_data(intervals, kind, duration, d, a, b, bound, scan, checkpoint)
        intervals[-1]["port"] = PORT_NAMES[port]

    def hold(kind, port, d, a, duration, bound, scan=-1, checkpoint=""):
        interval_data(intervals, kind, duration, d, a, a, bound, scan, checkpoint)
        intervals[-1]["port"] = PORT_NAMES[port]

    for pass_id, route in enumerate(passes, 1):
        first = route[0][0]
        view = views[first.orientation]
        idx = remap[first.orientation]
        port = first.port
        outside = first.root - first.exterior_travel * view.direction
        if old_port is not None and old_port != port:
            hold("exterior_port_change", old_port, old_route, old_exterior, PORT_CHANGE_S,
                 (None, None, None), checkpoint="manual_fixture_reposition")
        hold("loaded_exterior_setup", port, idx, outside, SETUP_S, (None, None, None),
             checkpoint="commanded_start")
        motion("insertion", port, idx, outside, first.root, first.sweep)
        last = first
        for j, (shot, transit) in enumerate(route):
            if transit is not None:
                motion("between_scan_holds", port, idx, last.root, shot.root, transit)
            if port not in checked_ports:
                # A retreat is a subset of the previously cleared insertion translation.
                pullback = min(120., .8 * shot.exterior_travel)
                withdrawn = shot.root - pullback * view.direction
                _, rejected_coverage, gaps = frame_coverage(
                    tank, withdrawn + view.nodes[-1], view.head
                )
                if len(rejected_coverage):
                    pullback = .97 * shot.exterior_travel
                    withdrawn = shot.root - pullback * view.direction
                    _, rejected_coverage, gaps = frame_coverage(
                        tank, withdrawn + view.nodes[-1], view.head
                    )
                motion("verification_retreat", port, idx, shot.root, withdrawn, shot.sweep)
                hold("capture_inhibited", port, idx, withdrawn, SETTLE_S, shot.sweep,
                     checkpoint="working_distance_out_of_window")
                motion("reacquire", port, idx, withdrawn, shot.root, shot.sweep)
                checks.append(dict(port=PORT_NAMES[port], test="out_of_window",
                                   pass_gate=(len(rejected_coverage) == 0), coil_ray_gap_mm=gaps,
                                   retreat_mm=pullback))
                assert not len(rejected_coverage)
                checked_ports.add(port)
            shot_id = len(frames)
            hold("settle", port, idx, shot.root, SETTLE_S, shot.sweep, scan=shot_id)
            hold("heat_and_capture", port, idx, shot.root, EXPOSURE_S, shot.sweep, scan=shot_id)
            record_ready = intervals[-1]["end_s"]
            optical[shot.visible] = True
            fresh = shot.coverage[~covered[shot.coverage]]
            covered[fresh] = True
            current[fresh] = shot_id
            shot_masks.append(shot.coverage)
            view_masks.append(shot.visible)
            tip = shot.root + view.nodes[-1]
            coil_center = tip + COIL_PLANE_MM * view.head[:, 0]
            frames.append(dict(
                frame=shot_id, pass_id=pass_id, port=PORT_NAMES[port], complete_s=record_ready,
                view=idx, target_cell=shot.target, target_surface=GROUP_NAMES[tank.kinds[shot.target]],
                head_x_mm=float(tip[0]), head_y_mm=float(tip[1]), head_z_mm=float(tip[2]),
                coil_x_mm=float(coil_center[0]), coil_y_mm=float(coil_center[1]), coil_z_mm=float(coil_center[2]),
                nominal_pitch_deg=view.pitch, yaw_deg=view.yaw, roll_deg=view.roll,
                coil_min_gap_mm=shot.coil_gap[0], coil_max_gap_mm=shot.coil_gap[1],
                optical_cm2=float(tank.areas[shot.visible].sum()/100),
                thermal_geometry_cm2=float(tank.areas[shot.coverage].sum()/100),
                incremental_cm2=float(tank.areas[fresh].sum()/100),
            ))
            last = shot
        old_port, old_route = port, idx
        old_exterior = last.root - last.exterior_travel * view.direction
        motion("withdrawal", port, idx, last.root, old_exterior, last.sweep)
        hold("tool_outside", port, idx, old_exterior, 0., last.sweep, checkpoint="below_tank")
        # The certified exterior limit used in path checking includes the oriented head corners.
        actual_top = max((old_exterior + view.nodes)[:, 1].max() + BODY_RADIUS_MM,
                         ((HEAD_GUARD_CORNERS @ view.head.T)[:, 1].max()
                          + view.nodes[-1, 1] + old_exterior[1]))
        assert actual_top <= -29.999

    pose_rows = []
    for k, interval in enumerate(intervals):
        start, end = np.array([interval["root_start_mm"], interval["root_end_mm"]])
        d = route_specs[interval["view"]]
        r = np.array(d["module_frames"][-1])
        q = Rotation.from_matrix(r).as_quat()
        samples = max(1, int(np.ceil(np.linalg.norm(end - start) / REPLAY_MOVEMENT_MM)))
        for f in (np.arange(samples) / samples if k + 1 < len(intervals)
                  else np.arange(samples + 1) / samples):
            position = start + (end - start) * f
            head = position + d["nodes_mm"][-1]
            row = dict(
                step=len(pose_rows), time_s=round(interval["start_s"] + f * (interval["end_s"] - interval["start_s"]), 5),
                port=interval["port"], phase=interval["phase"], view=interval["view"], scan=interval["scan"],
                root_x_mm=round(float(position[0]), 5), root_y_mm=round(float(position[1]), 5),
                root_z_mm=round(float(position[2]), 5), head_x_mm=round(float(head[0]), 5),
                head_y_mm=round(float(head[1]), 5), head_z_mm=round(float(head[2]), 5),
                q_x=float(q[0]), q_y=float(q[1]), q_z=float(q[2]), q_w=float(q[3]),
                base_pitch_deg=d["pitch_deg"], base_yaw_deg=d["yaw_deg"], base_roll_deg=d["roll_deg"],
                body_gap_bound_mm=interval["swept_body_gap_mm"], head_gap_bound_mm=interval["swept_head_gap_mm"],
                rear_gap_bound_mm=interval["swept_rear_gap_mm"], min_scaled_tangent=d["tangent_minimum"],
                equilibrium_residual_Nm=d["residual_Nm"],
            )
            row.update({f"{name}_N": value for name, value in zip(ROPE_NAMES, d["loads_N"])})
            row.update({f"{name}_command_mm": value for name, value in zip(ROPE_NAMES, d["commands_mm"])})
            pose_rows.append(row)

    groups = []
    for k, name in enumerate(GROUP_NAMES):
        region = tank.kinds == k
        total = float(tank.areas[region].sum()/1e6)
        camera = float(tank.areas[optical & region].sum()/1e6)
        accepted = float(tank.areas[covered & region].sum()/1e6)
        groups.append(dict(surface=name, mask_area_m2=total, camera_m2=camera, usable_m2=accepted,
                           unscanned_m2=total-accepted, usable_percent=float(100 * accepted / total)))
    assert covered.sum() == (current >= 0).sum()
    assert covered.sum() > 0 and np.all(~covered | optical)
    assert float(tank.areas[covered].sum()/1e6) == summary["covered_m2"]
    results = {
        **summary, "coverage_cells": len(tank.centers), "tile_mm": args.tile_mm,
        "orientation_spacing_deg": args.yaw_spacing, "target_spacing_mm": args.target_spacing,
        "head_payload_g": HEAD_MASS_KG * 1000, "nominal_head_com_mm": float(bank["com_mm"]),
        "tank_sha256": SOURCE_HASH,
        "catalogue_sha256": source_digest(args.catalogue),
        "archived_commands_sha256": source_digest(MOTION / "controller_states.npz"),
        "baseline_revision": subprocess.check_output(
            ["git", "merge-base", "HEAD", "origin/main"], cwd=ROOT, text=True).strip(),
        "ports": {p: sum(f["port"] == p for f in frames) for p in PORT_NAMES},
        "used_orientations": len(used), "estimated_duration_s": intervals[-1]["end_s"],
        "motion_records": len(pose_rows), "capture_inhibition": checks,
        "geometric_optical_area_m2": float(tank.areas[optical].sum()/1e6),
        "usable_area_percent": 100 * float(tank.areas[covered].sum()/tank.areas.sum()),
        "minimum_body_swept_gap_mm": min(v["swept_body_gap_mm"] for v in intervals if v["swept_body_gap_mm"] is not None),
        "minimum_head_swept_gap_mm": min(v["swept_head_gap_mm"] for v in intervals if v["swept_head_gap_mm"] is not None),
        "minimum_rear_swept_gap_mm": min(v["swept_rear_gap_mm"] for v in intervals if v["swept_rear_gap_mm"] is not None),
        "minimum_tension_N": min(min(d["loads_N"]) for d in route_specs),
        "maximum_tension_N": max(max(d["loads_N"]) for d in route_specs),
        "maximum_module_rotation_deg": np.max([d["bends_deg"] for d in route_specs], axis=0).tolist(),
        "minimum_tangent": min(d["tangent_minimum"] for d in route_specs),
        "used_base_pitch_deg": sorted({d["pitch_deg"] for d in route_specs}),
        "used_base_yaw_deg": sorted({d["yaw_deg"] for d in route_specs}),
        "used_base_roll_deg": sorted({d["roll_deg"] for d in route_specs}),
        "working_distance_screen_mm": [WORKING_MM[0] + WORKING_GUARD_MM, WORKING_MM[1] - WORKING_GUARD_MM],
        "scope": "Quasi-static CAD survey, provisional assembled head and camera/coil geometry, no thermal detection qualification.",
        "generated_eastern": datetime.now(ZoneInfo("America/New_York")).isoformat(timespec="seconds"),
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    csv_rows(output / "scan_frames.csv", frames)
    csv_rows(output / "motion.csv.gz", pose_rows)
    csv_rows(output / "coverage_by_surface.csv", groups)
    np.savez_compressed(
        output / "surface_coverage.npz", points_mm=tank.centers, normal=tank.normals,
        area_mm2=tank.areas, surface=tank.kinds, tank_triangle=tank.sources,
        first_frame=current, optically_seen=optical,
        frame_offsets=np.r_[0, np.cumsum([len(f) for f in shot_masks])],
        frame_surface_cells=np.concatenate(shot_masks),
        optical_offsets=np.r_[0, np.cumsum([len(f) for f in view_masks])],
        optical_surface_cells=np.concatenate(view_masks),
    )
    np.savez_compressed(output / "used_equilibria.npz", catalogue_ids=np.array(
        [views[k].source for k in used]), z=np.array([bank["z"][views[k].source] for k in used]))
    dump(output / "summary.json", results)
    with gzip.open(output / "replay.bin", "wt", encoding="utf-8") as f:
        # Keep all time intervals and shape/rope values. The metrics use the full surface mask.
        # Display points include every captured cell and a deterministic 3x thinning elsewhere.
        display = np.where(covered | optical | (np.arange(len(covered)) % 3 == 0))[0]
        json.dump(dict(
            summary=results, groups=groups, intervals=intervals, shapes=route_specs, frames=frames,
            ports_mm=tank.ports.tolist(),
            samples=np.c_[tank.centers[display].round(1), tank.kinds[display],
                          current[display], optical[display].astype(int)].tolist(),
            rope_names=ROPE_NAMES,
        ), f, separators=(",", ":"), allow_nan=False)
    print("Exported", len(pose_rows), "motion records and", len(frames),
          "scan frames, duration", round(results["estimated_duration_s"] / 60, 2), "min", flush=True)
