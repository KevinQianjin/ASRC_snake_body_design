"""Constrain first-hit rays near the outer lip of the lower CAD panel.

A ray close to parallel with the vertical lip may miss the top face and hit
the lip several mm lower.  For search only, move its intercept inwards from
the actual CAD edge.  The original nine first intersections still decide.
"""
from blend_outer import *
from guards import aw, frame

def profile_from_cad(e):
    # Derive this long outer edge from a real panel triangle. The same plane
    # is shared by all contiguous parts of this boundary.
    tri=e.w.tri
    edge=(tri[:,:,0].max(axis=1)<-205.)&(np.ptp(tri[:,:,2],axis=1)>450.)
    edge &= (np.isclose(tri[:,:,1].max(axis=1),18.5)&np.isclose(tri[:,:,1].min(axis=1),7.))
    v=tri[edge]
    assert len(v)>0
    normal=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    normal*=np.sign(normal[:,0])[:,None]
    id=np.flatnonzero((abs(normal[:,1])<.0001)&(abs(normal[:,0])>.99))
    assert len(id)>0
    j=id[0]
    return normal[j],v[j,0],v[j,:,1].max()

def lip(e,keys,method=0,spare=.12,weight=1.08):
    n,o,floor=profile_from_cad(e)
    pat=aw.GRID*np.r_[0.,e.g.probe.span]+aw.FRONT
    def bias(l,key):
        if key not in keys:return np.zeros((0,l.J.shape[-1])),np.zeros(0),np.zeros(0)
        F=frame(l.P);df=frame(l.J)
        d=F[:,0];dd=df[:,0]
        start=l.P[49]+pat@F.T
        jq=l.J[49]+np.einsum('ij,kjl->ikl',pat,df)
        if method==0:
            t=(floor-start[:,1])/d[1]
            dx=jq+t[:,None,None]*dd
            dx-=np.outer(np.ones(len(pat)),d)[:,:,None]*(dx[:,1]/d[1])[:,None]
        else:
            t=np.full(len(pat),27.82 if method==1 else 24.)
            dx=jq+t[:,None,None]*dd
        h=(start+t[:,None]*d-o)@n - spare
        gr=np.einsum('i,kij->kj',n,dx)
        keep=h<6.
        return gr[keep],h[keep],np.full(keep.sum(),weight)
    return bias

def accept(e,k,q,name):
    flags=[(t,check_static(e,r,t))for t,r in zip(k,q)]
    print('POSES',name,[t for t,ok in flags if not ok],flush=True)
    if not all(v for t,v in flags):return
    f=Z/'atlas'/(name+'_'+short(k)+'.npz')
    store(f,k,q)
    if connect_all(e,f) or cross(e,f,'secured'+f.stem):
        print('AVAILABLE',name,short(k),flush=True)
        return True

def solve_group(e,k,q,name,options=None):
    tests=options or [(0,.11,.77),(1,.01,.77),(0,.011,.15),(1,.004,.19),(2,.01,.18)]
    for i,(mode,spare,guard) in enumerate(tests):
        if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
        e.discovery_bias=lip(e,k,mode,spare)
        try:
            r,pass_,v=refine(e,k,q,steps=34,spread=510.,safety=guard,slow=.0011)
        finally:e.discovery_bias=None
        label=name+'s'+str(i)
        print('EDGE',label,round(v,7),pass_,flush=True)
        if not pass_:store(Z/'atlas'/('x'+label+'_'+short(k)+'.npz'),k,r)
        if accept(e,k,r,label):return True

if __name__=='__main__':
    e=Scene()
    print(profile_from_cad(e))
    for s in sys.argv[1:]:
        k,q=fetch(next((Z/'atlas').glob(s+'_*.npz')))
        solve_group(e,k,q,'rim'+s)
