"""Explore alternate first-hit surfaces for marginal standoff and exposure poses.

All target and heating samples must still intercept the intended ID.  A
peripheral range ray can meet the panel or another raised CAD feature, so a
smooth local projection can miss a different feasible branch.  These hints
alter only seeds. The physical mesh and the final ray tests are unchanged.
"""
from lip_guard import *
from guards import frame
from contextlib import contextmanager

def outline(e,ids,q,slots,offset=0):
    pat=aw.GRID*np.r_[0.,e.g.probe.span]+aw.FRONT
    desired={}
    targets=[(k,np.asarray(t['center_mm']))for k,t in e.t.items() if k.startswith('A1-')and abs(t['center_mm'][1]-23.5)<1.e-5]
    for i in slots:
        k=ids[i];r=q[i]
        F=frame(points(r));a=F[:,0]
        pos=points(r)[49]+pat@F.T
        far=np.argsort(-(18.5-pos[:,1])/a[1])
        hh=far[offset]
        spot=pos[hh]+a*((21.5-pos[hh,1])/a[1])
        v,center=min(targets,key=lambda y:np.linalg.norm(y[1]-spot))
        desired[k]=(int(hh),center)
        print('NEAREST',k,v,hh,round(np.linalg.norm((center-spot)[::2]),2),flush=True)
    return pat,desired

def attract(e,ids,pat,desired,radius=4.56,weight=1.2,want_lip=True):
    simple=lip(e,ids,0,.06,.84)if want_lip else None
    def extra(l,k):
        if simple is not None:old,g,h=simple(l,k)
        else:old,g,h=np.zeros((0,l.J.shape[-1])),np.zeros(0),np.zeros(0)
        if k not in desired:return old,g,h
        i,target=desired[k];F=frame(l.P);df=frame(l.J)
        src=l.P[49]+F@pat[i];J=l.J[49]+np.einsum('ijk,j->ik',df,pat[i])
        a=F[:,0];u=(21.5-src[1])/a[1]
        dx=J+u*df[:,0]
        dx=dx-np.outer(a,dx[1]/a[1])
        ray=src+a*u
        dv=(ray-target)[::2];r=np.linalg.norm(dv)
        jac=-dv@dx[::2]/max(r,1.e-7)
        return np.vstack([old,jac]),np.r_[g,radius-r],np.r_[h,weight]
    return extra

def search(e,source,slots,target,mode=0):
    k,q=fetch(next((Z/'atlas').glob(source+'_*.npz')))
    if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
    pat,desired=outline(e,k,q,slots,mode)
    for mul,radius in [(.59,4.72),(1.63,4.15)]:
        e.discovery_bias=attract(e,k,pat,desired,radius,mul)
        try:
            par=dict(tight,depth_window=520.,steps=18,soft=.001,control=.001,damping=.012,tilt=.0006,depth_cost=.00024,
                    midrange=True,trust=18.,prior_scale=.02)
            par.pop('strict',None)
            good,q,error=optimize(e,k,q,**par)
            print('LOCAL',source,slots,mul,round(error,5),round(quality_test(e,k,q),5),flush=True)
            if good:q=good;break
        finally:e.discovery_bias=None
    v=quality_test(e,k,q)
    if v>2.05:return
    if good or v<.018:
        if accept(e,k,q,target):return True
    e.discovery_bias=lip(e,k,0,.036)
    try:
        r,ok,best=refine(e,k,q,steps=34,safety=.66,spread=520.,slow=.00088)
    finally:e.discovery_bias=None
    print('FINAL',target,short(k),round(best,7),ok,flush=True)
    if ok and accept(e,k,r,target):return True
    store(Z/'atlas'/('x'+target+'_'+short(k)+'.npz'),k,r)
    if best<.008:return solve_group(e,k,r,target+'fit')

def work(e):
    trials=[
      ('xg142u152d0p7',[5],0),('xdiag142r34s0m1',[1],1),
      ('xg142u152d0p7',[0,5],0),('xjunction0n1',[4],0),
      ('xjunction0n2',[0,4],0),('xdiag142r34s0m1',[0,3],0),
      ('xg142u152d0p5',[0,1],0),('xg142u152d0p1',[5],0),
      ('xjunction0n1',[0,4],1),('xdiag142r34s0m1',[1],0),
      ('xfiberL12v17f0s1',[0,4],0),('xg142u152d0p0',[0,5],0)]
    for i,(src,slots,mode) in enumerate(trials):
        try:
            with budget(300):
                if search(e,src,slots,'spot'+str(i),mode)and '142u152'in src:return
        except (KeyError,StopIteration,AssertionError,ValueError,Cutoff,np.linalg.LinAlgError) as ex:print('SKIP',repr(ex)[:104],flush=True)

if __name__=='__main__':work(Scene())
