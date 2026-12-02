"""Clearance to finite, stepped rim sections during a pose or an actual feed stroke."""

from pathlib import Path
import sys

import numpy as np
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "wing_fastener_mission_20261130"))
from wing_scene import Wing
from aperture_motion import Gate, body_margin, clips_after, corners
from crossing_steer import CrossingClearance
from aim_windows import box_margin
from inspection_checks import CAD_DEFLECTION_MM, MIN_GAP_MM, REAR_EXPOSURE_LIMIT_MM, REAR_RADIUS_MM
from rod_catalog import BODY_RADIUS_MM
from sweep_bounds import tube_bound
from active_motion import Rejected
sys.path.insert(0, str(HERE.parent / "wing_path_search_20261202"))
from rim_distances import centerline_segments


@njit(cache=True)
def rim_distance(segments, planes, plane_x, cap):
    """Capped distance to the union of the outward half-planes at a convex rim section."""
    best = cap * cap
    for a, b in segments:
        x0, x1 = a[0] - plane_x, b[0] - plane_x
        if max(0., min(x0, x1), -max(x0, x1)) ** 2 >= best:
            continue
        for ny, nz, intercept in planes:
            v0 = ny*a[1] + nz*a[2] + intercept
            v1 = ny*b[1] + nz*b[2] + intercept
            if max(0., -max(v0, v1)) ** 2 >= best:
                continue
            dx, dv = x1 - x0, v1 - v0
            if x0*x1 <= 0. and dx != 0. and v0 - x0*dv/dx >= 0.:
                return 0.
            den = dx*dx + dv*dv
            t = max(0., min(1., -(x0*dx+v0*dv)/den)) if den > 0. else 0.
            best = min(best, x0*x0+min(0., v0)**2, x1*x1+min(0., v1)**2,
                       (x0+t*dx)**2+(v0+t*dv)**2)
    return np.sqrt(best)


def for_rims(gate, segments, radius, cap=42.):
    pad = radius + CAD_DEFLECTION_MM
    gap = cap
    for rim in (gate, *gate.inner_rims):
        local = np.ascontiguousarray(segments @ rim.basis)
        gap = min(gap, rim_distance(local, rim.planes, rim.x, gap+pad) - pad)
    return gap


def chords(hull):
    a, b = np.triu_indices(len(hull), 1)
    return np.stack((hull[a], hull[b]), axis=1)


class NativeClearance(CrossingClearance):
    def rim(self, segments, radius):
        return for_rims(self.gate, segments, radius)

    def static(self, wing, nodes, frame):
        reach = (nodes[0]-self.support) @ self.axis
        if not 0. <= reach <= REAR_EXPOSURE_LIMIT_MM:
            raise Rejected("rear_carriage_access")
        body = self.rim(centerline_segments(nodes), BODY_RADIUS_MM)
        if body < MIN_GAP_MM:
            raise Rejected("body_at_native_rim")
        shell = corners(self.probe, nodes[-1], frame)
        head = self.rim(chords(shell), 0.)
        if head < MIN_GAP_MM:
            raise Rejected("head_at_native_rim")
        guard = box_margin(wing, self.probe, nodes[-1], frame, np.zeros(3), maximum=42.)
        if guard is None:
            raise Rejected("probe_guard")
        body = min(body, body_margin(wing, nodes))
        if body < MIN_GAP_MM:
            raise Rejected("body_guard")
        return body, min(guard, head), self.rear_gap(wing, nodes[0])

    def rear_gap(self, wing, root):
        shaft = np.array([self.support, root])
        portal = self.rim(shaft[None], REAR_RADIUS_MM)
        if portal < MIN_GAP_MM:
            raise Rejected("rear_at_native_rim")
        return min(portal, tube_bound(wing, shaft, np.zeros(3), REAR_RADIUS_MM, "rear"))

    def feed(self, wing, nodes, frame, delta):
        end = nodes + delta
        near, far = (nodes, end) if delta @ self.axis >= 0. else (end, nodes)
        reaches = (np.array([near[0], far[0]])-self.support) @ self.axis
        if reaches[0] < 0. or reaches[1] > REAR_EXPOSURE_LIMIT_MM:
            raise Rejected("rear_carriage_access")
        body = self.rim(centerline_segments(nodes, delta), BODY_RADIUS_MM)
        if body < MIN_GAP_MM:
            raise Rejected("swept_body_at_native_rim")
        rear = self.rear_gap(wing, far[0])
        shell = corners(self.probe, nodes[-1], frame)
        swept = np.vstack((shell, shell+delta))
        if self.rim(chords(swept), 0.) < MIN_GAP_MM or not clips_after(wing, swept):
            raise Rejected("crossing_head_swept_guard")
        body = min(body, tube_bound(wing, nodes, delta, BODY_RADIUS_MM, "body"))
        return body, MIN_GAP_MM, rear
