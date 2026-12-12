"""Refine nearly admissible anchored shapes without relaxing any original limit."""
from interchange import *

tolerance=dict(low=2.51,force=.008,spare=.003,view=.004,angle=.005,control=.00077,soft=.00069,
               tilt=.0022,trust=28.,steps=38,strict=1,damping=.013,hard=1.9)
def describe(e,kk,v):
    m=[]
    for r,k in zip(v,kk):
        x,_,_,err=view_constraints(e,linear(r),k,0,0)
        y=bridge(e.G,shape(r),shape(r))[0]
        try:optical_proof(e.w,e.g,e.t[k],shape(r));opt=True
        except (ValueError,AssertionError):opt=False
        if min(err)<-.0001 or y or not opt:m.append((k,err.round(3).tolist(),y,opt))
    print('diagnostic',m[:5],flush=True)
def retry(e,src,dirname,out,tag,modes=(0,2,1),**over):
    keys,q=fetch(Z/dirname/(src+'.npz'))
    label=tag+src.split('_')[0].lstrip('x')
    param=tolerance.copy();param.update(over)
    sol,f=fit(e,keys,label,q,'atlas',3,**param)
    if not sol:
        if f.exists():describe(e,keys,fetch(f)[1])
        return
    if out!=keys:
        sol,f=fit(e,out,label,average(e,out,keys,sol,False,1),'atlas',3,**param)
        if not sol:return
    return paths(e,f,perms(len(out)),modes=modes,retry_rot=False)
def run(e):
    p=panels()
    for raw,idx in [('245,254',[0,1,2,3]),('23,26',[0,1])]:
        ks=list(map(key,raw.split(',')))
        d=p['T2'].index(ks[0])
        for j in ['w2v4','w1v4','w1v0','w0v0','w0v3','w0v4']:
            f='x'+j+'_'+raw
            if not (Z/'atlas'/(f+'.npz')).exists():continue
            if retry(e,f,'atlas',[p['T2'][d+i] for i in idx],'tz'):break
    for j in ['xmirror9_168,170,172,174,176','xmirror9_160,162,164,166,168','xright3_161,163,165,167,169,171,173,175,177,178']:
        path=Z/'atlas'/(j+'.npz')
        if path.exists():retry(e,j,'atlas',fetch(path)[0],'tz',modes=(1,0),steps=23)
if __name__=='__main__':run(Scene())
