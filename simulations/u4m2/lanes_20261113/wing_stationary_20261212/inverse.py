"""Loaded shape continuation for a common, rigidly anchored scan frame."""
from response import *
from scipy.linalg import cho_solve
from guards import optics,body,probe,distances
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional
import traceback,warnings
from scipy.linalg import LinAlgWarning
from scipy import sparse
from scipy.optimize import linprog
from itertools import combinations
from refit_loads import quadratic
warnings.filterwarnings("ignore",category=LinAlgWarning)
EYE=np.eye(3)
EDGE=np.array([[l,h,w] for l in (0.,66.) for h in (-12.,12.) for w in (-16.,16.)])
def points(r):
    p=r["root"]+r["nodes"]@r["base"].T
    B=r['base']@r["frames"][-1]
    return np.vstack([p,p[-1]+EDGE@B.T])
def left(v):
    return np.cross(EYE,v[...,None,:]).swapaxes(-1,-2)

def cuts(F,df,bend,cap,skip=0):
    u=F[::8]
    du=df[::8]
    v=np.swapaxes(u[:-1],1,2)@u[1:]
    r=Rotation.from_matrix(v[-2:]).as_rotvec()
    ang=np.linalg.norm(r,axis=1)
    a=r/ang[:,None]
    n=df.shape[-1]
    m=r.shape[0]
    spin=np.einsum('ijkn,ilk->ijln',du,u)
    omega=spin[:,[2,0,1],[1,2,0]]
    d=np.swapaxes(u[-3:-1],1,2)@(omega[-2:]-omega[-3:-1])
    # Inverse SO(3) left Jacobian of the module rotations.
    h=np.array([xmat(q) for q in r])
    coef=(1.-.5*ang/np.tan(.5*ang))/ang**2
    diff=np.degrees((EYE-.5*h+coef[:,None,None]*(h@h))@d)
    j=np.einsum('ij,ijk->ik',a,diff)
    rg=np.r_[cap]-np.degrees(ang)
    if not skip:return -j,rg
    mat=[-j];g=[rg]
    for i in range(2):
        if rg[i]>skip:continue
        x=np.cross(a[i],EYE[abs(a[i]).argmin()]);x/=np.linalg.norm(x)
        y=np.cross(a[i],x)
        phi=np.arange(8)*np.pi/4
        side=x*np.cos(phi[:,None])+y*np.sin(phi[:,None])
        for rad in [.16,.42,.8]:
            t=np.cos(rad)*a[i]+np.sin(rad)*side
            mat.append(-t@diff[i]);g.append(cap[i]-np.degrees(t@r[i]))
    return np.vstack(mat),np.concatenate(g)
def linear(r,rotate=True,guide=LIM,extra=0):
    z,f,b,x=[r[k] for k in ('z','tension','base','root')]
    sol=impulse(z,f,b)
    A=sol.C.T
    if rotate:A=np.c_[A,sol.G@(b.T@xmat(EYE[1]))*.01]
    D=solve(sol.H,-A,assume_a="sym",check_finite=False)
    dx,df=deriv(sol,D)
    p=points(r);m=D.shape[1]
    local=np.zeros((58,3,m))
    local[2:50]=1000.*dx
    local[50:]=local[49]+np.einsum('ij,kjl->ikl',EDGE,df[-1])
    dy=np.zeros((58,3,m+3))
    dy[:,:,:m]=b@local
    if rotate:dy[:,:,12:15]+=.01*left(p-x)
    dy[:,:,m:]=EYE
    rot=np.zeros((49,3,3,m));rot[1:]=df
    C,c=cuts(sol.F,rot,r["bend"],guide[1:],extra)
    C=np.pad(C,((0,0),(0,3)))
    return SimpleNamespace(r=r,D=D,P=p,J=dy,B=C,b=c,L=sol.L,C=sol.C,H=sol.H)

def update(l,dy,weight=1.,rotate=True,feed_delta=0.,new_length=None,eps=1.e-9):
    t=dy*weight
    r=l.r;f=r['tension']+t[:12]
    b=change(r['base'],t[12:15]) if rotate else r['base']
    x=r['root']+t[-3:]+feed_delta*b[:,0]
    if b[1,0]<=.07:raise ValueError('feed orientation')
    a=correction(r['z']+l.D@t[:-3],f,b,eps=eps)
    return state(a,x,r['length']+feed_delta if new_length is None else new_length)

def check_static(env,r,k=None,lim=LIM):
    if not cap(r,lim):return False
    sh=shape(r)
    if bridge(env.G,sh,sh)[0]:return False
    if k is not None:
        try:optical_proof(env.w,env.g,env.t[k],sh)
        except (AssertionError,ValueError):return False
    return True

def project(q,ix,n):
    out=np.zeros((len(q),n))
    out[:,ix]=q
    return out
def closest_seed(keys):
    init=loaded()
    pts=np.array([points(init[k])[49] for k in keys])
    return keys[np.argmin(np.linalg.norm(pts-pts.mean(axis=0),axis=1))]
def seed(r):
    return state(correction(r['z'],r['tension'],r['base']),r['root'],r['length'])

def compact(sol):
    return np.array([min(min(r['tension']) for r in sol),max(max(r['tension']) for r in sol),
       max(r['bend'][-2] for r in sol),max(r['bend'][-1] for r in sol)])
def view_constraints(env,l,k,spare=0.22,view=.30,reach=6.,hard=2.):
    a,v=body(env.G,l.P,l.J,spare,reach)
    # The upstream shaft has its own smaller radius and can traverse the
    # aperture when the first arm node is inside the bay. Include it in
    # the search, as well as in the independent swept-surface test.
    if hasattr(l,'r') and l.r['root'][1]>-40.:
        r=l.r
        segment=min(r['length'],(r['root'][1]+43.)/r['base'][1,0])
        d=spine(env.G,np.stack([r['root']-segment*r['base'][:,0],r['root']]),25.501+spare+reach)[0]
        if d[0]<25.50001+spare+reach:
            shaft=l.J[0].copy()
            if shaft.shape[1]==18:shaft[:,12:15]-=segment*(1.-d[1])*.01*left(r['base'][:,0])
            a=np.vstack([a,d[2:]@shaft])
            v=np.r_[v,d[0]-25.50001-spare]
    b,w=probe(env.G,l.P,l.J,spare,reach)
    # A seed search may use continuation on its objective only. The CAD
    # intersections, static acceptance and final replay always use the real targets.
    c,u=optics(getattr(env,'seed_window',env.w),env.g,env.t[k],l.P,l.J,view,7.)
    c0=l.P[50:,1]
    above=c0.min()-5.-spare
    x=np.vstack([l.B,a,b,c,l.J[50+c0.argmin(),1]])
    y=np.r_[l.b,v,w,u,above]
    penalty=np.r_[np.full(len(l.b),hard),np.full(len(v)+len(w),1.),np.full(len(u),.82),1.]
    score=np.array([l.b.min(),v.min(initial=10.),w.min(initial=10.),u.min(initial=10.),above])
    return x,y,penalty,score

def bundle(env,keys,start=None,steps=24,debug=0,lim=LIM,force=.12,low=2.69,spare=.23,view=.28,
           change_pose=True,regular=.09,soft=.055,trust=18.,angle=.13,tilt=.13,pressure=0.,
           objective=None,anchor=None,history=None,extrapolate=0.,stop_after=3,extra=0,hard=2.4,smooth=.015):
    """Simultaneously fit one common translation/rotation and a force vector per exposure."""
    t0=time.monotonic()
    n=len(keys)
    if isinstance(start,str) or start is None:start=loaded()[start or closest_seed(keys)]
    if isinstance(start,dict):
        first=seed(start)
        poses=[first]*n
    else:
        poses=[seed(r) for r in start]
        assert len(poses)==n
    for r in poses:assert np.linalg.norm(r['base']-poses[0]['base'])+np.linalg.norm(r['root']-poses[0]['root'])<1.e-6
    prior=[points(r) for r in poses]
    b0=poses[0]['base'];x0=poses[0]['root']
    force0=np.array([r['tension'] for r in poses])
    X=np.array([env.t[key]['center_mm'] for key in keys])
    for j in range(n):
        V=prior[j]
        p=V[49]+frame(V)[:,0]*84.
        prior[j]=V+(X[j]-p)*np.r_[np.linspace(0.,1.,50),np.ones(8)][:,None]
    aim=np.asarray(lim)-np.array([force,angle,angle*.76])
    N=n*12+6
    score=1.e12;best=None;good=None;bg=1.e12;bad=0;last=0;since=0;restart=0
    start_pos=poses
    for i in range(steps):
        M=[];e=[];G=[];g=[];loss=[];loc=[];cost=0.;marg=[];scores=[];sl=[];opt=[]
        b=poses[0]['base'];x=poses[0]['root']
        dB=Rotation.from_matrix(b@b0.T).as_rotvec()*100
        w=np.r_[[tilt]*3,[.027]*3]
        M.append(np.pad(np.diag(w),((0,0),(N-6,0))))
        e.append(w*np.r_[dB,x-x0])
        f=np.array([r['tension'] for r in poses])
        for j,(key,r) in enumerate(zip(keys,poses)):
            l=linear(r,True,aim,extra)
            ix=np.r_[np.arange(j*12,(j+1)*12),np.arange(N-6,N)]
            A,h,q,m=view_constraints(env,l,key,spare,view,max(2.,min(15.,trust/2)),hard)
            G.append(project(A,ix,N));g.append(h);loss.append(q);marg.append(m)
            weight=np.r_[[.004]*8,[.011]*17,[.014]*16,[.023]*8,[soft]*9]
            M.append(project((l.J*weight[:,None,None]).reshape(-1,18),ix,N))
            e.append(((l.P-prior[j])*weight[:,None]).ravel())
            M.append(project(np.diag([regular]*12),ix[:12],N));e.append((f[j]-force0[j])*regular)
            if pressure:
                hi=(f[j]>lim[0]-3.5)
                if hi.any():
                    M.append(project(np.eye(12)[hi]*pressure,ix[:12],N))
                    e.append(pressure*(f[j,hi]-(lim[0]-4.)))
            if smooth:
                a=project(l.J[49],ix,N)
                if j:
                    M.append((a-pa)*smooth);e.append(smooth*(l.P[49]-pp-X[j]+X[j-1]))
                pa=a;pp=l.P[49]
            if objective:
                for c,v in objective(l,j,i):
                    M.append(project(c,ix,N));e.append(v)
            loc.append((l,ix))
        e=np.concatenate(e)
        M=np.vstack(M)
        g=np.concatenate(g);G=np.vstack(G);loss=np.concatenate(loss)
        violation=loss*np.maximum(0.,-g)
        value=np.linalg.norm(violation)
        reg=np.linalg.norm(e)
        err=np.min(marg,axis=0)
        worst=max(2.5-f.min(),f.max()-lim[0],*(compact(poses)[2:]-lim[1:]))
        feas=(worst<=0 and min(err[1:3])+spare>0. and err[3]+view>=-.0005 and err[4]+spare>0.)
        if debug:print('fit',i,'q',round(value,4),round(reg,3),'slack',err.round(3),'actual',compact(poses).round(3),'t',round(time.monotonic()-t0,2),flush=True)
        if history is not None:history.append((i,value,err,poses))
        quality=reg+300.*(value+max(worst,0.)*5)
        if quality<score:
            best=poses;score=quality;bad=0
        else:bad+=1
        if feas and (good is None or quality<bg):
            if all(check_static(env,r,k,lim) for r,k in zip(poses,keys)):
                bg=quality;good=poses
                if value<.008 and i>=1:break
        if good is not None:
            since+=1
            if since>=stop_after:break
        if i==steps-1 or bad>6:break
        factor=min(1.,max(.13,.55**bad))
        radii=np.r_[[5.8*factor]*3,[trust*1.6*factor]*3] if change_pose else np.zeros(6)
        lo=np.r_[np.maximum(np.minimum(low-f,5.),-7.*factor).ravel(),-radii]
        hi=np.r_[np.minimum(np.maximum(aim[0]-f,-5.),7.*factor).ravel(),radii]
        if not change_pose:lo[-6:]=-1.e-10;hi[-6:]=1.e-10
        try:
            dy=bounded_fit(M,e,lo,hi,G,-g,loss=loss*22.,damping=.019)
        except ValueError:break
        if not change_pose:dy[-6:]=0.
        if np.linalg.norm(dy)<1.e-5:break
        norm=max(np.linalg.norm(l.J@dy[ix],axis=1).max() for l,ix in loc)
        a0=min(1.,trust*factor/(norm+1.e-10))
        for rate in (a0,.54*a0,.22*a0,.10*a0,.04*a0):
            try:
                newer=[update(l,dy[ix],rate) for l,ix in loc]
                if np.max([np.linalg.norm(new["z"]-old["z"]) for new,old in zip(newer,poses)])>1.1:continue
                break
            except (ValueError,np.linalg.LinAlgError):pass
        else:break
        poses=newer
    return good,best,score

def store(root,keys,rows):
    def idstr(k):return '.'.join(k)
    assert len(rows)==len(keys)
    label=idstr(keys)
    np.savez_compressed(root,**batch(rows,label),keys=np.array(keys))
def fetch(file):
    d=dict(np.load(file))
    return list(map(str,d['keys'])),[get(d,i) for i in range(len(d['z']))]
def sample():
    env=Scene()
    for s in sys.argv[1:]:
        ids=s.split(',')
        keys=['A'+k[0]+'-'+k[1:].zfill(3) for k in ids]
        print("START",keys)
        try:
            sol,b,score=bundle(env,keys,debug=1)
            print("RESULT",keys,bool(sol),round(score,2),compact(sol or b).round(3),flush=True)
            if sol:store(Z/'fit'/s,keys,sol)
        except Exception:traceback.print_exc()
if __name__=='__main__':sample()
