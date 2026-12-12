"""Fast analytic tangent used for candidate discovery. Separate solver for acceptance."""
from anchored import *
import ctypes as ct,subprocess
from shared_bore import wall_grid
from scipy.linalg import solve,cho_factor,cho_solve
from types import SimpleNamespace
from guards import frame
P=ct.c_void_p
def ptr(v):return None if v is None else v.ctypes.data

@lru_cache(None)
def plant():
    Z.mkdir(parents=True,exist_ok=True)
    file=Z/"response.so"
    if not file.is_file() or file.stat().st_mtime<(F/'response.cpp').stat().st_mtime:
        scratch=Z/f"response_{os.getpid()}.so"
        subprocess.run(['g++','-O3','-std=c++17','-shared','-fPIC','-ffp-contract=off',str(F/'response.cpp'),'-o',str(scratch)],check=True)
        scratch.replace(file)
    p=InspectionPlant(HEAD_COM_MM)
    lib=ct.CDLL(str(file))
    lib.initialize.argtypes=[P]*6+[ct.c_double]*3+[ct.c_int,P,P]
    lib.response.argtypes=[P]*10
    lib.linear.argtypes=[P,ct.c_int,P,P,P]
    lib.linear.restype=None
    assert len(p.scale)==192 and p.sub==8 and p.guide_cells==2
    assert p.payload==.5 and abs(p.center_mm-28.)<1.e-9 and len(p.planar.u)==4
    assert np.all(p.routes==np.array([[1]*4+[0]*2,[1]*5+[0],[1]*6]))
    left,right=[wall_grid(a,p.step) for a in p.profiles]
    x=np.r_[-left[0][:0:-1],right[0]]*.001
    r=np.r_[left[1][:0:-1],right[1]]*.001
    arrays=list(map(dbl,[p.scale,p.mass,p.offsets3,p.planar.u,p.planar.w,p.bellmouth_profiles]))
    assert lib.initialize(*map(ptr,arrays),p.l,p.payload,p.center_mm*.001,len(x),ptr(x),ptr(r))==0
    fw=FixedWinch(p).drive
    return SimpleNamespace(model=p,lib=lib,ea=fw.ea,free=fw.free)
def impulse(z,f,b,tangent=True):
    db=plant()
    z,f,up=dbl(z),dbl(f),dbl(b[1])
    assert z.shape==(192,) and f.size==12
    g=np.empty(192);H=np.empty((192,192)) if tangent else None
    dy=np.empty((12,192));L=np.empty(12);G=np.empty((192,3));x=np.empty((49,3));frames=np.empty((49,3,3))
    rc=db.lib.response(*map(ptr,[z,f,up,g,H,dy,L,G,x,frames]))
    if rc or not np.isfinite(g).all():raise ValueError("span response")
    return SimpleNamespace(z=z,f=f.ravel(),base=b,g=g,H=H,C=dy,L=L,G=G,x=x,F=frames)
def xmat(q):
    a,b,c=q
    return np.array([[0.,-c,b],[c,0.,-a],[-b,a,0.]])
def state(sol,root,length=1020.):
    p=plant()
    F=sol.F[::8];bends=np.degrees(Rotation.from_matrix(F[:-1].transpose(0,2,1)@F[1:]).magnitude())
    return dict(z=sol.z,base=sol.base,root=np.array(root),length=float(length),tension=sol.f,
            bend=bends,frames=F,nodes=np.vstack([np.zeros(3),sol.x*1000.+[20,0,0]]),
            residual=p.model.residual(sol.g),rest=1000.*(sol.L+p.free)/(1+sol.f/p.ea))
def deriv(sol,U):
    p=plant();u=dbl(U);n=u.shape[1]
    assert u.shape[0]==192
    X=np.empty((48,3,n));F=np.empty((48,3,3,n))
    p.lib.linear(ptr(u),n,ptr(X),ptr(F),ptr(sol.F))
    return X,F
def correction(z,f,b,iterations=11,eps=1.e-10,winch=None):
    # Solve in absolute cable force, or continue under prescribed unstrained lengths.
    p=plant()
    if winch is not None:
        winch=dbl(winch).ravel()*.001
    for k in range(iterations):
        r=impulse(z,f,b)
        if winch is not None:
            tensions=p.ea*np.maximum(0.,r.L+p.free-winch)/winch
            r.g+=r.C.T@(tensions-r.f)
            r.f=f=tensions
        err=np.max(np.abs(r.g*p.model.scale))
        if err<eps:return r
        if err>8. or k==iterations-1:break
        h=r.H if winch is None else r.H+r.C.T@((p.ea*(f>1.e-7)/winch)[:,None]*r.C)
        step=solve(h,-r.g,assume_a='sym',check_finite=False)
        a=np.max(np.abs(step/p.model.scale))
        if a>.25:raise ValueError(('step outside basin',a))
        z=z+step
    raise ValueError(('root solver',err,k))

def true_fit(r,eps=1.e-7):
    # Restore the reference model at force control. Never clip an evaluated tension.
    p=plant().model;b=r['base'];z=r['z'];f=r['tension'];p.orient(b)
    for j in range(6):
        g=p.evaluate(z,f.reshape(3,4))[1]
        if p.residual(g)<=eps:
            return dict(rebuild(p,z,f,b,r['root']),base=b,length=r['length'])
        h=impulse(z,f,b).H
        z=z+solve(h,-g,assume_a='sym')
    h=p.hessian(z,f.reshape(3,4))
    x=correct(p,z,f,h)
    if x is None:raise ValueError("reference correction")
    return dict(rebuild(p,x,f,b,r['root']),base=b,length=r['length'])

def tests():
    db=plant();p=db.model
    res=[]
    for i,(key,r) in enumerate(loaded().items()):
        if i%9 and key not in ['A1-048','A1-080','A1-002','A3-012']:continue
        p.orient(r['base']);z=r['z'];T=r['tension'];b=r["base"]
        sol=impulse(z,T,b);x=state(sol,r['root'])
        ref=p.evaluate(z,T.reshape(3,4),detail=True)
        dh=0.
        C=p.control_jacobian(z)
        if i%36==0:
            dh=np.max(abs(p.hessian(z,T.reshape(3,4))-sol.H))
        rng=np.random.default_rng(757+i)
        U=rng.standard_normal((192,4))
        X,R=deriv(sol,U)
        d=1.e-6
        dif=[]
        for j in range(4):
            a=impulse(z+d*U[:,j],T,b);b1=impulse(z-d*U[:,j],T,b)
            dif.append([max(abs((a.g-b1.g)/2/d-sol.H@U[:,j])),max(abs((a.L-b1.L)/2/d-sol.C@U[:,j])),
                       np.max(abs((a.x-b1.x)[1:]/2/d-X[:,:,j])),np.max(abs((a.F-b1.F)[1:]/2/d-R[:,:,:,j]))])
        errors=np.max(dif,axis=0)
        rr=state(correction(z,T,b),r['root'])
        refz=true_fit(rr)
        item=dict(id=key,ref_grad=float(max(abs(sol.g-ref[1]))),ref_H=dh,ref_C=np.max(abs(C-sol.C)),
             ref_Lmm=np.max(abs(ref[2]['rope_lengths'].ravel()-sol.L))*1000.,ref_node_mm=np.max(abs(x['nodes']-r['nodes'])),
             tangent_fd=errors[0],rope_fd=errors[1],node_fd=errors[2],frame_fd=errors[3],
             ref_reconstructed_mm=np.max(abs(refz['nodes']-r['nodes'])),ref_residual=refz['residual'])
        print(key,'errors',["%.2g"%y for y in list(item.values())[1:]],flush=True)
        res.append(item)
    t=time.perf_counter()
    for j in range(500):impulse(z,T,b)
    print("ms",2*(time.perf_counter()-t))
    csvout(OUT/'solver_checks.csv',res)
if __name__=='__main__':tests()
