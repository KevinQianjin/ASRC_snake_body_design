"""Find the local admission envelope for a straight 63 mm cylinder at the three native aperture sections."""
import argparse
from pathlib import Path
import numpy as np

from port_study import Wing,gates,save
from native_clearance import BODY_RADIUS_MM,CAD_DEFLECTION_MM,for_rims
from rim_distances import plane_distance


def first_loss(test,maximum):
    previous=0.
    assert test(0.)>=5.
    for value in np.linspace(0.,maximum,33)[1:]:
        if test(value)<5.:
            lo,hi=previous,float(value)
            for _ in range(18):
                mid=(lo+hi)/2.
                if test(mid)>=5.:lo=mid
                else:hi=mid
            return lo,hi
        previous=float(value)
    return maximum,None


def run(a):
    scene=Wing(a.cad);pts=gates(scene,a.ports);rows=[];largest=0.
    for label,gate in pts.items():
        inner=gate.inner_rims[-1];center=inner.center@inner.basis.T
        for az in range(0,360,15):
            radial=inner.basis[:,1:3]@[np.cos(np.radians(az)),np.sin(np.radians(az))]
            def distance(angle,offset=0.,reference=False):
                direction=-inner.normal*np.cos(np.radians(angle))+radial*np.sin(np.radians(angle))
                pos=center+offset*radial
                length=150./abs(direction@inner.normal)
                span=np.asarray([[pos-length*direction,pos+length*direction]])
                if reference:
                    pad=BODY_RADIUS_MM+CAD_DEFLECTION_MM
                    return min(42.,*(plane_distance(r,span,pad+42.)-pad for r in (gate,*gate.inner_rims)))
                return for_rims(gate,span,BODY_RADIUS_MM)
            angle,fail=first_loss(distance,89.)
            offset,outer=first_loss(lambda x:distance(0.,x),320.)
            assert fail is not None and outer is not None
            for deg,delta in ((angle,0.),(fail,0.),(0.,offset),(0.,outer)):
                error=abs(distance(deg,delta)-distance(deg,delta,True));largest=max(largest,error)
                if error>1e-7:raise ValueError("Independent native rim disagreement")
            rows.append(dict(port=label,azimuth_deg=az,normal_center_gap_mm=distance(0.),centered_last_pass_tilt_deg=angle,
                             centered_first_fail_tilt_deg=fail,axial_last_pass_offset_mm=offset,axial_first_fail_offset_mm=outer))
    save(a.out,dict(body_radius_mm=BODY_RADIUS_MM,geometric_guard_mm=CAD_DEFLECTION_MM,required_free_gap_mm=5.,
                    reference_plane="Innermost sampled CAD section; azimuth measured from its vertical in-plane axis",
                    coverage="Straight cylinder through three local measured rings. Full body, head, feed and panel surfaces require whole-route checks.",
                    azimuths_per_opening=24,independent_bracket_comparisons=len(rows)*4,worst_distance_disagreement_mm=largest,rows=rows))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("cad","ports","out"):p.add_argument(name,type=Path)
    run(p.parse_args())
