"""Predict longer rail moves from adjacent optimized poses, then correct to equilibrium."""
from tube_search import *
def accelerate(a,b,u):
    ra=a[0]['base'];rb=b[0]['base']
    w=Rotation.from_matrix(rb@ra.T).as_rotvec()
    drift=Rotation.from_rotvec(u*w).as_matrix()
    B=drift@rb
    assert B[1,0]>.08
    # Extrapolate around the middle of the travel, never the distant
    # outside support point, to avoid spurious lateral motion from rotation.
    x=np.mean([r['root']for r in b],axis=0)
    X=x+u*(x-np.mean([r['root']for r in a],axis=0))
    length=np.array([(1.+u)*r['length']-u*l['length']for l,r in zip(a,b)])
    length+=1020.-max(length)
    rows=[]
    for p,r,t in zip(a,b,length):
        force=np.clip((1.+u)*r['tension']-u*p['tension'],2.50131,25.99869)
        z=(1.+u)*r['z']-u*p['z']
        trial=correction(z,force,B,eps=1.e-10)
        rows.append(state(trial,X+(t-np.mean(length))*B[:,0],t))
    return rows
def quality_test(e,k,poses):
    lim=np.r_[LIM]-[.0013,.001,.00072]
    data=cov(e,k,poses,lim,.00091,.00116,4.,3.2,False)
    return level(data,poses,lim[0],2.5013)
def chase(e,name,x,y,iterations=18,lock=False):
    t0=time.monotonic()
    def load(n):return fetch(next((Z/'atlas').glob(n+'_*.npz')))
    k,p=load(x);targets,q=load(y)
    assert k==targets
    best=quality_test(e,k,q)
    size=1.85
    idle=0
    for it in range(iterations):
        if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
        accepted=False
        for amount in [size,size*.35,0.]:
            try:
                r=accelerate(p,q,amount)
                before=quality_test(e,k,r)
                if before>max(.65,best*50.) and amount>.05:continue
                sub,sol,delta=solve_minimax(e,k,r,lock=lock,time_steps=29 if amount>0. else 40,init=.0009 if amount>0. else .039)
                print('EXTRAPOLATE',it,round(amount,4),round(before,7),round(delta,7),int(sol),round(time.monotonic()-t0,1),flush=True)
                if delta<best-2.e-7 or sol:
                    tag=name+'y'+str(it)
                    f=Z/'atlas'/(('' if sol else 'x')+tag+'_'+short(k)+'.npz')
                    store(f,k,sub)
                    report(e,k,sub)
                    if sol:return connect_all(e,f)
                    p,q=q,sub
                    idle=idle+1 if best-delta<.000007 else 0
                    best=delta;size=min(3.,amount*1.44+.37) if amount>.02 else 2.18
                    accepted=True
                    break
            except (ValueError,AssertionError,np.linalg.LinAlgError) as ex:print('SKIP',it,amount,repr(ex)[:64],flush=True)
        if not accepted or idle>2:break
    return False
if __name__=='__main__':
    e=Scene()
    chase(e,*sys.argv[1:4],iterations=int(sys.argv[4]) if len(sys.argv)>4 else 18,lock=os.getenv("ASRC_FEED_BETWEEN")!='1')
