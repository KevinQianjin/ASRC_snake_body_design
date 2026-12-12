"""Find a home for a single residual fastener in a fixed end or roof setup.

This inverse search approaches the stationary fixture from the actual target
normal, bootstrapped with a loaded pose from the corresponding panel.
"""
from reassign import *
from flip_recover import cross
from roll_family import roll_about_axis
from wrap_wall import place
from guards import frame

def target_fit(e,t,station,raw,variant,steps=21):
    B=station['base']
    d=B[:,0]
    Y=1. if t[1]=='2' else -1.
    T=np.r_[e.t[t]['center_mm']]
    # Match the fixture roll approximately, then solve again under gravity.
    if variant in [1,2]:
        A=B.T@raw['base']
        turn=np.rad2deg(np.arctan2(A[1,2]-A[2,1],A[1,1]+A[2,2]))
        if variant==2:turn=((turn+90.)%180.)-90.
        try:raw=roll_about_axis(raw,turn)
        except (ValueError,np.linalg.LinAlgError):pass
    p=place(raw,B,station['root'],station['length'])
    goal=np.r_[0.,Y,0.]
    target=T-81.*goal
    off=(target-points(p)[49])@d
    p=plate(p,np.clip(off,-268.,290.))
    best=1e5;result=None
    for it in range(steps):
        l=linear(p,False,np.r_[LIM]-[.002,.001,.001])
        P=l.P;f=p['tension'];J=l.J
        F=frame(P);O=frame(J)
        def mat(M):
            return np.column_stack([M[:,:12],M[:,12:]@d])
        a=1. if it<3 else .31 if it<8 else .018
        align=F[:,0]@goal
        cost=np.vstack([mat(J[49])*a,mat(O[:,0])*66.*a,np.diag([.044]*12+[.012])])
        err=np.r_[(P[49]-target)*a,(F[:,0]-goal)*66.*a,np.zeros(13)]
        M,h=basic(e,P,J,.006,6.)
        q,w=(optics(e.w,e.g,e.t[t],P,J,.01,4.) if align>.61 and it>1 else (np.zeros((0,15)),np.zeros(0)))
        G=mat(np.vstack([l.B,M,q]))
        H=np.r_[l.b,h,w]
        weights=np.r_[[2.7]*len(l.b),[.21 if it<7 else 1.]*len(h),[1.05]*len(w)]
        val=np.linalg.norm(np.minimum(H,0.)*weights)+.00005*np.linalg.norm(err)
        if len(w) and val<best:
            best=val;result=p
            if val<.004 and check_static(e,p,t):break
        step=bounded_fit(cost,err,np.r_[np.maximum(np.minimum(2.502-f,4.),-8.4),-46.],
            np.r_[np.minimum(np.maximum(25.998-f,-4.),8.4),46.],G,-H,loss=weights*(1.9 if it<7 else 8.),damping=.016)
        if np.linalg.norm(step)<2.e-6:break
        for rate in (1.,.51,.27,.13):
            try:
                p=update(l,np.r_[step[:12],np.zeros(3)],rotate=False,weight=rate,feed_delta=rate*step[12])
                break
            except (ValueError,np.linalg.LinAlgError):pass
        else:break
    return result,best

def reach(e,source,target,seed_source,shape_type,variant,code,source_target=None):
    k,p=prior(source);t=key(str(target))
    u,a=prior(seed_source)
    goal=source_target or t
    src=a[u.index(goal)] if goal in u else a[len(a)//2]
    sizes=len(k)
    if shape_type=='end':
        sub=[[0,14],[0,4,14,15,28],[0,1,2,3,4,14,15,28]]
    elif shape_type=='paired':
        sub=[[0,sizes//2-1],[0,sizes//2-1,sizes//2,sizes-1]]
    else:
        sub=[[0,sizes-1]]
    v,z=target_fit(e,t,p[0],src,variant)
    print('Project',code,t,source,seed_source,round(z,4),flush=True)
    if z>112. or v is None:return
    prevk=k;prevq=p;ans=None
    for m,ids in enumerate(sub+[list(range(len(p)))]):
        keys=[k[i]for i in ids]
        start=average(e,keys,prevk,prevq,False,1)+[v]
        ans=prepared(e,keys+[t],start,code+'m'+str(m),'atlas' if len(keys)==len(p) else 'seed',29,.37)
        if not ans:return False
        hk,hp=fetch(ans)
        prevk=hk[:-1];prevq=hp[:-1];v=hp[-1]
        print('Projection fit',code,len(hp),round(np.ptp([r['length']for r in hp]),2),flush=True)
    return connect_all(e,ans) or cross(e,ans,'carry'+ans.stem)

def study(e):
    a,b,w='cr0b10v1','cr11b20v3','outer0near0roundwall7'
    jobs=[(w,251,'stationup16t19','end'),(w,164,'z0_162','end'),
          (b,140,'z1_140','paired'),(a,140,'stationcols384042','paired'),
          (b,164,'z0_162','paired'),('rangeskyT29u16',145,'c_143','single'),
          ('joinroof1T20v9',145,'n0_143','single'),('releaseacrossesc2v1',145,'n0_143','single'),
          (b,251,'rangeskyT29u16','paired'),(a,230,'joinroof1T28v15','paired'),
          (w,230,'advaz7q13','end'),(w,263,'stationup17t21','end'),
          (a,212,'joinroof1T20v9','paired'),(b,230,'rangeskyT29u16','paired'),
          (a,23,'joinroof1T20v9','paired'),(w,145,'n0_143','end')]
    for variant in [2,0,1]:
        for j,job in enumerate(jobs):
            try:
                with budget(278):
                    if reach(e,*job,variant,'across'+str(j)+'s'+str(variant)):return
            except (AssertionError,StopIteration,ValueError,Cutoff,np.linalg.LinAlgError) as err:
                print('Exit',j,repr(err)[:82],flush=True)
if __name__=='__main__':study(Scene())
