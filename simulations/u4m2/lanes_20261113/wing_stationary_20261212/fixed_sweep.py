"""Nonlinear correction of large changes in bend during axial retraction."""
from mirror import *
from corridor import link,through,refine,fastcheck,duration,interior
def release(env,start,mode=0,dt=21.,depth=1.3,steps=35,spare=.9,angle=.36,start_force=.18,debug=0,
            spot=None,validate=True,lim=LIM,**opts):
    r=seed(start)
    route=[r]
    q0=-999;prev=-1.e4;stuck=0
    for i in range(steps):
        p=points(r)
        q=projection(env,r,p,None,None,0.,fast=True)
        delta=start['length']-r['length']
        if debug:print('x',i,mode,'error',round(q,1),'head',p[54:].mean(axis=0).round(1),'feed',round(delta,1),'bend',r['bend'][-2:].round(1),'spare',distances(env.G,p).round(2),flush=True)
        if (q>=-.9 or i==0) and straight(env,r,0):
            route.append(plate(r,-outward(r)))
            return True,route
        if q>q0+.32:q0=q;stuck=0
        else:stuck+=1
        if stuck>5 or i+1==steps:return False,route
        margin=np.array([start_force,angle,angle*.9])
        aim=np.r_[lim]-margin
        try:
            l,v,a,d=drive(env,r,aim,delta,mode=mode,dt=dt,depth=depth,spare=spare,**opts)
        except (ValueError,np.linalg.LinAlgError):return False,route
        if spot is not None:spot.append((q,r))
        new=None
        for mult in [1.,.58,.30,.14,.06,.02]:
            try:
                s=update(l,np.r_[v[:12],np.zeros(3)],rotate=False,weight=a*mult,feed_delta=-v[-1]*a*mult)
                if not cap(s) or not check_static(env,s):
                    if np.max(s['bend'][-2:]-lim[1:])>5.:continue
                    s=refine(env,s,spare=spare*.7,margins=margin*.54,steps=5)
                    if not s:continue
                if np.max(np.linalg.norm(points(s)-p,axis=1))<.015:continue
                if bridge(env.G,shape(r),shape(s))[0] and mult>.25:continue
                if validate:
                    branch=link(env,r,s,grid=4,bank=[5],spare=.75)
                    if branch is None:continue
                    route+=branch[1:]
                else:
                    if bridge(env.G,shape(r),shape(s))[0]:continue
                    route.append(s)
                new=s
                break
            except (ValueError,np.linalg.LinAlgError):continue
        if new is None:return False,route
        r=new
    return False,route
def modes(ref):
    area=int(ref[1])
    if area==1:return [
             dict(mode=0,dt=23.,depth=1.45),dict(mode=3,dt=21.,depth=1.06),
             dict(mode=1,dt=22.,depth=2.25,sharpness=.08),
             dict(mode=0,dt=22.,depth=2.9,settle=.018,spare=.66),
             dict(mode=0,dt=24.,depth=1.5,spare=.70,bend=.069),
             dict(mode=4,dt=19.,depth=1.,spare=.45,expand=14.),
             dict(mode=2,dt=18.,depth=2.,sharpness=.12,bend=.13),
             dict(mode=0,dt=17.,depth=.16,expand=25.,spare=.42)]
    return [dict(mode=0,dt=24.),dict(mode=2,dt=17.,depth=2.2),dict(mode=1,dt=20.)]
def scan_path(env,poses,grid=4,detailed=0,spare=1.2):
    out=[poses[0]];fail=[]
    for i,(a,b) in enumerate(pairwise(poses)):
        path=link(env,a,b,grid=grid,spare=spare,maxlevel=5,bank=[7],debug=detailed)
        if not path:
            for margin in [.46,1.7,.12]:
                path=link(env,a,b,grid=grid,spare=margin,maxlevel=6,bank=[11],margins=np.array([.09,.1,.1])*min(1.,margin/.55))
                if path:break
        if path:out+=path[1:]
        else:fail.append(i);out+=[b]
    return out,fail
def route_pack(out,p,labels,outs):
    cand=[]
    n=len(p)
    for i,a in outs.items():
        for j,b in outs.items():
            for first in [True,False]:
                left=(p[i:0:-1] if first else p[i:-1])
                right=(p[:j:-1] if first else p[:j])
                main=p if first else p[::-1]
                seq=a[:0:-1]+left+main+right[1:]+b[1:] if j!=(n-1 if first else 0) else a[:0:-1]+left+main+b[1:]
                # Walk all the way back to exit j, including pose j.
                if first:tail=p[j:-1][::-1]
                else:tail=p[1:j+1]
                seq=a[:0:-1]+left+main+tail+b[1:]
                mark=['']*(len(a)-1+len(left))+(labels if first else labels[::-1])+['']*(len(tail)+len(b)-1)
                assert len(mark)==len(seq)
                cand.append((duration(seq),mark,seq))
    time_used,keys,seq=min(cand,key=lambda z:z[0])
    store(out,keys,seq)
    return time_used,seq
def complete(env,path,mode_ids=None,allviews=False,debug=0,skip=False,allow_partial=False,
             scan=None,save_as=None,order=None,all_exits=False):
    t=time.perf_counter()
    if isinstance(path,(str,Path)):
        path=Path(path)
        keys,poses=fetch(path);name=path.stem
    else:
        (keys,poses)=path;name=short(keys)
    if save_as:name=save_as
    print('try',name,flush=True)
    poses=[seed(r) for r in poses]
    for k,r in zip(keys,poses):
        if not check_static(env,r,k):print('reject',name,k,'static',flush=True);return False
    if scan is None:
        p,f=scan_path(env,poses,detailed=int(debug>1))
        if f:
            print('gap',name,f,flush=True)
            return False
        labels=[next((k for k,x in zip(keys,poses) if r is x),'') for r in p]
    else:labels,p=scan
    store(Z/'stand'/name,labels,p)
    outs={}
    seq=order or list(dict.fromkeys([0,len(p)-1]+([i for i,k in enumerate(labels) if k] if allviews else [])))
    variants=modes(keys[0])
    for i in mode_ids if mode_ids is not None else range(len(variants)):
        for j in seq:
            if j in outs:continue
            r=p[j]
            try:
                ok,w=release(env,r,debug=debug,validate=False,**variants[i])
                if debug:print("result",ok,len(w),round(duration(w),2))
                if not ok:continue
                w=through(env,w,grid=4,limit=7)
                if not w:continue
                outs[j]=w
                if not all_exits:break
            except (ValueError,np.linalg.LinAlgError):continue
        if outs and not all_exits:break
        if len(outs)==len(seq):break
    if not outs:
        print('noexit',name,round(time.perf_counter()-t,2),flush=True)
        return False
    cost,u=route_pack(Z/'cases'/name,p,labels,outs)
    print('OK',name,len(u),round(cost,2),'exit',list(outs),'time',round(time.perf_counter()-t,2),flush=True)
    return True
if __name__=='__main__':
    e=Scene()
    import glob
    for pattern in sys.argv[1:]:
        for f in sorted((Path(s) for s in glob.glob(str(Z/'trial'/(pattern+'.npz')))),key=lambda x:x.stem):
            if (Z/'cases'/f.name).exists():continue
            try:complete(e,f,**json.loads(os.getenv('OPT','{}')))
            except Exception:traceback.print_exc()
