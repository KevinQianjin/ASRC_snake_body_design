"""Depth continuation, robust fit and stricter re-solves at zero stroke."""
from reduce_stroke import *
def resize(q,amount):
    d=np.array([r['length'] for r in q])
    f=d-d.max()
    if f.min()<-.00001:f=amount*f/abs(f.min())
    return [dict(r,root=r['root']+(m-old+.5*(np.ptp(d)-amount))*r['base'][:,0],length=1020.+m) for r,old,m in zip(q,d-d.max(),f)]
def drive_in(e,ks,start,tag,steps=10,style=0,dest=None):
    if dest is None:dest=Z/'axial'/'atlas'
    pre=1 if style==1 else 2
    pref=dict(tolerance,steps=22,trust=18.,tilt=.003,control=.001,soft=.0008,stop=2)
    opts=dict(tight,steps=24,trust=18.,stop=1)
    for w in [pref,opts]:w.pop('strict')
    v=start
    climb=.72
    saved=[]
    for i in range(steps):
        t=time.monotonic()
        last=np.ptp([r['length'] for r in v])
        req=0 if (last<1.5 or i+1==steps) else max(0.,last*climb-.22)
        init=resize(v,req)
        opt=dict(pref if pre else opts,depth_window=req/.98,depth_cost=.008)
        u,b,val=optimize(e,ks,init,**opt)
        if not u and val<.109:
            u,b,val=optimize(e,ks,b,**dict(opts,depth_window=req/.97,depth_cost=.0035))
        now=np.ptp([r['length'] for r in (u or b)])
        print('stroke',tag,i,int(bool(u)),round(req,3),round(now,3),round(val,4),round(time.monotonic()-t,1),flush=True)
        if not u or (req and now>=last-.10):
            if not req or climb>.91:break
            climb=.6*climb+.4
            pre=0
            continue
        v=u
        if not req:
            f=Z/'atlas'/('zero'+tag+'_'+short(ks)+'.npz')
            store(f,ks,u)
            return f,saved
        climb=max(.52,climb*.94)
        f=dest/('inside'+tag+'m'+str(i)+'_'+short(ks)+'.npz')
        store(f,ks,u)
        saved.append(f)
    return None,saved
def shrink_all(e,pat):
    for pattern in pat:
        for f in sorted((Z/'axial'/'atlas').glob(pattern+'*.npz')):
            tag=f.stem.split('_')[0]
            k,p=fetch(f)
            if 'x'==tag[0]:continue
            g,s=drive_in(e,k,p,tag,steps=10)
            if g:trycourse(e,g,cap=21,opts=(0,2,5),save='zero')
if __name__=='__main__':shrink_all(Scene(),sys.argv[1:])
