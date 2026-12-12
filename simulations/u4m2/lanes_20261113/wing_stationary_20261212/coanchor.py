"""Continue from separate single-target solutions to one shared root and shaft frame."""
from side_groups import *
def difference(B0,x0,B,x):
    return np.r_[100.*Rotation.from_matrix(B0@B.T).as_rotvec(),x0-x]
def fold(e,keys,w,steps=18,limit=26.,blend=.3,diagnostic=0,soft=.015):
    # At iteration i use a soft alignment of the individual bases to form a warm start.
    # Only solutions with exactly coincident frames are returned by the final search.
    n=len(keys)
    v=[seed(a) for a in w]
    ref=[points(a) for a in v]
    upper=np.r_[25.98,97.98,23.98];lower=2.52;N=n*12+6
    idx=[np.r_[np.arange(i*12,(i+1)*12),np.arange(N-6,N)] for i in range(n)]
    for it in range(steps):
        B=Rotation.from_matrix(np.stack([q['base'] for q in v])).mean().as_matrix()
        M=np.mean([q['root'] for q in v],axis=0)
        shift=[difference(B,M,q['base'],q['root']) for q in v]
        D=np.linalg.norm(shift,axis=1).max()
        mu=1. if D<25. or it>=steps-2 else np.clip(blend+it*.065,0.,1.)
        T=np.stack([q['tension'] for q in v])
        A=[];h=[];weights=[];G=[];g=[];jac=[]
        group=0.
        for i,(key,q,ix) in enumerate(zip(keys,v,idx)):
            l=linear(q,True,upper)
            jac.append(l)
            a,b,weight,m=view_constraints(e,l,key,.014,.02,9.,2.)
            d=shift[i]*mu
            group+=np.linalg.norm(weight*np.minimum(0.,b))
            A.append(project(a,ix,N));h.append(b+a[:,12:]@d);weights.append(weight)
            ids=np.r_[17,25,33,39,46,49,50,53,54,55,56,57]
            wt=np.r_[.4,.5,.7,.9,1.,1.8,1.2,1.2,1.6,1.6,1.6,1.6]*soft
            J=(l.J[ids]*wt[:,None,None]).reshape(-1,18)
            target=((l.P[ids]-ref[i][ids])*wt[:,None]).ravel()
            G.append(project(J,ix,N));g.append(target+J[:,12:]@d)
        damp=np.r_[[.034]*(12*n),[.046]*3,[.009]*3]
        G.append(np.diag(damp));g.append(np.zeros(N))
        low=np.r_[np.maximum((lower-T).ravel(),-7.),[-8.]*3,[-38.]*3]
        high=np.r_[np.minimum((upper[0]-T).ravel(),7.),[8.]*3,[38.]*3]
        try:step=bounded_fit(np.vstack(G),np.concatenate(g),low,high,np.vstack(A),-np.concatenate(h),loss=np.concatenate(weights)*8.,damping=.006)
        except ValueError:break
        s=[step[ix]+np.r_[np.zeros(12),mu*d] for ix,d in zip(idx,shift)]
        rate=min(1.,limit/max(max(np.linalg.norm(l.J@d,axis=1)) for l,d in zip(jac,s)))
        if diagnostic:print('couple',it,round(group,2),round(D,3),round(rate,2),compact(v).round(3))
        for m in [1.,.5,.25,.1]:
            try:q=[update(l,dx,weight=rate*m) for l,dx in zip(jac,s)]
            except (ValueError,np.linalg.LinAlgError):continue
            v=q;break
        else:break
        if D<.015:break
    B=Rotation.from_matrix(np.stack([q['base'] for q in v])).mean().as_matrix()
    x=np.mean([q['root'] for q in v],axis=0)
    if max(np.linalg.norm(difference(B,x,r['base'],r['root'])) for r in v)>30:raise ValueError('frame gap')
    return [state(correction(r['z'],r['tension'],B,iterations=20),x,r['length']) for r in v]
def cluster(e,keys,prior,code,region='atlas',opt=1,debug=0,**kw):
    f=Z/region/(code+'_'+short(keys)+'.npz')
    if f.exists():return fetch(f)[1],f
    try:
        v=fold(e,keys,prior,diagnostic=debug,**kw)
        pen=dict(tolerance,steps=22,trust=24.,damping=.043,control=.004,tilt=.012,soft=.003)
        if opt:pen.update(force=.024,angle=.024,spare=.022,view=.022,low=2.52)
        return fit(e,keys,code,v,region,3,**pen)
    except (ValueError,np.linalg.LinAlgError,AssertionError) as err:
        print('could not couple',code,repr(err)[:100],flush=True)
        return None,None

def end_join(e):
    a,u=load_views('endee1')
    b,v=load_views('a_180,179')
    center=a[:2]+b
    ends=[a[2],a[12],a[13],a[-1]]
    ref=[u[2],u[12],u[13],u[-1]]
    for j,kw in enumerate([{},dict(blend=.16,limit=16.),dict(soft=.08,blend=.5)]):
        w,f=cluster(e,center,u[:2]+v,'corn'+str(j),opt=0,debug=j==0,**kw)
        if w:
            print('local pair',j,flush=True)
            z,g=cluster(e,center+ends,w+ref,'wall'+str(j),'seed',opt=0,**kw)
            if not z:continue
        else:
            z,g=cluster(e,center+ends,u[:2]+v+ref,'merge'+str(j),'seed',opt=0,**kw)
            if not z:continue
        kk=center+a[2:]
        mid=z[:4]+average(e,kk[4:15],ends[:2],z[4:6],False,1)+average(e,kk[15:],ends[2:],z[6:],False,1)
        vv,g=fit(e,kk,'allwall'+str(j),mid,'atlas',3,steps=31,strict=0)
        if vv:
            for seq in [[2,3,0,1]+list(range(4,len(kk))),[3,2,1,0]+list(range(4,len(kk)))]:
                if complete(e,([kk[k] for k in seq],[vv[k] for k in seq]),mode_ids=[0,1],allviews=True,save_as='whole'+str(j)):return

def top_join(e):
    q=panels()['T2'];a,b,c=q[17:20]
    sources=['s_254','s_257','e5_260,263','link0tp0k2_23,26','link0w0v0_29,212,215,218,221','tr2v1_245,248,251','h0_233,236,239,242','e0_26,29']
    for row,(t1,t2) in enumerate([(a,b),(b,c),(q[16],a)]):
        small=[t1,t2]
        reps=[]
        for idx,src in enumerate(sources):
            dim='z' if idx in [3,4,7] else ''
            reps.append(graft(e,small,src,dim))
        for i,j in [(0,1),(2,2),(0,2),(2,1),(4,1),(0,4),(3,2),(2,3),(4,2),(2,7),(4,7),(7,4),(6,3),(6,7),(7,6)]:
            start=[reps[i][0],reps[j][-1]]
            code='separate%d%d'%(i,j)
            v,f=cluster(e,small,start,code,opt=0,blend=.3,soft=.022)
            if v and paths(e,f,perms(2),modes=(0,2),retry_rot=False):break
        else:continue
        if row==0:break
if __name__=='__main__':
    e=Scene()
    for x in sys.argv[1:]:globals()[x+'_join'](e)
