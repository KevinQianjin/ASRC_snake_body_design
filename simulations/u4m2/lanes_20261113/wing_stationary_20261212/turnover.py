"""Fit upper targets by steering and retracting inside a floor visit.

Use a single continuous arm and one carrier. First aim the loaded arm at
the upper fastener along each candidate fixed line of insertion. Then optimize
the mount and all individual forces together. A static fit must still obtain a
clear in-bay connection, approach and exit before being admitted as a visit.
"""
from borrow_view import *
def initial_roof(e,k,r,dirz=0.,seed_mode=0,steps=26,debug=0):
    d=r['base'][:,0]
    B=r['base']
    T=np.array(e.t[k]['center_mm'])
    anchor=rear(r)
    if seed_mode==0:
        # Reduce both differential loads using force continuation.
        p=r
        g=r['tension'].copy().reshape(3,4);f=g.copy()
        f[:]=.5*(g+np.roll(g,2,axis=1))
        f[0]=.4*f[0]+.6*g[0]
        for u in np.linspace(0.,1.,9)[1:]:
            p=state(correction(p['z'],((1-u)*g+u*f).ravel(),B,iterations=21),r['root'],r['length'])
    elif seed_mode==1:
        p=r
    elif seed_mode==2:
        # Pass a lightly bent upper pose through a sequence of loaded
        # fixed-length orientations. A zero-configuration force solve can
        # switch equilibrium branches and is unsuitable as an initializer.
        spec,v=prior('joinroof1T20v9' if d[2]>0. else 'stationup17t21')
        p=place(v[len(v)//2],B,r['root'],r['length'])
    else:
        spec,v=prior(seed_mode)
        a=min(range(len(v)),key=lambda i:abs(int(spec[i][3:])-int(k[3:])))
        p=place(v[a],B,r['root'],r['length'])
    # First take most of the feed error out geometrically.
    vector=np.r_[-.082,np.sqrt(1.-dirz**2-.082**2),dirz]
    origin=T-vector*82.+np.r_[9.,0.,0.]
    offset=(origin-points(p)[49])@d
    p=plate(p,np.clip(offset,-290.,130.))
    best_pose=p
    best=1.e5
    for j in range(steps):
        l=linear(p,False,np.r_[LIM]-[.003,.003,.001])
        f=p['tension'];P=l.P
        def compact(mat):
            return np.column_stack([mat[:,:12],mat[:,12:]@d])
        M=compact(l.J[49])
        look=frame(P)[:,0];dlook=compact(frame(l.J)[:,0])
        # Guide the initial turn without picking a final roll or optical ray.
        gain=1. if j<4 else (.3 if j<9 else .026)
        W=np.vstack([M*gain,dlook*gain*56.,np.diag([.043]*12+[.014])])
        err=np.r_[(P[49]-origin)*gain,(look-vector)*gain*56.,np.zeros(13)]
        ang_j=compact(l.B);ang_h=l.b
        v,g=basic(e,P,l.J,.01,8.)
        va,ga=compact(v),g
        if j>=3 and look[1]>.49:
            u,w=optics(e.w,e.g,e.t[k],P,l.J,.009,6.)
            jj=compact(u);dd=w
        else:jj=np.zeros((0,13));dd=np.zeros(0)
        G=np.vstack([ang_j,va,jj]);H=np.r_[ang_h,ga,dd]
        weights=np.r_[[2.4]*len(ang_h),[.18 if j<7 else .95]*len(ga),[1.1]*len(dd)]
        if look[1]>.61:
            val=np.linalg.norm(np.minimum(H,0.)*weights)+1.e-5*np.linalg.norm(err)
            if val<best:best=val;best_pose=p
            if val<.01 and check_static(e,p,k):break
        step=bounded_fit(W,err,np.r_[np.maximum(np.minimum(2.502-f,4.),-9.),-40.],
            np.r_[np.minimum(np.maximum(25.998-f,-4.),9.),40.],G,-H,loss=weights*(1.6 if j<7 else 8.),damping=.016)
        t=np.r_[step[:12],0.,0.,0.]
        rate=min(1.,39./(np.linalg.norm(l.J@t+step[-1]*d,axis=1).max()+.0001))
        if debug:print('seed',j,round(best,3),P[49].round(1),look.round(2),round(rate,4),flush=True)
        for a in (1.,.54,.21,.09):
            try:
                p=update(l,t,a*rate,rotate=False,feed_delta=step[-1]*a*rate)
                assert np.linalg.norm(rear(p)-anchor)<1.e-6
                break
            except (ValueError,np.linalg.LinAlgError):pass
        else:break
    return best_pose,best
def attempt(e,source,k,it,variant,dirz=0.,layout=0,skip_weak=True):
    h,q=prior(source)
    if len(h)>7 and layout==0:
        idx=sorted(set([0,len(h)//2,len(h)-1]))
    else:idx=[0,len(h)-1]
    if layout==1:idx=[0,len(h)-1]
    r=q[len(h)//2]
    p,best=initial_roof(e,k,r,dirz,variant,steps=24)
    print('FIXED',source,k,it,'loss',round(best,4),'axis',frame(points(p))[:,0].round(2),'feed',round(p['length']-r['length'],1),flush=True)
    if best>85. and skip_weak:return
    code='mix'+source[:12].replace('_','')+k[3:]+'v'+str(it)
    pars=dict(tight,depth_window=485.,midrange=True,depth_cost=.000075,tilt=.00082,control=.0007,soft=.0008,prior_scale=.058,damping=.021,steps=31,trust=36.)
    for stage,active in enumerate([idx,list(range(len(h)))]):
        keys=[h[j]for j in active]+[k]
        if not stage:seed=[q[j]for j in active]+[p]
        else:seed=average(e,h,kk[:-1],old[:-1],False,1)+[old[-1]]
        region='atlas' if stage else 'seed'
        sol,path=fit(e,keys,code,seed,region,3,**pars)
        if not sol:
            if not path.exists():return
            v=fetch(path)[1];d=quality_test(e,keys,v)
            if d>3.:return
            v,ok,g=refine(e,keys,v,steps=34,safety=.48,spread=485.)
            print('PARTIAL',code,short(keys),round(d,5),round(g,6),ok,flush=True)
            path=Z/'atlas'/(('' if ok else 'x')+'mr'+code+'_'+short(keys)+'.npz')
            store(path,keys,v)
            if not ok:return
            sol=v
        kk=keys;old=sol
    print('TURNOVER',short(kk),path.stem,flush=True)
    return connect_all(e,path)
def run(e):
    T=panels()['T2']
    batches=[('rspan0_125,',9),('n0_143,145,147,149,151',9),('link0rpcv1',9),
        ('n0_153,155,157,159',9),('rspan0_15,',9),('wide1_163',16),
        ('joinborderR22',9),('rspan0_15,',0),('wide1_163',20),('joinborderR18',9)]
    for it,(v,angle) in enumerate([(0,.18),(2,.44),(1,.0),('rangeskyT29u16',.29),(2,-.26),(0,-.48)]):
        if len(sys.argv)>1 and it<int(sys.argv[1]):continue
        for s,a in batches:
            try:
                _,q=prior(s)
                signed=-angle if q[0]['root'][2]>0. else angle
                if attempt(e,s,T[a],it,v,signed):return
            except (ValueError,AssertionError,np.linalg.LinAlgError) as ex:
                print('SKIP',it,s,repr(ex)[:70],flush=True)
if __name__=='__main__':run(Scene())
