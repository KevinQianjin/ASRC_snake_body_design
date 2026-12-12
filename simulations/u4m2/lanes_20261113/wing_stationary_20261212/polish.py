"""Trust-limited anchoring of replicated poses, with nonlinear active-surface updates."""
from transfer import *
def cov(env,keys,poses,aim,spare,view,reach=4.,hard=2.,need=True,extra=0):
    data=[]
    for k,r in zip(keys,poses):
        if need:l=linear(r,True,aim,extra)
        else:l=SimpleNamespace(r=r,P=points(r),J=np.zeros((58,3,1)),B=np.zeros((2,1)),b=aim[1:]-r['bend'][-2:])
        A,h,q,m=view_constraints(env,l,k,spare,view,reach,hard)
        if getattr(env,'discovery_bias',None) is not None:
            d,j,p=env.discovery_bias(l,k)
            A,h,q=np.vstack([A,d]),np.r_[h,j],np.r_[q,p]
        data.append((l,A,h,q,m))
    return data
def merit(data,poses,aim,low):
    vio=np.hstack([np.minimum(h,0.)*q for _,A,h,q,m in data])
    f=np.stack([r['tension'] for r in poses])
    return np.linalg.norm(np.r_[vio,(np.maximum((low-f),0.)*1.55).ravel(),(np.maximum(f-aim[0],0.)*1.55).ravel()])
def optimize(env,keys,start=None,steps=32,debug=0,lim=LIM,force=.084,low=2.594,spare=.149,view=.175,angle=.092,
             control=.014,soft=.011,trust=21.,tilt=.05,damping=.066,hard=2.3,stop=1,extra=0,
             boost=0.,pressure=0.,keep=0.,only_pose=False,slide=1.,history=None,steer=None,pull=1.,bias=None,hint=None,depth_window=0.,depth_cost=.0035,midrange=False,
             local_stop=.0002,prior_scale=1.):
    n=len(keys);t0=time.perf_counter()
    if isinstance(start,str) or start is None:start=loaded()[start or closest_seed(keys)]
    if isinstance(start,dict):poses=[seed(start)]*n
    else:poses=[seed(s) for s in start]
    source=poses
    b0=poses[0]['base'];x0=poses[0]['root']
    nf=n if depth_window>0 else 0
    def origin(rows):
        if midrange:
            # The free common origin absorbs the center of the min/max stroke.
            # This allows asymmetric sets of holds, including many near one stop.
            dist=np.array([r['length'] for r in rows])
            return rows[0]['root']+(.5*(dist.min()+dist.max())-dist[0])*rows[0]['base'][:,0]
        return np.mean([r['root'] for r in rows],axis=0)
    if nf:x0=origin(poses)
    assert all(np.linalg.norm(r['base']-b0)+np.linalg.norm(rear(r)-rear(poses[0]))<1.e-6 for r in poses)
    def pack(rows):
        if not nf or rows is None:return rows
        # This constant offset fixes the deepest hold at the original extension.
        diff=1020.-max(a['length'] for a in rows)
        return [dict(a,length=a['length']+diff) for a in rows]
    f0=np.stack([r['tension'] for r in poses])
    prior=[]
    for r,k in zip(poses,keys):
        p=points(r)
        offset=env.t[k]['center_mm']-(p[49]+frame(p)[:,0]*83.)
        prior.append(p+offset*np.r_[np.linspace(0.,1.,50),np.ones(8)][:,None])
    aim=np.r_[lim]-[force,angle,angle*.8]
    N=n*12+6+nf
    indices=[np.r_[np.arange(i*12,(i+1)*12),np.arange(N-6,N)] for i in range(n)]
    good=best=None;best_score=ok_score=1.e15;bad=0;since=0
    scale=damping;stuck=0
    for it in range(steps):
        data=cov(env,keys,poses,aim,spare,view,7.,hard,extra=extra)
        def augmented(table,seq):
            vv=merit(table,seq,aim,low)
            if steer:
                _,gr,w=steer(seq[0]['base'],seq[0]['root'],it)
                vv=np.hypot(vv,np.linalg.norm(np.minimum(0.,gr)*w))
            return vv
        viol=augmented(data,poses)
        f=np.stack([r['tension'] for r in poses])
        b=poses[0]['base'];x=poses[0]['root']
        if nf:
            x=origin(poses)
            depth=np.array([(a['root']-x)@b[:,0] for a in poses])
            checks=np.stack([a['root'] for a in poses])-x-depth[:,None]*b[:,0]
            assert abs(checks).max()<1.e-7
        dr=Rotation.from_matrix(b@b0.T).as_rotvec()*100.
        rel=np.r_[dr,x-x0]
        err=np.min([z[-1] for z in data],axis=0)
        score=viol+(.00015*np.linalg.norm(f-f0)+.000022*np.linalg.norm(rel))*prior_scale
        if debug:print('it',it,'v',round(viol,4),'w',err.round(3),'m',compact(poses).round(3),'damp',round(scale,4),'t',round(time.perf_counter()-t0,2))
        if history is not None:history.append((score,err,poses))
        if score<best_score-1.e-7:best_score=score;best=poses;bad=0
        else:bad+=1
        if (not steer or min(steer(b,x,it)[1])>=-.15) and (not nf or np.ptp(depth)<=depth_window+1.e-6) and cap_all(poses,lim) and min(err[1:3])+spare>-.001 and err[3]+view>-.0001 and err[4]+spare>-.0001:
            if score<ok_score and all(check_static(env,r,k,lim) for k,r in zip(keys,poses)):
                good=poses;ok_score=score
                if viol<local_stop:break
        if good:
            since+=1
            if since>stop:break
        if it==steps-1 or bad>4 or stuck>5:break
        G=[];g=[];Q=[];M=[];E=[]
        scale_b=np.r_[[tilt]*3,[tilt*.21]*3]
        R=np.r_[np.full(12*n,control),np.full(nf,depth_cost),scale_b]
        M.append(np.diag(R));E.append(np.r_[(f-f0).ravel(),depth if nf else np.zeros(0),rel]*R)
        def at_hold(mat,ix,i):
            u=project(mat,ix,N)
            if nf:
                u[:,n*12+i]=mat[:,-3:]@b[:,0]
                u[:,-6:-3]+=.01*depth[i]*(mat[:,-3:]@left(b[:,0]))
            return u
        def increment(dy,i,rate):
            t=dy[indices[i]].copy()
            if nf:t[-3:]+=depth[i]*(change(b,t[12:15]*rate)[:,0]-b[:,0])/rate
            return t
        if steer:
            A,h,w=steer(b,x,it)
            G.append(project(A,np.arange(N-6,N),N));g.append(h);Q.append(w)
        if bias is not None:
            t0b,goal,mask=bias
            M.append(project(np.diag(mask),np.arange(N-6,N),N))
            E.append(mask*np.r_[100.*Rotation.from_matrix(b@t0b.T).as_rotvec(),x-goal])
        for i,((l,A,h,q,sg),ix) in enumerate(zip(data,indices)):
            G.append(at_hold(A,ix,i));g.append(h);Q.append(q)
            use=np.r_[np.arange(9,49,8),49,50,53,54,57]
            weight=soft*np.r_[[.52]*5,[1.]*5]
            M.append(at_hold((l.J[use]*weight[:,None,None]).reshape(-1,18),ix,i))
            E.append(((l.P[use]-prior[i][use])*weight[:,None]).ravel())
            if hint is not None:
                ids,des,wh=hint[i]
                M.append(at_hold((l.J[ids]*wh[:,None,None]).reshape(-1,18),ix,i))
                E.append(((l.P[ids]-des)*wh[:,None]).ravel())
            if pressure:
                for index in np.flatnonzero(f[i]>lim[0]-3.):
                    M.append(np.eye(N)[ix[index]:ix[index]+1]*pressure)
                    E.append(np.r_[(f[i,index]-lim[0]+4.)*pressure])
        G=np.vstack(G);g=np.concatenate(g);Q=np.concatenate(Q)
        W=np.vstack(M);e=np.concatenate(E)
        reg=np.r_[[1.]*(12*n),[.19]*nf,[1.]*3,[.18]*3]
        W=np.vstack([W,np.diag(reg*scale)])
        e=np.r_[e,np.zeros(N)]
        radii=np.r_[[6.3]*3,[36.]*3]*slide
        delta=min(9.,max(.25,5./(1.+scale*.12)))
        depth_min=np.clip(-depth_window*.499-depth,-32.,18.) if nf else np.zeros(0)
        depth_max=np.clip(depth_window*.499-depth,-18.,32.) if nf else np.zeros(0)
        lo=np.r_[np.maximum(np.minimum(low-f,1.),-delta).ravel(),depth_min,-radii]
        hi=np.r_[np.minimum(np.maximum(aim[0]-f,-1.),delta).ravel(),depth_max,radii]
        try:
            step=bounded_fit(W,e,lo,hi,G,-g,loss=Q*11.,damping=.001)
        except ValueError:break
        if np.linalg.norm(step)<1.e-5:break
        if slide==0:step[-6:]=0.
        maxmotion=max(np.linalg.norm(z[0].J@step[ix],axis=1).max() for z,ix in zip(data,indices))
        if nf:
            maxmotion=max(np.linalg.norm(z[0].J@increment(step,i,1.)+step[n*12+i]*b[:,0],axis=1).max() for i,z in enumerate(data))
        rate=min(1.,trust/(maxmotion+1.e-8))
        if maxmotion<.005 and np.linalg.norm(step)<.03:break
        best2=None;mer=1.e8
        for frac in (1.,.54,.24,.10,.04):
            rt=rate*frac
            try:
                alt=[update(z[0],increment(step,i,rt),rt,feed_delta=step[12*n+i]*rt if nf else 0.) for i,z in enumerate(data)]
                altval=augmented(cov(env,keys,alt,aim,spare,view,3.,hard,False),alt)
                if altval<mer:best2=alt;mer=altval;relrate=frac
                if mer<viol*(1.-rt*.32) or mer<.02:break
            except (ValueError,np.linalg.LinAlgError):continue
        if best2 is None:break
        if mer>viol*1.02 and it and scale<1.7:
            scale*=2.9
            stuck+=1
            continue
        if mer>viol*1.16 and it>4:
            if good:break
            if bad==2:poses=best
        if mer>viol*.993:stuck+=1
        else:stuck=0
        if relrate<.5:scale=min(3.,scale*1.85)
        elif relrate>=.99 and mer<viol*.9:scale=max(.022,scale*.73)
        else:scale=max(.027,scale*.94)
        poses=best2
    return pack(good),pack(best),best_score
def cap_all(poses,lim):return all(cap(r,lim) for r in poses)
def test(env,keys,var='c',start=None,ev=0,debug=0,**opts):
    t=time.perf_counter();name=short(keys)
    try:
        sol,b,s=optimize(env,keys,start,debug=debug,**opts)
        print("OPT",var,name,int(bool(sol)),round(s,3),compact(sol or b).round(3),'time',round(time.perf_counter()-t,2),flush=True)
        p=Z/'trial'/((var if sol else 'x'+var)+'_'+name+'.npz')
        store(p,keys,sol or b)
        if sol and ev:evaluate(env,p,trycount=ev)
        return sol,b
    except Exception:traceback.print_exc();return None,None
def trial(env):
    p=panels()
    groups=runs()+[p['B'][:2],p['W'],p['T2'][:4],p['T2'][6:10],p['T2'][-4:],p['T2'][:2],p['T2'][6:8],p['T2'][-2:]]
    groups=groups[20:]+groups[:20]
    for kk in groups:
        name=short(kk)
        if any((Z/'cases').glob('*_'+name+'.npz')):continue
        test(env,kk,steps=24,ev=1)
if __name__=='__main__':
    env=Scene()
    if not sys.argv[1:]:trial(env)
    else:
        for k in sys.argv[1:]:
            init=None
            if '/' in k:ks,init=fetch(Z/(k+'.npz'))
            else:ks=list(map(key,k.split(',')))
            test(env,ks,'p',init,debug=1,**json.loads(os.getenv('OPT','{}')))
