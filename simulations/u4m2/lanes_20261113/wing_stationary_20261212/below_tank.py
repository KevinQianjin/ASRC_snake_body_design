"""Unlatch and position a new rail only when the complete robot is below the tank."""
from station_order import *
from validate_locked import *
from exterior import slide_height
from corridor import fastcheck
def match_length(z,f,B,x,L,rest):
    return state(correction(z,f,B,winch=rest,iterations=24),x,L)
def adjust_command(r,target=None,need=0,soft=0.):
    B=r['base']
    if target is None:target=r['rest']
    aim=np.r_[25.26,97.28,23.4]
    for k in range(14):
        T=r['tension'];z=r['z'];cmd=r['rest']
        if cap(r) and (k>=5 or min(T)>2.90 and max(T)<25.71 and np.max(r['bend'][-2:]-aim[1:])<.45):return r
        s=impulse(z,T,B);p=plant()
        kappa=1000.*p.ea/cmd
        K=s.H+s.C.T@(kappa[:,None]*s.C)
        D=solve(K,-s.C.T,assume_a='sym',check_finite=False)
        jac=EYE12+kappa[:,None]*(s.C@D)
        dx,df=deriv(s,D)
        A,g=cuts(s.F,np.concatenate([np.zeros((1,3,3,12)),df]),r['bend'],aim[1:],extra_angle)
        G=np.vstack([jac,-jac,A])
        h=np.r_[3.41-T,T-aim[0],-g]
        c=np.r_[np.ones(24),np.full(len(A),2.3)]
        J=-cmd/(T+p.ea)
        W=np.vstack([np.diag(J),jac*.14])
        v=np.r_[cmd-target,np.zeros(12)]
        try:step=bounded_fit(W,v,-np.full(12,80.),np.full(12,80.),G,h,loss=24.*c,damping=.015)
        except ValueError:
            if cap(r):return r
            raise
        if np.linalg.norm(step)<1.e-5:break
        for u in [1.,.6,.3,.12,.04]:
            try:
                r=match_length(z+D@(step*u),np.maximum(.0,T+jac@(step*u)),B,r['root'],r['length'],cmd+J*step*u)
                break
            except (ValueError,np.linalg.LinAlgError):continue
        else:break
    if not cap(r):raise ValueError(('load envelope',compact([r])))
    return r
EYE12=np.eye(12)
extra_angle=10.
def mixed(a,b,t):
    mix=lambda k:(1.-t)*a[k]+t*b[k]
    B,L=frame_rule(a,b)[0](t)
    target=mix('rest');x=mix('root')
    try:
        q=match_length(mix('z'),mix("tension"),B,x,L,target)
    except (ValueError,np.linalg.LinAlgError):
        try:
            s=correction(mix('z'),mix('tension'),B,iterations=20);q=state(s,x,L)
        except (ValueError,np.linalg.LinAlgError):
            # Keep the tilted actuator command and continue from the nearer side.
            aa=a if t<=.5 else b
            zz=aa['z'];ff=aa['tension'];up=aa['base']
            for u in np.arange(1,9)/8.:
                R=Rotation.from_rotvec(Rotation.from_matrix(B@up.T).as_rotvec()*u).as_matrix()@up
                nxt=match_length(zz,ff,R,x,L,aa['rest']*(1-u)+target*u)
                zz=nxt['z'];ff=nxt['tension']
            q=nxt
    if not cap(q):q=adjust_command(q,target)
    assert np.linalg.norm(rear(q)-mixrear(a,b,t))<1.e-6
    return q
def mixrear(a,b,t):return (1-t)*rear(a)+t*rear(b)
def ready(q,level=-31.05):
    return dict(q,root=q['root']+np.r_[0.,min(0.,level-top(q)),0.])
def checkleg(env,q,r,grid=8,threshold=-13.):
    if below_bound(q,r)>threshold:return False
    ok,h,v=fastcheck(env,q,r,grid=grid,free=True)
    if not ok:return False
    return all(below_bound(a,b)<=threshold for a,b in pairwise([q]+v+[r]))
def split(env,a,b,grid,depth=0):
    if checkleg(env,a,b,grid):return [b]
    if depth>7:raise ValueError(('transfer',compact([a,b]),link_time(a,b)))
    m=ready(mixed(a,b,.5))
    return split(env,a,m,grid,depth+1)+split(env,m,b,grid,depth+1)
def transition(env,a,b,grid=8,debug=False):
    assert top(a)<-31. and top(b)<-31.
    rate=frame_rule(a,b)[1]
    nmax=max(2,int(np.ceil(max(rate/25.,abs(a['rest']-b['rest']).max()/15.))))
    if nmax<=4 and checkleg(env,a,b,grid):return [a,b]
    for n in dict.fromkeys([nmax,2,nmax+4,3,1]):
        try:
            q=[a]+[mixed(a,b,t) for t in np.arange(1,n)/n]+[b]
            q=slide_height(q)
            path=[q[0]]
            for x,y in pairwise(q):path+=split(env,x,y,grid)
            return path
        except (ValueError,np.linalg.LinAlgError,AssertionError) as err:
            if debug:print('transfer try',n,str(err)[:145],flush=True)
            last=err
    raise last
def identifier(a,b):
    h=lambda r:hashlib.sha256(fn(r)).hexdigest()[:16]
    x,y=h(a),h(b)
    return '-'.join(sorted([x,y])),x>y
def get_exchange(e,a,b,grid=8,cache=True,debug=0):
    name,flip=identifier(a,b)
    # A checked below-floor offset takes precedence over the direct chord.
    corrected=name+"-recenter0.npz"
    if cache and all((Z/d/corrected).is_file() for d in ("bridge","verified_moves","dense32/verified_moves")):
        name=name+"-recenter0"
    path=Z/'bridge'/(name+'.npz')
    if cache and path.is_file():
        labels,q=fetch(path)
        if flip:q=q[::-1]
        assert fn(a)==fn(q[0]) and fn(b)==fn(q[-1])
    else:
        q=transition(e,a,b,grid,debug)
        store(path,['']*len(q),q[::-1] if flip else q)
    return name,flip,q
def exchange(e,order,grid=8,debug=0):
    lab=order['schedule']
    r=[];errors=[];start=time.perf_counter()
    for i,(v,w) in enumerate(pairwise(lab)):
        a=fetch(Z/'cases'/(v['src']+'.npz'))[1][0 if v['reverse'] else -1]
        b=fetch(Z/'cases'/(w['src']+'.npz'))[1][-1 if w['reverse'] else 0]
        try:
            name,flip,q=get_exchange(e,a,b,grid,True,debug)
            r.append(dict(key=name,reverse=bool(flip),seq=i+1,seconds=float(duration(q)),guess=float(link_time(a,b)),knots=len(q)))
            print('transfer',i+1,len(q),round(duration(q),2),'est',round(link_time(a,b),2),'t',round(time.perf_counter()-start,2),flush=True)
        except Exception as err:
            errors.append(i+1)
            print('EXTERIOR_FAIL',i+1,err);traceback.print_exc()
    print('moved',len(r),round(sum(x['seconds'] for x in r),2),'failures',errors,flush=True)
    order.update(exchanges=r,errors=errors)
    return order
def validate_exterior(e,order,grid=8):
    paths=[Z/'bridge'/(x['key']+'.npz') for x in order['exchanges']]
    process(e,paths,Z/'verified_moves',grid,free=True)
if __name__=="__main__":
    e=Scene()
    base=sys.argv[1]
    u=exchange(e,read(Z/(base+'_order.json')),debug=1)
    save(Z/(base+'_journey.json'),u)
    if len(sys.argv)>2:validate_exterior(e,u)
