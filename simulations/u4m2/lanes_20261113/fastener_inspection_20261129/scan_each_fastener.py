"""Audit each marked fastener on three intact local CAD fragments."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

import fcl
import numpy as np
from scipy.spatial import cKDTree
from scipy.stats import qmc
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector

from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_DocumentTool

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assembled_mission_20261129"))
from assemble_ledger import read, write
from source_local_screen import LocalScene, native_region
from bench_scan import attitude, coil_screen
from inspection_checks import (
    COIL_CLEAR_APERTURE_HALF_MM, EFFECTIVE_HALF_MM, FOCUS_MM, INCIDENCE_DEG,
    MIN_GAP_MM, TANGENTS, WORKING_GUARD_MM, WORKING_MM, frame_coverage, guard_box_gap,
)
from rod_catalog import COIL_PLANE_MM, LENS_PLANE_MM
from tank_geometry import mesh_model

TRAVEL_MM = 25.
FEED_MM_S = 30.
SETTLE_S = 1.5
CAPTURE_S = 10.
DELTA_MM = COIL_PLANE_MM - LENS_PLANE_MM
WINDOW_MM = np.array(WORKING_MM) + WORKING_GUARD_MM * np.array([1., -1.])


def placed_reference(path):
    """Read the occurrence transforms in the supplied three-fragment STEP."""
    doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    reader = STEPCAFControl_Reader()
    reader.ReadFile(str(path))
    if not reader.Transfer(doc):
        raise ValueError("Unable to read combined inspection CAD")
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    root, children = TDF_LabelSequence(), TDF_LabelSequence()
    tool.GetFreeShapes(root)
    if root.Length() != 1 or not tool.GetComponents_s(root.Value(1), children) or children.Length() != 3:
        raise ValueError("Expected a root with three placed region occurrences")
    placements = {}
    for index in range(1, children.Length() + 1):
        label = children.Value(index)
        name = TDataStd_Name()
        if not label.FindAttribute(TDataStd_Name.GetID_s(), name):
            raise ValueError("Missing region occurrence name")
        transform = tool.GetLocation_s(label).Transformation()
        matrix = np.array([[transform.Value(i, j) for j in range(1, 5)] for i in range(1, 4)])
        rotation = matrix[:, :3]
        if not np.allclose(rotation.T @ rotation, np.eye(3)) or not np.isclose(np.linalg.det(rotation), 1.):
            raise ValueError("Expected a proper rigid STEP occurrence transform")
        placements[name.Get().ToExtString()] = (rotation, matrix[:, 3])
    return [placements[f"Area {n}"] for n in (1, 2, 3)]


def sampled_mesh_error(source, destination):
    """Use the closest triangle only where there is no near-identical vertex."""
    gaps = cKDTree(destination.vertices).query(source.vertices)[0]
    sampled = gaps > .05
    if sampled.any():
        _, gaps[sampled], _ = trimesh.proximity.closest_point(destination, source.vertices[sampled])
    return float(gaps.max())


def include_placed_neighbours(scenes, path):
    placements = placed_reference(path)
    clouds = [s.vertices @ r.T + offset for s, (r, offset) in zip(scenes, placements, strict=True)]
    source_faces = [s.faces for s in scenes]
    placed = trimesh.util.concatenate([trimesh.Trimesh(v, f, process=False)
                                       for v, f in zip(clouds, source_faces, strict=True)])
    vertices, faces, _, _ = native_region(path)
    reference = trimesh.Trimesh(vertices, faces, process=False)
    errors = [sampled_mesh_error(placed, reference), sampled_mesh_error(reference, placed)]
    if max(errors) > .36:
        raise ValueError(f"STEP occurrence transforms did not match the combined surface mesh: {errors}")
    for i, (scene, (rotation, offset)) in enumerate(zip(scenes, placements, strict=True)):
        others = [j for j in range(3) if i != j]
        vertices = [scene.vertices, *((clouds[j] - offset) @ rotation for j in others)]
        faces = [source_faces[i], *(source_faces[j] for j in others)]
        idx = np.cumsum([0] + [len(v) for v in vertices[:-1]])
        scene.vertices = np.vstack(vertices)
        scene.faces = np.vstack([f + k for f, k in zip(faces, idx, strict=True)])
        scene.part_ids = np.r_[scene.part_ids, np.full(sum(len(f) for f in faces[1:]), -1, dtype=int)]
        scene.mesh = trimesh.Trimesh(scene.vertices, scene.faces, process=False)
        scene.rays = RayMeshIntersector(scene.mesh)
        scene.wall = fcl.CollisionObject(mesh_model(scene.vertices, scene.faces))
    return dict(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                max_bidirectional_vertex_surface_error_mm=errors, inspected_occurrences=3)


def candidate_poses(point, normal, samples):
    """Sample camera incidence, azimuth, roll, axial depth and optic offsets."""
    cone, azimuth, roll, depth, height, width = samples.T
    normal = normal / np.linalg.norm(normal)
    tilt = np.arccos(1. - cone * (1. - np.cos(np.radians(INCIDENCE_DEG))))
    side = attitude(-normal, 0.)[:, 1:]
    tangent = np.column_stack((np.cos(2 * np.pi * azimuth), np.sin(2 * np.pi * azimuth))) @ side.T
    view = -np.cos(tilt[:, None]) * normal - np.sin(tilt[:, None]) * tangent
    y = side[:, 0] - (view @ side[:, 0])[:, None] * view
    y /= np.linalg.norm(y, axis=1)[:, None]
    y = np.cos(2 * np.pi * roll[:, None]) * y + np.sin(2 * np.pi * roll[:, None]) * np.cross(view, y)
    axes = np.stack((view, y, np.cross(view, y)), axis=2)

    distance = max(FOCUS_MM[0], DELTA_MM + WINDOW_MM[0])
    end = min(FOCUS_MM[1], DELTA_MM + WINDOW_MM[1])
    local = np.column_stack((distance + (end - distance) * depth, 48. * (height - .5), 48. * (width - .5)))
    radius = np.linalg.norm(local, axis=1)
    direction = local / radius[:, None]
    # Rodrigues rotation maps the off-axis target direction to the sight axis.
    cross = np.cross(direction, [1., 0., 0.])
    skew = np.cross(cross[:, None, :], np.eye(3)[None, :, :]).transpose(0, 2, 1)
    frames = axes @ (np.eye(3) + skew + (skew @ skew) / (1. + direction[:, 0, None, None]))
    lenses = point - radius[:, None] * view
    return lenses - LENS_PLANE_MM * frames[:, :, 0], frames


def samples_in_view(points, normals, heads, frames):
    axes = frames[:, :, 0]
    vectors = points[None, :, :] - heads[:, None, :] - LENS_PLANE_MM * axes[:, None, :]
    coordinates = vectors @ frames
    depth = coordinates[:, :, 0]
    offset = abs(coordinates[:, :, 1:])
    extent = offset.max(axis=2)
    cosine = -np.einsum("npi,pi->np", vectors, normals) / np.linalg.norm(vectors, axis=2)
    inside = (
        (depth >= FOCUS_MM[0]) & (depth <= FOCUS_MM[1])
        & (depth - DELTA_MM >= WINDOW_MM[0]) & (depth - DELTA_MM <= WINDOW_MM[1])
        & (extent <= EFFECTIVE_HALF_MM)
        & (extent * DELTA_MM <= COIL_CLEAR_APERTURE_HALF_MM * depth)
        & (cosine >= np.cos(np.radians(INCIDENCE_DEG)))
        & np.all(offset[:, :, ::-1] < depth[:, :, None] * TANGENTS, axis=2)
    )
    return inside.all(axis=1)


def check_owned_rays(scene, owner, points, heads, frames):
    axes = frames[:, :, 0]
    lenses = heads + LENS_PLANE_MM * axes
    vectors = points[None, :, :] - lenses[:, None, :]
    space = np.einsum("npi,ni->np", vectors, axes) - DELTA_MM
    camera_starts = np.broadcast_to(lenses[:, None, :], vectors.shape)
    coil_starts = points[None, :, :] - space[:, :, None] * axes[:, None, :]
    destinations = np.broadcast_to(points, vectors.shape).reshape(-1, 3)
    first, face = scene.first_hit(np.vstack((camera_starts.reshape(-1, 3), coil_starts.reshape(-1, 3))),
                                  np.tile(destinations, (2, 1)))
    demand = np.stack((np.linalg.norm(vectors, axis=2), space))
    valid = (face >= 0) & (scene.part_ids[np.maximum(face, 0)] == owner)
    return (valid.reshape(demand.shape) & (abs(first.reshape(demand.shape) - demand) <= .85)).all(axis=0)


def translation_fan(frame):
    yield "axial", TRAVEL_MM * frame[:, 0]
    for inclination in (90., 55., 125.):
        axial, transverse = np.cos(np.radians(inclination)), np.sin(np.radians(inclination))
        for azimuth in np.arange(0., 360., 30.):
            side = frame[:, 1:] @ [np.cos(np.radians(azimuth)), np.sin(np.radians(azimuth))]
            yield "directional", TRAVEL_MM * (axial * frame[:, 0] + transverse * side)


def confirmed_receipt(scene, slots, head, frame, start):
    _, heated, window = frame_coverage(scene, head, frame, require_target_part=True)
    if not np.isin(slots, heated).all():
        return None, "optical_or_coil_open"
    static = guard_box_gap(scene, head, frame, np.zeros(3))
    if static < MIN_GAP_MM:
        return None, "probe_clearance_open"
    swept = guard_box_gap(scene, start, frame, head - start)
    if swept < MIN_GAP_MM:
        return None, "swept_approach_open"
    travel = float(np.linalg.norm(start - head))
    receipt = dict(local_status="passed", head_mm=head.tolist(), frame=frame.tolist(), start_mm=start.tolist(),
                min_gap_mm=swept, static_gap_mm=static, coil_distance_mm=window,
                verified_cap_samples=[1, 2, 3, 4, 5], approach_duration_s=travel / FEED_MM_S,
                settle_duration_s=SETTLE_S, exposure_duration_s=CAPTURE_S,
                local_capture_s=travel / FEED_MM_S + SETTLE_S + CAPTURE_S)
    return receipt, None


def screen_holds(scene, owner, slots, samples, counts):
    points, normals = scene.centers[slots], scene.normals[slots]
    heads, frames = candidate_poses(scene.cap_xyz[owner], scene.cap_normal[owner], samples)
    counts["stationary_attempts"] += len(heads)
    mask = samples_in_view(points, normals, heads, frames)
    counts["five_in_optical_footprint"] += int(mask.sum())
    heads, frames, samples = heads[mask], frames[mask], samples[mask]
    possible, _ = coil_screen(scene, heads, frames, 70.)
    counts["nine_ray_window_passes"] += int(possible.sum())
    heads, frames, samples = heads[possible], frames[possible], samples[possible]
    owned = check_owned_rays(scene, owner, points, heads, frames)
    best = []
    if len(owned):
        best = (np.flatnonzero(owned[int(owned.sum(axis=1).argmax())]) + 1).tolist()
    complete = owned.all(axis=1)
    counts["all_five_owned_rays"] += int(complete.sum())
    return list(zip(samples[complete], heads[complete], frames[complete], strict=True)), best


def find_stroke(scene, slots, holds, counts):
    nearest = []
    for sample, head, frame in holds:
        gap = guard_box_gap(scene, head, frame, np.zeros(3))
        nearest.append((gap, sample))
        if gap < MIN_GAP_MM:
            counts["static_probe_interference"] += 1
            continue
        counts["static_guard_passes"] += 1
        for label, travel in translation_fan(frame):
            counts["swept_guard_attempts"] += 1
            start = head - travel
            if guard_box_gap(scene, start, frame, travel) >= MIN_GAP_MM:
                receipt, _ = confirmed_receipt(scene, slots, head, frame, start)
                if receipt:
                    return dict(**receipt, approach=label), nearest
                counts["canonical_optical_recheck_rejected"] += 1
                break
    return None, nearest


def refine_holds(scene, owner, slots, nearest, seed, counts):
    """Concentrate geometric trials around the best three nearly clear holds."""
    near = sorted(nearest, key=lambda pair: pair[0], reverse=True)[:3]
    best = max((gap for gap, _ in near), default=None)
    if best is None or best < 2.:
        return None, best
    offsets = qmc.Sobol(d=6, scramble=True, seed=seed + 42000).random_base2(9) * 2. - 1.
    circular = [1, 2]
    for nearest_gap, centre in near:
        for radius in (.08, .04, .02, .01, .005):
            local = centre + radius * offsets
            azimuth_and_roll = local[:, circular] % 1.
            local = np.clip(local, 0., 1.)
            local[:, circular] = azimuth_and_roll
            counts["near_threshold_trials"] += len(local)
            holds, _ = screen_holds(scene, owner, slots, local, counts)
            receipt, sampled = find_stroke(scene, slots, holds, counts)
            if receipt:
                return receipt, best
            if sampled:
                gap, parameters = max(sampled, key=lambda pair: pair[0])
                best = max(best, gap)
                if gap > nearest_gap:
                    nearest_gap, centre = gap, parameters
    return None, best


def search(scene, target, owner, slots, previous, power, with_neighbours):
    counts = Counter()
    prior_rejection = None
    if previous["local_status"] == "passed":
        head, frame, start = (np.asarray(previous[key]) for key in ("head_mm", "frame", "start_mm"))
        receipt, prior_rejection = confirmed_receipt(scene, slots, head, frame, start)
        if receipt:
            return dict(**receipt, search_checks={"revalidated_existing_pose": 1},
                        accepted_from="revalidated_prior_pose", approach=previous.get("approach", "earlier_translation"))
        counts["prior_pose_failed_recheck"] = 1

    # Use a reproducible, separate sampling scramble for each target ID.
    seed = int(target["id"].replace("A", "").replace("-", ""))
    samples = qmc.Sobol(d=6, scramble=True, seed=seed).random_base2(power)
    holds, best_witnesses = screen_holds(scene, owner, slots, samples, counts)
    receipt, nearest = find_stroke(scene, slots, holds, counts)
    method = "new_six_axis_search"
    if receipt is None:
        receipt, best_static = refine_holds(scene, owner, slots, nearest, seed, counts)
        method = "near_threshold_refinement"
    if receipt:
        return dict(**receipt, accepted_from=method, search_checks=dict(counts),
                    prior_pose_rejection=prior_rejection)

    # Visibility witnesses aid diagnosis, but the row receives zero credited points without a full stroke.
    prior_checks = {} if with_neighbours else previous["checks"]
    if counts["static_guard_passes"] or prior_rejection == "swept_approach_open" or prior_checks.get("approach_tests", 0):
        reason = "swept_approach_open"
    elif (counts["all_five_owned_rays"] or prior_rejection == "probe_clearance_open"
          or prior_checks.get("visible_target_and_coil", 0)):
        reason = "probe_clearance_open"
    else:
        reason = "optical_or_coil_open"
    return dict(local_status="open", open_reason=reason, best_new_static_gap_mm=best_static,
                best_new_optical_sample_slots=best_witnesses, verified_cap_samples=[], local_capture_s=None,
                search_checks=dict(counts), accepted_from=None, prior_pose_rejection=prior_rejection)


def check_area(number, path, scene, targets, baseline, out, power, with_neighbours):
    previous = {r["id"]: r for r in read(baseline / f"area-{number}.json.gz")}
    records = []
    for target, owner in zip(targets, scene.id_to_owner, strict=True):
        owner = int(owner)
        slots = np.arange(5 * owner, 5 * owner + 5)
        result = search(scene, target, owner, slots, previous[target["id"]], power, with_neighbours)
        records.append(dict(**target, **result, native_cap_mm=scene.cap_xyz[owner].tolist(),
                            sample_points_mm=scene.centers[slots].tolist(),
                            prior_checks=previous[target["id"]]["checks"], assembled_capture_id=None,
                            assembled_capture_s=None, mission_status="awaiting_assembled_cavity_registration"))
        if len(records) % 10 == 0:
            print(f"Area {number}: {len(records)}/{len(targets)} checked", flush=True)
    write(out / f"area-{number}.json.gz", records)
    marking = np.full(len(scene.faces), -1, dtype=int)
    for i, owner in enumerate(scene.id_to_owner):
        marking[scene.part_ids == owner] = i
    np.savez_compressed(out / f"area-{number}-mesh.npz", vertices=scene.vertices, faces=scene.faces, red_target=marking)
    return dict(area=number, targets=len(records),
                local_probe_cap_and_stroke_passed=sum(r["local_status"] == "passed" for r in records),
                local_open=sum(r["local_status"] == "open" for r in records),
                prior_local_passed=sum(r["local_status"] == "passed" for r in previous.values()),
                accepted_from=dict(Counter(r["accepted_from"] for r in records if r["accepted_from"])),
                open_reasons=dict(Counter(r["open_reason"] for r in records if r["local_status"] == "open")),
                maximum_cap_axis_registration_mm=scene.max_match_mm,
                source_sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def export_checklist(path, groups):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Target ID", "Area", "STEP annotated faces", "Local result", "Local evidence stage",
                         "Required cap samples", "Credited local cap samples", "Local capture time (s)",
                         "Local swept gap (mm)", "Minimum coil gap (mm)", "Maximum coil gap (mm)",
                         "New tested poses", "Near-threshold trials", "New all-five optical candidates",
                         "Best tested stationary gap for open target (mm)", "Assembled result", "Assembled capture ID"])
        for area, records in enumerate(groups, 1):
            for record in records:
                coil = record.get("coil_distance_mm", [None, None])
                count = record["search_checks"]
                writer.writerow([record["id"], area, " ".join(map(str, record["faces"])), record["local_status"],
                                 record.get("open_reason", record["accepted_from"]), 5,
                                 len(record["verified_cap_samples"]), record["local_capture_s"], record.get("min_gap_mm"),
                                 *coil, count.get("stationary_attempts", 0), count.get("near_threshold_trials", 0),
                                 count.get("all_five_owned_rays", 0), record.get("best_new_static_gap_mm"),
                                 record["mission_status"], record["assembled_capture_id"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("panels", type=Path, nargs=3)
    parser.add_argument("--combined", type=Path, help="Include the three-fragment STEP occurrence placement")
    parser.add_argument("--power", type=int, default=12, help="Sobol poses per open target, as a power of two")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
    sources = [a["targets"] for a in inventory["areas"]]
    scenes = [LocalScene(path, rows) for path, rows in zip(args.panels, sources, strict=True)]
    combined = include_placed_neighbours(scenes, args.combined) if args.combined else None
    if combined is not None:
        print(combined, flush=True)
    areas = []
    for area, (path, scene, rows) in enumerate(zip(args.panels, scenes, sources, strict=True), 1):
        row = check_area(area, path, scene, rows, args.baseline, args.output, args.power, combined is not None)
        areas.append(row)
        print(row, flush=True)
    groups = [read(args.output / f"area-{area}.json.gz") for area in range(1, 4)]
    records = [record for group in groups for record in group]
    assert len(set(r["id"] for r in records)) == len(records) == 168
    totals = Counter()
    for record in records:
        totals.update(record["search_checks"])
    summary = dict(areas=areas, complete_local_targets=len(records), certified_assembled_robot_captures=0,
                   tests=dict(totals), poses_per_open_target=2**args.power, per_fastener=True,
                   combined_fragment_reference=combined,
                   scope=("Five tagged cap samples and a local stroke per specified fastener, including the supplied "
                          "neighbouring STEP occurrences" if combined else
                          "Five tagged cap samples and a local stroke per specified fastener on its own CAD fragment"))
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    export_checklist(args.output / "fastener_checklist.csv", groups)


if __name__ == "__main__":
    main()
