"""Reconstruct simultaneous winch motion and feed across a native cutout."""

from collections import Counter
from itertools import combinations

import numpy as np

from aim_windows import box_margin, optical
from aperture_motion import Clearance, body_margin, clips_after, corners
from inspection_checks import CAD_DEFLECTION_MM, MIN_GAP_MM, REAR_EXPOSURE_LIMIT_MM
from rod_catalog import BODY_RADIUS_MM, HEAD_COM_MM
from solve_routes import (Rejected, Transitions, angles_of, encode_edge, joined, ordered_paths, recheck_reverse,
                          register, straight_starts)


def plane_margin(gate, shell):
    """Project the swept convex hull intersected with a safety slab at the cutout."""
    return min(rim_margin(rim, shell) for rim in (gate, *gate.inner_rims))


def rim_margin(gate, shell):
    shell = shell @ gate.basis
    pad = CAD_DEFLECTION_MM + MIN_GAP_MM
    lo, hi = gate.x - pad, gate.x + pad
    if shell[:, 0].min() > hi or shell[:, 0].max() < lo:
        return 1000.
    cut = [v[1:] for v in shell if lo <= v[0] <= hi]
    # Every hull edge joins two vertices. Extra chords lie inside the hull.
    for a, b in combinations(shell, 2):
        for boundary in (lo, hi):
            if min(a[0], b[0]) < boundary < max(a[0], b[0]):
                u = (boundary - a[0]) / (b[0] - a[0])
                cut.append((a + u * (b - a))[1:])
    return gate.projected_margin(np.asarray(cut), None) - CAD_DEFLECTION_MM


class CrossingClearance(Clearance):
    def static(self, wing, nodes, frame):
        length = (nodes[0] - self.support) @ self.axis
        if length < 0. or length > REAR_EXPOSURE_LIMIT_MM:
            raise Rejected("rear_carriage_access")
        gate = self.gate
        portal = gate.crossing_envelope(nodes)
        if portal < MIN_GAP_MM:
            raise Rejected("rod_at_aperture_edge")
        head_portal = plane_margin(gate, corners(self.probe, nodes[-1], frame))
        if head_portal < MIN_GAP_MM:
            raise Rejected("probe_at_aperture_edge")
        guard = box_margin(wing, self.probe, nodes[-1], frame, np.zeros(3), maximum=42.)
        if guard is None:
            raise Rejected("probe_guard")
        body = min(body_margin(wing,nodes), portal)
        if body < MIN_GAP_MM:
            raise Rejected("body_guard")
        return body, min(guard, head_portal), self.rear_gap(wing, nodes[0])

    def feed(self, wing, nodes, frame, delta):
        end = nodes + delta
        a, b = (nodes, end) if delta @ self.axis >= 0. else (end, nodes)
        if (a[0] - self.support) @ self.axis < 0.:
            raise Rejected("rear_carriage_access")
        body, rear = self.body_and_rear(wing, a, b)
        shell = np.vstack((corners(self.probe, a[-1], frame), corners(self.probe, b[-1], frame)))
        if plane_margin(self.gate, shell) < MIN_GAP_MM or not clips_after(wing, shell):
            raise Rejected("crossing_head_swept_guard")
        return body, MIN_GAP_MM, rear


def head_coordinate(gate, base, root, sample):
    return float((root + base @ (sample.nodes[-1] + 33. * sample.frames[-1, :, 0])) @ gate.normal)


def crossing_edge(wing, gate, model, base, root, source, target):
    a, s = source
    b, t = target
    x, y = root + s * base[:, 0], root + t * base[:, 0]
    _, first = model.get(a, a, 0.)
    _, last = model.get(b, b, 0.)
    endpoints = [head_coordinate(gate, base, point, pose) for point, pose in ((x, first), (y, last))]
    if abs(t - s) > 1e-6 and min(endpoints) <= gate.x <= max(endpoints):
        edge = model.certify(wing, a, b, base, x, y, fine=True)
        route = [("articulate_through_aperture", edge)]
        recheck_reverse(wing, model, base, a, b, route)
        return route
    return joined(wing, model, base, root, source, target)


def moving_cutout(gate, base, edges):
    for label, edge in edges:
        if label != "articulate_through_aperture":
            continue
        for point, following in zip(edge.pieces, edge.pieces[1:]):
            a, b = (head_coordinate(gate, base, knot.root, knot.sample) for knot in (point, following))
            if min(a, b) <= gate.x <= max(a, b) and np.linalg.norm(point.root - following.root) > .001:
                commands = float(np.linalg.norm(point.sample.rest - following.sample.rest))
                if commands > .001:
                    return commands
    raise Rejected("no_winch_motion_in_aperture_slab")


def progressive(wing, checks, model, base, angles, root, start, capture, flags):
    """Find a linked path through exact command states with different feed positions."""
    gate = checks.gate
    _, first = model.get(start, start, 0.)
    _, last = model.get(capture, capture, 0.)
    axis = checks.axis
    approach = root + first.nodes @ base.T
    parked_head = corners(gate.probe, approach[-1], base @ first.frames[-1])
    nearest = min((approach @ gate.normal).min() - BODY_RADIUS_MM, (parked_head @ gate.normal).min())
    parked = float((gate.x + 33. - nearest) / (axis @ gate.normal))
    if not -1020. <= parked < 0.:
        raise Rejected("parked_crossing_stroke")
    poses = [start]
    layers = [[(parked, min(checks.static(wing, approach + parked * axis, base @ first.frames[-1])))]]
    for u in np.arange(1., 10.) / 10.:
        key, sample = model.get(start, capture, float(u))
        pointing = base @ sample.frames[-1]
        world = root + sample.nodes @ base.T
        view = register(model, angles, sample.z, sample.rest.reshape(3, 4) / 1000., model.check_tangent(key, sample))
        centered = (gate.x - (world[-1] + 33. * pointing[:, 0]) @ gate.normal) / (axis @ gate.normal)
        ideal = (1. - u) * parked
        proposals = np.unique(np.r_[ideal, centered, centered + np.array([-125., -70., -35., 35., 70., 125.]),
                                    ideal + np.array([-95., -47., 47., 95.])])
        accepted = []
        for feed in proposals:
            if feed < parked - 3. or feed > 58.:
                continue
            try:
                gaps = checks.static(wing, world + feed * axis, pointing)
            except Rejected as error:
                flags[str(error)] += 1
                continue
            accepted.append((float(feed), min(gaps)))
        if not accepted:
            raise Rejected("crossing_feed_layer_empty")
        poses.append(view)
        layers.append(accepted)
    poses.append(capture)
    layers.append([(0., min(checks.static(wing, root + last.nodes @ base.T, base @ last.frames[-1])))])
    rejected, edges = set(), {}
    schedule = np.linspace(parked, 0., len(layers))
    for _ in range(14):
        order = ordered_paths(layers, rejected, schedule)
        if order is None:
            break
        for layer, (left, right) in enumerate(zip(order, order[1:]), 1):
            key = (layer, left, right)
            if key in edges:
                continue
            try:
                edges[key] = crossing_edge(wing, gate, model, base, root, (poses[layer - 1], layers[layer - 1][left][0]),
                                            (poses[layer], layers[layer][right][0]))
            except (Rejected, RuntimeError, ValueError, np.linalg.LinAlgError) as error:
                flags[str(error)] += 1
                rejected.add(key)
                break
        else:
            return [edge for layer, (i, j) in enumerate(zip(order, order[1:]), 1) for edge in edges[layer, i, j]]
    raise Rejected("no_certified_crossing_connection")


def trace_crossing(wing, gate, bank, owner, head, seed, base, flags):
    angles = angles_of(base)
    nodes = bank["nodes"][seed]
    axis = base[:, 0]
    root = head - base @ nodes[-1]
    support = root - 1020. * axis
    if axis @ gate.normal >= -.14 or support @ gate.normal <= gate.x + 35.:
        raise Rejected("fixture_root_outside_access")
    checks = CrossingClearance(gate, axis, support)
    catalogue = {k: [] for k in ("pitch", "roll", "z", "rest", "stiffness")}
    catalogue["com_mm"] = HEAD_COM_MM
    model = Transitions(catalogue, pose_clearance=checks.static, feed_clearance=checks.feed)
    capture = register(model, angles, bank["z"][seed], bank["rest"][seed].reshape(3, 4) / 1000., bank["stiffness"][seed])
    _, hold = model.get(capture, capture, 0.)
    world, frame = root + hold.nodes @ base.T, base @ hold.frames[-1]
    found, coil = optical(wing, gate.probe, owner, world[-1, None], frame[None], Counter())
    if not len(found) or not gate.keeps_inboard(world[-1], frame):
        raise Rejected("crossing_final_optical_window")
    checks.static(wing, world, frame)
    for start in straight_starts(model, angles, bank):
        _, first = model.get(start, start, 0.)
        turn = float(np.degrees(np.arccos(np.clip(first.frames[-1, :, 0] @ hold.frames[-1, :, 0], -1., 1.))))
        if turn < .35 and np.linalg.norm(first.nodes[-1] - hold.nodes[-1]) < 1.:
            continue
        try:
            edges = progressive(wing, checks, model, base, angles, root, start, capture, flags)
            commanded = moving_cutout(gate, base, edges)
        except (Rejected, RuntimeError, ValueError, np.linalg.LinAlgError) as error:
            flags[str(error)] += 1
            continue
        first_edge, *remaining = edges
        start_knot = first_edge[1].pieces[0]
        return dict(capture_owner=owner, root_frame=base.tolist(), pose_angles_deg=angles, support_mm=support.tolist(),
                    local_shape_seed=int(seed), coil_mm=coil[0].tolist(), active_axis_turn_deg=turn,
                    concurrent_cutout_command_change_mm=commanded,
                    active_tip_displacement_mm=float(np.linalg.norm(first.nodes[-1] - hold.nodes[-1])),
                    feed_assist_mm=float(np.linalg.norm(start_knot.root - root)), input_command_direction_deg=None,
                    entry=encode_edge(first_edge[1], base),
                    steering=[dict(phase=label, **encode_edge(edge, base)) for label, edge in remaining])
    raise Rejected("no_linked_crossing_motion")
