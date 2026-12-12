"""Refine a fixed mount with continuous rotations and an inequality constrained SQP.

Search-only active-set cuts are rebuilt after each batch. Every retained trial is
rechecked with the complete nonlinear distance and ray budget, including the
constraints temporarily outside the active set.
"""
from pivot import *
from scipy.optimize import minimize
def jacrot(w):
    n=np.linalg.norm(w)
    if n<.00003:return EYE+.5*xmat(w)+xmat(w)@xmat(w)/6.
    return EYE+xmat(w)*((1.-np.cos(n))/n**2)+(xmat(w)@xmat(w))*((n-np.sin(n))/n**3)
def limits(e,k,l,buffer=.00031):
    J=l.J;P=l.P;r=l.r
    d=spine(e.G,P[:50],50.)
    u=d[:,1,None,None]
    grad=np.einsum('ij,ijk->ik',d[:,2:],(1-u)*J[:49]+u*J[1:50])
    arm=d[:,0]-37.-buffer
    cap=4.
    box_d=box(e.G,P,5.50001+cap)
    if len(box_d):
        row=box_d[box_d[:,0].argmin()]
        from guards import spin_jac
        jb=row[1:]@np.vstack([J[50:].mean(axis=0),spin_jac(frame(P),frame(J))])
        hb=row[0]-5.50001-buffer
    else:
        jb=np.zeros(18);hb=cap-buffer
    go,ho=optics(e.w,e.g,e.t[k],P,J,buffer,1.e7)
    # In these searches the shaft lies wholly below the underside.
    # Keep a root-height guard to avoid leaving that domain during the SQP.
    return np.vstack([l.B,grad,jb,go,-J[0,1]]),np.r_[l.b,arm,hb,ho,-40.-r['root'][1]]
def sqp(e,k,q,iterations=50,phase=.00042,scale=1.,window=1.2,motion=1.,trace=0,mu=.000011):
    q=[seed(r) for r in q]
    m=len(k);n=13*m+6
    b=q[0]['base'];x=np.mean([r['root']for r in q],axis=0)
    ell=np.array([r['length']for r in q])
    t=ell-ell.mean()
    assert np.max(np.linalg.norm(np.array([r['root']for r in q])-x-t[:,None]*b[:,0],axis=1))<1.e-5
    assert max(r['root'][1] for r in q)<-40.
    f=np.array([r['tension']for r in q])
    idx=[np.r_[np.arange(12*i,12*i+12),np.arange(n-6,n)]for i in range(m)]
    aim=np.array(LIM)-phase*np.array([1.35,.90,.70])
    low=2.5+phase*1.35
    lo=np.r_[np.maximum(-5.*motion,(low-f).ravel()),np.full(m,-18.*motion),np.full(3,-5.7*motion),np.full(3,-28.*motion),-.003]
    hi=np.r_[np.minimum(5.*motion,(aim[0]-f).ravel()),np.full(m,18.*motion),np.full(3,5.7*motion),np.full(3,28.*motion),30.]
    rescale=np.r_[np.full(12*m,1.),np.full(m,5.),np.full(3,1.3),np.full(3,6.),.02]*scale
    z0=[r['z'].copy() for r in q]
    cached={}
    calls=0;best=1.e6;bestq=q
    active=[]
    csrc=[]
    for i,r in enumerate(q):
        l=linear(r,True,aim)
        D,h=limits(e,k[i],l,phase)
        a=np.flatnonzero(h<window)
        if len(h)-1 not in a:a=np.r_[a,len(h)-1]
        active.append(a);csrc.append(l)
    def calc(u):
        nonlocal cached,calls,best,bestq
        if cached and np.array_equal(cached['u'],u):return cached
        calls+=1
        v=u*rescale
        delta=v[:-1]
        w=.01*delta[-6:-3];bnew=Rotation.from_rotvec(w).as_matrix()@b
        rj=jacrot(w)
        X=x+delta[-3:]
        j_all=[];values=[];rows=[]
        try:
            for i,r in enumerate(q):
                dy=delta[idx[i]]
                force=f[i]+dy[:12]
                fd=delta[12*m+i]
                length=t[i]+fd
                y=X+length*bnew[:,0]
                # A tangent predictor is only a seed; all forces and poses are re-equilibrated.
                a=correction(z0[i]+csrc[i].D@dy[:15],force,bnew,eps=2.e-11,iterations=14)
                p=state(a,y,ell[i]+fd);rows.append(p)
                l=linear(p,True,aim);J,h=limits(e,k[i],l,phase)
                ii=active[i];M=map_pose(J[ii],idx[i],n,12*m+i,length,bnew,True)
                M[:,-6:-3]=M[:,-6:-3]@rj
                wgt=np.where(ii<2,3.2,np.where((ii>=52)&(ii<len(h)-1),.82,1.))
                j_all.append(np.c_[M*wgt[:,None],np.ones(len(ii))])
                values.append(h[ii]*wgt)
            vv=np.concatenate(values);G=np.vstack(j_all)*rescale[None]
            gap=-min(vv)
            if gap<best+.00005 and bnew[1,0]>.07:
                full=level(cov(e,k,rows,aim,phase,phase,4.,3.2,False),rows,aim[0],low)
                if full<best:
                    best=full;bestq=rows
                    if trace and (calls<7 or calls%10==0):print('trial',calls,round(best,8),round(np.linalg.norm(delta),3),flush=True)
            cached=dict(u=u.copy(),y=vv+v[-1],G=G,label=gap,r=rows)
        except (np.linalg.LinAlgError,ValueError,AssertionError,FloatingPointError):
            if not cached:raise
            return dict(u=u,y=np.full_like(cached['y'],-500.),G=cached['G'],label=500.,r=None)
        return cached
    zero=np.zeros(n+1);before=calc(zero)['label']
    actual=np.clip(zero,lo/rescale,hi/rescale)
    actual[-1]=np.clip((before+1.e-4)/rescale[-1],0.,hi[-1]/rescale[-1])
    def objective(u):return u[-1]+mu*(u[:-1]@u[:-1])
    def gradient(u):return np.r_[2.*mu*u[:-1],1.]
    def cons(u):return calc(u)['y']*25.
    def dc(u):return calc(u)['G']*25.
    ans=minimize(objective,actual,jac=gradient,method='SLSQP',bounds=list(zip(lo/rescale,hi/rescale)),constraints=dict(type='ineq',fun=cons,jac=dc),options=dict(maxiter=iterations,ftol=4.e-10))
    fix=lambda t:dict(t,length=t['length']+1020.-max(v['length'] for v in bestq))
    ok=all(check_static(e,r,t) for r,t in zip(bestq,k))
    print('SQP',len(k),ans.status,ans.nit,calls,'from',round(before,8),'to',round(best,8),round(float(ans.x[-1]*rescale[-1]),8),ok,flush=True)
    return [fix(t)for t in bestq],ok,best
def runopt(e,pat,name,rounds=6,direct=False):
    src=max((Z/'atlas').glob(pat+'_*.npz'),key=lambda f:f.stat().st_mtime)
    k,q=fetch(src)
    t0=time.monotonic()
    best=1.e4
    for i in range(rounds):
        pp=.00038 if i<3 else .000082
        start=q
        if not direct and len(k)==10 and i<2:
            sub=[0,2,3,6,9];sk=[k[j]for j in sub]
            sol,fine,z=sqp(e,sk,[q[j]for j in sub],iterations=66,phase=pp,motion=1.,window=2.1,mu=.0000009,trace=i==0)
            print('critical',z,round(time.monotonic()-t0,1),flush=True)
            b=sol[0]['base'];D=sol[0]['root'];h=sol[0]['length'];p=[]
            for j,v in enumerate(q):
                if j in sub:p.append(sol[sub.index(j)]);continue
                r=v['length']-q[0]['length']
                p.append(state(correction(v['z'],v['tension'],b),D+r*b[:,0],h+r))
            q=p
        sol,fine,z=sqp(e,k,q,iterations=46,phase=pp,scale=[1.,.63,1.33][i%3],window=.74 if i%2==0 else 2.,motion=.8,mu=.0000013)
        print('batch',name,i,z,round(time.monotonic()-t0,1),flush=True)
        ext=('' if fine else 'x')+name+str(i)
        dest=Z/'atlas'/(ext+'_'+short(k)+'.npz')
        store(dest,k,sol)
        if fine:return connect_all(e,dest)
        if best<z-1.e-6:q=start
        else:q=sol;best=z
        if i>2 and z>.055:break
    return False
if __name__=='__main__':
    e=Scene()
    for s in sys.argv[1:]:
        try:
            if runopt(e,s,'dense'+s[:12],direct=False):break
        except (AssertionError,ValueError,np.linalg.LinAlgError):traceback.print_exc()
