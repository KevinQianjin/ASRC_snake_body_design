"""Solve winch-driven shape changes and bound their reconstructed swept envelopes."""

from dataclasses import dataclass
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
BASELINE = HERE.parent / "thermal_inspection_20261129"
sys.path.insert(0, str(BASELINE))
from inspection_checks import (
    HEAD_GUARD_CORNERS, MIN_GAP_MM, exterior_shift, insertion_gaps,
    static_gaps, translation_gaps,
)
from rod_catalog import (
    BODY_RADIUS_MM, HEAD_COM_MM, M6_SCREEN_DEG, ROPE_FLOOR_N, ROPE_PLANNER_CEILING_N,
    FixedWinch, InspectionPlant, make_record, root_frame, yaw_matrix,
)

MESH_MOTION_RESERVE_MM = .25
MAX_INTERVAL_MOTION_MM = 9.
MINIMUM_TANGENT = 1.e-7
SELF_SCREEN_BEFORE_M6 = 8  # the terminal module is adjacent to the probe attachment


@dataclass(frozen=True)
class Sample:
    z: np.ndarray
    rest: np.ndarray
    force: np.ndarray
    nodes: np.ndarray
    frames: np.ndarray
    bend: np.ndarray
    residual: float
    geometry_margin: float
    self_gap: float


@dataclass(frozen=True)
class Knot:
    sample: Sample
    root: np.ndarray
    gaps: tuple
    tangent: float | None


@dataclass(frozen=True)
class Edge:
    pieces: tuple
    lower_gaps: tuple
    axis_error_deg: float
    node_error_mm: float
    checks: int


class Rejected(RuntimeError):
    pass


def head_nonlocal_gap(nodes, frame):
    """Bound head box clearance to the body before the adjoining M6 segment."""
    early = nodes[:-SELF_SCREEN_BEFORE_M6]
    points = early[:-1, None] + (early[1:] - early[:-1])[:, None] * np.linspace(0, 1, 5)[None, :, None]
    box_center = HEAD_GUARD_CORNERS.mean(axis=0)
    box_halfwidth = np.ptp(HEAD_GUARD_CORNERS, axis=0) / 2
    relative = (points - nodes[-1]) @ frame - box_center
    gap = np.linalg.norm(np.maximum(abs(relative) - box_halfwidth, 0), axis=2).min(axis=1)
    guard = np.linalg.norm(np.diff(early, axis=0), axis=1) / 8
    return float(np.min(gap - guard) - BODY_RADIUS_MM)


def nodal_motion(a, b, root_delta):
    body = float(np.linalg.norm(b.nodes-a.nodes+root_delta, axis=1).max())
    angle = float(Rotation.from_matrix(a.frames[-1].T @ b.frames[-1]).magnitude())
    tip = float(np.linalg.norm(b.nodes[-1]-a.nodes[-1]+root_delta))
    head = tip + np.linalg.norm(HEAD_GUARD_CORNERS, axis=1).max() * angle
    return body, head


class Transitions:
    """Reuse the same equilibrium sequence across tank-facing yaws and fixture locations."""

    def __init__(self, bank, *, pose_clearance=static_gaps, feed_clearance=translation_gaps):
        self.bank = bank
        self.pose_clearance = pose_clearance
        self.feed_clearance = feed_clearance
        self.plant = InspectionPlant(float(bank.get("com_mm", HEAD_COM_MM)))
        self.winch = FixedWinch(self.plant)
        self.local = None
        self.samples = {}
        self.eigen = {}
        self.solves = 0
        self.retensioned = 0

    def orient(self, index):
        angles = (float(self.bank["pitch"][index]), float(self.bank["roll"][index]))
        if self.local != angles:
            self.plant.orient(root_frame(*angles))
            self.winch = FixedWinch(self.plant)
            self.local = angles

    def get(self, a, b, u, guess=None):
        if u <= 1e-12:
            a, b, u = a, a, 0.
        elif u >= 1-1e-12:
            a, b, u = b, b, 0.
        elif b < a:
            a, b, u = b, a, 1-u
        if a == b:
            u = 0.
        key = (a, b, round(u, 10))
        if key in self.samples:
            return key, self.samples[key]
        self.orient(a)
        assert (self.bank["pitch"][a], self.bank["roll"][a]) == (self.bank["pitch"][b], self.bank["roll"][b])
        commands = ((1-u)*self.bank["rest"][a] + u*self.bank["rest"][b]).reshape(3, 4)/1000
        if a == b:
            z = self.bank["z"][a]
            self.eigen[key] = float(self.bank["stiffness"][a])
        else:
            if guess is None:
                guess = (1-u)*self.bank["z"][a] + u*self.bank["z"][b]
            try:
                for attempt in range(3):
                    z, _, _ = self.winch.solve(guess, commands)
                    self.solves += 1
                    force = self.winch.drive.force(z, commands)
                    if force.min() >= ROPE_FLOOR_N or attempt == 2:
                        break
                    # Keep the opposing strands loaded through a large bend. Export the adjusted
                    # locked lengths and re-equilibrate instead of altering the reported force.
                    commands = self.winch.drive.inverse(z, np.maximum(force, 3.1))
                    guess = z
                    self.retensioned += 1
            except (RuntimeError, ValueError, np.linalg.LinAlgError) as error:
                raise Rejected("winch_equilibrium") from error
        force = self.winch.drive.force(z, commands)
        nodes, frames, bend, details = make_record(self.plant, z)
        residual = self.plant.residual(self.plant.evaluate(z, force)[1])
        geometry = self.plant.geometry_constraints(z, details)
        if np.min(geometry) < -1e-7 or np.abs(details["q"][:, 3]).max() > .05 or bend[-1] > M6_SCREEN_DEG:
            raise Rejected("rod_geometry_or_M6_bend")
        if force.min() < ROPE_FLOOR_N or force.max() > ROPE_PLANNER_CEILING_N:
            raise Rejected("rope_force")
        if residual > 2.0e-7:
            raise Rejected("equilibrium_residual")
        nonlocal_rod = (np.sqrt(1 + geometry[len(z)//4:].min()) - 1.) * 2 * BODY_RADIUS_MM
        self_gap = min(head_nonlocal_gap(nodes, frames[-1]), nonlocal_rod)
        if self_gap < 0:
            raise Rejected("nonlocal_self_clearance")
        s = Sample(z, commands.ravel()*1000, force.ravel(), nodes, frames, bend, residual,
                   float(geometry.min()), float(self_gap))
        self.samples[key] = s
        return key, s

    def check_tangent(self, key, s):
        if key not in self.eigen:
            self.orient(key[0])
            try:
                self.eigen[key] = self.winch.drive.stability(s.z, s.rest.reshape(3, 4)/1000,
                                                           s.force.reshape(3, 4))
            except (ValueError, np.linalg.LinAlgError) as error:
                raise Rejected("tangent_stiffness") from error
        if self.eigen[key] <= MINIMUM_TANGENT:
            raise Rejected("tangent_stiffness")
        return self.eigen[key]

    def certify(self, tank, a, b, base, root0, root1, fine=False):
        root0, root1 = np.asarray(root0), np.asarray(root1)
        if a == b:
            key, pose = self.get(a, a, 0.)
            n, f = root0+pose.nodes @ base.T, base @ pose.frames[-1]
            gaps = self.feed_clearance(tank, n, f, root1-root0)
            if min(gaps) < MIN_GAP_MM:
                raise Rejected("feed_sweep")
            spring = self.check_tangent(key, pose)
            return Edge((Knot(pose, root0, gaps, spring), Knot(pose, root1, gaps, spring)), gaps, 0., 0., 2)
        knots, stats, limits = {}, [0., 0.], []

        def evaluate(u, guess=None):
            if u in knots:
                return knots[u]
            key, sample = self.get(a, b, u, guess)
            point = root0 + u*(root1-root0)
            n, f = point+sample.nodes @ base.T, base @ sample.frames[-1]
            gaps = self.pose_clearance(tank, n, f)
            if min(gaps) < MIN_GAP_MM:
                raise Rejected("articulation_wall_clearance")
            check = self.check_tangent(key, sample) if fine or (8*u).is_integer() else None
            knots[u] = Knot(sample, point, gaps, check)
            return knots[u]

        def split(lo, hi, left, right, level):
            mid = (lo+hi)/2
            center = evaluate(mid, (left.sample.z+right.sample.z)/2)
            prediction = (left.sample.nodes+right.sample.nodes)/2
            err = float(np.linalg.norm(center.sample.nodes-prediction, axis=1).max())
            linear_velocity = nodal_motion(left.sample, right.sample, (right.root-left.root) @ base)
            rotation = Rotation.from_matrix(left.sample.frames[-1].T @ right.sample.frames[-1]).as_rotvec()
            estimated_frame = left.sample.frames[-1] @ Rotation.from_rotvec(.5*rotation).as_matrix()
            axis_err = float(Rotation.from_matrix(estimated_frame.T @ center.sample.frames[-1]).magnitude())
            head_dev = err + np.linalg.norm(HEAD_GUARD_CORNERS,axis=1).max()*axis_err
            left_move = nodal_motion(left.sample, center.sample, (center.root-left.root) @ base)
            right_move = nodal_motion(center.sample, right.sample, (right.root-center.root) @ base)
            move = np.maximum(left_move, right_move)
            minimum = np.min([left.gaps, center.gaps, right.gaps], axis=0)
            lower = minimum - np.r_[move, abs(hi-lo)*np.linalg.norm(root1-root0)]/2
            lower[:2] -= MESH_MOTION_RESERVE_MM
            step_cap = 4.5 if fine else MAX_INTERVAL_MOTION_MM
            nonlocal_gap = min(left.sample.self_gap, center.sample.self_gap, right.sample.self_gap)
            if (max(move) <= step_cap and err <= .25 and head_dev <= .25
                    and min(lower) >= MIN_GAP_MM and nonlocal_gap > max(move) + .5):
                limits.append(lower)
                stats[0] = max(stats[0], float(np.degrees(axis_err)))
                stats[1] = max(stats[1], err)
                return
            if level >= 8 or max(linear_velocity) > 800:
                raise Rejected("articulation_interval_margin")
            split(lo, mid, left, center, level+1)
            split(mid, hi, center, right, level+1)

        split(0., 1., evaluate(0.), evaluate(1.), 0)
        return Edge(tuple(knots[u] for u in sorted(knots)), tuple(np.min(limits, axis=0)), *stats, len(knots))


def matrix(pitch, yaw, roll):
    return yaw_matrix(yaw) @ root_frame(pitch, roll)


def enter(tank, sample, matrix_, root):
    axis = matrix_[:, 0]
    n, f = root+sample.nodes @ matrix_.T, matrix_ @ sample.frames[-1]
    shift = exterior_shift(n, f, axis)
    if shift > 1500.:
        raise Rejected("feed_stroke")
    gaps = insertion_gaps(tank, n, f, shift)
    if any(x is None or x < MIN_GAP_MM for x in gaps):
        raise Rejected("aperture_entry")
    return root-shift*axis, gaps
