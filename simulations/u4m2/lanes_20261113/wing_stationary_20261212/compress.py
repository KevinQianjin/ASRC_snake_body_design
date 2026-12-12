"""Shorten repeat and steering legs with a fresh loaded check at each shortcut."""
from fixed_sweep import *
import hashlib
from held_rod import check_ref
from kinematics import frame_rule
def fn(row):
    return np.r_[row['root'],row['base'].ravel(),row['length'],row['rest']].round(9).tobytes()
def suggested_keys(name,q):
    return name+'-' +hashlib.sha256('|'.join(sorted(q)).encode()).hexdigest()[:8]
def same(r,q):
    return max(abs(r['z']-q['z']))<1e-9 and max(abs(r['rest']-q['rest']))<1e-7 and np.max(abs(r['base']-q['base']))<1e-10
def aligned(p):
    return max(np.ptp(np.array([rear(r) for r in p]),axis=0))<1.e-7 and np.max(np.ptp(np.array([r['base'] for r in p]),axis=0))<1.e-10
ALLOW_FEED = os.getenv("ASRC_FEED_BETWEEN","0")=="1"

def immersion(a,b):
    # Bound departure from the interpolated corner chord for the box rotation.
    x,y=shape(a),shape(b)
    c=np.clip((np.trace(x[2]@y[2].T)-1.)/2.,-1.,1.)
    sag=np.linalg.norm(EDGE,axis=1).max()*(1.-np.sqrt((1.+c)/2.))
    return min(np.min(x[1][:,1]),np.min(y[1][:,1]))-sag
def route_integrity(label,p,allowed=None):
    ix=[i for i,v in enumerate(label) if v]
    assert len(p)==len(label) and len(set(label[i] for i in ix))==len(ix)>0
    if allowed is not None:assert sorted(label[i] for i in ix)==sorted(allowed)
    assert aligned(p)
    a,b=ix[0],ix[-1]
    assert min(a,len(p)-1-b)>0
    u=p[a:b+1]
    if ALLOW_FEED:
        # The rear point and all three frame axes are still locked, including roll.
        # The only support actuator available is the shaft stroke along this line.
        r0=p[a]
        assert 0.0 < min(r['length'] for r in u) <= max(r['length'] for r in u) <= 1020.000001
        for r in u:
            assert np.linalg.norm(r['root']-r0['root']-(r['length']-r0['length'])*r0['base'][:,0]) < 1.e-6
        assert min((immersion(q,r) for q,r in pairwise(u)),default=immersion(r0,r0))>5.
    else:
        assert np.ptp(np.array([r['root'] for r in u]),axis=0).max()<1.e-7
        assert np.ptp(np.array([r['length'] for r in u]))<1.e-7
    assert all(cap(r) for r in p)
    assert max(outward(q) for q in [p[0],p[-1]])<=1.e-5
    return a,b
def shrink(env,p,grid=4,min_step=.005):
    if len(p)<3:return p
    out=[p[0]]
    begin=0
    while begin<len(p)-1:
        if fn(p[begin])==fn(p[-1]):
            if len(out)>1:out[-1]=p[-1]
            return out
        stop=begin+1
        for j in range(len(p)-1,begin+1,-1):
            a,b=p[begin],p[j]
            # Pure translation into / out of the aperture is its own segment.
            if j>begin+1 and (same(a,p[begin+1]) or same(p[j-1],b)) and not same(a,b):continue
            if max(abs(a["rest"]-b["rest"]))>16.:continue
            if (np.max(np.linalg.norm(points(a)-points(b),axis=1))>104. and not same(a,b)):continue
            if fastcheck(env,a,b,grid)[0]:stop=j;break
        out.append(p[stop])
        begin=stop
    return out
def reduce_pass(env,k,p,chosen,precise=4):
    labels=[key if key in chosen else '' for key in k]
    mark=[0]+[i for i,l in enumerate(labels) if l]+[len(k)-1]
    times=[duration(p[i:j+1]) for i,j in pairwise(mark)]
    parts=[];lookup={}
    for x,y in pairwise(mark):
        a=p[x:y+1]
        tok=tuple(fn(r) for r in a)
        if tok[::-1] in lookup:
            cut=lookup[tok[::-1]][::-1]
        else:
            cut=shrink(env,a,precise)
        lookup[tok]=cut
        parts.append(cut)
    left,mid,right=parts[0],parts[1:-1],parts[-1]
    ll=[labels[mark[1]]]
    pp=[p[mark[1]]]
    for j,m in enumerate(mid):
        pp+=m[1:]
        ll+=['']*(len(m)-2)+[labels[mark[j+2]]]
    assert len(pp)==len(ll)
    orig=left[:-1]+pp+right[1:]
    lab=['']*(len(left)-1)+ll+['']*(len(right)-1)
    route_integrity(lab,orig,chosen)
    return orig,lab
def compress_selected(env,n,selected,output,force=False):
    dir=Z/'cases'
    ks,q=fetch(dir/(n+'.npz'))
    name=suggested_keys(n,selected)
    dest=output/(name+'.npz')
    if dest.exists() and not force:return
    repair=0
    t=time.perf_counter()
    route_integrity(ks,q)
    rows,lab=reduce_pass(env,ks,q,selected)
    assert duration(rows)<=duration(q)+.002
    print('cut',n,len(q),len(rows),'s',round(duration(q),2),round(duration(rows),2),'elapsed',round(time.perf_counter()-t,2),flush=True)
    store(dest,lab,rows)
def simplify(env,plan):
    folder=Z/'trim'
    folder.mkdir(exist_ok=True)
    for n,t in plan.items():
        try:compress_selected(env,n,t,folder)
        except Exception:traceback.print_exc()
if __name__=='__main__':
    e=Scene()
    simplify(e,read(Z/((sys.argv[1] if len(sys.argv)>1 else 'provisional')+'.json')))
