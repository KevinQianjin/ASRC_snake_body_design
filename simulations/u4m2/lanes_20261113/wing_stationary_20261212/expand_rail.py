"""Attach neighboring end holds while preserving the previously reached positions."""
from rigid_mount import *
def crop(e,sk,keys,q,by,angle=0.,align=0.,mirror=False):
    R=matrix(angle)
    old=positions(e,keys)
    if mirror:
        q=[mirror_state(x,'z') for x in q]
        old=old*[1.,1.,-1.]
    new=positions(e,sk)
    m=old.mean(axis=0)
    shift=align*(new.mean(axis=0)-m)
    d=old+shift
    r=[dict(x,base=R@x['base'],root=m+R@(x['root']-m)+shift) for x in q]
    p=[]
    for x in new:
        D=np.linalg.norm(x[None]-d,axis=1)
        i,j=np.argsort(D)[:2]
        y=r[i]
        dd=d[j]-d[i];along=(x-d[i])@dd/(dd@dd)
        if abs(along)>.001 and along>=0:
            try:y=interior(y,r[j],np.clip(along,0.,1.))
            except (ValueError,np.linalg.LinAlgError):pass
        if along<0 and by:
            shift=(r[j]['length']-r[i]['length'])*along*by
            y=plate(y,np.clip(shift,-23.,23.))
        p.append(y)
    return p
def extend(e,sk,label,init,size,scalar=.0018,modes=(0,2,5),cap=22,short=False,skip_exit=False):
    options=dict(tolerance,depth_window=size,steps=24,trust=29.,depth_cost=scalar,tilt=.003,control=.0014,
                 soft=.0009,damping=.023)
    failed=(Z/'atlas'/('x'+label+'_'+globals()['short'](sk)+'.npz'))
    src=init
    if short and len(sk)>3:
        sg=[sk[0],sk[-1]]
        u,c=fit(e,sg,label,[init[0],init[-1]],'seed',3,**options)
        if u is None:return
        src=average(e,sk,sg,u,False,1)
    q,f=fit(e,sk,label,src,'atlas',3,**options)
    if not q:
        if not f.exists():return
        _,v=fetch(f)
        val=merit(cov(e,sk,v,np.r_[LIM],0.,0.,4.,2.,False),v,np.r_[LIM],2.5)
        if val>.13:return
        q,f=fit(e,sk,label+'b',v,'atlas',3,**dict(tight,depth_window=size,depth_cost=.0003,steps=26))
    if q:
        print('EXPANDED',f.stem,'depth',round(np.ptp([r['length'] for r in q]),2),flush=True)
        if skip_exit or trycourse(e,f,cap=cap,opts=modes,save='range'):return f
    return None
def grow(e,group,x,y,templates,tag,window=96.,quick=0):
    sk=panels()[group][x:y]
    for i,d in enumerate(templates):
        src,ax,b,h,m=d
        files=sorted((Z/'cases').glob(src+'*.npz'))
        if not files:continue
        key0=files[0].stem
        keys,q=load_views(key0)
        code=tag+group+str(x)+'u'+str(y)+'a'+str(i)
        try:
            init=crop(e,sk,keys,q,b,ax,h,bool(m))
            f=extend(e,sk,code,init,window,short=(i>=quick and quick>0),cap=27)
            if f:return f
        except (AssertionError,ValueError,np.linalg.LinAlgError) as err:print('reject',code,repr(err)[:93],flush=True)
def first(e):
    A='stationup0t7';B='stationup0t6';C='stationup13t18';D='stationup17t21';E='stationup18t21'
    G='advaz7q13';H='solmx1p';I='link0w0v0'
    front=[(A,0,1,0,0),(A,0,0,.6,0),(A,7,1,.3,0),(B,-8,0,0,0),(I,0,0,1,0),(C,0,0,1,1),(G,-25,0,1,0),(E,0,0,1,1)]
    rear=[(D,0,1,0,0),(E,0,1,.44,0),(D,7,0,.5,0),(D,-8,0,0,0),(E,16,1,.75,0),(A,0,1,1,1),(C,0,0,1,0)]
    mid=[(G,0,0,.4,0),(C,0,1,.75,0),(H,0,1,.5,0),(C,15,1,1,0),(G,18,0,.64,0),(A,0,0,1,1),(H,18,1,1,0),(G,-9,1,.65,0)]
    for n,g in [((0,9),front),((9,17),mid),((16,21),rear),((0,8),front),((8,16),mid),((8,17),mid),
        ((9,16),mid),((15,21),rear),((7,16),mid),((0,10),front),((10,17),mid)]:
        grow(e,'T2',*n,g,'sky',window=126.,quick=4)
def lower(e):
    A='pulln2';B='link0ll6';C='link0ll10';D='stationlo16t19';E='stationzig303234';G='stationzig3236'
    H='swiftre0t3';I='n0_164';J='swiftre4t4';Q='a_172';P='k2_150';W='z1_140';V='g1_128'
    cases=[(7,12,[B,C,A,V]),(11,15,[C,V,E,B]),(10,15,[C,B,E,V]),(6,11,[B,A,C,V]),
           (0,7,[A,B,C]),(0,8,[A,B,C]),(17,19,[D,G,E,B]),(18,22,[W,H,P]),(19,23,[H,W,P]),
           (32,38,[I,Q,J]),(33,38,[I,Q,J]),(29,34,[J,I,Q]),
           (21,25,[H,P,I]),(24,28,[P,J,I]),(28,32,[J,I,Q]),(27,33,[J,I,Q]),
           (21,26,[H,J,I]),(22,27,[H,P,J]),(25,30,[J,P,I]),(30,34,[I,J,Q])]
    for a,b,c in cases:
        templates=[(src,0,1.,.35,0) for src in c]+[(c[0],-7,0,0,0),(c[1],7,0,.75,0),(c[1],-12,1,1,0),(c[2],13,0,1,0)]
        grow(e,'L',a,b,templates,'extend',window=93.,quick=4 if b-a>=5 else 0)
if __name__=='__main__':
    e=Scene()
    for name in sys.argv[1:]:globals()[name](e)
