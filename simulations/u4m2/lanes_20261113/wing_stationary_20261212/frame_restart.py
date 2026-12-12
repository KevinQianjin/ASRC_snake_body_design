"""Explore alternative fixture rolls and antagonist loading distributions.

Use the same rotation at every trial hold. Re-solve the gravitational load
after changing the fixture, then enforce every unmodified target constraint.
"""
from reassign import *
from roll_family import roll_about_axis
from flip_recover import cross
def restart(r,turn,load=0):
    v=roll_about_axis(r,turn) if turn else dict(r)
    if load:
        t=v['tension'].copy().reshape(3,4)
        # For each pair preserve the differential, change the common preload.
        a=(t[:,:2]-t[:,2:])*.5
        c=np.abs(a)
        share=np.array(load)[:,None]
        center=np.clip((1.-share)*(2.502+c)+share*(25.998-c),2.502,25.998)
        force=np.hstack([center+a,center-a]).ravel()
        v=state(correction(v['z'],force,v['base'],iterations=21),v['root'],v['length'])
    return v

def assemble(e,k,p,sub,v,kind):
    b=v[0]['base'];n0=sub[0]
    q=[]
    if not kind:
        return average(e,k,[k[i] for i in sub],v,False,1)
    for j,r in enumerate(p):
        if j in sub:
            q.append(v[sub.index(j)])
            continue
        ref=min(range(len(sub)),key=lambda i:abs(sub[i]-j))
        m=r['length']-p[sub[ref]]['length']
        x=v[ref]['root']+b[:,0]*m
        q.append(state(correction(r['z'],r['tension'],b,iterations=16),x,v[ref]['length']+m))
    return q

def one(e,f,sub,turn,load,code,limit=.34):
    k,q=fetch(f)
    if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
    p=[restart(r,turn,load) for r in q]
    h=[k[i]for i in sub]
    n=code+'s'
    v=[p[i]for i in sub]
    par=dict(tight,depth_window=484.,midrange=True,depth_cost=.000065,soft=.00065,control=.00083,tilt=.00047,prior_scale=.091,damping=.017,trust=31.,steps=24)
    ans,src=fit(e,h,n,v,'seed',3,**par)
    if not ans:
        if not src.exists():return
        v=fetch(src)[1];b=quality_test(e,h,v)
        if b>limit:return
        u,z,c=refine(e,h,v,steps=29,safety=.3,spread=484.,slow=.0027)
        print('RESTORED',code,short(h),int(z),round(c,7),flush=True)
        sk=Z/'seeds'/(('' if z else 'x')+code+'c_'+short(h)+'.npz')
        store(sk,h,u)
        if not z:return
        ans=u
    for kind in (1,0):
        try:r=assemble(e,k,p,sub,ans,kind)
        except (ValueError,np.linalg.LinAlgError):continue
        if len(k)==len(h):
            target=Z/'atlas'/(code+'q_'+short(k)+'.npz')
            store(target,k,r)
        else:
            target=prepared(e,k,r,code+'v'+str(kind),'atlas',35,.225)
            if not target:continue
        print('RESTORED SET',target.name,flush=True)
        if connect_all(e,target) or cross(e,target,'switch'+target.stem):
            print('ROUTE',target.stem,flush=True)
            return True
        if len(k)==len(h):return False
    return False
def roll_trials(e,selected):
    jobs=[
        ('xrefdoors0q0',[0,1,2],.25),
        ('xdensexfollowfront5',[0,2,3,6,9],.069),
        ('xdensexrsxskyT216u3',[0,2,4],.175),
        ('xdensexrsxarcT29t13',[0,7],.25),
        ('xouter25w32d1p0',[0,6],.45)
    ]
    angles=[(-19,0),(23,0),(0,[.5,.45,.5]),(0,[.8,.24,.8]),(-43,0),(54,0),
            (-75,0),(90,0),(8,[.25,.1,.8]),(-6,[.15,.84,.23]),(34,[.8,.4,.4]),
            (-26,[.41,.7,.44]),(0,[.02,.01,.1]),(7,[.98,.91,.87]),
            (-54,[.78,.35,.47]),(65,[.25,.55,.24])]
    for i,(ang,t) in enumerate(angles):
        for j in selected:
            pattern,subset,lim=jobs[j]
            code='branch'+str(j)+'t'+str(i)
            try:
                f=next((Z/'atlas').glob(pattern+'_*.npz'))
                with budget(240):
                    if one(e,f,subset,ang,t,code,lim):return True
            except (ValueError,StopIteration,AssertionError,np.linalg.LinAlgError,Cutoff) as err:
                print('SKIP',code,repr(err)[:71],flush=True)
if __name__=='__main__':roll_trials(Scene(),list(map(int,sys.argv[1:])) or [0,1,2,3,4])
