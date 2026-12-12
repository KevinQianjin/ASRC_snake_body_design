"""Re-solve reflected and shifted passes on the original registered CAD and target IDs."""
from side_groups import *
def reuse(e,label,source,targets,dims='',retrace=True,**opt):
    a,b=load_views(source)
    f=Z/'atlas'/(label+'_'+short(targets)+'.npz')
    v=graft(e,targets,source,dims)
    keep=all(check_static(e,r,k) for k,r in zip(targets,v))
    if keep:
        store(f,targets,v)
        print('same footprint',f.stem,flush=True)
    else:
        par=dict(tolerance,strict=1,steps=21,trust=22.,control=.002,damping=.024,soft=.002,tilt=.004)
        par.update(opt)
        v,f=fit(e,targets,label,v,'atlas',3,**par)
    if not v:return False
    try:
        with budget(15):
            if paths(e,f,perms(len(targets)),modes=(0,1,2),retry_rot=False):return True
    except Cutoff:print('path cutoff',label)
    if retrace and keep:
        # Apply the same gravity-preserving transform to each command, with validation.
        mask,rows=fetch(Z/'cases'/(source+'.npz'))
        R=np.diag([(-1 if axis in dims else 1.) for axis in 'xyz'])
        C=positions(e,targets);D=positions(e,a)@R.T
        h=C.mean(axis=0)-D.mean(axis=0)
        ids=cdist(D+h,C).argmin(axis=1)
        if len(set(ids))!=len(targets):return False
        idx={key:targets[i] for key,i in zip(a,ids)}
        labels=[idx.get(k,'') for k in mask]
        path=[reroot(mirror_state(r,dims),h) for r in rows]
        if not all(check_static(e,r,k or None) for k,r in zip(labels,path)):return False
        if all(fastcheck(e,a,b,4)[0] for a,b in pairwise(path)):
            store(Z/'cases'/f.name,labels,path)
            print('ACCEPT',f.stem,'rigid shifted exit',flush=True)
            return True
    return False
def row3(e):
    q=panels()['T2']
    s='link0tp0k2_23,26'
    k='link0w0v0_29,212,215,218,221'
    v='link0tp0k0_218,221,224,227,230'
    mid='d_221,224,227,230'
    imp='tr2v1_245,248,251'
    for a,n,srcs in [(17,2,[s]),(16,3,[s,imp]),(14,5,[k,v,s]),(15,4,[k,mid,s]),(14,4,[v,k,s]),(12,5,[k,v]),(10,5,[k,v]),(7,5,[k,v]),(8,5,[k,v]),(18,2,[s]),(0,4,[k,v,s]),(0,3,[k,s]),(1,4,[k,s]),(4,5,[v,k]),(3,5,[k,v]),(6,5,[k,v]),(9,5,[k,v]),(13,5,[k,v])]:
        if any((Z/'cases').glob('*_'+short(q[a:a+n])+'.npz')):continue
        for j,src in enumerate(srcs):
            dim='z' if (a>8)!=(src==imp) else ''
            try:
                if reuse(e,'rev'+str(j),src,q[a:a+n],dim):break
            except Exception:traceback.print_exc()
if __name__=="__main__":row3(Scene())
