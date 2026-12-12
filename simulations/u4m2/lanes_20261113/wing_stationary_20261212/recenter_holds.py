"""Increase the optical, obstacle, load and joint margins at settled poses.

The fixture, rail feed, target ID and order are frozen. A convex subproblem
proposes a small tendon-load change. The nonlinear equilibrium is recomputed
in full, and only a physical free-length vector is exported. The raw proposal
has no authority to qualify a trajectory or any intervening state.
"""
from lip_guard import *
from fine_path import path_details,enhanced,checked,suggested_keys
from joint_slack import qp
from held_rod import check_ref

def score(e,k,r):
    A,P=distances(e.G,points(r))
    test=optical_test(e.w,e.g,e.t[k],shape(r))
    if test is None:return -np.inf
    f=r['tension'];b=r['bend']
    return min(A,P,float(min(f))-2.5,26.-float(max(f)),98.-b[-2],24.-b[-1],
        100.-max(b[:4]),test[0]-3.,28.-test[1])

def matrices(e,k,r,feed=False,want=.117,strict=.3,slew=.40,cap_step=1.8,origin=None):
    if origin is None:origin=r
    l=linear(r)
    u=13 if feed else 12
    def J(M):
        return np.column_stack([M[:,:12],M[:,-3:]@r['base'][:,0]]) if feed else M[:,:12]
    f=r['tension'];a,b,s,h=view_constraints(e,l,k,0.,0.,reach=2.8,hard=1.)
    # Keep the exact optics as a backend check. A fraction of the request
    # is sufficient for auxiliary focus and incidence constraints.
    d,v=optics(e.w,e.g,e.t[k],l.P,l.J,0.,7.)
    nc=len(v)
    merit=np.full(len(b),want)
    if nc:
        from guards import aw
        F=frame(l.P);st=l.P[49]+(aw.GRID*np.r_[0.,e.g.probe.span]+aw.FRONT)@F.T
        xy,_=e.w.first_hit(st,st+F[:,0]*70.)
        near=np.sum(xy-3.<7.)+np.sum(28.-xy<7.)
        merit[len(b)-nc+min(nc,near):-1]=want*strict
    merit[-1]=.00025
    I=np.eye(u)[:12]
    M=[J(a),I,-I]
    h=[b-merit,f-2.5-want,26.-f-want]
    if e.t[k]['center_mm'][0]<-179. and k.startswith('A1-'):
        helper=lip(e,[k],0,want*.5)
        T,D,_=helper(l,k)
        if len(T):
            M.append(J(T));h.append(D)
    # Estimate free length changes via the implicit static tangent.
    ea=plant().ea
    rest=(1000.*l.C@l.D[:,:12])/(1.+f[:,None]/ea)-np.diag(r['rest']/(ea+f))
    rest=np.c_[rest,np.zeros(12)] if feed else rest
    loc=J(l.J[[14,24,32,40,48,49,50,53,54,57]].reshape(-1,18))
    bias=r['rest']-origin['rest']
    M.extend([rest,-rest]);h.extend([slew+bias,slew-bias])
    reg=np.r_[[.064]*12,[.32] if feed else []]
    penalty=np.vstack([loc*.102,rest*.77,np.diag(reg)])
    rhs=np.r_[(points(r)-points(origin))[[14,24,32,40,48,49,50,53,54,57]].ravel()*.102,bias*.77,reg*np.r_[f-origin['tension'],[r['length']-origin['length']] if feed else []]]
    trust=.38
    low=np.r_[np.maximum(-cap_step,2.5-f),[max(-trust,origin['length']-.65-r['length'])]if feed else []]
    high=np.r_[np.minimum(cap_step,26.-f),[min(trust,1020.-r['length'],origin['length']+.65-r['length'])]if feed else []]
    vv=np.hstack(h)
    delta,slack=qp(np.vstack(M),vv,penalty,low,high,np.ones(len(vv)),.00089,.00089*penalty.T@rhs)
    def pose(t):
        df=delta[:12]*t
        axis=r['base'][:,0]
        shift=t*delta[-1] if feed else 0.
        g=correction(r['z']+l.D[:,:12]@df,f+df,r['base'],eps=2.e-11)
        return state(g,r['root']+shift*axis,r['length']+shift)
    return pose,want-slack,rest@delta

def refine_target(e,k,row,goal=.112,feed=False,steps=8,slew=.4):
    p=seed(row)
    start=best=score(e,k,p)
    if best>=goal:return row,start,start
    result=row
    strict=.23
    cap_step=1.8
    for it in range(steps):
        try:
            calc,pred,j=matrices(e,k,p,feed=feed,want=goal,strict=strict,slew=slew,cap_step=cap_step,origin=row)
        except (ValueError,AssertionError,np.linalg.LinAlgError):break
        saved=best
        for frac in (1.,.6,.25,.085,.025):
            try:
                r=calc(frac)
                if not cap(r)or max(abs(row['rest']-r['rest']))>slew+1.e-4:continue
                val=score(e,k,r)
                if val>best+1.e-6 and check_static(e,r,k):
                    best=val;result=r
                    if val>goal*.99 or val>saved+max(0.,pred-saved)*.64:break
            except (AssertionError,ValueError,np.linalg.LinAlgError):continue
        if best>.991*goal:break
        if best<saved+.00003:
            strict*=.17;cap_step*=.45
            if cap_step<.21:break
        p=result
    if result is not row:
        try:
            new=check_ref(result)
            assert cap(new) and check_static(e,new,k)
            actual=score(e,k,new)
            if actual>start+1.e-6:return new,start,actual
        except (AssertionError,ValueError,np.linalg.LinAlgError):pass
    return row,start,start

def prepare(src,dest,feed=False,goal=.112,except_names=()):
    import time
    t0=time.perf_counter();e=Scene();count=0;vals=[]
    plan=read(Z/(src+'.json'));output=Z/dest;output.mkdir(exist_ok=True)
    for tag,ids in plan.items():
        if tag in except_names:continue
        f=(Z/'trim'/(suggested_keys(tag,ids)+'.npz'))
        k,q=fetch(f);assert sorted(filter(bool,k))==sorted(ids)
        out=[]
        for j,t in enumerate(k):
            if not t:continue
            r=q[j];before=score(e,t,r)
            assert before>-.00012,(t,before)
            new,start,after=refine_target(e,t,r,goal,feed)
            out.append(dict(id=t,old_margin=float(before),new_margin=float(after),
              payout_delta_mm=float(np.max(abs(new['rest']-r['rest']))),
              feed_delta_mm=float(new['length']-r['length'])))
            q[j]=new
            count+=int(after>before+1.e-5)
            vals.append(after)
        store(output/f.name,k,q)
        save(output/(tag+'.json'),out)
        print('RESERVE',tag,len(vals),count,[int(np.sum(np.array(vals)>=a))for a in [.001,.01,.05,.1]],round(time.perf_counter()-t0,2),flush=True)
    assert len(vals)==168 or except_names
if __name__=='__main__':prepare(*sys.argv[1:3],feed='--feed' in sys.argv[3:])
