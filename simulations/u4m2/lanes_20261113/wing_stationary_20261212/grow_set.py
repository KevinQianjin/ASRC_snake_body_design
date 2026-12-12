"""Track new target groups gradually from the closest existing scan windows.

Only the initializer moves the virtual aiming objective. All ray intersections,
static acceptance tests, stored subjects and path replay use the registered CAD.
"""
from joint_slack import *
def init_group(e,k,source,tune):
    name=max((Z/'cases').glob(source+'*.npz'),key=lambda f:len(f.name))
    old,q=load_views(name.stem)
    v=positions(e,k);w=positions(e,old)
    # Prefer the same physical row for the alternating lower-skin pattern.
    mult=3.2 if tune in (0,2) else 1.
    d=np.linalg.norm((v[:,None]-w[None])*[mult,1.,1.],axis=-1)
    near=d.argmin(axis=1)
    if tune==2:near=np.rint(np.linspace(0,len(q)-1,len(k))).astype(int)
    return [q[i] for i in near],w[near]-v
def continue_group(e,k,source,tune,name,lock=False):
    q,offset=init_group(e,k,source,tune)
    if lock:assert np.ptp([r['length'] for r in q])<1e-6
    depth=0 if lock else 215.
    t0=time.monotonic()
    steps=[.34,.70,.92] if tune==0 else [.51,.82] if tune==1 else [.16,.42,.66,.88]
    for level in steps:
        synthetic=SimpleNamespace(centers=e.w.centers.copy(),tri=e.w.tri,normals=e.w.normals,first_hit=e.w.first_hit)
        for s,h in zip(k,offset):
            i=e.t[s]['owner'];synthetic.centers[i*5:i*5+5]+=(1.-level)*h
        e.seed_window=synthetic
        try:
            params=dict(tight,steps=12,depth_window=depth,midrange=True,tilt=.002,control=.002,soft=.001,
                      depth_cost=.0005,trust=24.,prior_scale=.2,damping=.019)
            params.pop('strict')
            _,q,err=optimize(e,k,q,**params)
        finally:del e.seed_window
        if err>6.:print('far',name,short(k),level,round(err,4),flush=True);return
    ww=dict(tight,steps=25,depth_window=depth,midrange=True,depth_cost=.0002,prior_scale=.018)
    v,f=fit(e,k,name,q,'atlas',3,**ww)
    if not v:
        if not f.exists():return False
        q=fetch(f)[1]
        err=merit(cov(e,k,q,np.r_[LIM],0.,0.,5.,2.,False),q,np.r_[LIM],2.5)
        if err>.34:return False
        q,sol,val=solve_minimax(e,k,q,lock=lock,time_steps=23)
        print('edge',name,short(k),round(val,5),round(time.monotonic()-t0,1),flush=True)
        if not sol:return False
        f=Z/'atlas'/(name+'m_'+short(k)+'.npz')
        store(f,k,q)
    assert not hasattr(e,'seed_window')
    return runpass(e,f)
def task(e,data,tunes,lock=False):
    for t in tunes:
        for j,(grp,a,b,refs) in enumerate(data):
            targets=panels()[grp][a:b]
            if any((Z/'cases').glob('*_'+short(targets)+'.npz')):continue
            for n,src in enumerate(refs):
                if not any((Z/'cases').glob(src+'*.npz')):continue
                try:
                    name='fiber'+grp+str(a)+'v'+str(b)+'f'+str(n)+'s'+str(t)
                    if continue_group(e,targets,src,t,name,lock):break
                except (ValueError,AssertionError,np.linalg.LinAlgError) as err:print('skip',name,repr(err)[:86],flush=True)
def roof(e):
    refs=[('T2',16,21,['stationup17t21','stationup18t21']),('T2',9,17,['rangeskyT29u16','joinroof1T28v15']),
        ('T2',0,10,['joinroof1T20v9h2r','rangeskyT20u8']),('T2',10,17,['rangeskyT29u16','stationup13t18'])]
    task(e,refs,[0,2])
def lower(e):
    lower=[('R',17,22,['joinborderR18v23h1','n0_143','link0rpcv1']),('R',10,17,['rspan0_125','rspan0_129']),
        ('R',16,21,['joinborderR18v23h1','link0rpcv1']),('R',21,29,['joinborderR22v29','n0_153']),
        ('L',12,17,['stationzig262830','stationlo13t17']),('L',17,21,['stationcols3840','stationlo16t19']),
        ('L',16,20,['stationlo16t19','stationcols3840']),('L',20,25,['stationlo21t25','swiftre0t3']),
        ('L',30,38,['cornerborderL33v38','rangeextendL30u34']),('L',25,31,['joinborderL25v30','joinborderL25v29']),
        ('L',31,38,['cornerborderL33v38','joinborderL34v38']),
        ('R',10,18,['rspan0_125','link0right7_125']),('R',16,22,['joinborderR18v23h1','link0rpcv1']),
        ('R',0,11,['rspan0_15,','wide0_15,']),('R',11,18,['rspan0_125','rspan0_129'])]
    task(e,lower,[0,1,2])
def strict(e):
    ins=[('T2',17,19,['tr2v1_245','solmx1p','e5_260,263']),('L',16,19,['r0_134','z0_134']),
         ('T2',13,18,['solmx1p','tr2v1_245']),('L',17,19,['z0_134','r0_134']),('T2',0,7,['link0w0v0','link0tp0k2'])]
    task(e,ins,[0,1,2],True)
if __name__=='__main__':
    e=Scene()
    for arg in sys.argv[1:]:globals()[arg](e)
