"""Reference re-equilibration on the actual winch schedule, and loaded sweep checks."""
from compress import *
from held_rod import check_ref,tangent
import itertools
META=['K','self_gap','tangent_analytical','legacy','self_rod','self_head','geometry','extension','correction_mm','force_delta']
def ordered(plan):
    return [Z/'trim'/(suggested_keys(n,q)+'.npz') for n,q in plan.items()]
def kinid(r):
    return hashlib.sha256(np.concatenate([r['base'].ravel(),r['rest'],r['z']]).tobytes()).hexdigest()[:30]
def recalculate(r,cached,legacy):
    k=kinid(r)
    if k in cached:
        q=cached[k]
        return dict(q,root=r['root'],length=r['length'])
    q=check_ref(r,legacy=legacy)
    assert np.linalg.norm(q['z']-r['z'])<.01
    cached[k]=q
    return q
def save_checked(dest,labels,p,ix,hits,meta):
    data=batch(p,dest.stem)
    data.update(keys=np.array(labels),knots=np.array(ix),optics=np.array(json.dumps(hits)),meta=np.array(json.dumps(meta)))
    for k in META:data[k]=np.array([v[k] for v in p])
    temp=dest.with_suffix('.pending.npz')
    np.savez_compressed(temp,**data)
    temp.replace(dest)
def checked(dest):
    d=dict(np.load(dest,allow_pickle=False))
    labels=list(map(str,d['keys']))
    p=[dict(get(d,i),**{k:d[k][i].item() for k in META}) for i in range(len(labels))]
    return labels,p,list(map(int,d['knots'])),json.loads(str(d['optics'])),json.loads(str(d['meta']))
def top(r):
    s=shape(r)
    return max(s[0][1:,1].max()+31.5,s[1][:,1].max(),s[0][:2,1].max()+20.)
def below_bound(a,b):
    st,st2=shape(a),shape(b)
    cos=np.clip(np.trace(st[2]@st2[2].T)*.5-.5,-1.,1.)
    T=np.linalg.norm(EDGE,axis=1).max()*(1.-np.sqrt((1.+cos)/2))
    return max(top(a),top(b),st[1][:,1].max()+T,st2[1][:,1].max()+T)
def audit_pass(env,labels,rows,dest=None,grid=8,free=False,legacy=False,detail=0):
    cache={};p=[];ix=[];proof={};tags=[];maxdev=0.;worst=-1e6;bridges=0;main=0;changing=0;cache_seg={};cache_proof={}
    def sweep(a,b,n):
        nonlocal worst,bridges
        if free:
            h=below_bound(a,b);worst=max(worst,h)
            if h>-5.50001:raise ValueError(('overhead',n,h))
        sa,sb=shape(a),shape(b)
        code,sp=bridge(env.G,sa,sb)
        if code:raise ValueError(('sweep',n,code))
        bridges+=1
        return sp
    if not free:route_integrity(labels,rows)
    else:assert not any(labels)
    for i,(key,r) in enumerate(zip(labels,rows)):
        z=recalculate(r,cache,legacy)
        if key:
            proof[key]=optical_proof(env.w,env.g,env.t[key],shape(z))
        if i:
            main+=1;u=rows[i-1];a=p[-1]
            sweep(a,z,(i-1,i))
            if not same(u,r):
                changing+=1
                # The original commands and physical rail interpolation are the inputs at every fraction.
                for j in range(1,grid):
                    w=j/grid
                    try:
                        h=interior(u,r,w,free=free)
                        y=recalculate(h,cache,legacy)
                    except (AssertionError,ValueError,np.linalg.LinAlgError) as exc:
                        raise ValueError(('at',i-1,j,str(exc))) from exc
                    if free:
                        assert np.linalg.norm(rear(y)-((1-w)*rear(a)+w*rear(z)))<1e-6
                    linear=(1-w)*shape(a)[0]+w*shape(z)[0]
                    maxdev=max(maxdev,np.linalg.norm(shape(y)[0]-linear,axis=1).max())
                    sweep(p[-1],y,(i-1,j))
                    p.append(y);tags.append('')
                sweep(p[-1],z,(i-1,grid))
        ix.append(len(p));p.append(z);tags.append(key)
    if not free:route_integrity(tags,p)
    times=[link_time(a,b) for a,b in pairwise(rows)]
    info=dict(grid=grid,legacy=legacy,free=free,states=len(p),knots=len(rows),transitions=main,changes=changing,
        unique_states=len(cache),bridge_tests=bridges,peak_y_mm=worst if free else None,maximum_chord_mm=float(maxdev),
        time_s=float(sum(times)),leg_s=list(map(float,times)),max_ref_mm=max(y['correction_mm'] for y in p),
        min_K=min(y['K'] for y in p),min_self_mm=min(y['self_gap'] for y in p))
    if dest is not None:save_checked(dest,tags,p,ix,proof,info)
    return tags,p,ix,proof,info
def process(env,paths,output,grid,free=False,legacy=False,force=False):
    output.mkdir(parents=True,exist_ok=True)
    t=time.perf_counter()
    for j,src in enumerate(paths):
        start=time.perf_counter()
        dest=output/src.name
        if dest.is_file() and not force:continue
        labels,q=fetch(src)
        try:
            tags,p,ix,proof,info=audit_pass(env,labels,q,dest,grid=grid,free=free,legacy=legacy)
        except Exception as err:
            print('AUDIT_FAIL',src.stem,str(err)[:280],flush=True)
            traceback.print_exc()
            continue
        print("AUDIT",j+1,src.stem,len(q),len(p),info["unique_states"],"minK",round(info['min_K'],4),"s",round(time.perf_counter()-start,2),'total',round(time.perf_counter()-t,1),flush=True)
if __name__=='__main__':
    env=Scene()
    route=read(Z/(os.getenv('PLAN','provisional')+'.json'))
    g=int(os.getenv('GRID',8));old=bool(int(os.getenv('REF',0)))
    out=Z/os.getenv('CHECK','proof')
    paths=ordered(route)
    if sys.argv[1:]:paths=[p for p in paths if any(p.stem.startswith(k) for k in sys.argv[1:])]
    process(env,paths,out,g,legacy=old)
