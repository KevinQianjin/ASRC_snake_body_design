"""Cross-check all nine native section planes, crossing candidates and target ownership."""
import argparse
from pathlib import Path
from collections import Counter
import numpy as np

from port_study import Wing, gates, read_gz, save
from native_clearance import CAD_DEFLECTION_MM, for_rims
from rim_distances import plane_distance
from portal_aim import ray_sphere
from verify_route import verify


def run(a):
    wing=Wing(a.cad);ports=gates(wing,a.ports)
    rng=np.random.default_rng(20261202)
    result={}
    for label,gate in ports.items():
        worst=0.;low=0;high=0
        for i in range(160):
            r=(gate,*gate.inner_rims)[i%3]
            center=r.center@r.basis.T
            shift=r.basis@np.r_[rng.uniform(-55.,55.),rng.uniform(-1.2,1.2,size=2)*np.ptp(r.bounds,axis=0)*.5]
            point=center+shift
            seg=point+rng.normal(0.,14.,size=(4,2,3))
            if i%4==0:seg[:,1]=seg[:,0]
            if i%5==0:seg-=((seg@r.normal-r.x)[:,:,None])*r.normal
            radius=(0.,12.,31.5)[i%3];pad=radius+CAD_DEFLECTION_MM
            exact=min(42., *(plane_distance(s,seg,42.+pad)-pad for s in (gate,*gate.inner_rims)))
            fast=for_rims(gate,seg,radius)
            worst=max(worst,abs(exact-fast));low+=fast<5.;high+=fast>=5.
        assert worst<2e-8 and low and high
        result[label]=dict(segment_groups=160,native_sections=3,max_error_mm=worst,failing=low,passing=high)
    import copy
    seed=read_gz(a.control)[0]
    wrong=copy.deepcopy(seed);wrong["trace"]["capture_owner"]+=1
    try:verify(wing,ports,wrong)
    except ValueError:pass
    else:raise AssertionError("Modified route wrongly accepted under old hash")
    from port_study import digest
    wrong["trace_sha256"]=digest(wrong["trace"])
    try:verify(wing,ports,wrong)
    except AssertionError:pass
    else:raise AssertionError("Wrong native owner wrongly accepted")
    segments=np.array([[[-3.,0,0],[0,0,0],[3.,0,0]]])
    hits=ray_sphere(segments,np.zeros((1,3)),2.)
    assert len(hits)==2
    for ids,indices,directions in hits:np.testing.assert_allclose(np.linalg.norm(directions,axis=1),1.)
    save(a.out,dict(ports=result,corrupt_hash_rejected=True,wrong_native_owner_rejected=True,sphere_intersections=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","control","out"):p.add_argument(k,type=Path)
    run(p.parse_args())
