"""Re-solve distributed U4+M2 turn seeds with the existing 500 g locked-winch plant."""

import argparse
from itertools import product
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "wing_fastener_mission_20261130"))
from wing_scene import encode
from directional_bank import save
from rod_catalog import HEAD_COM_MM, FixedWinch, InspectionPlant, equilibrium, root_frame
from solve_routes import retuned_rest


def trial(plant, pitch, roll, azimuth, u_angle, m5, m6, *, force_recovery=False):
    base = root_frame(pitch, roll)
    plant.orient(base)
    winch = FixedWinch(plant)
    # Angles below only seed the nonlinear solve. Recover all six module rotations from its output.
    cells = plant.sub
    q = np.zeros((plant.m, 4))
    side = np.array([np.sin(np.radians(azimuth)), np.cos(np.radians(azimuth))])
    for i, bend in enumerate([u_angle / 4.] * 4 + [m5, m6]):
        q[i*cells:(i+1)*cells, 1:3] = np.radians(bend) * side / cells
    seed = q.ravel() * plant.scale
    command = retuned_rest(plant, winch, seed, np.full((3, 4), 11.))
    # Move excessive antagonist loads back into the planner's interval and re-solve gravity.
    # The final acceptance function rechecks the whole plant against the unmodified gates.
    for _ in range(4):
        seed, _, _ = winch.solve(seed, command)
        tension = winch.drive.force(seed, command)
        if tension.min() >= 2.52 and tension.max() <= 29.98:
            break
        command = winch.drive.inverse(seed, np.clip(tension, 2.9, 29.15))
    if force_recovery:
        # Resolve the actual force balance at a bounded load. The inverse at a frozen
        # shape alone does not impose those loads after the structure has moved.
        from scipy.optimize import root
        forces = np.clip(winch.drive.force(seed, command), 2.9, 29.15)
        solve = root(lambda z: plant.evaluate(z, forces)[1], seed,
                     jac=lambda z: plant.hessian(z, forces), method="hybr",
                     options={"xtol": 2e-9, "maxfev": 110})
        if plant.residual(plant.evaluate(solve.x, forces)[1]) > 2e-7:
            return None, "bounded_force_equilibrium", base
        seed = solve.x
        command = winch.drive.inverse(seed, forces)
    answer, reason = equilibrium(plant, seed, command)
    return answer, reason, base


def run(args):
    with np.load(args.bank) as archive:
        bank = {k: archive[k] for k in ("z", "nodes", "frames", "bend", "tension", "rest",
                                         "residual", "stiffness", "seed", "pitch", "roll", "root_frame")}
    args.out.mkdir(parents=True, exist_ok=False)
    plant = InspectionPlant(HEAD_COM_MM)
    pilot = list(product((0.,), (0., 90.), (0., 180.), (55., 80.), (78., 95.), (19.,)))
    if args.family == "mixed":
        cases = list(product((-24., 0., 24.), (-90., 0., 90., 180.), (0., 180., 24., 156.),
                             (38., 70.), (68., 91.), (12., 22.)))
        rng = np.random.default_rng(61202)
        cases = [cases[i] for i in rng.permutation(len(cases))]
    elif args.family == "tight":
        cases = list(product((-24., 0., 24.), (-90., 0., 90., 180.), (-20., 0., 20., 150., 180., 210.),
                             (15., 37., 60., 82.), (98., 115.), (8., 17.)))
        rng = np.random.default_rng(61203)
        cases = [cases[i] for i in rng.permutation(len(cases))]
    else:
        cases = pilot
    if args.count:
        cases = cases[:args.count]
    records, good = [], []
    for index, case in enumerate(cases):
        try:
            result, reason, base = trial(plant, *case, force_recovery=args.force_recovery)
        except (ValueError, RuntimeError, np.linalg.LinAlgError) as e:
            result, reason = None, str(e)
        row = dict(case=index, requested=list(case), status=reason)
        if result:
            turn = float(np.degrees(np.arccos(np.clip(result["frames"][-1, 0, 0], -1., 1.))))
            row.update(turn_deg=turn, resolved_module_deg=result["bend"].tolist(),
                       force_range_N=[result["tension"].min(), result["tension"].max()])
            result.update(seed=-(10000+index), pitch=case[0], roll=case[1], root_frame=base)
            row["bank_row"] = len(bank["seed"]) + len(good)
            good.append(result)
        records.append(row)
        if (index+1) % 8 == 0 or index+1 == len(cases):
            save(args.out / "exact_states.npz", bank, good)
            encode(args.out / "trials.json", records)
            angles = [r["turn_deg"] for r in records if "turn_deg" in r]
            print(f"{len(records)}/{len(cases)} tested; {len(good)} accepted; largest true bend {max(angles, default=0.):.2f} deg", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bank", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--family", choices=("pilot", "mixed", "tight"), default="pilot")
    p.add_argument("--count", type=int)
    p.add_argument("--force-recovery", action="store_true")
    run(p.parse_args())
