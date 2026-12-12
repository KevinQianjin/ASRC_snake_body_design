"""Carry an extra lower-row exposure along its own staggered line.

Candidates at intermediate distances are numerical starting points only.
All static tests, retained commands, and geometry checks use registered IDs.
"""
from lane_transfer import *
from wrap_wall import place

def approach(e,original,extra,ref,edge,tag,retries=2,driver=1):
    old,p=prior(original)
    ext=key(str(extra))
    allk=sorted(old+[ext])
    if any((Z/'cases').glob('*_'+short(allk)+'.npz')):return True
    active=[key(str(i))for i in edge]
    k=sorted(set(active+[ext]))
    starter=key(str(ref))
    q=[p[old.index(t if t!=ext else starter)]for t in k]
    delta=positions(e,[starter])[0]-positions(e,[ext])[0]
    cur=0.
    step=.23 if driver==1 else .36
    while cur<1.-1.e-9:
        u=min(cur+step,1.)
        env=SimpleNamespace(centers=e.w.centers.copy(),tri=e.w.tri,normals=e.w.normals,first_hit=e.w.first_hit)
        loc=e.t[ext]['owner']*5
        env.centers[loc:loc+5]+=(1.-u)*delta
        e.seed_window=env
        try:
            weight=1. if u<.84 else .2
            params=dict(tight,depth_window=460.,depth_cost=.0015*weight,midrange=True,steps=17,control=.0038*weight,
                soft=.004*weight,tilt=.009*weight,prior_scale=.03,trust=10.,damping=.032*weight)
            params.pop('strict',None)
            _,v,err=optimize(e,k,q,**params)
        finally:del e.seed_window
        print('MOVE',tag,short(k),round(u,3),round(err,6),np.round(v[0]['base'][:,0],4),flush=True)
        if (err>.06 if cur<.88 and u<.95 else err>.9) and step>.07 and retries>0:
            step*=.48
            retries-=1
            continue
        if err>1.5 or err>.7 and u<.85:return
        q=v
        cur=u
        step=min(step*1.16,.36)
    part=prepared(e,k,q,tag+'s','seed',24,.65)
    if not part:return
    print("EXTRA POSE",tag,short(k),flush=True)
    h,r=fetch(part)
    for m in (0,1,2):
        if allk==h and m>0:break
        v=average(e,allk,h,r,False,m)
        if m==0:
            for i,t in enumerate(allk):
                if t in h:continue
                near=min((c for c in h if c in old),key=lambda j:abs(int(t[-3:])-int(j[-3:])))
                a=r[h.index(near)];j=old.index(t)
                v[i]=place(p[j],a['base'],a['root'],a['length'],p[j]['length']-p[old.index(near)]['length'])
        f=prepared(e,allk,v,tag+'u'+str(m),'atlas',35,.45)
        if f and (connect_all(e,f) or cross(e,f,'ab'+f.stem)):
            print('COMPLETE ROW',f.name,flush=True)
            return True

def explore(e):
    tail='alignedrefshift3v11'
    inside='alignedrefpoints1s0'
    back='alignedpoints4s0'
    tests=[(tail,159,163,[161,163,175,178]),
           (inside,159,155,[145,151,157]),
           (inside,161,157,[145,151,157]),
           (tail,159,163,[161,163,165,167,169,171,173,175,177,178]),
           (tail,159,161,[161,178]),
           (inside,159,155,[145,149,151,153,155,157]),
           (back,161,165,[159,163,175,178]),
           (tail,159,163,[161,175,177,178]),
           (inside,161,157,[145,149,151,153,155,157])]
    for i,job in enumerate(tests):
        try:
            with budget(720):
                if approach(e,*job,'curve'+str(i)):return
        except (ValueError,StopIteration,AssertionError,Cutoff,np.linalg.LinAlgError) as exc:
            print('SKIP',i,repr(exc)[:95],flush=True)
if __name__=='__main__':explore(Scene())
