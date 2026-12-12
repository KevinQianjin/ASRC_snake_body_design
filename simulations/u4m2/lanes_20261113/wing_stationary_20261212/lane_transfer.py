"""Reassign a staggered row from four feasible inward exposures to both columns."""
from reassign import *
from flip_recover import cross
from types import SimpleNamespace

def continuation(e,old,p,new,tag,mode):
    kk=[key(str(i))for i in new]
    nset=[j for j,k in enumerate(kk)if k not in old]
    if any((Z/'cases').glob('*_'+short(kk)+'.npz')):return True
    u=positions(e,old);v=positions(e,kk)
    dist=np.linalg.norm((v[:,None]-u[None])*[.1,1.,1.],axis=-1)
    which=dist.argmin(axis=1)
    if mode==1:
        for j in nset:which[j]=max(0,which[j]-1)
    q=[p[j]for j in which]
    offset=u[which]-v
    if mode==2:
        q=average(e,kk,old,p,False,1);offset[nset,2]*=.18
    if mode==3:levels=[]
    else:levels=[.28,.56,.81,.94]
    for level in levels:
        tmp=SimpleNamespace(centers=e.w.centers.copy(),tri=e.w.tri,normals=e.w.normals,first_hit=e.w.first_hit)
        for j in nset:
            b=e.t[kk[j]]['owner']*5;tmp.centers[b:b+5]+=(1.-level)*offset[j]
        e.seed_window=tmp
        try:
            params=dict(tight,depth_window=482.,depth_cost=.00011,midrange=True,steps=13,
                   soft=.0005,control=.00065,tilt=.0005,prior_scale=.081,damping=.015,trust=26.)
            params.pop('strict',None)
            _,q,g=optimize(e,kk,q,**params)
        finally:del e.seed_window
        print('Track',tag,level,round(g,5),flush=True)
        if g>5. or level>.78 and g>1.:return False
    f=prepared(e,kk,q,tag,'atlas',30,.5)
    if not f:return False
    return connect_all(e,f) or cross(e,f,'migrate'+f.stem)

def adjust(e):
    k,v=fetch(next((Z/'atlas').glob('center159v0_*')))
    j,q=prior('alignedrefshift3v11')
    outs=[
        (k,v,[145,149,151,153,155,157,159]),
        (k,v,[145,149,151,153,155,157]),
        (j,q,[159,161,163,165,167,169,171,173,175,177,178]),
        (k,v,[145,149,151,153,155,157,161]),
        (j,q,[159,163,165,167,169,171,173,175,177,178])]
    done=set()
    for method in [0,3,2,1]:
        for idx,(keys,poses,new) in enumerate(outs):
            if idx in done:continue
            try:
                if continuation(e,keys,poses,new,'points'+str(idx)+'s'+str(method),method):
                    done.add(idx);print('Available',idx,flush=True)
                    if 0 in done or {1,2}<=done or {3,4}<=done:return True
            except (AssertionError,ValueError,np.linalg.LinAlgError)as err:print('drop',repr(err)[:71],flush=True)
if __name__=='__main__':adjust(Scene())
