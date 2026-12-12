"""Adaptive stationary-frame passage between loaded states. Keep the frame fixed."""
from segments import *
from trials import short
def interpolate(a,b,t):
    try:return interior(a,b,t)
    except (ValueError,np.linalg.LinAlgError):
        z,f,x,L=[(1-t)*a[k]+t*b[k] for k in ('z','tension','root','length')]
        return state(correction(z,f,a['base']),x,L)
def refine(env,r,spare=.9,margins=(.16,.22,.18),steps=10,lead=None,move=0.,bias=None,ld=1.,debug=False):
    """Find a nearby collision-free shape without moving the rail or the root."""
    aim=np.r_[LIM]-margins
    q=r
    best=None;score=1.e6;nt=0
    low=2.5+margins[0]
    p0=points(r);f0=r['tension']
    a0=p0 if lead is None else lead
    for i in range(steps):
        l=linear(q,False,aim)
        A,h=basic(env,l.P,l.J,spare,max(5.,1.+spare))
        g=np.r_[l.b,h]
        G=np.vstack([l.B,A])[:,:12]
        f=q['tension']
        w=np.r_[np.full(len(l.b),2.5),np.ones(len(A))]
        error=np.linalg.norm(w*np.minimum(0.,g))
        over=np.max(np.r_[low-f,f-aim[0],0.])
        if debug:print('   refine',i,np.round([error,over,*distances(env.G,l.P)],3),compact([q]).round(2))
        if error+over<score and check_static(env,q):
            best=q;score=error+over
            if score<.025 or i>4 and score<.12:break
        if i==steps-1:break
        # Original travel preference. Prefer moving the end of the instrument over the spine.
        weight=np.r_[[.009]*33,[.024]*16,[.04]*9]*ld
        M=[(l.J[:,:,:12]*weight[:,None,None]).reshape(-1,12),np.eye(12)*.11]
        e=[((l.P-a0)*weight[:,None]).ravel(),(f-f0)*.11]
        if bias is not None:
            M.append(l.J[50:,:,:12].mean(axis=0)*.28)
            e.append((l.P[50:].mean(axis=0)-bias)*.28)
        try:v=bounded_fit(np.vstack(M),np.concatenate(e),np.maximum(np.minimum(low-f,3.),-4.),np.minimum(np.maximum(aim[0]-f,-3.),4.),G,-g,loss=12.*w,damping=.034)
        except ValueError:break
        length=np.max(np.linalg.norm(l.J[:,:,:12]@v,axis=1))
        if np.linalg.norm(v)<1.e-5:break
        t=min(1.,15./(length+1.e-7))
        for factor in [1.,.56,.24,.1]:
            try:q=update(l,np.r_[v,np.zeros(3)],weight=t*factor,rotate=False)
            except (ValueError,np.linalg.LinAlgError):continue
            break
        else:break
    return best

def fastcheck(env,a,b,grid=4,free=False,partial=False,calc=False,margin=5.):
    """Both command chord and piecewise loaded-intermediate envelopes must clear."""
    try:
        p,q=shape(a),shape(b)
        code=bridge(env.G,p,q,margin)[0]
        if code and not partial:return False,code,None
        if np.max(np.abs(a['z']-b['z']))<1.e-10 and not free:return not code,code,[]
        u=p;out=[]
        for i in range(1,grid):
            s=interior(a,b,i/grid,free)
            if not cap(s):return False,'limits',s
            v=shape(s)
            c=bridge(env.G,u,v,margin)[0]
            if c:return False,c,s
            u=v
            out.append(s)
        c=bridge(env.G,u,q,margin)[0]
        if c or code:return False,c or code,None
        return True,None,out
    except (ValueError,np.linalg.LinAlgError):return False,"balance",None

def link(env,a,b,level=0,maxlevel=5,grid=4,spare=1.1,debug=0,bank=None,**opts):
    ok,code,m=fastcheck(env,a,b,grid=grid)
    if debug:print('  '*level,'link',int(ok),code,'at',round(link_time(a,b),3))
    if ok:return [a,b]
    if level>=maxlevel:return None
    if bank is not None:
        bank[0]-=1
        if bank[0]<0:return None
    try:s=interpolate(a,b,.5)
    except (ValueError,np.linalg.LinAlgError):return None
    cur=spare*.7**level
    if not check_static(env,s) or (code=='limits' or distances(env.G,points(s)).min()<cur*.76):
        new=refine(env,s,spare=cur,**opts)
        if new is None:return None
        s=new
    opts.update(maxlevel=maxlevel,grid=grid,spare=spare,debug=debug,bank=bank)
    f=link(env,a,s,level+1,**opts)
    if f:
        g=link(env,s,b,level+1,**opts)
        if g:return f[:-1]+g
    return None
def duration(q):
    return sum(link_time(a,b) for a,b in pairwise(q))
def through(env,seq,debug=0,grid=4,maxlevel=5,limit=10,**opts):
    path=[seq[0]]
    for i,(x,y) in enumerate(pairwise(seq)):
        h=link(env,x,y,debug=debug,grid=grid,maxlevel=maxlevel,bank=[limit],**opts)
        if not h:
            if debug:print("no link",i)
            return None
        path+=h[1:]
    return path
def escape_search(env,r,modes=None,debug=0,grid=4,steps=36,lite=0):
    if modes is None:
        modes=([dict(mode=3,dt=20.),dict(mode=0,dt=15.),dict(mode=1,dt=20.,expand=15.),dict(mode=0,dt=13.,depth=2.,sharpness=.09)] if r['bend'][-2]>75. else [dict(mode=0,dt=23.),dict(mode=2,dt=15.,depth=1.8),dict(mode=3,dt=17.)])
    for opts in modes[:lite or None]:
        try:
            ok,q=escape(env,r,steps=steps,**opts)
            if debug:print('egress',opts,ok,len(q),flush=True)
            if not ok:continue
            w=through(env,q,debug=debug>=2,grid=grid)
            if w:return w
        except (ValueError,np.linalg.LinAlgError):continue
    return None
def savepath(dest,keys,seq,views):
    labels=['']*len(seq)
    for k,r in zip(keys,views):
        idx=next(i for i,s in enumerate(seq) if r is s or (abs(r['length']-s['length'])<1.e-7 and np.max(abs(r['tension']-s['tension']))<1.e-6))
        assert not labels[idx]
        labels[idx]=k
    assert sum(map(bool,labels))==len(keys)
    store(dest,labels,seq)
def evaluate(env,path,debug=0,grid=4,trycount=1,joins=True,saveas=Z/"cases"):
    start=time.perf_counter()
    keys,x=fetch(path)
    print("BEGIN",path.stem,flush=True)
    p=[x[0]];missing=[]
    for i,(a,b) in enumerate(pairwise(x)):
        h=through(env,[a,b],debug=debug>=2,grid=grid)
        if h:p+=h[1:]
        else:missing.append(i);p+=[b]
    if not missing:
        savepath(Z/'stand'/path.stem,keys,p,x)
    print('JOIN',path.stem,'fails',missing,'n',len(p),'s',round(duration(p),2),flush=True)
    if missing and joins:return
    outs={}
    for j in list(dict.fromkeys([0,len(x)-1])):
        w=escape_search(env,x[j],debug=debug,grid=grid,lite=trycount)
        if w:outs[j]=w;store(Z/'bench'/(path.stem+'_'+str(j)),[keys[j]]+['']*(len(w)-1),w)
        print("EXIT",j,len(w) if w else 0,round(duration(w),2) if w else '-',flush=True)
    if outs and not missing:
        n=len(x)-1
        a=outs.get(0) or p[:-1]+outs[n]
        b=outs.get(n) or p[:0:-1]+outs[0]
        route=a[::-1][:-1]+p+b[1:]
        # Mark only exposures on the scan, never the repeated poses of the return.
        mark=['']*(len(a)-1)+fetch(Z/'stand'/path.name)[0]+['']*(len(b)-1)
        store(saveas/path.stem,mark,route)
        print('ROUTE',path.stem,len(keys),len(route),round(duration(route),2),'time',round(time.perf_counter()-start,2),flush=True)
    else:print('FAILED',path.stem,round(time.perf_counter()-start,2),flush=True)
if __name__=="__main__":
    env=Scene()
    import glob
    for g in sys.argv[1:]:
        for name in sorted(glob.glob(str(Z/g))):
            p=Path(name)
            if (Z/'cases'/p.name).exists():continue
            try:evaluate(env,p,debug=int(os.getenv('DEBUG',0)),trycount=int(os.getenv('COUNT',1)))
            except Exception:traceback.print_exc()
