"""Match high-curvature spatial shapes to measured optical windows, then solve the new gravity."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

import numpy as np

from native_clearance import (BODY_RADIUS_MM, CAD_DEFLECTION_MM, Gate, MIN_GAP_MM, NativeClearance, Wing,
                              centerline_segments, for_rims)
from active_motion import Rejected
from aim_windows import Probe, optical
from solve_routes import angles_of, fit
from rod_catalog import HEAD_COM_MM, InspectionPlant, equilibrium
from turn_bank import save
from wing_scene import encode


def match(args):
    with np.load(args.bank) as f:
        bank = {k: f[k] for k in f if k != "com_mm"}
    wing = Wing(args.cad)
    gate = Gate(wing, Probe(24., 32.))
    opt = json.load(gzip.open(args.windows))
    prior = set(args.only or [])
    args.out.mkdir(exist_ok=False, parents=True)
    shapes = np.flatnonzero((np.arange(len(bank["z"])) >= args.start_index)
                            & (bank["frames"][:, -1, 0, 0] <= np.cos(np.radians(args.min_turn))))
    # Rank exact static placements of the shape first. Each surviving pose is only a seed
    # until all actuator equilibria have been resolved at the new world gravity direction.
    notes, offers = [], []
    for row in opt:
        if row["area"] not in args.areas or (prior and row["id"] not in prior):
            continue
        flags = Counter()
        candidates = []
        for j, window in enumerate(row["poses"]):
            head, frame = np.asarray(window["head_mm"]), np.asarray(window["frame"])
            if not gate.keeps_inboard(head, frame):
                continue
            bases = frame @ bank["frames"][shapes, -1].transpose(0,2,1)
            for seed, base in zip(shapes, bases, strict=True):
                flags["shape_and_optical_pose"] += 1
                axis = base[:, 0]
                nodes = head + (bank["nodes"][seed]-bank["nodes"][seed,-1]) @ base.T
                support = nodes[0]-1020.*axis
                if axis @ gate.normal >= -.14 or support @ gate.normal <= gate.x+35.:
                    flags["outside_fixture"] += 1
                    continue
                rim = for_rims(gate, centerline_segments(nodes), BODY_RADIUS_MM)
                if rim < MIN_GAP_MM:
                    flags["body_at_native_rim"] += 1
                    continue
                try:
                    gaps = NativeClearance(gate, axis, support).static(wing, nodes, frame)
                except Rejected as e:
                    flags[str(e)] += 1
                    continue
                tilt = np.degrees(np.arccos(np.clip(base[1]@bank["root_frame"][seed,1], -1.,1.)))
                candidates.append(dict(id=row["id"], window=j, seed=int(seed), gravity_change_deg=float(tilt),
                                       gaps_mm=list(gaps), score=float(min(gaps)-.12*tilt)))
        flags["shape_fits_at_unresolved_gravity"] = len(candidates)
        candidates.sort(key=lambda c: -c["score"])
        # Different parent families/optical windows get a separate loaded feasibility attempt.
        used = set()
        for c in candidates:
            b = bank["frames"][c["seed"],-1,:,0]
            key = (c["window"], tuple(np.round(b,1)))
            if key not in used:
                offers.append(c)
                used.add(key)
            if len(used) == args.keep:
                break
        notes.append(dict(id=row["id"], checks=dict(flags)))
        encode(args.out/"seeds.json", offers)
        encode(args.out/"targets.json", notes)
        if candidates or len(notes)%10==0:
            print(f"{row['id']}: {len(candidates)} unrefitted placements; {len(offers)} prioritized",flush=True)


def refit(args):
    with np.load(args.bank) as f:
        bank = {k: f[k] for k in f if k != "com_mm"}
    wing = Wing(args.cad)
    gate = Gate(wing, Probe(24., 32.))
    opt = {r["id"]:r for r in json.load(gzip.open(args.windows))}
    tasks = json.loads((args.seeds/"seeds.json").read_text())
    tasks.sort(key=lambda o:-o["score"])
    fwd, rear = [r for r in tasks if r["id"] in ("A1-001","A1-002")], [r for r in tasks if r["id"] not in ("A1-001","A1-002")]
    order = sorted(rear, key=lambda o: -o["score"]) + fwd
    args.out.mkdir(parents=True, exist_ok=False)
    accepted, holds, log = [], [], []
    plant = InspectionPlant(HEAD_COM_MM)
    tried = Counter()
    for original in order:
        name, seed = original["id"], original["seed"]
        if any(h["id"]==name for h in holds) or tried[name] >= args.per_target:
            continue
        if len(log)>=args.attempts:
            break
        tried[name]+=1
        window = opt[name]["poses"][original["window"]]
        head, frame = np.asarray(window["head_mm"]), np.asarray(window["frame"])
        base = frame @ bank["frames"][seed,-1].T
        item = original.copy()
        try:
            base,z,rest,_,_,_ = fit(frame,base,bank["z"][seed],bank["rest"][seed])
            angles = angles_of(base)
            plant.orient(base)
            check, why = equilibrium(plant,z,rest)
            if check is None:
                raise Rejected(why)
            actual = base @ check["frames"][-1]
            idx, coil = optical(wing, gate.probe, opt[name]["owner"], head[None], actual[None], Counter())
            if not len(idx) or not gate.keeps_inboard(head, actual):
                raise Rejected("refitted_optical_window")
            axis = base[:, 0]
            nodes = head + (check["nodes"]-check["nodes"][-1]) @ base.T
            support = nodes[0]-1020.*axis
            if axis @ gate.normal >= -.14 or support @ gate.normal <= gate.x+35.:
                raise Rejected("outside_fixture")
            gaps = NativeClearance(gate, axis, support).static(wing,nodes,actual)
            from rod_catalog import root_frame
            # Store the standard zero-yaw attitude. It has exactly the same gravity components.
            original_gravity = root_frame(angles[0], angles[2])
            np.testing.assert_allclose(original_gravity[1], base[1], atol=1e-8)
            check.update(root_frame=original_gravity, seed=-700000-len(accepted), pitch=angles[0], roll=angles[2])
            turn = float(np.degrees(np.arccos(check["frames"][-1,0,0].clip(-1,1))))
            holds.append(dict(id=name,seed=len(bank["seed"])+len(accepted),root_frame=base.tolist(),
                              head_mm=head.tolist(),coil_mm=coil[0].tolist(),gaps_mm=list(gaps),bend_deg=turn))
            accepted.append(check)
            item.update(status="verified_static_hold", turn_deg=turn)
            save(args.out/"exact_states.npz", bank, accepted)
            encode(args.out/"holds.json",holds)
        except (Rejected, ValueError, RuntimeError, np.linalg.LinAlgError) as e:
            item["status"] = str(e)
        log.append(item)
        encode(args.out/"refits.json",log)
        print(f"{len(log)} {name}: {item['status']}",flush=True)
    save(args.out/"exact_states.npz",bank,accepted)
    encode(args.out/"holds.json",holds)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("match","refit"))
    for k in ("cad","bank","windows","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--min-turn",type=float,default=125.)
    p.add_argument("--start-index",type=int,default=256)
    p.add_argument("--areas",type=int,nargs="+",default=(1,))
    p.add_argument("--only",nargs="+")
    p.add_argument("--keep",type=int,default=6)
    p.add_argument("--seeds",type=Path)
    p.add_argument("--attempts",type=int,default=25)
    p.add_argument("--per-target",type=int,default=3)
    a=p.parse_args()
    (match if a.mode=="match" else refit)(a)
