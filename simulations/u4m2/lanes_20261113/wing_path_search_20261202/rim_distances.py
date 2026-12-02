"""Measure spatial clearance to the outside of each native convex rim section."""

import numpy as np

from aperture_motion import corners
from inspection_checks import CAD_DEFLECTION_MM, REAR_RADIUS_MM
from rod_catalog import BODY_RADIUS_MM


def edge_to_ray_squared(start, end):
    """Squared distance from a 2-D segment to the ray (0, v >= 0)."""
    change = end - start
    size = (change * change).sum(axis=-1)
    at_origin = np.divide(-(start * change).sum(axis=-1), size, out=np.zeros_like(size), where=size > 0.)
    closest = start + np.clip(at_origin, 0., 1.)[..., None] * change
    origin = (closest * closest).sum(axis=-1)
    start_ray = start[..., 0] ** 2 + np.minimum(start[..., 1], 0.) ** 2
    end_ray = end[..., 0] ** 2 + np.minimum(end[..., 1], 0.) ** 2
    d = change[..., 0]
    crossing = np.divide(-start[..., 0], d, out=np.full_like(d, -1.), where=d != 0.)
    hit = (crossing >= 0.) & (crossing <= 1.) & (start[..., 1] + crossing * change[..., 1] >= 0.)
    return np.where(hit, 0., np.minimum(np.minimum(start_ray, end_ray), origin))


def plane_distance(rim, segments, broad_range):
    local = segments @ rim.basis
    depth = local[..., 0] - rim.x
    axial = np.maximum(0., np.maximum(depth.min(axis=1), -depth.max(axis=1)))
    selected = axial < broad_range
    far_bound = float(np.min(axial[~selected], initial=np.inf))
    if not np.any(selected):
        return far_bound
    signed = local[selected, :, 1:] @ rim.planes[:, :2].T + rim.planes[:, 2]
    dx = np.broadcast_to(depth[selected, :, None], signed.shape)
    pairs = np.stack((dx, signed), axis=-1)
    distance = np.sqrt(edge_to_ray_squared(pairs[:, 0], pairs[:, 1]).min())
    return min(far_bound, float(distance))


def centerline_segments(nodes, delta=None):
    static = np.stack((nodes[:-1], nodes[1:]), axis=1)
    if delta is None:
        return static
    # The parallelogram boundary contains a minimizer for distance to a ray
    # after projection to the rim plane and its outward half-space normal.
    connectors = np.stack((nodes, nodes + delta), axis=1)
    return np.concatenate((static, static + delta, connectors), axis=0)


def head_edges(gate, nodes, frame, delta=None):
    shell = corners(gate.probe, nodes[-1], frame)
    if delta is not None:
        shell = np.vstack((shell, shell + delta))
    left, right = np.triu_indices(len(shell), 1)
    return np.stack((shell[left], shell[right]), axis=1)


def lowest_rim_distances(gate, path):
    """Check all saved poses and the complete fixed-shape translation hulls."""
    axis = np.asarray(path["root_frame"])[:, 0]
    final = np.asarray(path["steering"][-1]["knots"][-1]["root_mm"])
    support = np.asarray(path.get("support_mm", final - 1020. * axis))
    minimum = np.full(3, np.inf)
    radii = np.array([BODY_RADIUS_MM, 0., REAR_RADIUS_MM]) + CAD_DEFLECTION_MM

    def inspect(knot, delta=None):
        nodes, frame = np.asarray(knot["nodes_mm"]), np.asarray(knot["head_frame"])
        farther = nodes[0]
        if delta is not None and delta @ axis > 0.:
            farther = farther + delta
        # The rear shaft extends from the stationary fixture along the fixed feed axis.
        rear = np.stack((support, farther))[None]
        objects = (centerline_segments(nodes, delta), head_edges(gate, nodes, frame, delta), rear)
        for rim in (gate, *gate.inner_rims):
            for index, item in enumerate(objects):
                bound = plane_distance(rim, item, radii[index] + 8.) - radii[index]
                minimum[index] = min(minimum[index], bound)

    for edge in (path["entry"], *path["steering"]):
        knots = edge["knots"]
        a, b = knots[0], knots[-1]
        delta = np.subtract(b["root_mm"], a["root_mm"])
        translated = np.linalg.norm(delta) > 1e-7 and all(
            k["commands_mm"] == a["commands_mm"] and k["z"] == a["z"] for k in knots
        )
        if translated:
            inspect(a, delta)
        else:
            for knot in knots:
                inspect(knot)
    return minimum.tolist()
