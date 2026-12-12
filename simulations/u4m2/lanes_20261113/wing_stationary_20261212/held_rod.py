"""Original loaded-rod force, geometry and residual checks on the saved length schedule."""
from segments import *
import hashlib
from active_motion import head_nonlocal_gap
from scipy.linalg import eigvalsh
def check_ref(r,eps=8.e-8,legacy=False,strict=True):
    p=plant().model
    p.orient(r['base'])
    z=r['z'];d=plant()
    lengths=r['rest'].reshape(3,4)/1000.
    # Near a support reversal the reference residual can require additional iterations.
    # Never export a corrected pose with loads from the preceding iterate.
    for j in range(24):
        data=p.evaluate(z,detail=True)[2]
        f=d.ea*np.maximum(0.,data['rope_lengths']+d.free-lengths)/lengths
        g=p.evaluate(z,f)[1]
        res=p.residual(g)
        sol=impulse(z,f,r['base'])
        H=sol.H+sol.C.T@((d.ea/lengths.ravel())[:,None]*sol.C)
        if res<=eps or j==23:break
        z=z+solve(H,-g,assume_a='sym',check_finite=False)
    if res>2.e-7:raise ValueError(('reference residual N m',res))
    tang=eigvalsh(H,subset_by_index=[0,0],check_finite=False)[0]
    K=FixedWinch(p).drive.stability(z,lengths,f) if legacy else tang
    frames=data['frames'];F=frames[::p.sub]
    bend=np.degrees(Rotation.from_matrix(F[:-1].transpose(0,2,1)@F[1:]).magnitude())
    nodes=np.vstack([np.zeros(3),data['points']*1000.+[20.,0.,0.]])
    geo=p.geometry_constraints(z,data)
    body=(np.sqrt(1.+geo[len(z)//4:].min())-1.)*63.
    nose=head_nonlocal_gap(nodes,frames[-1])
    gap=min(body,nose)
    s=dict(r,z=z,tension=f.ravel(),residual=res,bend=bend,nodes=nodes,frames=F,self_gap=gap,K=K,
           tangent_analytical=tang,legacy=bool(legacy),self_rod=body,self_head=nose,geometry=float(np.min(geo)),extension=np.max(np.abs(data['q'][:,3])),
           correction_mm=float(np.max(np.linalg.norm(nodes-r['nodes'],axis=1))),force_delta=float(np.max(np.abs(r['tension']-f.ravel()))))
    if strict:
        assert cap(s),(compact([s]),res, K,gap)
        assert s['geometry']>=-1.e-7 and s['extension']<=.05
        assert s["correction_mm"]<.02 and s['force_delta']<.01,(s['correction_mm'],s['force_delta'])
    return s
def bench():
    ts=[]
    env=Scene()
    for i,p in enumerate(sorted((Z/'cases').glob("*.npz"))[::5]):
        keys,poses=fetch(p)
        j=next(j for j,k in enumerate(keys) if k)
        r=poses[j]
        start=time.perf_counter()
        q=check_ref(r,strict=False)
        b=time.perf_counter()
        x=check_ref(r,legacy=True,strict=False)
        c=time.perf_counter()
        a=(b-start,c-b);ts.append(a)
        print(keys[j],np.round([q['K'],x['K'],x['self_gap'],*a],5),'delta',q['correction_mm'],q['force_delta'],'clear',check_static(env,q,keys[j]),'geom',q['geometry'],flush=True)
    print(np.median(ts,axis=0))
if __name__=='__main__':bench()
