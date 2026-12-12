"""Insert an in-bay clearance waypoint while the rear fixture remains locked."""
from wrap_wall import *
from corridor import interpolate
from recover_edges import fix_leg
def back_off(e,mid,space=.7,keep=.05,steps=12,depth=0,debug=False):
    # For transitions only. The inspection energy is off, the head must stay inside the bay.
    a=plate(mid,depth)
    x=a
    scale=keep/.06
    aim=np.r_[LIM]-[keep,1.2*keep,keep]
    best=None;mer=1e8
    for i in range(steps):
        l=linear(x,False,aim)
        f=x['tension']
        p=l.P
        J=l.J[:,:,:13].copy()
        J[:,:,12]=x['base'][:,0]
        c,b=basic(e,p,J,space,7.)
        idx=50+p[50:,1].argmin()
        h=np.r_[l.b,b,p[idx,1]-5.-space]
        C=np.vstack([l.B[:,:13],c,J[idx,1]])
        coeff=np.r_[np.full(len(l.b),2.1),np.ones(len(c)+1)]
        val=np.linalg.norm(np.minimum(0.,h)*coeff)+max(0.,2.5+keep-min(f),max(f)-aim[0])
        if debug:print('move',i,val,distances(e.G,p).round(3),round(x['length'],2),compact([x]).round(3))
        if val<mer and check_static(e,x) and p[idx,1]>5.:
            best=x;mer=val
            if val<.002 or val<.10 and i>4:break
        w=np.r_[np.ones(50)*.007,np.ones(8)*.038]
        A=np.vstack([(J*w[:,None,None]).reshape(-1,13),np.diag(np.r_[[.06]*12,.025])])
        d=np.r_[((p-points(a))*w[:,None]).ravel(),(f-a['tension'])*.06,(x['length']-a['length'])*.025]
        lo=np.r_[np.maximum(np.minimum(2.5+keep-f,2.),-5.),-min(18.,x['length']-770.)]
        hi=np.r_[np.minimum(np.maximum(aim[0]-f,-2.),5.),min(18.,1020.-x['length'])]
        try:dy=bounded_fit(A,d,lo,hi,C,-h,loss=coeff*22.,damping=.009)
        except ValueError:break
        if np.linalg.norm(dy)<1.e-5:break
        wt=min(1.,23./(np.max(np.linalg.norm(J@dy,axis=1))+1e-8))
        for t in [1.,.56,.31,.15]:
            try:x=update(l,np.r_[dy[:12],np.zeros(3)],rotate=False,weight=wt*t,feed_delta=wt*t*dy[12]);break
            except (ValueError,np.linalg.LinAlgError):continue
        else:break
    return best

def slew(e,a,b,grid=5,count=0,steps=None):
    if steps is None:steps=[31]
    good,why,detail=fastcheck(e,a,b,grid)
    if good:return [a,b]
    if count>=7 or steps[0]<=0:return None
    for t,space,spare,initial in [(0.5,1.3,.16,-1.),(.28,.55,.056,-4.),(.65,1.,.1,-3.),(.5,.2,.019,1.),(.45,2.6,.22,-10.)]:
        if steps[0]<=0:break
        steps[0]-=1
        try:
            src=interpolate(a,b,t)
            f=.78**count
            s=back_off(e,src,space*f,spare*f,depth=min(1020.-src['length'],initial*f))
            if not s:continue
            u=slew(e,a,s,grid,count+1,steps)
            if not u:continue
            v=slew(e,s,b,grid,count+1,steps)
            if v:return u[:-1]+v
        except (AssertionError,ValueError,np.linalg.LinAlgError):pass
    return None
def wallroute(e,name):
    k,q=fetch(Z/'atlas'/(name+'.npz'))
    p=slew(e,q[0],q[1],grid=8)
    print('connect',name,len(p or []),flush=True)
    if not p:
        v=slew(e,q[0],q[2],grid=8)
        u=slew(e,q[2],q[1],grid=8)
        if v and u:p=v[:-1]+u
    if not p:return False
    v=[p] if isinstance(p,dict) else p
    for i,j in pairwise(range(1,len(q))):
        x,fail=scan_path(e,[q[i],q[j]])
        if fail:x=slew(e,q[i],q[j])
        if not x:
            print('reject edge',i,j,flush=True);return False
        v+=x[1:]
    seen=set()
    labels=[]
    for r in v:
        a=next((k[j] for j,t in enumerate(q) if t is r and k[j] not in seen),'')
        seen.add(a);labels.append(a)
    f=Z/'atlas'/('swing'+name+'.npz')
    assert len([t for t in labels if t])==len(k)
    store(f,labels,v)
    print('connected',name,len(v),len(k),round(duration(v),1),flush=True)
    orders=[len(v)-1,0, next(i for i,s in enumerate(labels) if s=='A3-025'),next(i for i,s in enumerate(labels) if s=='A3-001'), next(i for i,s in enumerate(labels) if s=='A1-002')]
    return complete(e,(k,q),mode_ids=[0,1,2],allviews=True,scan=(labels,v),order=orders,save_as='wall'+name)
if __name__=='__main__':
    e=Scene()
    for n in sys.argv[1:]:
        if not (Z/'atlas'/(n+'.npz')).exists():continue
        if wallroute(e,n):break
