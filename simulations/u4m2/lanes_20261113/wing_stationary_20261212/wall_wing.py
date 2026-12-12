"""Attempt a thirty-target visit from the two-hole panel towards the lower wing edge."""
from blend_outer import *

def focus(e,number,source,variant):
    prior_keys,old=prior('outer0near0roundwall7')
    t=key(str(number))
    x=positions(e,[t])[0]
    src=prior_keys[source]
    dx=positions(e,[src])[0]-x
    ref=[0,4,14,15] if variant!=1 else [0,14]
    ks=[t]+[prior_keys[i]for i in ref]
    poses=[old[source]]+[old[j] for j in ref]
    name='endwing'+str(number)+'v'+str(variant)+'a'+str(source)
    progress=0.
    step=.128 if variant!=2 else .23
    for j in range(18):
        weight=min(1.,progress+step)
        obj=SimpleNamespace(centers=e.w.centers.copy(),tri=e.w.tri,normals=e.w.normals,first_hit=e.w.first_hit)
        owner=e.t[t]['owner']*5
        obj.centers[owner:owner+5]+=(1.-weight)*dx
        e.seed_window=obj
        try:
            par=dict(tight,depth_window=470.,depth_cost=.00011,midrange=True,steps=14,prior_scale=.045,
               trust=23.,control=.0009,tilt=.0009,soft=.00059,damping=.019)
            par.pop('strict',None)
            _,q,dist=optimize(e,ks,poses,**par)
        finally:del e.seed_window
        print('CORNER',name,round(weight,3),round(dist,4),flush=True)
        if dist>.88 and step>.045:
            step*=.56;continue
        if dist>1.8:return
        progress=weight
        poses=q
        if progress==1.:break
        step=min(.22,step*1.16)
    ans=prepared(e,ks,poses,name+'c','seed',34,.52)
    if not ans:return
    print('CORNER PAIR',name,flush=True)
    for m,idx in enumerate([[0,1,2,3,4,14,15,28],list(range(len(old)))]):
        h,q=fetch(ans)
        k=[prior_keys[i] for i in idx]
        start=[]
        for i,r in zip(idx,k):
            if r in h:
                start.append(q[h.index(r)]);continue
            a=ref[min(range(len(ref)),key=lambda j:abs(i-ref[j]))]
            neighbor=q[h.index(prior_keys[a])]
            start.append(place(old[i],neighbor['base'],neighbor['root'],neighbor['length'],old[i]['length']-old[a]['length']))
        ans=prepared(e,[t]+k,[q[0]]+start,name+'b'+str(m),'atlas' if m else 'seed',37,.59)
        if not ans:return
    return connect_all(e,ans) or cross(e,ans,'wing'+ans.stem)
def follow_wall(e):
    for variant,src in [(0,1),(1,2),(2,0),(1,1)]:
        for target in (164,176,152):
            try:
                if focus(e,target,src,variant):
                    print('END WALL GROUP',src,target,flush=True)
                    if target==164:return
            except (ValueError,AssertionError,KeyError,np.linalg.LinAlgError,StopIteration)as err:print("EXIT",str(err)[:100],flush=True)
if __name__=='__main__':follow_wall(Scene())
