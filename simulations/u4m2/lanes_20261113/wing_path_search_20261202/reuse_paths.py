"""Search the verified wing trajectories for additional native-cap acquisitions."""

import argparse
from collections import Counter, defaultdict
from itertools import pairwise
import json
from pathlib import Path
import sys
import time

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.stats import qmc

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "wing_fastener_mission_20261130"))
from aim_windows import Probe, box_clear, optical
from aperture_motion import Gate, body_margin
from assemble_ledger import read
from inspection_checks import CAD_DEFLECTION_MM, MIN_GAP_MM, REAR_RADIUS_MM
from publish_replay import timeline
from rod_catalog import BODY_RADIUS_MM, COIL_PLANE_MM
from solve_routes import Rejected
from transfer_routes import certify
from wing_scene import Wing, encode


def end_knot(path):
    return path["steering"][-1]["knots"][-1]


def with_capture(path, target, coil, steering):
    """Use an audited prefix with the same reverse sequence and a new exposure hold."""
    first = path["entry"]["knots"][0]
    last = steering[-1]["knots"][-1]
    source = np.asarray(first["head_frame"])[:, 0]
    capture = np.asarray(last["head_frame"])[:, 0]
    relative_tip_motion = (
        np.asarray(last["nodes_mm"][-1]) - last["root_mm"]
        - np.asarray(first["nodes_mm"][-1]) + first["root_mm"]
    )
    return {
        **path, "target_id": target["id"], "area": target["area"],
        "capture_owner": target["owner"], "coil_mm": coil.tolist(),
        "steering": steering, "source_anchor_id": path["target_id"],
        "active_axis_turn_deg": float(np.degrees(np.arccos(np.clip(source @ capture, -1., 1.)))),
        "active_tip_displacement_mm": float(np.linalg.norm(relative_tip_motion)),
        "feed_assist_mm": float(sum(np.linalg.norm(np.subtract(a["root_mm"], b["root_mm"]))
                                  for edge in steering for a, b in pairwise(edge["knots"]))),
    }


def audited_knots(paths, gates):
    locations, heads, frames = [], [], []
    for path in paths:
        initial = path["entry"]["knots"][0]["commands_mm"]
        gate = gates[path["entry_label"]]
        for edge_index, edge in enumerate(path["steering"]):
            for knot_index, knot in enumerate(edge["knots"][1:], 1):
                head = np.asarray(knot["nodes_mm"][-1])
                frame = np.asarray(knot["head_frame"])
                if knot["commands_mm"] == initial or not gate.keeps_inboard(head, frame):
                    continue
                if min(knot["gaps_mm"]) < MIN_GAP_MM or knot["scaled_tangent"] <= 0.:
                    continue
                locations.append((path, edge_index, knot_index))
                heads.append(head)
                frames.append(frame)
    return locations, np.asarray(heads), np.asarray(frames)


def capture_on_prefix(wing, probe, gates, target, knots, flags):
    locations, heads, frames = knots
    nearby = np.flatnonzero(np.linalg.norm(heads - target["center_mm"], axis=1) <= 99.)
    flags["audited_inboard_knots_near_target"] = len(nearby)
    matched, ranges = optical(wing, probe, target["owner"], heads[nearby], frames[nearby], flags)
    for at, coil in zip(nearby[matched], ranges, strict=True):
        path, edge_index, knot_index = locations[at]
        edge = path["steering"][edge_index]
        prefix = [*path["steering"][:edge_index], {**edge, "knots": edge["knots"][:knot_index + 1]}]
        candidate = with_capture(path, target, coil, prefix)
        timeline(wing, probe, candidate, gates[path["entry_label"]])
        return candidate
    return None


def near_route_samples(path):
    """Sentinels used only to rank proposals before full sweep certification."""
    knots = [path["entry"]["knots"][0], path["entry"]["knots"][-1]]
    for edge in path["steering"]:
        knots.extend((edge["knots"][len(edge["knots"]) // 2], edge["knots"][-1]))
    return knots


def coarse_route_margin(wing, probe, gate, path, sample, rotation, translation, crossing_aware):
    original_base = np.asarray(path["root_frame"])
    axis = rotation @ original_base[:, 0]
    root = np.asarray(end_knot(path)["root_mm"])
    support = rotation @ path.get("support_mm", root - 1020. * original_base[:, 0]) + translation
    frame = rotation @ path["entry"]["knots"][-1]["head_frame"]
    nodes = np.asarray(path["entry"]["knots"][-1]["nodes_mm"]) @ rotation.T + translation
    margin = gate.crossing_envelope(nodes, axis)
    if margin < MIN_GAP_MM or (not crossing_aware and not gate.head_ray(nodes, frame, axis)):
        return None, "coarse_entry_projection"
    for knot in sample:
        nodes = np.asarray(knot["nodes_mm"]) @ rotation.T + translation
        frame = rotation @ knot["head_frame"]
        if not box_clear(wing, probe, nodes[-1], frame, np.zeros(3)):
            return None, "coarse_transit_head"
        if wing.point_gap(nodes[::2]).min() < BODY_RADIUS_MM + CAD_DEFLECTION_MM + MIN_GAP_MM:
            return None, "coarse_transit_body"
        rear = gate.crossing_envelope(np.array([support, nodes[0]]), radius=REAR_RADIUS_MM)
        if rear < MIN_GAP_MM:
            return None, "coarse_rear_aperture"
        margin = min(margin, rear)
    return margin, None


class TransferSearch:
    def __init__(self, wing, probe, gates, paths, args):
        self.wing, self.probe, self.gates = wing, probe, gates
        self.paths = [path for path in paths if not path.get("concurrent_cutout_command_change_mm")]
        self.reach = args.reach
        self.per_anchor = args.per_anchor
        self.crossing_aware = args.crossing_aware
        samples = qmc.Sobol(d=4, scramble=True, seed=261202).random_base2(args.power)
        yaw = (2. * samples[:, 0] - 1.) * args.yaw_span
        self.rotations = Rotation.from_euler("y", yaw[:, None], degrees=True).as_matrix()
        self.offsets = np.column_stack((COIL_PLANE_MM + 6. + 19. * samples[:, 1],
                                      1.8 * (samples[:, 2:] - .5) * probe.effective))
        self.references = {path["target_id"]: near_route_samples(path) for path in self.paths}

    def placements(self, target, flags):
        cap = np.asarray(target["center_mm"])
        offers = []
        for path in self.paths:
            native = np.asarray(self.wing.records[path["capture_owner"]]["center_mm"])
            if np.linalg.norm(native - cap) > self.reach:
                continue
            gate = self.gates[path["entry_label"]]
            final = end_knot(path)
            old_head = np.asarray(final["nodes_mm"][-1])
            frames = self.rotations @ np.asarray(final["head_frame"])
            heads = cap - np.einsum("nij,nj->ni", frames, self.offsets)
            roots = self.rotations @ np.asarray(final["root_mm"])
            shifts = heads - self.rotations @ old_head
            adjustment = np.linalg.norm((roots + shifts) - final["root_mm"], axis=1)
            tested = np.flatnonzero(adjustment <= self.reach)
            flags["continuous_fixture_placements"] += len(tested)
            matches, coils = optical(self.wing, self.probe, target["owner"], heads[tested], frames[tested], flags)
            for index, coil in zip(tested[matches], coils, strict=True):
                rotation, translation = self.rotations[index], shifts[index]
                nodes = np.asarray(final["nodes_mm"]) @ rotation.T + translation
                inboard = gate.keeps_inboard(heads[index], frames[index])
                rim = gate.crossing_envelope(nodes)
                if not inboard or rim < MIN_GAP_MM:
                    flags["transfer_terminal_rim"] += 1
                    continue
                if not box_clear(self.wing, self.probe, heads[index], frames[index], np.zeros(3)):
                    flags["transfer_terminal_head"] += 1
                    continue
                if body_margin(self.wing, nodes) < MIN_GAP_MM:
                    flags["transfer_terminal_body"] += 1
                    continue
                sample = self.references[path["target_id"]]
                margin, failure = coarse_route_margin(self.wing, self.probe, gate, path, sample, rotation,
                                                      translation, self.crossing_aware)
                if failure:
                    flags[failure] += 1
                    continue
                score = min(rim, margin, 30.) - .07 * adjustment[index]
                offers.append((float(score), path, rotation, translation, coil))
        return sorted(offers, key=lambda offer: offer[0], reverse=True)

    def capture(self, target, flags, candidates):
        offers = self.placements(target, flags)
        flags["transfer_after_transit_sentinels"] = len(offers)
        selected = defaultdict(int)
        for _, path, rotation, shift, coil in offers:
            key = path["target_id"]
            if selected[key] >= self.per_anchor:
                continue
            if flags["transfer_full_sweep_trials"] >= candidates:
                break
            selected[key] += 1
            flags["transfer_full_sweep_trials"] += 1
            try:
                result = certify(self.wing, self.gates[path["entry_label"]], path, rotation, shift, coil, target,
                                 crossing_aware=self.crossing_aware)
            except (Rejected, RuntimeError, ValueError, np.linalg.LinAlgError) as error:
                flags["transfer_" + str(error)] += 1
                continue
            timeline(self.wing, self.probe, result, self.gates[path["entry_label"]])
            return result
        return None


def run(args):
    started = time.monotonic()
    wing, probe = Wing(args.cad), Probe(24., 32.)
    markers = {"oval": wing.evidence["aperture"], **json.loads(args.apertures.read_text(encoding="utf-8"))}
    gates = {name: Gate(wing, probe, marker) for name, marker in markers.items()}
    paths = [item["trace"] for item in read(args.receipts)]
    known = {path["target_id"] for path in paths}
    targets = [target for target in wing.records if target["id"] not in known
               and (not args.only or target["id"] in args.only)]
    if not targets:
        raise ValueError("No open targets in the requested subset")
    knots = audited_knots(paths, gates)
    transfer = TransferSearch(wing, probe, gates, paths, args) if args.transfer else None
    attempts, passes = [], []
    args.output.mkdir(parents=True, exist_ok=False)
    print(f"{len(knots[0])} audited inboard knots available from {len(paths)} seed paths", flush=True)
    for target in targets:
        knot_flags, transfer_flags = Counter(), Counter()
        captured = capture_on_prefix(wing, probe, gates, target, knots, knot_flags)
        method = "audited_prefix" if captured else None
        if not captured and transfer:
            captured = transfer.capture(target, transfer_flags, args.candidates)
            if captured:
                method = "crossing_aware_transfer" if args.crossing_aware else "continuous_fixture_transfer"
        if captured:
            captured.update(pass_id=len(passes) + 1, followup_method=method)
            passes.append(captured)
            encode(args.output / "passes.json.gz", passes)
            print(f"{target['id']} captured with {method}", flush=True)
        attempts.append(dict(id=target["id"], owner=target["owner"], area=target["area"],
                             method=method, knot_checks=dict(knot_flags), transfer_checks=dict(transfer_flags),
                             checks=dict(knot_flags + transfer_flags)))
        encode(args.output / "route_attempts.json", attempts)
        if len(attempts) % 16 == 0:
            print(f"{len(attempts)}/{len(targets)} open targets screened, {len(passes)} new routes", flush=True)
    checks = Counter()
    for trial in attempts:
        checks.update(trial["checks"])
    encode(args.output / "passes.json.gz", passes)
    encode(args.output / "summary.json", dict(
        tested_targets=len(attempts), seed_paths=len(paths), available_inboard_knots=len(knots[0]),
        source_aperture_passes=len(passes), registered_wing_tank_passes=0,
        probe_section_mm=probe.span.tolist(), transfer_enabled=bool(transfer),
        crossing_aware=args.crossing_aware,
        samples_per_fixture_anchor=2 ** args.power if transfer else 0,
        fixture_yaw_span_deg=args.yaw_span if transfer else None,
        fixture_reach_mm=args.reach if transfer else None,
        full_sweep_limit=args.candidates if transfer else None,
        full_sweep_limit_per_anchor=args.per_anchor if transfer else None,
        checks=dict(checks), elapsed_s=time.monotonic() - started,
    ))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("cad", "apertures", "receipts", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--transfer", action="store_true")
    parser.add_argument("--crossing-aware", action="store_true")
    parser.add_argument("--power", type=int, default=8)
    parser.add_argument("--candidates", type=int, default=6)
    parser.add_argument("--per-anchor", type=int, default=2)
    parser.add_argument("--yaw-span", type=float, default=18.)
    parser.add_argument("--reach", type=float, default=130.)
    run(parser.parse_args())
