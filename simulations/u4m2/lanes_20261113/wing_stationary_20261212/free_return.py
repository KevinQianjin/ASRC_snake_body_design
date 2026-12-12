"""Search the release corridor at intermediate poses as well as at exposures."""
from corner_path import *
def options_exit():
    return [dict(depth=27.,dt=14.,bend=.18,spare=.23,angle=.19,sharpness=.10),
            dict(depth=11.5,dt=21.,bend=.12,spare=.5,angle=.22,sharpness=.09),
            dict(depth=6.,dt=23.,bend=.07,spare=.35,angle=.10,mode=1),
            dict(depth=45.,dt=17.,bend=.15,spare=.22,angle=.15,low=2.59),
            dict(depth=1.,dt=21.,bend=.045,spare=.5,mode=4),
            dict(depth=17.,dt=19.,bend=.31,spare=.85,angle=.49,sharpness=.025),
            dict(depth=22.,dt=13.,bend=.10,spare=.3,mode=2),
            dict(depth=6.,dt=21.,bend=.2,spare=.78,mode=0,settle=.12)]
def retarget(p,amount):
    return [dict(r,length=r['length']+amount) for r in p]
def departure(e,path,tag,variants,slots=4,maxtries=40,logbest=False):
    lab,p=fetch(path)
    # Axis locations are the same. Select the initial rear position only below the tank.
    ix=np.flatnonzero(np.array(lab)!='')
    inside=list(range(len(p)))
    mid=[ix[0],ix[-1],ix[len(ix)//2],ix[-2],ix[1]]+np.linspace(0,len(p)-1,7,dtype=int).tolist()
    order=list(dict.fromkeys([int(i) for i in mid]))[:slots]
    trial=0;closest=-np.inf
    for n,param in enumerate(variants):
        for i in order:
            trial+=1
            if trial>maxtries:return False
            try:
                r=p[i]
                u=param.copy()
                u.setdefault('expand',max(0.,1020.-r['length'])+([6.,0.,25.,0.][n%4] if n>0 else 0.))
                ok,v=release(e,r,steps=67,validate=False,**u)
                gap=projection(e,v[-1],points(v[-1]),None,spare=0.,fast=True)
                if gap>closest or ok:
                    print('escape',tag,n,i,len(v),round(gap,2),ok,flush=True)
                    if logbest:store(Z/'stand'/('aspire'+tag+'.npz'),['']*len(v),v)
                    closest=gap
                if not ok:continue
                w=through(e,v,limit=14,grid=4,maxlevel=6)
                if not w:
                    w=[v[0]]
                    for x,y in pairwise(v):
                        sub=link(e,x,y,grid=4,maxlevel=6,bank=[12])
                        if not sub:sub=bypass(e,x,y,intervals=(.4,.099))
                        if not sub:break
                        w+=sub[1:]
                    if w[-1] is not v[-1]:continue
                bias=min(0.,1020.-max(t['length'] for t in w+p))
                if min(t['length'] for t in w+p)+bias<.1:continue
                out=Z/'cases'/(tag+'.npz')
                cost,r=route_pack(out,retarget(p,bias),lab,{i:retarget(w,bias)})
                print('FOUND',tag,'shift',bias,'exit',i,'variant',n,'duration',round(cost,3),flush=True)
                return True
            except (ValueError,AssertionError,np.linalg.LinAlgError):continue
    return False
def back(e):
    for j,item in enumerate(['borderL30v34h0','borderL30v34h1','borderL30v34h2r','borderL33v38h2']):
        paths=sorted((Z/'stand').glob('path'+item+'_*.npz'))
        if not paths:continue
        f=paths[0]
        if any((Z/'cases').glob('*_'+f.name.split('_')[1])):continue
        opts=options_exit()
        if j==3:opts=opts[1:]+opts[:1]
        if departure(e,f,'extra'+f.stem,opts,slots=4,maxtries=19,logbest=True):return
def checks(e):
    for label in sys.argv[2:]:
        f=next((Z/'stand').glob(label+'*.npz'))
        departure(e,f,'more'+f.stem,options_exit(),slots=5,maxtries=30)
if __name__=='__main__':globals()[sys.argv[1]](Scene())
