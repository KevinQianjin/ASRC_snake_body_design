"""Retarget both sides of the paired floor rows with a common sliding rail.

Generate physically distinct starting directions, preserving gravity when
carrying a solution across the longitudinal plane. Fit all true target and
wall constraints, then solve the approach and withdrawal independently.
"""
from borrow_view import *
def graft_near(e,k,source,dims,yaw=0.,bias=1.,slope=0.,local=.0):
    h,p=prior(source)
    p=[mirror_state(s,dims) if dims else s for s in p]
    R=matrix(yaw);X=positions(e,k);old=positions(e,h)
    old*=np.r_[(-1 if 'x' in dims else 1),1.,(-1 if 'z' in dims else 1)]
    mid=old.mean(axis=0)
    shift=(X.mean(axis=0)-mid)*bias
    ref=mid+shift+(old-mid)@R.T
    p=[dict(r,base=R@r['base'],root=mid+shift+R@(r['root']-mid))for r in p]
    weights=np.r_[1.+local,1.,1.]
    index=np.argmin(np.linalg.norm(weights*(X[:,None]-ref[None]),axis=2),axis=1)
    q=[p[i] for i in index]
    if slope:q=[plate(r,s) for r,s in zip(q,np.linspace(-slope/2,slope/2,len(k)))]
    return q
def solve_floor(e,g,l,h,code,seedname,mirror,angle,bias,travel,near,manner):
    k=panels()[g][l:h]
    if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
    name=code+g+str(l)+'t'+str(h)
    q=graft_near(e,k,seedname,mirror,angle,bias,travel,near)
    params=dict(tight,depth_window=432.,midrange=True,depth_cost=.000083,prior_scale=.082,steps=25,trust=35.,damping=.024,hard=2.4)
    if manner:
        sub=sorted(set([0,len(k)-1]+([1] if manner==2 else [])+([len(k)-2] if manner==3 else [])))
        sk=[k[i] for i in sub]
        src=[q[i] for i in sub]
        r,f=fit(e,sk,name,src,'seed',3,**dict(params,steps=22))
        if not r:
            if not f.exists():return False
            r=fetch(f)[1]
            if quality_test(e,sk,r)>.9:return False
        q=average(e,k,sk,r,False,1)
        if manner>1:
            for i,v in zip(sub,r):q[i]=v
    p,f=fit(e,k,name,q,'atlas',3,**params)
    if not p:
        if not f.exists():return False
        q=fetch(f)[1];val=quality_test(e,k,q)
        if val>.34:return False
        p,ok,v=refine(e,k,q,steps=31,safety=.52)
        print('FLOOR',name,round(val,5),round(v,6),int(ok),flush=True)
        f=Z/'atlas'/(('' if ok else 'x')+'dual'+name+'_'+short(k)+'.npz')
        store(f,k,p)
        if not ok:return False
    print('AVAILABLE',g,l,h,f.stem,round(np.ptp([r['length'] for r in p]),2),flush=True)
    return connect_all(e,f)
def trials(e,g,l,h,sources,first,stop):
    for m in range(first,stop):
        key=sources[m%len(sources)]
        prefix,dim=key.split(':') if ':' in key else (key,'')
        mode=m//len(sources)
        angle,bias,t,near,method=[(0.,1.,0.,2.3,0),(0.,.46,0.,1.,1),
                    (-7.,.89,0.,.25,0),(8.,1.,0.,1.5,2),(0.,.52,18.,0.,3),
                    (12.,.78,29.,1.,0),(-16.,.27,-9.,.3,0),(0.,.1,0.,.25,3)][mode%8]
        try:
            if solve_floor(e,g,l,h,'road'+str(m)+'k',prefix,dim,angle,bias,t,near,method):
                return True
        except (AssertionError,ValueError,StopIteration,np.linalg.LinAlgError) as exc:
            print('miss',g,l,h,prefix,repr(exc)[:74],flush=True)
    return False
def right(e):
    r0='rspan0_125,';r1='link0rpcv';r2='rspan0_141,';r3='joinborderR18';r4='spanfiberR21';r5='n0_143,';r6='rspan0_129,'
    alt='stationlo16t19:x';back='stationcols384042:x'
    grid=[(16,21,[r3,r1,r2,r3+':z',r1+':z',r6,alt,back,r5+':z',r4]),
          (20,29,[r4,r5,'link0right9','rspan0_15,:z',r0+':z']),
          (16,20,[r1,r2,r3,r1+':z',r6,alt,back,r5+':z']),
          (19,29,[r4,r5,'link0right9','rspan0_15,:z',r0+':z']),
          (10,18,[r6,r0,'link0right7',r1,r4+':z',r3+':z'])]
    for stage in range(8):
        for a,b,bank in grid:
            if stage>=3 and a in (19,10):continue
            if trials(e,'R',a,b,bank,stage*len(bank),(stage+1)*len(bank)):
                if (a,b) in ((16,21),(19,29),(10,18)):return
                others=(20,29)if a==16 else(16,20)
                if any((Z/'cases').glob('*_'+short(panels()['R'][slice(*others)])+'.npz')):return
def left_floor(e):
    a='stationlo16t19';b='stationcols384042';c='stationzig262830';d='stationlo21t25'
    jobs=[(16,21,[a,b,'stationcols343638','joinborderR18:x','rspan0_141,:x','link0rpcv:x']),
         (12,17,[c,a,'stationlo13t17','link0ll10','rspan0_125,:x']),
         (17,21,[b,a,'z1_140',d,'rspan0_141,:x','link0rpcv:x']),
         (16,20,[a,b,'stationcols343638',c,'joinborderR18:x','link0rpcv:x']),
         (20,25,[d,'swiftre0t3',b,'g1_128:z','n0_143,:x']),
         (30,38,['cornerborderL33','wide1_163:x','rspan0_15,:xz','cornerextendL0:z','joinborderL25v30'])]
    for stage in range(4):
        for i,j,bank in jobs:
            if trials(e,'L',i,j,bank,stage*len(bank),(stage+1)*len(bank)):
                if (i,j) in ((16,21),(30,38)):return
                other={(12,17):(17,21),(17,21):(12,17),(16,20):(20,25),(20,25):(16,20)}[i,j]
                if any((Z/'cases').glob('*_'+short(panels()['L'][slice(*other)])+'.npz')):return
if __name__=='__main__':
    e=Scene()
    for name in sys.argv[1:]:globals()[name](e)
