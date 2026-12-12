"""Local group expansion with paired rows and full registered parts."""
from spanfit import *
def version(env,side,idx,m,arrange=0):
    p=panels()[side]
    if arrange==0:take=np.arange(idx,idx+m)
    elif arrange==1:take=np.arange(idx,idx+2*m,2)
    elif arrange==2:take=np.r_[np.arange(idx,idx+m-1),idx+m]
    kk=[p[i] for i in take]
    return kk
def source_bases(env,kk,sparse,variant=0):
    P=positions(env,kk)
    left=P.mean(axis=0)[0]<0
    back=P.mean(axis=0)[2]<0
    refs=[('a_15,17,19,111,113','L' if left else 'R'),('a_143,145,147,149','N'),('m3_121,123,125,127','N'),
      ('m2_161,163,165,167','N'),('g1_128,130,132','N'),('k0_160,162,164','N'),('a_172,174,176','N'),
      ('b_113,115,117,119','N'),('c_165,167,169,171','N'),('m1_13,14,16,18','N')]
    lists=([3,8,5,0,6,1] if back else [0,7,9,3,2,8]) if abs(P.mean(axis=0)[2])>120 else ([1,5,8,4,2] if back else [2,7,4,0,1])
    n=len(sparse)
    old=loaded()
    for j in range(9):
        if j in (0,3,6):
            index=[n//2,0,-1][j//3]
            k=sparse[index]
            yield j,old[k]
        else:
            source=refs[lists[j-1-j//3]][0]
            ks,v=load_views(source)
            x,z=positions(env,ks).mean(axis=0)[::2]
            flip=('x' if (x<0)!=left else '')+('z' if (z<0)!=back else '')
            initial=graft(env,sparse,source,flip)
            yield j,initial
def fill(env,initial_keys,poses,targets):
    # Interpolate within each of the two lines of lower fasteners when both controls are known.
    pts=positions(env,initial_keys)
    out=[]
    for k in targets:
        if k in initial_keys:out.append(poses[initial_keys.index(k)]);continue
        x=positions(env,[k])[0]
        d=pts-x
        j=np.flatnonzero(abs(d[:,0])<10.)
        if len(j)<2:j=np.arange(len(d))
        near=j[np.linalg.norm(d[j],axis=1).argsort()[:2]]
        a,b=near
        w=np.clip(-d[a,2]/(d[b,2]-d[a,2]+1.e-9),.05,.95)
        try:r=interior(poses[a],poses[b],w)
        except Exception:r=poses[a]
        out.append(r)
    return out
def seek_span(env,kk,tries=4,large=False,attempts=(0,1,2,3,4,5,6,7,8),tag='n',first=False,shift=0,**kwargs):
    if any((Z/'cases').glob('*_'+short(kk)+'.npz')):return True
    for j,v in source_bases(env,kk,[kk[0],kk[-1]]):
        if j not in attempts:continue
        if j>=tries:break
        name=tag+str(j)
        sk=[kk[0],kk[-1]]
        e=[v]*2 if isinstance(v,dict) else v
        a,f=fit(env,sk,name,v,prec=2,steps=16,strict=1,trust=22.,**kwargs)
        if not a:
            if not f.exists():continue
            _,a=fetch(f)
            if not cap_all(a,(26.1,98.35,24.45)):continue
            vals=[]
            for r,k in zip(a,sk):
                _,_,__,g=view_constraints(env,linear(r),k,0.,0.)
                vals.append(g)
            if np.min(vals)<-.44:continue
        init=fill(env,sk,a,kk)
        b,g=fit(env,kk,name,init,'atlas',prec=2,steps=18,strict=0,trust=18.,**kwargs)
        if not b:continue
        if route_or_reorder(env,g,kk,b):return True
    return False
def route_or_reorder(env,g,kk,b):
    if complete(env,g,mode_ids=[0,1]):return True
    if len(kk)<=2:return False
    # Stay on one fastener line, cross once, return along the other line.
    for idx in [list(range(0,len(kk),2))+list(reversed(range(1,len(kk),2)))]:
        ks=[kk[i] for i in idx];q=[b[i] for i in idx]
        if complete(env,(ks,q),mode_ids=[0],save_as='tw'+g.stem,allviews=True):return True
    return False
def study(env,side):
    for n,ias,tries in [(5,[0,5,10,19,24,29,33],4),(6,[0,6,19,25,32],3),(4,[0,4,8,12,19,23,27,31,34],4)]:
        for i in ias:
            kk=version(env,side,i,n)
            try:seek_span(env,kk,tries=tries)
            except Exception:traceback.print_exc()
if __name__=='__main__':
    env=Scene()
    for s in sys.argv[1:]:study(env,s)
