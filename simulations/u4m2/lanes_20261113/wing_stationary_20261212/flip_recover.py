"""Connect opposite panels using fully loaded, clearance-seeking steering waypoints.

Back both endpoints away from the contact boundary before turning. Keep the
shaft axis, rear and roll fixed, and allow the shaft to slide between exposures.
No waypoint is counted as a shot.
"""
from free_return import *

def between(e,a,b,width=.28,steps=9):
    ts = np.linspace(0.,1.,steps)
    via=[]
    for t in ts:
        m=a if t==0. else b if t==1. else interpolate(a,b,t)
        clear=width+np.sin(np.pi*t)**2*min(3.,width*5.)
        t0=m
        if not check_static(e,m) or distances(e.G,points(m)).min()<clear:
            t0=None
            for frac in [1.,.45,.15,.035]:
                t0=back_off(e,m,space=clear*frac,keep=min(.085,clear*frac*.22),steps=19)
                if t0:break
        if not t0:
            print('No safe waypoint',t,round(m['length'],3),flush=True)
            return
        via.append(t0)
    res=[a]
    for i,(x,y) in enumerate(pairwise([a]+via+[b])):
        if x is y:continue
        side=branch(e,x,y,gap=width*.64,grid=5,cost=[16]) or branch(e,y,x,gap=width*.36,grid=5,cost=[16])
        if not side:
            print('No link',i,len(via),fastcheck(e,x,y,grid=5)[:2],round(x['length'],2),round(y['length'],2),flush=True)
            return
        if side[0] is y:side=side[::-1]
        assert side[0] is x and side[-1] is y
        res.extend(side[1:])
    return res

def cross(e,f,tag):
    k,q=fetch(f)
    if any(not check_static(e,r,t) for t,r in zip(k,q)):
        raise ValueError('Check the requested poses')
    h=Z/'stand'/(tag+'.npz')
    if not h.exists():
        p=[q[0]];labels=[k[0]]
        for i,(a,b) in enumerate(pairwise(q)):
            if k[i][1]==k[i+1][1]:
                w=bypass(e,a,b)
            else:
                w=None
            if not w:
                for width,steps in [(.28,9),(.74,13),(.15,13),(1.15,15),(.075,17)]:
                    try:w=between(e,a,b,width,steps)
                    except (ValueError,AssertionError,np.linalg.LinAlgError):continue
                    if w:break
            if not w:return False
            print('Traverse',k[i],k[i+1],len(w),round(duration(w),3),flush=True)
            labels+=['']*(len(w)-2)+[k[i+1]]
            p.extend(w[1:])
        print('Scan',len(p),np.ptp([r['length'] for r in p]),flush=True)
        store(h,labels,p)
    return departure(e,h,tag,[dict(mode=0,dt=19.,depth=1.3),dict(mode=0,dt=18.,depth=9.,spare=.67)]+options_exit(),slots=8,maxtries=56,logbest=True)
if __name__=='__main__':
    e=Scene()
    for s in sys.argv[1:]:
        try:
            f=next((Z/'atlas').glob(s+'_*.npz'))
            print('CROSS',s,cross(e,f,'flip'+f.stem),flush=True)
        except (AssertionError,ValueError,np.linalg.LinAlgError,StopIteration):traceback.print_exc()
