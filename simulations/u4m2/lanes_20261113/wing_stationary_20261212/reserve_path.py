"""Verify local retensioning proposals against adjacent movements before replay.

Keep fixture positions, the entry and exit poses, and the entire ordering.
A failed local sweep can only reduce the amount of a proposed revision. A
second full sweep and reference checks remain mandatory for each new route.
"""
from recenter_holds import score
from fine_path import *
from functools import lru_cache

def qualify(e,block,name,labels,prior,trial,grid):
    assert len(prior)==len(trial)==len(labels)
    at=[j for j,k in enumerate(labels)if k]
    assert at[0]>0 and at[-1]<len(labels)-1
    changes={i for i in at if np.max(abs(trial[i]['rest']-prior[i]['rest']))>1.e-7}
    use={i:1. for i in changes}
    fractions=(1.,.75,.5,.25,.1,.025,0.)
    bad=[]
    @lru_cache(None)
    def pose(i,u):
        if not u:return prior[i]
        if u==1.:return trial[i]
        try:
            s=check_ref(interior(prior[i],trial[i],u))
            if check_static(e,s,labels[i]) and score(e,labels[i],s)>score(e,labels[i],prior[i]):
                return s
        except (AssertionError,ValueError,np.linalg.LinAlgError):pass
        return None
    @lru_cache(None)
    def safe(j,a,b):
        if a==b==0.:return True
        p,q=pose(j,a),pose(j+1,b)
        if p is None or q is None:return False
        ok,c,_=fastcheck(e,p,q,grid)
        if not ok:bad.append([int(j),a,b,str(c)])
        return ok
    for j in sorted({d for i in changes for d in (i-1,i)}):
        a,b=use.get(j,0.),use.get(j+1,0.)
        if safe(j,a,b):continue
        def decr(t):
            return [s for s in fractions if s<=t]
        for x,y in sorted(itertools.product(decr(a),decr(b)),key=lambda v:-(min(v) +.6*sum(v))):
            if safe(j,x,y) and (x==a or safe(j-1,use.get(j-1,0.),x)):
                if a>0.:use[j]=x
                if b>0.:use[j+1]=y
                break
        else:
            low=j
            while low>=0 and use.get(low,0)>0:use[low]=0.;low-=1
            use[j+1]=0.
    for j in sorted({d for i in changes for d in (i-1,i)}):
        assert safe(j,use.get(j,0.),use.get(j+1,0.))
    out=[pose(i,use.get(i,0.)) for i in range(len(prior))]
    route_integrity(labels,out)
    assert fn(prior[0])==fn(out[0])and fn(prior[-1])==fn(out[-1])
    assert all(np.linalg.norm(rear(a)-rear(b))<1.e-6 and np.linalg.norm(a['base']-b['base'])<1.e-9 for a,b in zip(prior,out))
    status=[]
    for i in at:
        x,y=prior[i],out[i]
        status.append(dict(id=labels[i],fraction=use.get(i,0.),before=float(score(e,labels[i],x)),
             after=float(score(e,labels[i],y)),payout_delta_mm=float(np.max(abs(y['rest']-x['rest']))),
             root_delta_mm=float(np.linalg.norm(y['root']-x['root']))))
    print('LOCAL',block,name,'of',len(at),'attempted',len(changes),'retained',sum(u>0 for u in use.values()),'rejected proposals',len(bad),'extra',round(duration(out)-duration(prior),4),flush=True)
    return out,dict(visit=block,source=name,promoted_count=sum(u>0 for u in use.values()),exposures=status,
        failed_proposals=bad,added_duration=duration(out)-duration(prior))

def assemble(parent,folder,out,grid):
    t0=time.monotonic()
    e=Scene()
    plans=read(Z/(parent+'.json'))
    ds=read(Z/(parent+'_journey.json'))
    assert not ds['errors']
    changed={}
    summary=[]
    for ix,s in enumerate(ds['schedule'],1):
        src=s['src'];labels=plans[src]
        old=s['path']
        assert old==suggested_keys(src,labels)
        k,p=fetch(Z/'trim'/(old+'.npz'))
        h,u=fetch(Z/folder/(old+'.npz'))
        assert h==k
        trial,change=qualify(e,ix,old,k,p,u,int(grid))
        new=src
        if change['promoted_count']:
            new='reserve'+hashlib.sha256((src+out).encode()).hexdigest()[:13]
            store(Z/'cases'/(new+'.npz'),k,trial)
            store(Z/'trim'/(suggested_keys(new,labels)+'.npz'),k,trial)
        s.update(src=new,path=suggested_keys(new,labels))
        changed[new]=labels
        change['result']=s['path']
        summary.append(change)
    ds['origin']=parent
    ds['recentered_holds']=sum(r['promoted_count']for r in summary)
    assert len(changed)==len(plans)==len(ds['schedule'])
    assert len({t for v in changed.values() for t in v})==168
    save(Z/(out+'_adjustments.json'),summary)
    save(Z/(out+'_journey.json'),ds)
    save(Z/(out+'.json'),changed)
    print('UPDATED',out,ds['recentered_holds'],sum(r['added_duration']for r in summary),round(time.monotonic()-t0,1),flush=True)

if __name__=='__main__':assemble(*sys.argv[1:])
