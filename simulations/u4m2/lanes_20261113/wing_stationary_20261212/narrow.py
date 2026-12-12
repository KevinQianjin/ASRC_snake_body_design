"""Preserve a common locked rail while continuing along a cluster of nearly feasible poses."""
from view_branches import *
tight=dict(tolerance,steps=43,trust=14.,low=2.501,force=.001,angle=.00075,spare=.00071,view=.00085,control=.00024,soft=.00016,damping=.006,tilt=.00038,hard=2.2)
def rebranch(e,sk,q,tag,param=tight,pr=None,idx=0):
    sol,f=fit(e,sk,tag,q,'atlas',3,**param)
    if not sol:
        if f.exists():describe(e,sk,fetch(f)[1])
        return
    b=sol[0]['base'];r=sol[0]['root']
    print('obtained',tag,short(sk),r.round(1),b[:,0].round(3),b[:,1].round(3),flush=True)
    return sol,f
def trycourse(e,f,cap=16,opts=(0,2,1),save='sol'):
    try:
        with budget(cap):
            return strong(e,f,save=save,modes=opts,cap_s=None)
    except (Cutoff,ValueError,AssertionError,np.linalg.LinAlgError) as err:print('expired',type(err).__name__,f.stem,flush=True)
    return False
def source(base):
    k,q=fetch(Z/(base+'.npz'))
    return [a for a in k if a],[r for a,r in zip(k,q) if a]
def yaw(e,q,v):
    R=matrix(v)
    h=np.mean([points(u)[49]+frame(points(u))[:,0]*81. for u in q],axis=0)
    return [dict(r,base=R@r['base'],root=h+R@(r['root']-h)) for r in q]
def track(e,sk,q,name,i,rot=0,beta=0,delta=0):
    param=dict(tight,control=.0015,soft=.0013,tilt=.009,trust=27.,damping=.017,steps=24)
    q=yaw(e,q,rot)
    if beta!=0:
        b=Rotation.from_rotvec(np.array([0.,0.,np.deg2rad(beta)])).as_matrix()
        h=np.mean([points(u)[49]+frame(points(u))[:,0]*80. for u in q],axis=0)
        try:q=[dict(r,root=h+b@(r['root']-h),base=b@r['base']) for r in q]
        except Exception:return None
    if delta:param['bias']=(q[0]['base'],q[0]['root'],np.r_[np.full(3,.105),np.full(3,.013)]*delta)
    tag=name+str(i)
    a,f=fit(e,sk,tag,q,'atlas',3,**param)
    if not a and f.exists():
        kk,v=fetch(f)
        val=merit(cov(e,kk,v,np.r_[LIM],.0,.0,4.,2.,False),v,np.r_[LIM],2.5)
        if val>.095:return
        tmp=rebranch(e,sk,v,tag+'p')
        if not tmp:return
        a,f=tmp
    if not a:return
    r=a[0]
    print('static',tag,short(sk),r['root'].round(2),r['base'][:,0].round(3),flush=True)
    return trycourse(e,f,cap=20,opts=(0,2,5))
def mid(e):
    k,v=source('atlas/az12q17s0_239,242,245,248,251')
    for tag,ks,q in [('mx',k[1:],v[1:]),('mf',k,v)]:
        for i,(a,b,g) in enumerate([(10,0,1.),(15,6,1.),(20,0,.28),(-7,4,.6),(4,6,.7),(24,10,.36),(-16,2,.28),(2,12,0.),(13,2,0.)]):
            if track(e,ks,q,tag,i,a,b,g):return
def hard(e):
    tries=['atlas/xaz13q17s1_242,245,248,251','atlas/xaz14q18s5_245,248,251,254','atlas/xrev2_245,248,251,254',
       'atlas/xaz16q18s12_251,254','atlas/xaz16q18s0_251,254','atlas/xaz16q18s1_251,254','atlas/xaz16q18s4_251,254','atlas/xaz17q19s4_254,257',
       'atlas/xaz17q19s2_254,257','atlas/xaz15q18s5_248,254','atlas/xaz15q18s1_248,254']
    for i,t in enumerate(tries):
        if not (Z/(t+'.npz')).exists(): continue
        k,q=source(t)
        a=rebranch(e,k,q,'hard'+str(i))
        if a and trycourse(e,a[1],cap=24):print('FOUND',t,flush=True)
def growth(e):
    top=panels()['T2']
    s='atlas/az12q17s0_239,242,245,248,251'
    k,v=source(s)
    for a,b in [(13,17),(13,18),(14,18),(12,17),(16,18),(11,17),(13,16)]:
        g=top[a:b]
        for j,(fn,deg,gain) in enumerate([(s,0,0.),('cases/advaz7q13s0_224,227,230,233,236,239',5,.15),('cases/tr2v1_245,248,251',0,.3), (s,17,.1),('cases/h0_233,236,239,242',6,.18), (s,-6,.12),('cases/tr2v1_245,248,251',12,.25)]):
            src,r=source(fn)
            init=average(e,g,src,r,True,1)
            if track(e,g,init,'gp'+str(a)+'t'+str(b)+'p',j,deg,0,gain):break
if __name__=='__main__':
    e=Scene()
    for name in sys.argv[1:]:globals()[name](e)
