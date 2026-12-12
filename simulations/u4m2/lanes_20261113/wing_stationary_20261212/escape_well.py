"""Use directional hints to search other equilibria. Remove hints before routing or scoring."""
from redivide import *
def ray_hint(k,q,sign,component,strength=0.5,indices=None):
    # Ask for mild changes in orientation, not a new camera window.
    a,b=component
    vals={name:frame(points(x))[a,b]+s for name,x,s in zip(k,q,np.broadcast_to(sign,(len(k),)))}
    active=set(k if indices is None else [k[i] for i in indices])
    def guide(l,key):
        if key not in active:return np.zeros((0,l.J.shape[-1])),np.zeros(0),np.zeros(0)
        F=frame(l.P);df=frame(l.J)
        x=np.r_[F[a,b]-vals[key]]*55.
        j=df[a,b][None]*55.
        return np.vstack([j,-j]),np.r_[x,-x]+.04,np.r_[strength,strength]
    return guide
def search(e,source,name,hints,at=-1,fixed=False,go=True):
    path=next((Z/'atlas').glob(source+'_*.npz'))
    k,w=fetch(path)
    depth=0. if fixed else 214.
    assert np.ptp([x['length'] for x in w])<depth+1e-6
    if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
    for it,(mode,level) in enumerate(hints):
        tag=name+'v'+str(it)
        if (Z/'atlas'/('x'+tag+'_'+short(k)+'.npz')).is_file():continue
        try:
            i,j=mode
            rot=np.linspace(-level,level,len(k)) if i<0 else level
            e.discovery_bias=ray_hint(k,w,rot,(abs(i),j),strength=.40 if abs(level)<.18 else .25,indices=None if at==-1 else at)
            aim=dict(tight,spare=.001,view=.004,stop=6,steps=13,damping=.016,trust=22.,depth_window=depth,midrange=True,depth_cost=.00022,prior_scale=.05)
            aim.pop('strict')
            try:
                _,q,val=optimize(e,k,w,**aim)
            finally:e.discovery_bias=None
            setp=dict(tight,depth_window=depth,midrange=True,steps=31,trust=21.,depth_cost=.00011,prior_scale=.013,
                    control=.00008,soft=.00006,tilt=.00016,damping=.01)
            sol,f=fit(e,k,tag,q,'atlas',3,**setp)
            if sol:
                if go and runpass(e,f):return True
                if not go:return True
        except (ValueError,AssertionError,np.linalg.LinAlgError) as err:print('skip',tag,repr(err)[:100])
    return False
def elbows(e):
    alt=[((0,1),-.115),((0,1),.13),((2,0),.085),((2,0),-.083),((-2,0),.111),((-2,0),-.121),((0,1),.26),((0,1),-.25),((0,0),-.1),((0,0),.06),((2,1),-.24),((2,1),.24)]
    alt2=[((0,2),.13),((0,2),-.12),((2,0),.09),((2,0),-.1),((-2,0),.14),((-2,0),-.16),((0,2),.24),((0,2),-.27),((0,0),-.09),((0,0),.09)]
    for i in range(0,12,2):
        if search(e,'xskyT216u21a2','yaw'+str(i),alt[i:i+2]):return
        if search(e,'xarcT29t17i0','roll'+str(i),alt2[i:i+2]):return
        have_mid=search(e,'xskyT210u17a0b','esc'+str(i),alt2[i:i+2])
        have_front=search(e,'xarcT20t10i0k','yawtop'+str(i),alt[i:i+2])
        if have_front and have_mid:return
def anchored_pairs(e):
    h=[(x,s*u) for u in (.13,.25,.05,.36) for x in ((0,2),(2,0),(0,1),(-2,0)) for s in (-1.,1.)]
    for pat in ['xexact7','xexact8','xix3n1b','xholdup13t18s2z4','xix4n0b']:
        if not any((Z/'atlas').glob(pat+'_*.npz')):continue
        search(e,pat,'h'+pat,h,fixed=True)
if __name__=='__main__':
    for method in sys.argv[1:]:globals()[method](Scene())
