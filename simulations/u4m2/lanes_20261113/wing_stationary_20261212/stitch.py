"""Refine short in-bay maneuvers and test several exit directions before accepting a new route."""
from slew import *
from trace_exit import rescue
import itertools
def capture_chain(e,ks,q,limit=29):
    path=[q[0]];labels=[ks[0]]
    for j,(a,b) in enumerate(pairwise(q)):
        s,f=scan_path(e,[a,b])
        if f:
            s=slew(e,a,b,grid=6,steps=[limit])
            if not s:
                print('STITCH_FAIL',ks[j],ks[j+1],flush=True)
                return
            print('STITCH',ks[j],ks[j+1],len(s),flush=True)
        labels+=['']*(len(s)-2)+[ks[j+1]]
        path+=s[1:]
    return labels,path
def thread(e,f,name,swaps=(),ids=None,cost=48,skip_exit=False):
    ks,q=fetch(f)
    if not all(check_static(e,r,k) for r,k in zip(q,ks)):return False
    for it,per in enumerate([np.arange(len(ks)),*swaps]):
        k=[ks[i] for i in per];v=[q[i] for i in per]
        try:
            with budget(cost):
                key=name+str(it)+f.stem
                if (Z/'cases'/(key+'.npz')).exists():return True
                ans=capture_chain(e,k,v)
                if not ans:continue
                lab,p=ans
                store(Z/'stand'/('held'+key+'.npz'),lab,p)
                if skip_exit:return True
                sub=[] if ids is None else [lab.index(a) for a in ids]
                seq=list(dict.fromkeys([0,len(lab)-1]+sub+[lab.index(k[len(k)//2])]))
                for choice in [dict(mode=0,dt=22.,depth=1.43),options()[2],options()[1],dict(mode=0,dt=18.,depth=18.,spare=.66,bend=.06),dict(mode=0,dt=15.,depth=32.,spare=.29,bend=.22)]:
                    for j in seq:
                        try:
                            ok,u=release(e,p[j],validate=False,**choice)
                            if not ok:continue
                            w=through(e,u,grid=4,maxlevel=6,limit=12)
                            if not w:continue
                            duration_s,t=route_pack(Z/'cases'/(key+'.npz'),p,lab,{j:w})
                            print('ACCEPTED',key,j,round(duration_s,1),'s',round(np.ptp([r['length'] for r in p]),2),flush=True)
                            return True
                        except (ValueError,np.linalg.LinAlgError,AssertionError):continue
                print('NO EXIT',key,flush=True)
        except (Cutoff,AssertionError,ValueError,np.linalg.LinAlgError) as x:print('failed',f.stem,type(x).__name__,flush=True)
    return False
def fill(e):
    mask=['extendL0u7a1b','borderL22v26h3','borderL26v30h2','borderL30v34h2','lo27t32s4',
        'up12t18s2','up12t18s0','up12t18s1','up14t18s10','lo30t36s0']
    for m in mask:
        for f in sorted((Z/'atlas').glob(m+'_*.npz')):
            print('NEXT',f.name,flush=True)
            if any((Z/'cases').glob('*_'+f.name.split('_')[-1])):continue
            k,q=fetch(f)
            swap=np.arange(len(k))
            if m.startswith('extend'):swap[-2],swap[-1]=swap[-1],swap[-2]
            else:swap[0],swap[1]=swap[1],swap[0]
            thread(e,f,'stitch',swaps=[swap],cost=46)
def junctions(e):
    for pat in ['near0roundwall3v0','near0roundwall5v0','near0roundwall7v0']:
        if (Z/'atlas'/(pat+'.npz')).exists():
            thread(e,Z/'atlas'/(pat+'.npz'),'outer',ids=['A3-025','A1-002'],cost=74)
def gapsets(e):
    left=panels()['L']
    # Select inner and outer rows independently near the leading corner.
    sets=[[7,8,9,10,12],[7,8,9,10,11],[6,7,8,9,10,12],[11,13,14,15],[11,12,13,14],[11,13,15],[6,7,8,10,12],
          [0,1,2,3,4,5,7],[0,1,2,3,4,5,6,8],[0,1,2,3,4,5,8],[7,9,10,11],[7,8,9,10],[6,8,9,10,11],
          [10,11,13,14,15],[6,7,8,9,11],[10,12,13,14,15],[7,9,10,12],[7,9,11],
          [0,1,2,3,4,6,8],[5,7,9],[19,20,22],[19,21,22],[19,20,21],[21,23,24],[20,21,22,23,24],
          [16,17,19],[18,20,21],[15,16,18],[13,14,15,16,18],[14,15,16,18]]
    for idx in sets:
        ks=[left[i] for i in idx]
        code='alt'+str(idx[0])+'d'+str(idx[-1])
        if any((Z/'cases').glob('*_'+short(ks)+'.npz')):continue
        src=([10,7,5,0] if idx[0]<5 else [7,5,0,10,8] if idx[0]<13 else [3,0,1,5,9,8,4])
        if idx[0]>=18:src=[4,9,8,0,1]
        span_choice(e,ks,0,src,code,flip=idx[0]>=18,limit=115.,shortcut=20)
if __name__=='__main__':
    e=Scene()
    for name in sys.argv[1:]:globals()[name](e)
