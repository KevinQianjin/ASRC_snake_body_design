"""Optimize larger windows from the known opposite-wall templates."""
from bottom_span import *
from pullout import options
def paths(env,fs,group,modes=(0,1,2),retry_rot=True,heading=None):
    ks,states=fetch(fs)
    for i,perm in enumerate(group):
        keys=[ks[idx] for idx in perm];q=[states[idx] for idx in perm]
        base='link'+str(i)+fs.stem
        p,miss=scan_path(env,q)
        print('walk',base,miss,len(p),flush=True)
        if miss:continue
        tags=[next((l for l,y in zip(keys,q) if y is r),'') for r in p]
        store(Z/'stand'/base,tags,p)
        ordered_idx=[0,len(p)-1]
        if heading:
            ordered_idx+=[tags.index(k) for k in heading if k in tags]
        for j in modes:
            for a in ordered_idx:
                par=([dict(mode=0,dt=23.,depth=1.45),options()[2],dict(mode=3,dt=21.,depth=1.06),options()[0],options()[1],options()[4]])[j]
                try:
                    passed,run=release(env,p[a],validate=False,**par)
                    if not passed:continue
                    valid=through(env,run,limit=9)
                    if not valid:continue
                    sc,v=route_pack(Z/'cases'/base,p,tags,{a:valid})
                    print('WIN',base,len(ks),a,'option',j,'s',round(sc,2),flush=True)
                    return True
                except (ValueError,np.linalg.LinAlgError):continue
        if not retry_rot:break
    return False
def perms(n):
    return [list(range(n)),list(range(0,n,2))+list(range(1,n,2))[::-1],list(range(1,n,2))+list(range(0,n,2))[::-1]]
def mate(env,keys,name,flip,shift=1.,src='cases'):
    kk,w=load_views(name,src)
    G=np.diag([-1 if c in flip else 1 for c in 'xyz'])
    x=positions(env,kk)@G.T
    y=positions(env,keys)
    if flip:poses=[mirror_state(r,flip) for r in w]
    else:poses=w
    c=y.mean(axis=0)-x.mean(axis=0)
    c[0]=0.
    if shift is None:c*=0.
    else:c[2]*=shift
    n=cdist(y,x+c).argmin(axis=1)
    d=(y-x[n]).mean(axis=0)
    if shift is None:d[:]=0.
    elif shift==0.:d*=.25
    return [reroot(poses[j],d) for j in n]
fam=['rspan0_15,17,19,111,113,115,117,119,121,123','rspan0_15,17,19,111,113,115,117,119','n0_169,171,173,175,177,178','rspan0_155,157,159,161,163,165,167',
    'pulln1_13,14,16,18,110,112','pulln2_13,14,16,18,110,112','n0_143,145,147,149,151,153','rspan0_125,127,129,131,133,135','g1_128,130,132','rspan0_157,159,161,163,165,167,169']
def mate_sweep(env,keys,j,name,shift=1.,pick=0,mode=(0,1,2),steps=21):
    src=fam[j]
    k,srcv=load_views(src)
    p=positions(env,k).mean(axis=0);q=positions(env,keys).mean(axis=0)
    flip=('x' if p[0]*q[0]<0 else '')+('z' if p[2]*q[2]<0 else '')
    init=mate(env,keys,src,flip,shift)
    ix=np.r_[0,1,len(keys)-2,len(keys)-1] if pick==1 else (np.r_[0,len(keys)-1] if pick==2 else np.arange(len(keys)))
    probe=[keys[i] for i in ix];basis=[init[i] for i in ix]
    if len(ix)<len(keys):
        sol,f=fit(env,probe,name,basis,'seed',2,steps=17,strict=1,trust=22.,damping=.065)
        if not sol:
            if not f.is_file():return False
            sol=fetch(f)[1]
            if not cap_all(sol,[26.1,98.12,24.18]):return False
        for i,r in enumerate(init):
            k=np.argmin(abs(ix-i));same=np.flatnonzero(ix==i)
            if same.size:init[i]=sol[same[0]]
            else:
                shift=sol[0]['root']-r['root']
                T=np.r_[sol[k]['tension']-basis[k]['tension']]
                T=np.clip(T+r['tension'],2.55,25.94)
                dB=Rotation.from_matrix(sol[0]['base']@r['base'].T).as_rotvec()*100.
                try:init[i]=update(linear(r),np.r_[T-r['tension'],dB,shift])
                except Exception:init[i]=sol[k]
    v,f=fit(env,keys,name,init,'atlas',2,steps=steps,strict=0,trust=22.,damping=.076,soft=.005)
    if v:return paths(env,f,perms(len(keys))[:2],modes=mode,retry_rot=False)
    return False
def left(env):
    p=panels()['L']
    for a,n,js in [(0,10,[0,1]),(0,9,[0,1]),(1,10,[0]),(0,8,[0,1,5]),(6,6,[1,7,6]),(8,6,[7,6]),(10,5,[7,6]),(32,6,[2,3,9]),(25,7,[3,9,7]),(19,6,[6,7]),(20,5,[6,8]),(25,5,[9,5]),(29,5,[9,5]),(33,5,[9,5]),(7,6,[7,1]),(13,4,[7,1])]:
        keys=p[a:a+n]
        for j in js:
            try:
                if mate_sweep(env,keys,j,'mirror'+str(j),None if a==1 or j==0 else 1.,0 if n<=5 or j==0 else 1,(1,0),19):break
            except Exception:traceback.print_exc()
def right(env):
    p=panels()['R']
    for a,n,js in [(0,12,[0]),(0,11,[0]),(8,6,[0,7]),(10,6,[7]),(11,6,[7]),(14,5,[7,8]),(16,4,[7,6]),(18,6,[6,7]),(19,7,[6,7]),(20,8,[6,9]),(23,8,[9,3]),(29,9,[2,3,0]),(27,11,[0,2]),(28,10,[3,0,2]),(30,8,[2,3,0])]:
        keys=p[a:a+n]
        for j in js:
            try:
                if mate_sweep(env,keys,j,'right'+str(j),1.,0 if n<=6 or j in (0,2) else 1,(0,2,1),19):break
            except Exception:traceback.print_exc()
if __name__=='__main__':
    e=Scene()
    for x in sys.argv[1:]:globals()[x](e)
