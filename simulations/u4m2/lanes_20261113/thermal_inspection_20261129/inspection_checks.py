"""Continuous translations and provisional camera/coil overlap on the tank CAD."""

from itertools import product

import fcl
import numpy as np
from scipy.spatial import ConvexHull

from tank_geometry import CAD_DEFLECTION_MM, mesh_model
from rod_catalog import BODY_RADIUS_MM, COIL_PLANE_MM, LENS_PLANE_MM

MIN_GAP_MM = 5.
REAR_RADIUS_MM = 20.
REAR_EXPOSURE_LIMIT_MM = 1084.  # reference rear study case, not an actuator rating
COIL_HALF_MM = 35.
COIL_CLEAR_APERTURE_HALF_MM = 30.  # provisional clear aperture
EFFECTIVE_HALF_MM = np.sqrt(3000.) / 2  # square-equivalent Drive reference, 30 cm2
FOCUS_MM = (60., 105.)  # illustrative optics; actual focus range awaits calibration
FOV_DEG = (54., 38.)  # matches the handover's illustrative camera
TANGENTS = np.tan(np.radians(np.array(FOV_DEG) / 2))
WORKING_MM = (1., 30.)
WORKING_GUARD_MM = 2.
INCIDENCE_DEG = 32.
HEAD_GUARD_CORNERS = np.array(list(product((0., COIL_PLANE_MM),
                                          (-COIL_HALF_MM, COIL_HALF_MM),
                                          (-COIL_HALF_MM, COIL_HALF_MM))))
COIL_TEST_POINTS = np.array([(COIL_PLANE_MM, y, z)
                             for y, z in product((-COIL_HALF_MM, 0., COIL_HALF_MM), repeat=2)])


def capsule_strip(tank, chain, move, radius):
    """Distance to the exact swept line segments, less the capsule radius."""
    a = chain[:-1]
    b = chain[1:]
    if np.linalg.norm(move) < 1e-8:
        delta = b - a
        length = np.linalg.norm(delta, axis=1)
        anchors = (a[:, None, :] + np.linspace(0., 1., 5)[None, :, None]
                   * delta[:, None, :]).reshape((-1, 3))
        distances = tank.point_gap(anchors).reshape((-1, 5))
        return float(np.min(np.min(distances, axis=1) - length / 8)
                     - radius - CAD_DEFLECTION_MM)

    shifted = np.vstack([chain, chain + move])
    k = np.arange(len(a))
    n = len(chain)
    faces = np.vstack((np.c_[k, k + 1, k + n], np.c_[k + 1, k + n + 1, k + n]))
    # A straight segment parallel to its motion has a zero-area strip.
    # Include its exact swept line in a narrow, positive-area triangle.
    thin = np.linalg.norm(np.cross(b - a, move), axis=1) < 1e-7
    if thin.any():
        length = np.linalg.norm(move)
        axis = move / length
        probe = np.eye(3)[np.argmin(abs(axis))]
        side = np.cross(axis, probe)
        vertices = np.stack((a[thin], b[thin], a[thin] + move, b[thin] + move), axis=1)
        projection = vertices @ axis
        ii = np.arange(len(vertices))
        lo = vertices[ii, projection.argmin(axis=1)]
        hi = vertices[ii, projection.argmax(axis=1)]
        bands = np.stack((lo, hi, (lo + hi) / 2 + side * .001), axis=1).reshape((-1, 3))
        faces = faces[~np.tile(thin, 2)]
        faces = np.vstack((faces, np.arange(len(bands)).reshape((-1, 3)) + len(shifted)))
        shifted = np.vstack((shifted, bands))
    model = fcl.CollisionObject(mesh_model(shifted, faces))
    return float(tank.solid_gap(model) - radius - CAD_DEFLECTION_MM)


def guard_box_gap(tank, head, frame, move):
    corner = HEAD_GUARD_CORNERS @ frame.T + head
    if np.linalg.norm(move) < 1e-8:
        center = head + frame[:, 0] * COIL_PLANE_MM / 2
        box = fcl.CollisionObject(
            fcl.Box(COIL_PLANE_MM, 2 * COIL_HALF_MM, 2 * COIL_HALF_MM),
            fcl.Transform(np.ascontiguousarray(frame), np.ascontiguousarray(center)),
        )
        return float(tank.solid_gap(box) - CAD_DEFLECTION_MM)
    # Convex support volume includes the interval interior, including contained obstacles.
    v = np.vstack((corner, corner + move))
    hull = ConvexHull(v)
    faces = hull.simplices.copy()
    cross = np.cross(v[faces[:, 1]] - v[faces[:, 0]], v[faces[:, 2]] - v[faces[:, 0]])
    flip = (cross * hull.equations[:, :3]).sum(axis=1) < 0
    faces[flip] = faces[flip, ::-1]
    shape = fcl.Convex(v, len(faces), np.c_[np.full(len(faces), 3), faces].ravel())
    return float(tank.solid_gap(fcl.CollisionObject(shape)) - CAD_DEFLECTION_MM)


def rear_end(root, axis):
    """An external support at least 75 mm below the surveyed tank minimum."""
    return root - axis * max(1., (root[1] + 80.) / axis[1])


def static_gaps(tank, nodes, frame):
    zero = np.zeros(3)
    rear = np.stack((rear_end(nodes[0], frame_root_axis(nodes)), nodes[0]))
    return (
        capsule_strip(tank, nodes, zero, BODY_RADIUS_MM),
        guard_box_gap(tank, nodes[-1], frame, zero),
        rear_tube_gap(tank, rear),
    )


def frame_root_axis(nodes):
    axis = nodes[1] - nodes[0]  # exact rigid 20 mm base interface
    return axis / np.linalg.norm(axis)


def rear_tube_gap(tank, endpoints):
    vector = endpoints[1] - endpoints[0]
    length = np.linalg.norm(vector)
    axis = vector / length
    side = np.eye(3)[np.argmin(abs(axis))]
    side = np.cross(axis, side)
    side /= np.linalg.norm(side)
    frame = np.column_stack((side, np.cross(axis, side), axis))
    tube = fcl.CollisionObject(fcl.Capsule(REAR_RADIUS_MM, float(length)),
                               fcl.Transform(frame, endpoints.mean(axis=0)))
    return float(tank.solid_gap(tube) - CAD_DEFLECTION_MM)


def exterior_shift(nodes, frame, axis):
    top = max(nodes[:, 1].max() + BODY_RADIUS_MM,
              (HEAD_GUARD_CORNERS @ frame.T + nodes[-1])[:, 1].max())
    return max(30., (top + 30.) / axis[1])


def insertion_gaps(tank, nodes, frame, shift):
    axis = frame_root_axis(nodes)
    exterior = nodes - shift * axis
    body = capsule_strip(tank, exterior, nodes[0] - exterior[0], BODY_RADIUS_MM)
    if body < MIN_GAP_MM:
        return body, None, None
    head = guard_box_gap(tank, exterior[-1], frame, shift * axis)
    # The tube extends through the union of all shorter axial deployment segments.
    rear = rear_tube_gap(tank, np.stack((rear_end(nodes[0], axis), nodes[0])))
    return body, head, rear


def translation_gaps(tank, nodes, frame, delta):
    axis = frame_root_axis(nodes)
    left = rear_end(nodes[0], axis)
    right = rear_end(nodes[0] + delta, axis)
    length = max(np.linalg.norm(left - nodes[0]), np.linalg.norm(right - (nodes[0] + delta)))
    rear = np.stack((nodes[0] - length * axis, nodes[0]))
    return (
        capsule_strip(tank, nodes, delta, BODY_RADIUS_MM),
        guard_box_gap(tank, nodes[-1], frame, delta),
        capsule_strip(tank, rear, delta, REAR_RADIUS_MM),
    )


def hits_target_part(tank, hit_faces, tiles):
    """Check leaf identity independently from the numerical ray-distance tolerance."""
    valid = hit_faces >= 0
    valid[valid] = tank.part_ids[hit_faces[valid]] == tank.part_ids[tank.sources[tiles[valid]]]
    return valid


def frame_coverage(tank, head, frame, plane_guard=True, require_target_part=False):
    coil = head + COIL_PLANE_MM * frame[:, 0]
    lens = head + LENS_PLANE_MM * frame[:, 0]
    near = np.array(tank.tile_index.query_ball_point(coil, 74.), dtype=int)
    points = tank.centers[near]
    coordinates = (points - lens) @ frame
    depth = coordinates[:, 0]
    shot_direction = points - lens
    sight_length = np.linalg.norm(shot_direction, axis=1)
    cos_incidence = -np.einsum("ij,ij->i", shot_direction, tank.normals[near]) / np.maximum(sight_length, 1e-9)
    fov = np.all(abs(coordinates[:, 1:][:, ::-1]) < depth[:, None] * TANGENTS, axis=1)
    opening = np.max(abs(coordinates[:, 1:]), axis=1) * (COIL_PLANE_MM - LENS_PLANE_MM) / np.maximum(depth, .1)
    eligible = (fov & (depth >= FOCUS_MM[0]) & (depth <= FOCUS_MM[1])
                & (opening <= COIL_CLEAR_APERTURE_HALF_MM)
                & (cos_incidence >= np.cos(np.radians(INCIDENCE_DEG))))
    ids = near[eligible]
    first, hit = tank.first_hit(lens, tank.centers[ids])
    matches = abs(first - sight_length[eligible]) <= .85
    if require_target_part:
        matches &= hits_target_part(tank, hit, ids)
    seen = ids[matches]
    if not len(seen):
        return np.empty(0, int), np.empty(0, int), (None, None)
    vectors = (tank.centers[seen] - coil) @ frame
    gap = vectors[:, 0]
    inner = (np.max(abs(vectors[:, 1:]), axis=1) <= EFFECTIVE_HALF_MM
             ) & (gap >= WORKING_MM[0] + WORKING_GUARD_MM) & (gap <= WORKING_MM[1] - WORKING_GUARD_MM)
    hot = seen[inner]
    if len(hot):
        start = tank.centers[hot] - gap[inner, None] * frame[:, 0]
        first, hit = tank.first_hit(start, tank.centers[hot])
        matches = abs(first - gap[inner]) <= .85
        if require_target_part:
            matches &= hits_target_part(tank, hit, hot)
        hot = hot[matches]
    starts = COIL_TEST_POINTS @ frame.T + head
    standoff, _ = tank.first_hit(starts, starts + 70. * frame[:, 0])
    if plane_guard and not (
        standoff.min() >= WORKING_MM[0] + WORKING_GUARD_MM
        and standoff.max() <= WORKING_MM[1] - WORKING_GUARD_MM
    ):
        hot = np.empty(0, dtype=int)
    bounds = (float(standoff.min()), float(standoff.max())) if np.isfinite(standoff).all() else (None, None)
    return seen, hot, bounds
