"""Steer the U4, M5 and M6 endpoint tangents by bounded rope loads on the equilibrium manifold."""

import argparse
from pathlib import Path

import numpy as np
from scipy.linalg import solve
from scipy.optimize import lsq_linear, root

from turn_bank import InspectionPlant, FixedWinch, HEAD_COM_MM, equilibrium, encode, save
from rod_catalog import make_record


def axes(plant, state):
    # Only the rotations are needed for the finite-difference tracking Jacobian.
    q = (state / plant.scale).reshape(-1, 4)
    from scipy.spatial.transform import Rotation
    angles = q[:, [0, 2, 1]].copy()
    angles[:, 1] *= -1.
    cell = Rotation.from_rotvec(angles).as_matrix()
    rotation = np.eye(3)
    endpoint = []
    for i, step in enumerate(cell, 1):
        rotation = rotation @ step
        if i in (4*plant.sub, 5*plant.sub, 6*plant.sub):
            endpoint.append(rotation[:, 0].copy())
    return np.array(endpoint)


def target(azimuth, bends):
    a = np.radians(np.cumsum(bends))
    phi = np.radians(azimuth)
    return np.column_stack((np.cos(a), np.sin(a)*np.sin(phi), np.sin(a)*np.cos(phi)))


def correct(plant, guess, tension, hessian):
    forces = tension.reshape(3, 4)
    objective = lambda z: plant.evaluate(z, forces)[1]
    ans = root(objective, guess, jac=lambda _: hessian, method="hybr",
               options={"xtol": 5e-9, "maxfev": 70})
    return ans.x if plant.residual(objective(ans.x)) <= 2e-7 else None


def follow(plant, bank, idx, azimuth, goal, limit):
    base = bank["root_frame"][idx]
    plant.orient(base)
    state, tension = bank["z"][idx].copy(), bank["tension"][idx].copy()
    desired = target(azimuth, goal)
    np.testing.assert_allclose(axes(plant, state), bank["frames"][idx, [4, 5, 6], :, 0], atol=1e-8)
    weights = np.repeat([1., 1.2, 1.4], 3)
    winch = FixedWinch(plant)
    records, found = [], []
    for iteration in range(limit):
        end = axes(plant, state)
        error = (desired-end).ravel() * weights
        hessian = plant.hessian(state, tension.reshape(3, 4))
        response = solve(hessian, -plant.control_jacobian(state).T, assume_a="sym")
        eps = .003
        deriv = np.column_stack([((axes(plant, state+eps*d)-axes(plant, state-eps*d))/(2*eps)).ravel()
                                 for d in response.T])
        mat = np.vstack((weights[:, None]*deriv, .003*np.eye(12)))
        lo, hi = np.maximum(-4., 2.52-tension), np.minimum(4., 29.94-tension)
        delta = lsq_linear(mat, np.r_[error, np.zeros(12)], bounds=(lo, hi),
                           method="bvls", tol=5e-9).x
        accepted = False
        for fraction in (1., .5, .25, .125):
            step = delta * fraction
            forces = tension + step
            z = correct(plant, state+response@step, forces, hessian)
            if z is None or np.linalg.norm((desired-axes(plant, z)).ravel()*weights) >= np.linalg.norm(error)-1e-5:
                continue
            tension, state = forces, z
            accepted = True
            break
        if not accepted:
            records.append(dict(iteration=iteration, status="no_improving_bounded_step"))
            break
        nodes, frames, bend, _ = make_record(plant, state)
        turn = float(np.degrees(np.arccos(np.clip(frames[-1,0,0], -1., 1.))))
        row = dict(iteration=iteration, turn_deg=turn, resolved_module_deg=bend.tolist(),
                   force_range_N=[tension.min(), tension.max()], status="small_turn")
        if turn >= 110. and bend[-1] <= 27.:
            rest = winch.drive.inverse(state, tension.reshape(3, 4))
            tested, status = equilibrium(plant, state, rest)
            row["status"] = status
            if tested:
                np.testing.assert_allclose(tested["tension"], tension, atol=2e-6, rtol=0.)
                tested.update(seed=-500000, pitch=bank["pitch"][idx], roll=bank["roll"][idx], root_frame=base)
                found.append((row, tested))
        elif bend[-1] > 27.:
            row["status"] = "m6_module_rotation"
        records.append(row)
        if np.linalg.norm(error) < .018:
            break
    return records, found


def run(args):
    with np.load(args.bank) as f:
        bank = {k:f[k] for k in f if k != "com_mm"}
    args.out.mkdir(exist_ok=False, parents=True)
    plant = InspectionPlant(HEAD_COM_MM)
    # Fix gravity for each branch. Left/right and mixed planes are genuine body commands.
    cases = [(216, 180., 60., 86., 18.), (245, 0., 54., 87., 18.),
             (128,-90., 12., 107., 18.), (216, 150., 40., 98., 16.),
             (150, 170., 65., 90., 15.), (133, 12., 65., 87., 17.),
             (245, 180., 75., 97., 14.), (150,-165., 70., 90., 15.),
             (144, -90., 12., 126., 16.), (128, -65., 45., 104., 17.),
             (216, 176., 65., 105., 12.), (133, 165., 64., 101., 14.)]
    # The requested inputs may optionally supply other exact seed rows, planes and turns.
    if args.cases:
        import json
        cases = json.loads(args.cases.read_text())
    full, extra = [], []
    for trial, (idx, azimuth, u, m5, m6) in enumerate(cases):
        try:
            rows, accepted = follow(plant, bank, idx, azimuth, (u,m5,m6), args.steps)
        except (ValueError, RuntimeError, np.linalg.LinAlgError) as e:
            rows, accepted = [dict(status=str(e))], []
        # Keep accepted intermediate shapes separated in angle or tangent orientation.
        previous = None
        for r, state in accepted:
            tangents = state["frames"][[4,5,6], :, 0]
            if previous is not None and np.linalg.norm(tangents-previous) < .075 and r is not accepted[-1][0]:
                continue
            previous = tangents
            r["catalogue_row"] = len(bank["z"]) + len(extra)
            state["seed"] = -500000 - 100*trial - r["iteration"]
            extra.append(state)
        full.append(dict(trial=trial, initial_row=idx, bend_azimuth_deg=azimuth,
                         requested_group_bends_deg=[u,m5,m6], iterations=rows))
        save(args.out/"exact_states.npz", bank, extra)
        encode(args.out/"branches.json", full)
        largest = max((np.degrees(np.arccos(np.clip(s["frames"][-1,0,0],-1.,1.))) for s in extra), default=0.)
        print(f"Branch {trial+1}/{len(cases)}: {len(extra)} new accepted shapes, largest {largest:.2f} deg",flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bank", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--steps", type=int, default=16)
    p.add_argument("--cases", type=Path)
    run(p.parse_args())
