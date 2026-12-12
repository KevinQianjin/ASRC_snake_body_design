"""Use reachable windows on the opposite skin edge to seed the two left merges.

The signed image of the pose is only a predictor. Progressively adjust the
objective to the surveyed targets while keeping the actual tank and loading.
"""
from blend_outer import *
from floor_banks import graft_near

def opposite(e,prefix,dims,k,mode,tag):
    old,p=prior(prefix)
    x=positions(e,old)*np.array([-1. if u in dims else 1. for u in 'xyz'])
    y=positions(e,k)
    p=[mirror_state(r,dims) for r in p]
    window=len(y)
    candidates=[]
    # Staggered columns have different depth. Map one to the corresponding
    # column if possible instead of simply matching longitudinal coordinates.
    for start in range(len(p)+1-window):
        for sign in (1,-1):
            selection=list(range(start,start+window))[::sign]
            diff=y-x[selection]
            cost=np.linalg.norm(diff.mean(axis=0)*[.82,1.,.34])+2.*np.linalg.norm(np.std(diff,axis=0))
            candidates.append((cost,selection))
    if not candidates:return
    candidates.sort()
    use=candidates[min(len(candidates)-1,1 if mode==2 else 0)][1]
    d=y-x[use]
    shift=d.mean(axis=0)*[.42,1.,.63] if mode in (0,2) else d.mean(axis=0)*[.78,1.,.95] if mode==1 else np.zeros(3)
    q=[dict(p[j],root=p[j]['root']+shift)for j in use]
    offset=shift-d
    print('ROW',tag,short(k),prefix,dims,mode,round(np.max(np.linalg.norm(d,axis=-1)),2),flush=True)
    for u in ([.21,.51,.79,.92]if mode in (0,3) else [.4,.76]):
        window=SimpleNamespace(centers=e.w.centers.copy(),tri=e.w.tri,normals=e.w.normals,first_hit=e.w.first_hit)
        for j,t in enumerate(k):
            i=e.t[t]['owner']*5;window.centers[i:i+5]+=(1.-u)*offset[j]
        e.seed_window=window
        try:
            param=dict(tight,depth_window=480.,midrange=True,steps=16,control=.00075,tilt=.00154,soft=.0011,
             depth_cost=.00015,prior_scale=.06,trust=19.,damping=.014)
            param.pop('strict',None)
            _,q,z=optimize(e,k,q,**param)
        finally:del e.seed_window
        print('DRIFT',tag,u,round(z,5),flush=True)
        if z>8. or u>.75 and z>2.2:return
    f=prepared(e,k,q,tag,'atlas',32,.49)
    if not f:return
    print('COMPLETE POSES',f.name,flush=True)
    return connect_all(e,f) or cross(e,f,'across'+f.stem)

def work(e):
    cases=[('aligneddeepbridges0','x',31,38),('aligneddeepbridges0','x',26,32),
           ('acrossfiberL25','',20,26),('acrossfiberL25','',26,32),
           ('rspan0_15,','xz',31,38),('aligneddeepbridges0','x',25,32),
           ('joinborderR22','x',26,32),('link0right3_163','x',31,38),
           ('cornerextendL0','z',31,38),('acrossfiberL25','z',7,13),
           ('rspan0_15,','xz',26,32),('aligneddeepbridges0','x',20,26)]
    for m in [0,1,2,3]:
        for j,(prefix,which,lo,high) in enumerate(cases):
            group=panels()['L'][lo:high]
            if any((Z/'cases').glob('*_'+short(group)+'.npz')):continue
            try:
                with budget(415):
                    if opposite(e,prefix,which,group,m,'sheet'+str(j)+'m'+str(m)):
                        print('EXTRA ROW',lo,high,flush=True)
                        if (lo,high)in ((31,38),(25,32)):return
            except (ValueError,KeyError,StopIteration,Cutoff,AssertionError,np.linalg.LinAlgError)as ex:
                print('Exit',j,m,repr(ex)[:93],flush=True)
if __name__=='__main__':work(Scene())
