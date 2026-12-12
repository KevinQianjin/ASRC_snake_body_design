"""Plan roll presets for a symmetric, fully retracted fixture.

A half-turn of an entire setup is an alternative only if each of its twelve
opposed commands and all CAD views remain valid when re-solved. The fixture
is indexed outside. Its full orientation remains locked throughout a visit.
No upper bound is taken from the endpoint approximation.
"""
from transfer_bound import *

def hswap(x):
    return np.roll(np.asarray(x).reshape(-1,4),2,axis=1).ravel()
def index(r):
    z=(r['z'].reshape(-1,4)*np.array([1.,-1.,-1.,1.])).ravel()
    R=r['base']@np.diag([1.,-1.,-1.])
    f=hswap(r['tension'])
    y=state(correction(z,f,R,eps=1.e-11,iterations=21,winch=hswap(r['rest'])),r['root'],r['length'])
    delta=np.max(abs(shape(r)[0]-shape(y)[0]))
    assert delta<.0001,('rod change',delta)
    assert np.max(abs(y['rest']-hswap(r['rest'])))<1.e-6
    assert cap(y)
    return y

def inspect(e,plan):
    for name,ids in plan.items():
        key=suggested_keys(name,ids)
        label,q=knots(Z,False,key)
        hits=[(k,p) for k,p in zip(label,q)if k]
        errors=[]
        for k,r in hits:
            try:
                y=index(r)
                if not check_static(e,y,k):errors.append(k)
            except (ValueError,AssertionError,np.linalg.LinAlgError) as ex:
                errors.append([k,repr(ex)[:96]])
                if len(errors)>3:break
        print('CHECK',name[:21],len(hits),len(errors),errors[:1],flush=True)

def pick(ends):
    names=sorted(ends)
    for a,b in ends.values():assert fn(a)==fn(b)
    costs={}
    for j,l in itertools.combinations(names,2):
        u,v=ends[j][0],ends[l][0]
        costs[j,0,l,0]=min(link_time(u,v),link_time(u,half(v)))
    tour,info=physical_order(ends,costs)
    # Either assignment of the first frame is allowed. For a path with no
    # fixed first/last attitude one can realize the better parity of every edge.
    sign={tour[0][0]:False}
    for (j,_),(l,_) in pairwise(tour):
        u,v=ends[j][0],ends[l][0]
        sign[l]=bool(sign[j]^(link_time(u,v)>link_time(u,half(v))+.000001))
    if sum(sign.values())>len(names)/2:sign={k:not v for k,v in sign.items()}
    return tour,sign,info

def indexed_sets(src,dest,lo=120.):
    plan=read(Z/(src+'.json'))
    bank=endpoint_options(plan,retimed=(Z/(src+'_timing.json')).exists())
    test=[]
    for start in [lo,lo+45.,lo+110.,lo+200.]:
        spans={n:min(r[0],start)for n,r in bank.items()}
        order,sign,metric=pick(relocate(bank,spans))
        test.append((metric['objective_s'],spans,sign,order))
    last,spans,sign,order=min(test,key=lambda z:z[0])
    for j in range(3):
        trial={k:(a,[half(u) for u in p] if sign[k] else p,*rest) for k,(a,p,*rest)in bank.items()}
        nxt=polish_span(trial,lo,spans.copy(),order)
        course,flags,m=pick(relocate(bank,nxt))
        if m['objective_s']>=last-.00001:break
        last,spans,sign,order=m['objective_s'],nxt,flags,course
    print('Preset',round(test[0][0],3),round(last,3),sum(sign.values()),flush=True)
    e=Scene()
    out={};report=[]
    for name,(start,_,route,k,p)in bank.items():
        delta=float(spans[name]-start)
        assert delta<=.000001
        tag='set'+hashlib.sha256((name+'@'+repr(delta)).encode()).hexdigest()[:13]
        seq=[dict(r,length=r['length']+delta)for r in p]
        if sign[name]:
            tag='turn'+tag[3:]
            seq=[index(r)for r in seq]
            for r,s in zip(seq,k):
                if s:assert check_static(e,r,s),s
        assert min(q['length']for q in seq)>=lo-1e-6 and max(rear(r)[1]for r in seq)<-50.
        route_integrity(k,seq,plan[route])
        out[tag]=plan[route]
        report.append(dict(tag=tag,source=route,roll_deg=int(sign[name])*180,shift_mm=-delta))
        store(Z/'cases'/(tag+'.npz'),k,seq)
        store(Z/'trim'/(suggested_keys(tag,plan[route])+'.npz'),k,seq)
    save(Z/(dest+'_setup.json'),dict(minimum=lo,prediction=last,settings=report))
    save(Z/(dest+'.json'),out)

if __name__=='__main__':
    if len(sys.argv)==2:inspect(Scene(),read(Z/(sys.argv[1]+'.json')))
    else:indexed_sets(sys.argv[1],sys.argv[2],float(sys.argv[3]) if len(sys.argv)>3 else 120.)
