"""Feed and arm continuation on the fixed line of action. No exposure while feeding."""
from inverse import *
from rail import Rim
def key(s):
    return 'A'+s[0]+'-'+s[1:].zfill(3) if s[0]!='A' else s
def tag(k):return k[1]+str(int(k[3:]))
def get_test(s):
    return fetch(Z/'fit'/(s+'.npz')) if ',' in s else ([key(s)],[seed(loaded()[key(s)])])
@lru_cache(None)
def rim(env):
    return Rim(env,64)

def projection(env,r,pp,jac,grad=None,spare=.5,reach=2.,number=25,fast=False):
    """Support of post-start swept spheres at the aperture planes, in an approximating fan."""
    b=r['base'][:,0]
    a=rim(env)
    n=a.normal
    c=-n@b[::2]/b[1]
    h=np.hypot(1.,c)
    if grad is not None:dc=-(n@grad[::2]+c[:,None]*grad[1])/b[1]
    radius=np.r_[np.full(50,37.),np.full(8,5.5)]+spare
    xx=pp[:,::2]@n.T
    heights=np.array([x[0] for x in a.planes])
    lim=np.array([x[1] for x in a.planes])
    bp=pp[:,1,None,None]-heights[None,:,None]
    R=radius[:,None,None]
    gain=bp+R*c/h
    slack=lim[None]-xx[:,None]-np.where(gain>=0,bp*c+R*h,np.sqrt(np.maximum(0.,R*R-bp*bp)))
    slack=np.where(bp+R>0,slack,1000.)
    if fast:return slack.min()
    i,j,k=np.unravel_index(np.argmin(slack.reshape(58,-1),axis=1)+np.arange(58)*slack.shape[1]*slack.shape[2],slack.shape)
    good=np.flatnonzero(slack[i,j,k]<reach)
    if len(good)>number:
        ids=[]
        for v in [good[good<50],good[good>=50]]:
            if not v.size:continue
            least=v[slack[i[v],j[v],k[v]].argmin()]
            ids+=list(np.unique(np.r_[least,v[np.linspace(0,len(v)-1,min(len(v),number if v[-1]<50 else 8)).astype(int)]]))
        good=np.array(ids)
    i,j,k=i[good],j[good],k[good]
    val=slack[i,j,k]
    t=bp[i,j,0]
    cl=gain[i,j,k]
    cy=np.where(cl>0,c[k],-t/np.sqrt(np.maximum(.02,radius[i]**2-t**2)))
    trace=np.c_[n[k,0],cy,n[k,1]]
    A=-np.einsum("ij,ijk->ik",trace,jac[i])
    if grad is not None:A-=dc[k]*np.maximum(0.,cl[:,None])
    return A,val,i
def basic(env,P,J,spare=.25,reach=5.):
    a,x=body(env.G,P,J,spare,reach)
    b,y=probe(env.G,P,J,spare,reach)
    return np.vstack([a,b]),np.r_[x,y]
def straight(env,r,level=0):
    if outward(r)>=r['length']:return False
    a=r
    n=1<<level
    for u in range(n):
        b=plate(r,-outward(r)*(u+1)/n)
        if bridge(env.G,shape(a),shape(b))[0]:return False
        a=b
    return True

def drive(env,r,aim,delta,mode=0,jitter=None,dt=16,spare=.55,loss=26.,feedmax=370.,extra=0,low=2.69,
          settle=.03,depth=1.,bias=0.,bend=0.,toward=0.,push=0.,expand=0.,sharpness=.05,damping=.018):
    l=linear(r,False,aim,extra);p=l.P
    b=r['base'][:,0]
    J=l.J[:,:,:13].copy();J[:,:,-1]=-b
    m=l.B[:,:13].copy();m[:,-1]=0.
    A,h=basic(env,p,J,spare,8.)
    C,q,loc=projection(env,r,p,J,None,spare+1.15,3.,18)
    n=13
    M=[];e=[]
    weight=np.r_[[.012]*25,[.016]*16,[.022]*8,[.025]*9]
    if mode==2:weight*=.5
    M.append((weight[:,None,None]*J).reshape(-1,n));e.append(np.zeros(174))
    M.append(np.diag(np.r_[[sharpness]*12,.012]));e.append(np.r_[(r['tension']-6.)*settle,0.])
    gain=max(.11,depth)
    if mode in (1,3):
        # Encourage a less outboard probe and use the full headroom above a low target.
        xx=np.array([p[53],p[50:].mean(axis=0),p[33],p[49]])
        jj=np.stack([J[53],J[50:].mean(axis=0),J[33],J[49]])
        t=xx.copy()
        t[1,1]=np.clip(95.-t[1,1],0.,65.)+t[1,1]
        t[1,0]-=np.clip(t[1,0],-50.,50.)*(.65 if mode==1 else .18)
        t[2,0]-=.12*t[2,0]
        ww=np.array([0.,.15 if mode==1 else .24,.045,0.])
        M.append((jj*ww[:,None,None]).reshape(-1,n));e.append(((xx-t)*ww[:,None]).ravel())
    if mode==4:
        x=J[[41,49,50,53,54,57]]
        w=p[[41,49,50,53,54,57]]
        h_target=np.c_[-w[:,0],np.maximum(0,110.-w[:,1]),np.zeros(len(w))]
        M.append(x.reshape(-1,n)*.07);e.append(-h_target.ravel()*.07)
    if jitter is not None:
        M.append(np.vstack([J[33],J[49],J[50:].mean(axis=0)])*.16);e.append(-jitter*.16)
    if bend:
        M.append(-m*bend);e.append(bend*(aim[1:]-l.b-6.))
    M.append(np.eye(n)[-1:]*.093*gain);e.append(np.array([-.093*dt*gain*2.3]))
    G=np.vstack([m,A,C])
    rhs=-np.r_[l.b,h,q]
    importance=np.where(loc>=50,.75,1.)*(.06 if mode==3 else .102 if mode==1 else .15)
    V=np.r_[np.full(len(m),loss*1.7),np.full(len(A),loss),importance]
    f=r['tension']
    lo,hi=np.r_[np.maximum(np.minimum(low-f,2.),-6.),max(-dt,-delta-expand)],np.r_[np.minimum(np.maximum(aim[0]-f,-2.),6.),min(dt,feedmax-delta)]
    v=bounded_fit(np.vstack(M),np.concatenate(e),lo,hi,G,rhs,loss=V,damping=damping)
    amp=np.max(np.linalg.norm(J@v,axis=1))
    return l,v,min(1.,dt/(amp+1.e-8)),q.min(initial=5.)

def travel_step(env,l,v,alpha,strict=1,lim=LIM):
    r=l.r
    for factor in [1.,.65,.4,.2,.09,.04,.015]:
        w=alpha*factor
        try:
            s=update(l,np.r_[v[:12],0.,0.,0.],weight=w,rotate=False,feed_delta=-v[-1]*w)
        except (ValueError,np.linalg.LinAlgError):continue
        if not cap(s,lim):continue
        sh=shape(s)
        if bridge(env.G,sh,sh)[0]:continue
        if strict and bridge(env.G,shape(r),sh)[0]:continue
        return s,w
    return None,0.

def escape(env,r,debug=0,steps=55,lim=LIM,dt=16.,history=None,strict=1,mode=0,**opts):
    path=[seed(r)];beg=path[0]
    aim=np.r_[lim]-[.145,.19,.18]
    cool=0;past=[]
    for i in range(steps):
        now=path[-1]
        delta=beg['length']-now['length']
        p=points(now)
        q=projection(env,now,p,None,None,0.,fast=True)
        if debug:
            print(i,"m",mode,"gap",round(q,1),"tip",p[49].round(1),"end",p[54:].mean(axis=0).round(1),"feed",round(delta,1),"bend",now['bend'][-2:].round(2),"spare",distances(env.G,p).round(1),flush=True)
        if history is not None:history.append((q,p[49],delta))
        if (q>-1. or i==0) and straight(env,now):
            path.append(plate(now,-outward(now)))
            return True,path
        if i==steps-1:return False,path
        past.append(q)
        if len(past)>5 and max(past[-4:])-min(past[-5:])<.28:return False,path
        try:
            l,v,a,gap=drive(env,now,aim,delta,mode=mode,dt=dt,**opts)
            s,w=travel_step(env,l,v,a,strict,lim)
        except (ValueError,np.linalg.LinAlgError):s=None
        if s is None:return False,path
        if np.max(np.linalg.norm(points(s)-p,axis=1))<.032:return False,path
        path.append(s)
    return False,path
def desc(s):return np.array([projection(den,r,points(r),None,spare=0.,fast=True) for r in s])
if __name__=="__main__":
    den=Scene()
    for v in sys.argv[1:]:
        t=time.perf_counter()
        q=v.split(':');name=q[0]
        k,r=get_test(name)
        j=int(q[1]) if len(q)>1 else 0
        mode=int(q[2]) if len(q)>2 else 0
        opts=json.loads(os.getenv("OPT","{}"))
        ok,path=escape(den,r[j],int(os.getenv("DEBUG",0)),mode=mode,**opts)
        print('OUT',v,ok,len(path),desc(path[:-1] if ok else path).max().round(3),"in",round(time.perf_counter()-t,2),flush=True)
        store(Z/"entries"/v,[k[j]]*len(path),path)
