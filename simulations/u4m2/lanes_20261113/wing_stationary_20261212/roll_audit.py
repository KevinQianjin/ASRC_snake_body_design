"""Check probe-sweep invariance to the 180-degree relabelling of its corners.

This diagnostic operates on commanded segments, not on thermograms. It also
constructs deliberate intersections at every imaged fastener. Run after
packaging with Python and the same C++ toolchain as the full replay.
"""
from pathlib import Path
import sys,json,os,ctypes,subprocess,tempfile,hashlib
import numpy as np
from recheck import setup,HERE,read

def turned(s):
    # (x, ±y, ±z) => (x, ∓y, ∓z), preserving the world volume.
    return [s[0],s[1][[3,2,1,0,7,6,5,4]],s[2]*np.array([[1.],[-1.],[-1.]])]

def test(legs,src,reference):
    from gate_checks import Scene,shape,fetch
    from cast import lib,ptr,bridge
    old=ctypes.CDLL(str(reference)).between
    old.restype=lib.between.restype
    old.argtypes=lib.between.argtypes
    e=Scene()
    def control(a,b):
        g=np.zeros(3)
        return old(e.G.geo,*map(ptr,a),*map(ptr,b),5.,ptr(g))
    def check(a,b):
        return bridge(e.G,a,b)[0]
    total=0;single_fail=0;different=0;new_fail=0;new_diff=0
    negatives=set()
    edges=[]
    for v,labels,rows in legs:
        poses=[shape(r)for r in rows]
        opp=[turned(u)for u in poses]
        for j,t in enumerate(labels):
            if not t:continue
            # Translate just the test box to the surveyed fastener. This is
            # an intentional synthetic collision control, never a command.
            a=poses[j]
            b=[a[0],a[1]-np.mean(a[1],axis=0)+np.array(e.t[t]['center_mm']),a[2]]
            q=turned(b)
            assert check(b,b)==check(q,q)==-2,('undetected overlap',t)
            assert check(a,b)==check(opp[j],q)==-2,('undetected sweep',t)
            negatives.add(t)
        for j in range(1,len(poses)):
            a,b=poses[j-1:j+1];u,w=opp[j-1:j+1]
            x,y=control(a,b),control(u,w)
            m,n=check(a,b),check(u,w)
            total+=1
            single_fail+=int(bool(x or y))
            different+=int(x!=y)
            new_fail+=int(bool(m or n))
            new_diff+=int(m!=n)
            if x!=y or m or n:
                edges.append(dict(visit=v,local_edge=j,old=[x,y],updated=[m,n]))
    result=dict(input=src,checked='Each consecutive pair of commands during a visit and its opposite corner labelling',visit_chords=total,
        single_corner_rejected_either_order=single_fail,single_corner_label_disagreements=different,
        all_corner_rejected_either_order=new_fail,all_corner_label_disagreements=new_diff,
        synthetic_overlap_targets=len(negatives),negative_static_and_moving_tests=4*len(negatives),
        pad_mm=5.500001,problematic_edges=edges)
    print(json.dumps({k:v for k,v in result.items()if k!='problematic_edges'},indent=1),flush=True)
    assert new_fail==new_diff==0 and len(negatives)==168
    return result

def run(which,dest=None):
    os.environ['ASRC_FEED_BETWEEN']='1'
    src=Path(which).resolve()
    with tempfile.TemporaryDirectory(prefix='roll_check_')as temp:
        work=Path(temp)
        setup(work)
        for out,flag in [('swept.so',[]),('control.so',['-DASRC_CONTROL_ONE_CORNER'])]:
            subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC',*flag,str(HERE/'locked_geometry'/'swept.cpp'),'-o',str(work/out)],check=True)
        from gate_checks import fetch,suggested_keys
        if src.is_file():
            def gen():
                for j,(n,ks)in enumerate(read(src).items(),1):
                    labels,q=fetch(src.parent/'trim'/(suggested_keys(n,ks)+'.npz'))
                    yield j,labels,q
            legs=gen()
            rev=src.name
        else:
            s=src/'replay.npz'
            labels,q=fetch(s)
            legs=((g['visit'],labels[g['first']:g['stop']],q[g['first']:g['stop']])for g in read(src/'mission.json')if not g['transfer'])
            rev=hashlib.sha256(s.read_bytes()).hexdigest()
        data=test(legs,rev,work/'control.so')
        if dest:Path(dest).write_text(json.dumps(data,indent=2)+'\n',encoding='ascii')
if __name__=='__main__':run(*sys.argv[1:])
