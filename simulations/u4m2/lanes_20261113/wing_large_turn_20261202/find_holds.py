"""Screen large-turn equilibria against the actual marked fasteners and stepped opening."""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from native_clearance import (BODY_RADIUS_MM, CAD_DEFLECTION_MM, Gate, MIN_GAP_MM, REAR_RADIUS_MM,
                              NativeClearance, Wing, centerline_segments, for_rims)
from aim_windows import Probe, optical
from active_motion import Rejected
from rod_catalog import COIL_PLANE_MM
from wing_scene import encode


def placements(wing, gate, bank, ids, record, increments, standoffs, flags):
    n, p = np.asarray(record["normal"]), np.asarray(record["center_mm"])
    tip = bank["root_frame"][ids] @ bank["frames"][ids, -1]
    nominal = np.arctan2(-n[2], -n[0]) - np.arctan2(tip[:, 2, 0], tip[:, 0, 0])
    steps = nominal[:, None] + np.radians(increments)
    seeds = np.repeat(ids, len(increments))
    rotations = Rotation.from_euler("y", -steps.reshape(-1, 1)).as_matrix()
    bases = rotations @ bank["root_frame"][seeds]
    frames = bases @ bank["frames"][seeds, -1]
    inward = bases[:, :, 0] @ gate.normal
    use = (inward < -.14) & (frames[:, :, 0] @ n < -.70)
    flags["attitudes"] += len(seeds)
    accepted = []
    owners = record["owner"]
    for i in np.flatnonzero(use):
        seed, base, frame = int(seeds[i]), bases[i], frames[i]
        axis = base[:, 0]
        relative = (bank["nodes"][seed] - bank["nodes"][seed, -1]) @ base.T
        middle = np.array([COIL_PLANE_MM+17., 0., 0.])
        nominal_head = p-frame @ middle
        nominal_nodes = relative + nominal_head
        radius = float(np.linalg.norm(standoffs-middle, axis=1).max())
        rim = for_rims(gate, centerline_segments(nominal_nodes), BODY_RADIUS_MM)
        if rim+radius < MIN_GAP_MM:
            flags["entire_offset_grid_rejected_by_body_rim"] += 1
            continue
        heads = p-standoffs@frame.T
        roots = heads + relative[0]
        depths = heads @ gate.normal
        h = .5*gate.probe.span
        reach = (max(0., COIL_PLANE_MM * (frame[:, 0] @ gate.normal))
                 + np.abs(gate.normal @ frame[:, 1:]) @ h)
        allowed = ((depths+reach <= gate.x-MIN_GAP_MM)
                   & ((roots-1020.*axis)@gate.normal > gate.x+35.))
        positions = heads[allowed]
        if not len(positions):
            continue
        flags["optical_pose_offers"] += len(positions)
        indices, coil = optical(wing, gate.probe, owners, positions,
                                np.repeat(frame[None], len(positions), axis=0), flags)
        for j, bounds in zip(indices, coil, strict=True):
            head = positions[j]
            nodes = relative + head
            gap = for_rims(gate, centerline_segments(nodes), BODY_RADIUS_MM)
            if gap < MIN_GAP_MM:
                flags["matched_but_body_at_rim"] += 1
                continue
            gap_rear = for_rims(gate, np.array([[nodes[0]-1020.*axis, nodes[0]]]), REAR_RADIUS_MM)
            accepted.append(dict(seed=seed, base=base, head=head, coil=bounds,
                                 rank=min(gap, gap_rear, bounds[0], 28.-bounds[1]+5.),
                                 turn=float(np.degrees(np.arccos(bank["frames"][seed,-1,0,0].clip(-1,1))))))
    return accepted


def run(args):
    with np.load(args.bank) as archive:
        bank = dict(archive)
    wing = Wing(args.cad)
    gate = Gate(wing, Probe(24., 32.))
    args.out.mkdir(exist_ok=False, parents=True)
    angles = np.degrees(np.arccos(bank["frames"][:, -1, 0, 0].clip(-1, 1)))
    ids = np.flatnonzero((angles >= args.min_turn) & (np.arange(len(angles)) >= args.start_index))
    increments = np.arange(-32., 32.01, args.step)
    offsets = np.vstack((np.zeros((1, 2)), [[a*.56,b*.56] for a,b in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1))]))
    standoffs = np.array([(COIL_PLANE_MM+d,y,z) for d in (9.,13.,17.,21.,24.)
                          for y,z in offsets*gate.probe.effective])
    notes, holds = [], []
    for record in wing.records:
        if record["area"] not in args.areas or (args.only and record["id"] not in args.only):
            continue
        flags = Counter()
        offers = placements(wing, gate, bank, ids, record, increments, standoffs, flags)
        flags["optically_matched_with_clear_body_rims"] = len(offers)
        offers.sort(key=lambda x: (-x["rank"], -x["turn"]))
        seen = set()
        wins = 0
        for offer in offers:
            seed, base, head = offer["seed"], offer["base"], offer["head"]
            key = (seed, tuple(np.round(base[:, 0], 2)), tuple(np.floor(head/3.).astype(int)))
            if key in seen:
                continue
            seen.add(key)
            nodes = head + (bank["nodes"][seed] - bank["nodes"][seed, -1]) @ base.T
            frame = base @ bank["frames"][seed, -1]
            checks = NativeClearance(gate, base[:, 0], nodes[0]-1020.*base[:, 0])
            flags["full_static_checks"] += 1
            try:
                gaps = checks.static(wing, nodes, frame)
            except Rejected as error:
                flags[str(error)] += 1
            else:
                holds.append(dict(id=record["id"], seed=seed, root_frame=base.tolist(), head_mm=head.tolist(),
                                  coil_mm=offer["coil"].tolist(), gaps_mm=list(gaps), bend_deg=offer["turn"]))
                wins += 1
                if wins >= args.keep:
                    break
            if flags["full_static_checks"] >= args.max_static:
                break
        notes.append(dict(id=record["id"], retained_holds=wins, checks=dict(flags)))
        encode(args.out/"targets.json", notes)
        if wins:
            encode(args.out/"holds.json", holds)
        if wins or len(notes) % 8 == 0:
            print(f"{record['id']}: {wins} holds; {len(notes)} targets, {len(holds)} holds total", flush=True)
    encode(args.out/"holds.json", holds)
    encode(args.out/"summary.json", dict(targets=len(notes), states=len(ids), min_turn_deg=args.min_turn,
                                          yaw_step_deg=args.step, start_index=args.start_index,
                                          exact_targets=sum(n["retained_holds"]>0 for n in notes),
                                          checks=dict(sum((Counter(n["checks"]) for n in notes), Counter()))))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("cad", "bank", "out"):
        p.add_argument(k, type=Path)
    p.add_argument("--min-turn", type=float, default=90.)
    p.add_argument("--start-index", type=int, default=0)
    p.add_argument("--step", type=float, default=8.)
    p.add_argument("--areas", nargs="+", type=int, default=(1,))
    p.add_argument("--only", nargs="+")
    p.add_argument("--max-static", type=int, default=45)
    p.add_argument("--keep", type=int, default=3)
    run(p.parse_args())
