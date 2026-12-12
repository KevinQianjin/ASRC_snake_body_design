"""Extend count-critical windows by fitting endpoints and intermediate rays progressively."""
from boundary_span import *
from corner_path import run as connect
from stitch import thread
def curves(e,k,seq,mark,depth=178.,variant=0,angular=None,coarse=False):
    # Allow a common free origin on the rail, so the average extension does
    # not move the stroke boundary as arbitrary interior samples are added.
    n=len(k)
    edges=list(dict.fromkeys([0,n-1,n//2,1,n-2]))
    if angular is not None:
        a,b,axis=angular
        E=[0,n-1]
        sub=[k[i] for i in E]
        e.discovery_bias=prefer(sub,a,b,axis,weight=.38)
        try:
            opt=dict(tolerance,steps=14,stop=7,depth_window=depth,midrange=True,trust=24.,depth_cost=.0007)
            opt.pop('strict',None)
            _,q,_=optimize(e,sub,[seq[i] for i in E],**opt)
        finally:e.discovery_bias=None
        seq=average(e,k,sub,q,False,1)
    order=[list(range(n))] if variant==0 else ([sorted(edges[:2]),sorted(edges[:3]),list(range(n))] if variant==1 else [sorted(edges[:4]),list(range(n))])
    known=None
    for a in order:
        sk=[k[i] for i in a]
        region='atlas' if len(a)==n else 'seed'
        inp=[seq[i] for i in a] if not known else average(e,sk,*known,False,1)
        params=dict(tight,depth_window=depth,depth_cost=.00017,trust=33.,damping=.018,steps=23,soft=.00036,
                     control=.0005,tilt=.0017,midrange=True,prior_scale=.1,extra=0)
        if coarse:params.update(tolerance,steps=21,midrange=True,depth_cost=.0005,prior_scale=.3)
        q,f=fit(e,sk,mark,inp,region,3,**params)
        if not q:
            if not f.exists():return
            _,p=fetch(f)
            val=merit(cov(e,sk,p,np.r_[LIM],0.,0.,5.,2.,False),p,np.r_[LIM],2.5)
            if val>.42:return
            # Keep the geometric/force gates unchanged in the actual replay.
            polish=dict(tight,depth_window=depth,steps=36,midrange=True,depth_cost=.00004,
                        prior_scale=.022,damping=.006,trust=27.,control=.00006,soft=.00004,tilt=.00023)
            q,f=fit(e,sk,mark+'k',p,region,3,**polish)
            if not q:return
        known=(sk,q)
    return f
def runpass(e,src):
    if not src:return
    k,q=fetch(src)
    print('HOLD',src.stem,'span',round(np.ptp([s['length'] for s in q]),3),flush=True)
    if trycourse(e,src,cap=40,opts=(0,3,5,1),save='span'):return True
    try:
        with budget(66):
            if connect(e,src,'across'+src.stem):return True
    except (Cutoff,AssertionError,ValueError,np.linalg.LinAlgError):pass
    return False
def split(e,group,l,h,seed_list,name,shift=0,rounds=20):
    k=panels()[group][l:h]
    if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
    for m in range(shift,rounds):
        try:
            key,mirror=seed_list[m%len(seed_list)]
            d=max((Z/'cases').glob(key+'*.npz'),key=lambda f:len(f.name))
            sk,q=load_views(d.stem)
            phase=m//len(seed_list)
            align=([.62,1.,.13,.79,1.,.41,.0][m%7])
            angle=[0.,-7.,9.,16.,-14.,3.,-23.,27.][phase%8]
            start=crop(e,k,sk,q,1. if m%3 else 0.,angle,align,mirror)
            variant=([0,2,1,1,2,0][m%6])
            guide=None
            if phase>=2 and group=='T2':
                head=np.stack([frame(points(s))[:,0] for s in (start[0],start[-1])])
                u,v=head[:,2]
                scale=[-.18,.15,.24,-.1,.08,.02][m%6]
                guide=(np.clip(u+scale,-.49,.49),np.clip(v+scale,-.49,.49),(2,0))
            mark=name+group+str(l)+'t'+str(h)+'i'+str(m)
            f=curves(e,k,start,mark,variant=variant,angular=guide,coarse=bool(m%3==2))
            if runpass(e,f):return True
        except (ValueError,AssertionError,np.linalg.LinAlgError) as ex:print('skip',m,repr(ex)[:68],flush=True)
    return False
def upper(e):
    row='T2';front=('joinroof1T20v9h2r',False);middle=('rangeskyT29u16a1',False);rear=('stationup17t21',False)
    a=('joinroof1T28v15h3',False)
    b=('stationup13t18',False);c=('advaz7q13',False);p=('stationup18t21',False);t=('rangeskyT20u8',False)
    rev=lambda x:(x[0],True)
    tasks=[(9,17,[middle,a,b,rev(front),c,rev(t),rear]),(16,21,[rev(front),rear,p,rev(t),b,a,middle]),
           (0,10,[front,t,rev(p),rev(rear),a,c,middle]),(10,17,[middle,b,a,rev(front),c,rev(t),rear])]
    for step in range(6):
        for u,v,w in tasks:
            if split(e,row,u,v,w,'arc',7*step,7*(step+1)):
                if u in (9,16):return
                other=(10,17) if u==0 else (0,10)
                if any((Z/'cases').glob('*_'+short(panels()[row][slice(*other)])+'.npz')):return
if __name__=='__main__':upper(Scene())
