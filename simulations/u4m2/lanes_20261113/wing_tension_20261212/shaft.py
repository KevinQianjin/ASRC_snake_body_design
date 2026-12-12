"""Conservative bound for a single fixed carriage axis at a downward port.

The earlier coarse bound subdivides against a bounding box and can terminate
just above 5 mm, before the additional movement reserve has been subtracted.
When the root enters the aperture approach, also test the full possible
shaft instead of taking the coarse bound as the best available certificate.
"""
import numpy as np
from refined import Refined
from active_motion import Rejected
from native_clearance import REAR_RADIUS_MM,REAR_EXPOSURE_LIMIT_MM
from inspection_checks import CAD_DEFLECTION_MM

plain=Refined.rear_gap
def tight(self,w,root):
    distance=root@self.gate.normal-self.gate.x
    # The steeper port-1 approach also needs the fine bound just outside
    # the last body radius. Start one full body diameter before its plane.
    if distance>(63.0 if self.gate.label=="rib-1" else 31.5+5.):
        return plain(self,w,root)
    L=REAR_EXPOSURE_LIMIT_MM
    a=self.axis
    delta=root-self.support
    h=delta@a
    if h<0. or h>L or np.linalg.norm(delta-h*a)>1.e-7:
        raise Rejected("shaft outside axis")
    if not hasattr(self,"_vertical_bound"):
        far=self.support+L*a
        pitch=L/np.ceil(L/.1)
        pts=np.linspace(self.support,far,int(np.ceil(L/.1))+1)
        v=self.rim(np.array([[self.support,far]]),REAR_RADIUS_MM)
        b=float(min(w.point_gap(pts)))-REAR_RADIUS_MM-CAD_DEFLECTION_MM-.5*pitch
        self._vertical_bound=min(v,b)
        self._vertical_audit=dict(span_mm=float(L),sample_pitch_mm=float(pitch),rim_mm=float(v),cad_mm=b,lower_mm=float(self._vertical_bound))
    if self._vertical_bound<5:
        return plain(self,w,root)
    return self._vertical_bound
