"""Uncredited rib trials with a tighter lower bound on the same 63 mm body."""

import numpy as np
import common  # noqa: F401 - initialise the parent solver paths
from active_motion import Rejected
from aim_windows import box_margin
from aperture_motion import corners
from native_clearance import centerline_segments
from port_study import NativeClearance
from native_clearance import chords, REAR_EXPOSURE_LIMIT_MM, REAR_RADIUS_MM, tube_bound
from inspection_checks import MIN_GAP_MM, CAD_DEFLECTION_MM


def refined_body(w, n):
    # Distance is 1-Lipschitz on each centreline segment. Retain the original
    # bound far away and subdivide ONLY possible limiting segments.
    dv = np.diff(n, axis=0)
    length = np.linalg.norm(dv, axis=1)
    r = 31.5 + CAD_DEFLECTION_MM
    gap = w.point_gap(n[:-1] + 0.5 * dv) - r - length * 0.5
    active = gap < 14.0
    if active.any():
        sample = n[:-1][active, None, :] + np.linspace(0.0, 1.0, 33)[None, :, None] * dv[active, None, :]
        d = w.point_gap(sample.reshape(-1, 3)).reshape(-1, 33).min(axis=1)
        gap[active] = d - r - length[active] / 64.0
    return min(42.0, float(gap.min()))


class Refined(NativeClearance):
    def rear_gap(self, w, root):
        shaft = np.array([self.support, root])
        portal = self.rim(shaft[None], REAR_RADIUS_MM)
        if portal < MIN_GAP_MM:
            raise Rejected("rear_at_native_rim")
        return min(portal, tube_bound(w, np.linspace(*shaft, 96), np.zeros(3), REAR_RADIUS_MM, "rear"))

    def static(self, w, nodes, frame):
        if not 0.0 <= (nodes[0] - self.support) @ self.axis <= REAR_EXPOSURE_LIMIT_MM:
            raise Rejected("rear_carriage_access")
        body = self.rim(centerline_segments(nodes), 31.5)
        if body < MIN_GAP_MM:
            raise Rejected("body_at_native_rim")
        shell = corners(self.probe, nodes[-1], frame)
        head = self.rim(chords(shell), 0.0)
        if head < MIN_GAP_MM:
            raise Rejected("head_at_native_rim")
        box = box_margin(w, self.probe, nodes[-1], frame, np.zeros(3), maximum=42.0)
        if box is None:
            raise Rejected("probe_guard")
        body = min(body, refined_body(w, nodes))
        if body < MIN_GAP_MM:
            raise Rejected("body_guard")
        return body, min(box, head), self.rear_gap(w, nodes[0])
