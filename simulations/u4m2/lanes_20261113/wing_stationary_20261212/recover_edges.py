"""Repair failed conservative swept enclosures at the original tank geometry and limits."""
from validate_locked import *
from guards import full_clip
import re
def reliable(env,a,b,grid=8):
    good,why,c=fastcheck(env,a,b,grid)
    return good,why
def fix_leg(env,a,b,level=0,budget=None,grid=8):
    if budget is None:budget=[24]
    ok,why=reliable(env,a,b,grid)
    if ok:return [a,b]
    if level>=7 or budget[0]<=0:return None
    budget[0]-=1
    try:m=interior(a,b,.5)
    except (ValueError,np.linalg.LinAlgError):m=interpolate(a,b,.5)
    can=check_static(env,m)
    low=distances(env.G,points(m))
    if level<2:print(' adjust',why,level,'mid',can,low.round(3),compact([m]).round(4),flush=True)
    options=[0.,.48,1.2,.14,.05] if can else [.48,1.2,.17,.04]
    for gap in options:
        if budget[0]<0:break
        if not gap:q=m
        else:
            q=refine(env,m,spare=gap*.83**level,margins=np.r_[.085,.09,.08]*min(1.,gap/.34),steps=9)
            if not q:continue
        if not cap(q):continue
        p1=fix_leg(env,a,q,level+1,budget,grid)
        if p1:
            p2=fix_leg(env,q,b,level+1,budget,grid)
            if p2:return p1[:-1]+p2
    return None
def repair(env,f,output,cache,grid=8):
    labels,p=fetch(f)
    print('remediate',f.stem,flush=True)
    path=[p[0]];tags=[labels[0]];hits=[]
    for i,(a,b) in enumerate(pairwise(p)):
        q=fix_leg(env,a,b,grid=grid)
        if q is None:raise ValueError(('unresolved',i))
        if len(q)>2:hits.append((i,len(q)-2))
        path+=q[1:];tags+=['']*(len(q)-2)+[labels[i+1]]
    print('inserted',f.stem,hits,flush=True)
    route_integrity(tags,path)
    store(cache/f.name,tags,path)
    audit_pass(env,tags,path,output/f.name,grid=grid)
    print('RESTORED',f.stem,len(hits),'extra knots',len(path)-len(p),'s',round(duration(path)-duration(p),4),flush=True)
if __name__=='__main__':
    e=Scene()
    cache=Z/'fixed';cache.mkdir(exist_ok=True)
    out=Z/'proof'
    fnames=sys.argv[1:]
    if not fnames:fnames=[p.stem for p in ordered(read(Z/'provisional.json')) if not (out/p.name).is_file()]
    for name in fnames:
        f=Z/'trim'/(name+'.npz')
        if (out/f.name).exists():continue
        try:repair(e,f,out,cache)
        except Exception:traceback.print_exc()
