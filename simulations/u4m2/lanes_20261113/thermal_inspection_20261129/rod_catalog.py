"""Solve the shared-bore U4+M2 plant for different entry inclinations and rolls."""

import argparse
import itertools
import json
from pathlib import Path
import sys

import numpy as np
from numba import njit
from scipy.spatial.transform import Rotation

from tank_geometry import HERE

CLOSEOUT = HERE.parent / "closeout_20261128"
sys.path.insert(0, str(CLOSEOUT))
from mission_screen import FixedWinch, MOTION, after_mass_update, replay
from length_cycle import LengthDrive
from spatial_model import rotation

HEAD_MASS_KG = .5
HEAD_COM_MM = 28.
BODY_RADIUS_MM = 31.5
COIL_PLANE_MM = 66.
LENS_PLANE_MM = 12.
M6_SCREEN_DEG = 27.
ROPE_FLOOR_N = 2.5
ROPE_PLANNER_CEILING_N = 30.

# Archive holds include straightening, modest opposing yaw and changes in elevation.
SEEDS = (472, 520, 545, 1400, 2180, 2268, 2310, 2600, 2630, 2690, 2730)
PITCHES = (16, 20, 30, 42, 55, 68, 80, 88)
ROLLS = (0, 90, 180, -90)


@njit(cache=True)
def com_potential(state, scale, up, force, offset_mm):
    """Potential/gradient of the existing head mass moved along its local axis."""
    q = (state / scale).reshape((-1, 4))
    dr = np.empty((len(q), 3, 3, 3))
    matrices = np.empty((len(q), 3, 3))
    left = np.empty((len(q) + 1, 3))
    left[0] = up
    for i in range(len(q)):
        R, dR = rotation(np.array([q[i, 0], -q[i, 2], q[i, 1]]))
        matrices[i] = R
        dr[i, 0] = dR[0]
        dr[i, 1] = dR[2]
        dr[i, 2] = -dR[1]
        left[i + 1] = R.T @ left[i]
    suffix = np.array([offset_mm / 1000, 0., 0.])
    gradient = np.zeros(len(state))
    potential = force * (left[-1] @ suffix)
    for i in range(len(q) - 1, -1, -1):
        for j in range(3):
            gradient[4 * i + j] = force * (left[i] @ dr[i, j] @ suffix) / scale[4 * i + j]
        suffix = matrices[i] @ suffix
    return potential, gradient


class InspectionPlant:
    """Add the distal COM moment without changing the archived force or rope law."""
    def __init__(self, center_mm):
        self.rod, _ = replay.plant()
        self.center_mm = center_mm
        reference = json.loads((CLOSEOUT / "results/mission/mission_screen.json").read_text())
        after_mass_update(self.rod, reference["added_U1_mass_g"])
        assert self.rod.payload == HEAD_MASS_KG

    def __getattr__(self, name):
        return getattr(self.rod, name)

    def orient(self, attitude):
        self.base.R0 = attitude
        self.base.gw = attitude[1].copy()

    def offset_energy(self, z, gravity=9.81):
        return com_potential(z, self.scale, self.base.gw, self.payload * gravity, self.center_mm)

    def evaluate(self, z, T=None, gravity=9.81, detail=False):
        energy, gradient, shape = self.rod.evaluate(z, T, gravity, True)
        offset, moment = self.offset_energy(z, gravity)
        values = energy + offset, gradient + moment
        return (*values, shape) if detail else values

    def hessian(self, z, tensions):
        H = self.rod.hessian(z, tensions)
        if self.center_mm:
            derivative = np.zeros_like(H)
            h = 2e-5
            for j in range(len(z)):
                if j % 4 == 3:
                    continue
                delta = np.zeros_like(z)
                delta[j] = h
                derivative[:, j] = (
                    self.offset_energy(z + delta)[1] - self.offset_energy(z - delta)[1]
                ) / (2 * h)
            H += (derivative + derivative.T) / 2
        return H


def root_frame(pitch, roll):
    return (Rotation.from_euler("z", pitch, degrees=True)
            * Rotation.from_euler("x", roll, degrees=True)).as_matrix()


def yaw_matrix(yaw):
    # Positive yaw moves the forward direction toward positive tank width.
    return Rotation.from_euler("y", -yaw, degrees=True).as_matrix()


def make_record(model, solution):
    _, _, data = model.evaluate(solution, detail=True)
    frames = data["frames"]
    modules = frames[::model.sub]
    relative = np.einsum("nji,njk->nik", modules[:-1], modules[1:])
    bend = np.degrees(Rotation.from_matrix(relative).magnitude())
    nodes = np.vstack((np.zeros((1, 3)), 1000 * data["points"] + [20., 0., 0.]))
    return nodes, frames, bend, data


def equilibrium(model, start, lengths):
    drive = LengthDrive(model)
    solver = FixedWinch(model)
    rest = lengths.copy()
    try:
        for n in range(3):
            z, residual, _ = solver.solve(start, rest)
            tension = drive.force(z, rest)
            if tension.min() >= ROPE_FLOOR_N:
                break
            # Restore the tension floor through a new locked length, then solve again.
            rest = drive.inverse(z, tension + np.maximum(0., 3.15 - tension))
            start = z
        if tension.min() < ROPE_FLOOR_N or tension.max() > ROPE_PLANNER_CEILING_N:
            return None, "rope_force"
        points, frames, bend, details = make_record(model, z)
        if (model.geometry_constraints(z, details).min() < -1e-7
                or np.abs(details["q"][:, 3]).max() > .05):
            return None, "rod_geometry"
        if bend[-1] > M6_SCREEN_DEG:
            return None, "m6_module_rotation"
        eigen = drive.stability(z, rest, tension)
    except (RuntimeError, ValueError, np.linalg.LinAlgError):
        return None, "equilibrium"
    if eigen <= 1e-7:
        return None, "fixed_winch_tangent"
    return dict(z=z, nodes=points, frames=frames[::model.sub],
                bend=bend, tension=tension.ravel(), rest=rest.ravel() * 1000,
                residual=residual, stiffness=eigen), "accepted"


def verify_model(model, state):
    rng = np.random.default_rng(42)
    direction = rng.normal(size=len(state))
    direction /= np.linalg.norm(direction)
    dh = 2e-6
    e, g = model.offset_energy(state)
    fd = (model.offset_energy(state + dh * direction)[0]
          - model.offset_energy(state - dh * direction)[0]) / (2 * dh)
    np.testing.assert_allclose(fd, g @ direction, atol=1e-8, rtol=1e-6)
    np.testing.assert_allclose(
        e, model.payload * 9.81 * model.base.gw
        @ model.rod.base.kinematic_metrics(state)[1]["frames"][-1, :, 0]
        * model.center_mm / 1000,
        atol=1e-12,
    )
    np.testing.assert_allclose((yaw_matrix(67) @ model.base.R0)[1], model.base.R0[1])


def generate(output, center_mm, only, roll_mode):
    with np.load(CLOSEOUT / "results/mission/equilibria.npz") as f:
        states = f["z"]
    with np.load(MOTION / "controller_states.npz") as f:
        rests = f["motion_rest_m"]
    model = InspectionPlant(center_mm)
    model.orient(root_frame(42, 90))
    verify_model(model, states[472])
    records, trials = [], []
    if only:
        specs = ((472, 20, 0), (472, 42, 0), (472, 68, 0), (472, 88, 0),
                 (2268, 55, 0), (2630, 20, 0))
    else:
        rolls = (0, 180) if roll_mode == "paired" else ROLLS
        specs = tuple(itertools.product(SEEDS, PITCHES, rolls))
        if roll_mode == "paired":
            specs += tuple(itertools.product((472, 2268, 2630), (30, 55, 80), (90, -90)))
    for n, (seed, pitch, roll) in enumerate(specs):
        frame = root_frame(pitch, roll)
        model.orient(frame)
        result, reason = equilibrium(model, states[seed], rests[seed] - .00017)
        trials.append(dict(archive_step=seed, pitch_deg=pitch, roll_deg=roll, status=reason))
        if result is not None:
            result.update(seed=seed, pitch=pitch, roll=roll, root_frame=frame)
            records.append(result)
        if only or (n + 1) % 20 == 0:
            print(f"Catalogue {n + 1}/{len(specs)}: {len(records)} accepted; {reason}", flush=True)
    if not records:
        raise RuntimeError("No stable, tensioned scan shape")
    output.parent.mkdir(exist_ok=True, parents=True)
    np.savez_compressed(output, **{key: np.array([r[key] for r in records]) for key in records[0]},
                        trials=json.dumps(trials), com_mm=center_mm)
    print(f"Saved {len(records)} resolved shapes to {output}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--head-com-mm", type=float, default=HEAD_COM_MM)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--roll-mode", choices=("paired", "full"), default="paired")
    args = parser.parse_args()
    generate(args.output, args.head_com_mm, args.smoke, args.roll_mode)
