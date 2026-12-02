"""Cross-check the accelerated segment/rim calculation against the earlier independent implementation."""

import argparse
from pathlib import Path

import numpy as np

from native_clearance import Gate, Wing, rim_distance
from aim_windows import Probe
from rim_distances import plane_distance
from wing_scene import encode


def run(args):
    wing=Wing(args.cad); gate=Gate(wing,Probe(24.,32.))
    rng=np.random.default_rng(261202)
    maximum=0.; tested=0
    for rim in (gate,*gate.inner_rims):
        middle=np.mean(rim.bounds,axis=0)
        half=(rim.bounds[1]-rim.bounds[0])*.5
        for i in range(250):
            n=1+i%7
            v=rng.normal(size=(n,2,3))
            v[...,0]=v[...,0]*60.+rim.x
            v[...,1:]=v[...,1:]*half+middle
            if i%6==0:
                v[:,1,0]=v[:,0,0]
            if i%10==0:
                v[:,1]=v[:,0]
            cap=65.0
            actual=rim_distance(np.ascontiguousarray(v),rim.planes,rim.x,cap)
            world=v@rim.basis.T
            expected=min(cap,plane_distance(rim,world,cap))
            np.testing.assert_allclose(actual,expected,atol=2e-9,rtol=0.)
            maximum=max(maximum,abs(actual-expected));tested+=1
    encode(args.output,dict(compared_segment_groups=tested,rims=3,largest_difference_mm=float(maximum),
                            allowed_difference_mm=2e-9,includes_degenerate_and_coplanar_segments=True))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cad",type=Path)
    p.add_argument("output",type=Path)
    run(p.parse_args())
