"""Assess how much of the remaining exclusion comes from direction sampling.

Optional per-process substitution of the geometry gradient during search.
Only the ordinary full route audit can promote a candidate.
"""
from branch_data import *
from contextlib import contextmanager
import guards,ctypes,subprocess
from functools import lru_cache

@lru_cache(None)
def library():
    dest=Z/'probe_metric.so'
    src=Path(__file__).resolve().parent/'locked_geometry'/'metric.cpp'
    if not dest.exists() or dest.stat().st_mtime<src.stat().st_mtime:
        tmp=Z/f'probe_{os.getpid()}.so'
        subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',str(src),'-o',str(tmp)],check=True)
        tmp.replace(dest)
    so=ctypes.CDLL(str(dest.resolve()))
    so.round_gap.argtypes=guards.lib.box_constraints.argtypes
    so.round_gap.restype=guards.lib.box_constraints.restype
    so.facet_gap.argtypes=[ctypes.c_void_p];so.facet_gap.restype=ctypes.c_double
    return so

@contextmanager
def metric():
    original=guards.lib.box_constraints
    try:
        guards.lib.box_constraints=library().round_gap
        yield
    finally:guards.lib.box_constraints=original

def report(e,n):
    f=next((Z/'atlas').glob(n+'_*.npz'));k,q=fetch(f)
    def nearest(r):return float(box(e.G,points(r),6.35)[:,0].min(initial=6.35))
    old=np.array([nearest(r)for r in q])
    with metric():new=np.array([nearest(r)for r in q])
    assert np.all(new>=old-.0001)or np.any(old<0.)
    print('BOUND',n,short(k),'poly',old.round(3),'extra',(new-old).round(3),flush=True)
    with metric():
        e.discovery_bias=lip(e,k,0,.018)
        try:v,ok,score=refine(e,k,q,steps=30,safety=.43,spread=500.,slow=.00056)
        finally:e.discovery_bias=None
    print('METRIC',n,short(k),round(score,6),ok,flush=True)
    store(Z/'atlas'/('metric'+n+'_'+short(k)+'.npz'),k,v)

if __name__=='__main__':
    e=Scene()
    for n in sys.argv[1:]:report(e,n)
