"""Plan and replay a two-access, fixed-winch fuel tank survey."""

import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import time

import numpy as np

from tank_geometry import GROUP_NAMES, TankGeometry
from rod_catalog import BODY_RADIUS_MM, COIL_PLANE_MM, yaw_matrix
from inspection_checks import (
    COIL_HALF_MM, MIN_GAP_MM, REAR_EXPOSURE_LIMIT_MM, WORKING_MM,
    WORKING_GUARD_MM, exterior_shift, frame_coverage, insertion_gaps, rear_end,
    static_gaps, translation_gaps,
)

PORT_NAMES = ("A", "B")
PORT_SEMIAXES_MM = np.array([250., 100.])
TARGET_STANDOFF_MM = 15.5
STAGING_TRAVEL_LIMIT_MM = 1500.  # nominal plant travel budget for this simulation
EXPOSURE_S = 10.  # timing reference from the Drive comparison
SETTLE_S = 1.5  # planning estimate pending fixture tests
FEED_MM_S = 30.  # planning estimate pending fixture tests


@dataclass
class Orientation:
    source: int
    yaw: float
    base: np.ndarray
    nodes: np.ndarray
    frames: np.ndarray
    pitch: float
    roll: float
    bend: np.ndarray

    @property
    def direction(self):
        return self.base[:, 0]

    @property
    def head(self):
        return self.frames[-1]


@dataclass
class Shot:
    orientation: int
    port: int
    target: int
    root: np.ndarray
    exterior_travel: float
    sweep: tuple
    visible: np.ndarray
    coverage: np.ndarray
    coil_gap: tuple


def target_ids(tank, spacing):
    main_axis = np.argmax(abs(tank.normals), axis=1)
    direction = main_axis * 2 + (tank.normals[np.arange(len(main_axis)), main_axis] > 0)
    key = np.c_[tank.kinds, direction, np.floor(tank.centers / spacing)].astype(np.int32)
    _, first = np.unique(key, axis=0, return_index=True)
    return np.sort(first)


def make_orientations(bank, yaw_step, fixed):
    result = []
    for i in range(len(bank["root_frame"])):
        pitch, roll = float(bank["pitch"][i]), float(bank["roll"][i])
        if fixed and (pitch != 20. or roll != 0.):
            continue
        for yaw in np.arange(-180, 180, yaw_step):
            rotation = yaw_matrix(yaw) @ bank["root_frame"][i]
            result.append(Orientation(i, float(yaw), rotation, bank["nodes"][i] @ rotation.T,
                                      rotation @ bank["frames"][i], pitch, roll, bank["bend"][i]))
    return result


def rank_viewpoints(tank, targets, views):
    normals = tank.normals[targets]
    points = tank.centers[targets] + TARGET_STANDOFF_MM * normals
    candidates = []
    aligned = np.zeros(len(points), dtype=bool)
    for k, view in enumerate(views):
        axis = view.direction
        head = view.head
        normal_local = -normals @ head
        spread = COIL_HALF_MM * abs(normal_local[:, 1:]).sum(axis=1)
        good = (normal_local[:, 0]>.85) & (spread <=
            (WORKING_MM[1] - WORKING_MM[0] - 2 * WORKING_GUARD_MM) / 2)
        aligned |= good
        base = points - view.nodes[-1] - COIL_PLANE_MM * head[:, 0]
        good &= (base[:, 1] + 80.) / axis[1] <= REAR_EXPOSURE_LIMIT_MM
        subset = np.flatnonzero(good)
        if not len(subset):
            continue
        for port, origin in enumerate(tank.ports):
            depth = (base[subset, 1] - origin[1]) / axis[1]
            opening = base[subset] - axis * depth[:, None]
            radial = np.sum(((opening[:, [0, 2]] - origin[[0, 2]]) / PORT_SEMIAXES_MM)**2, axis=1)
            clear = (radial <= .95**2) & (depth >= -800.)
            hit = subset[clear]
            if not len(hit):
                continue
            # Prioritize a flat coil attitude and keep the rear away from the aperture edge.
            score = (1. - normal_local[hit, 0]) * 32. + radial[clear] * 2.
            score += .02 * view.bend[-2] + .013 * view.bend[-1]
            score += .004 * np.maximum(0., depth[clear])
            candidates.append(np.c_[hit, np.full(len(hit), k), np.full(len(hit), port), score])
    if not candidates:
        return np.empty((0, 4)), aligned
    all_candidates = np.vstack(candidates)
    order = np.lexsort((all_candidates[:, 3], all_candidates[:, 0]))
    return all_candidates[order], aligned


def evaluate(tank, bank, views, spacing, count, maximum):
    targets = target_ids(tank, spacing)
    options, aligned = rank_viewpoints(tank, targets, views)
    option_count = np.bincount(options[:, 0].astype(int), minlength=len(targets))
    bounds = np.r_[0, np.cumsum(option_count)]
    counters = Counter()
    shots = []
    probed = set()
    # Interleave the two compartment halves and surface classes before taking a finite subset.
    bands = {}
    for row, tile in enumerate(targets):
        key = (int(tank.kinds[tile]), int(tank.centers[tile, 0] > 820.))
        bands.setdefault(key, []).append(row)
    ordered = [band[lane] for lane in range(max(map(len, bands.values())))
               for band in bands.values() if lane < len(band)]
    for index, row in enumerate(ordered):
        tile = targets[row]
        if not aligned[row]:
            counters["no_camera_coil_attitude"] += 1
            continue
        alternatives = options[bounds[row]:bounds[row + 1]]
        if not len(alternatives):
            counters["outside_port_or_rear_budget"] += 1
            continue
        tried = Counter()
        for _, view_id, port_id, _ in alternatives:
            k, port = int(view_id), int(port_id)
            view = views[k]
            diversity = (port, int(view.pitch), int(view.yaw / 30))
            if tried[diversity]:
                continue
            if sum(tried.values()) >= count:
                break
            if maximum and len(probed) >= maximum:
                break
            tried[diversity] += 1
            probed.add((row, k, port))
            root = (tank.centers[tile] + TARGET_STANDOFF_MM * tank.normals[tile]
                    - view.nodes[-1] - COIL_PLANE_MM * view.head[:, 0])
            nodes = root + view.nodes
            # Stationary pose gates are cheaper than full translation gates.
            gaps = static_gaps(tank, nodes, view.head)
            if min(gaps) < MIN_GAP_MM:
                counters[("body_at_scan", "head_at_scan", "rear_at_scan")[np.argmin(gaps)]] += 1
                continue
            seen, useful, coil = frame_coverage(tank, nodes[-1], view.head)
            if not len(useful) or tank.areas[useful].sum() < 200.:
                counters["camera_coil_footprint"] += 1
                continue
            outside = exterior_shift(nodes, view.head, view.direction)
            if outside > STAGING_TRAVEL_LIMIT_MM:
                counters["travel_budget"] += 1
                continue
            swept = insertion_gaps(tank, nodes, view.head, outside)
            if any(g is None or g < MIN_GAP_MM for g in swept):
                counters["continuous_entry_or_exit"] += 1
                continue
            shots.append(Shot(k, port, int(tile), root, outside, swept, seen, useful, coil))
            break
        if (index + 1) % 100 == 0:
            print(f"Viewpoints {index+1}/{len(targets)}, {len(shots)} usable holds, "
                  f"{len(probed)} exact candidates", flush=True)
        if maximum and len(probed) >= maximum:
            counters["unscored_target_seeds_due_to_limit"] = len(targets) - index - 1
            break
    counts = dict(
        target_seeds=len(targets), orientation_yaw_cases=len(views),
        target_seeds_with_attitude=int(aligned.sum()),
        target_seeds_with_port_geometry=int(np.count_nonzero(option_count)),
        analytic_viewpoint_pairs=int(len(options)), exact_candidates=len(probed),
        passing_scan_holds=len(shots), rejection_counts=dict(counters),
    )
    return shots, counts


def greedy_coverage(tank, shots):
    if not shots:
        return [], np.zeros(len(tank.centers), bool)
    import heapq
    covered = np.zeros(len(tank.centers), bool)
    queue = [(-float(tank.areas[s.coverage].sum()), i) for i, s in enumerate(shots)]
    heapq.heapify(queue)
    selected = []
    while queue:
        upper, i = heapq.heappop(queue)
        shot = shots[i]
        fresh = shot.coverage[~covered[shot.coverage]]
        gain = float(tank.areas[fresh].sum())
        if gain <= 1e-8:
            continue
        if gain + 1e-8 < -upper:
            heapq.heappush(queue, (-gain, i))
            continue
        covered[fresh] = True
        selected.append(shot)
    return selected, covered


def route_passes(tank, views, shots):
    """Merge scan holds only when the complete inter-hold translation passes."""
    partitions = {}
    for shot in shots:
        partitions.setdefault((shot.port, shot.orientation), []).append(shot)
    passes = []
    for _, batch in sorted(partitions.items()):
        view = views[batch[0].orientation]
        remaining = batch.copy()
        while remaining:
            first = min(range(len(remaining)), key=lambda i: remaining[i].exterior_travel)
            route = [(remaining.pop(first), None)]
            while remaining:
                prev = route[-1][0]
                distances = [np.linalg.norm(p.root - prev.root) for p in remaining]
                for idx in np.argsort(distances)[:12]:
                    nxt = remaining[idx]
                    if distances[idx] > 100.:
                        break
                    bound = translation_gaps(tank, prev.root + view.nodes, view.head, nxt.root - prev.root)
                    if min(bound) >= MIN_GAP_MM:
                        route.append((remaining.pop(idx), bound))
                        break
                else:
                    break
                if route[-1][0] is prev:
                    break
            passes.append(route)
    return passes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tank", type=Path)
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tile-mm", type=float, default=15.)
    parser.add_argument("--target-spacing", type=float, default=42.)
    parser.add_argument("--yaw-spacing", type=float, default=15.)
    parser.add_argument("--alternatives", type=int, default=10)
    parser.add_argument("--max-exact-candidates", type=int, default=0)
    parser.add_argument("--fixed-20", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False, parents=True)
    began = time.monotonic()
    tank = TankGeometry(args.tank, args.tile_mm)
    with np.load(args.catalogue) as b:
        bank = {k: b[k] for k in b.files}
    views = make_orientations(bank, args.yaw_spacing, args.fixed_20)
    print(f"Surveyed {len(tank.centers)} cells, {tank.areas.sum()/1e6:.5f} m2 and {len(views)} entry frames", flush=True)
    shots, stats = evaluate(tank, bank, views, args.target_spacing, args.alternatives,
                            args.max_exact_candidates)
    selected, covered = greedy_coverage(tank, shots)
    passes = route_passes(tank, views, selected)
    summary = dict(search=stats, selected=len(selected), passes=len(passes),
                   area_m2=float(tank.areas.sum() / 1e6),
                   covered_m2=float(tank.areas[covered].sum() / 1e6),
                   elapsed_s=time.monotonic() - began)
    (args.output / "search_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    for k, name in enumerate(PORT_NAMES):
        relevant = [s for s in selected if s.port == k]
        print(name, len(relevant), "selected shots,",
              [float(min(getattr(views[s.orientation], a) for s in relevant)) if relevant else None
               for a in ("pitch", "yaw", "roll")], flush=True)
    print(json.dumps(summary, indent=2), flush=True)
    if passes:
        from export_mission import export
        export(tank, bank, views, passes, summary, args)


if __name__ == "__main__":
    main()
