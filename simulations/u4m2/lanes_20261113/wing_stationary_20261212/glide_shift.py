"""Reuse a staggered pattern by fitting a horizontal rigid motion about its target centroid.

Yawing the complete fixture before entry preserves the gravity vector. Select
seed yaws using the actual bottleneck at the three panels, then jointly solve
the common axis and the twelve independent winch loads at each hold.
"""
from lip_guard import *
from scipy.optimize import minimize_scalar

def window(e,src,reflect,ids,rank=0):
    k,q=prior(src)
    pos=positions(e,k)*[(-1. if d in reflect else 1.)for d in 'xyz']
    goal=positions(e,ids)
    d=pos[:,2]
    ix=np.argsort(-d)
    options=[]
    for j in range(len(q)-len(ids)+1):
        order=ix[j:j+len(ids)]
        delta=goal-pos[order]
        score=np.linalg.norm(delta.mean(axis=0)*[.7,1.,.125])+.81*np.linalg.norm(np.ptp(delta,axis=0))
        options.append((score,order))
    sel=sorted(options,key=lambda x:x[0])[min(rank,len(options)-1)][1]
    return [mirror_state(q[j],reflect)if reflect else q[j] for j in sel],pos[sel],goal

def orient(e,seeds,old,goal,factor=1.,rad=None):
    b=np.mean(old,axis=0);center=goal.mean(axis=0)
    P=np.array([points(y)[:50] for y in seeds])
    def yaw(a):return Rotation.from_rotvec([0.,a,0.]).as_matrix()
    def metrics(a):
        rot=yaw(a)
        pts=(P-b)@rot.T+center
        d=np.array([spine(e.G,x,55.)[:,0].min() for x in pts])
        error=goal-((old-b)@rot.T+center)
        return np.linalg.norm(np.minimum(d-37.4,0))+.39*np.linalg.norm(error)+.27*abs(a)
    if rad is None:
        choices=np.linspace(-.98,.98,41)
        best=choices[np.argmin(list(map(metrics,choices)))]
        rad=minimize_scalar(metrics,bounds=(best-.047,best+.047),method='bounded',options=dict(xatol=.0005)).x
    R=yaw(rad*factor)
    y=[dict(r,base=R@r['base'],root=center+R@(r['root']-b))for r in seeds]
    return y,rad*factor

def fit_group(e,ids,q,name,method=0,max_error=2.):
    e.discovery_bias=lip(e,ids,0,.024,weight=.81) if method!=2 else None
    try:
        if method in (0,2):
            entry=[0,len(ids)-2, len(ids)-1] if len(ids)%2==0 else [0,1,len(ids)-1]
            if method==2:entry=[0,len(ids)-1]
            active=[ids[i]for i in entry]
            seeds=[q[i]for i in entry]
            par=dict(tight,depth_window=505.,midrange=True,depth_cost=.00009,soft=.0007,control=.0005,tilt=.0011,prior_scale=.031,damping=.011,trust=26.,steps=24)
            par.pop('strict',None)
            _,v,b=optimize(e,active,seeds,**par)
            V=quality_test(e,active,v)
            print('PART',name,short(active),round(b,5),round(V,6),flush=True)
            if V>max_error:return
            if V>.025:
                v,_,w=refine(e,active,v,steps=16,safety=.65,spread=501.,slow=.0015)
                if w>.75:return
            init=[]
            for i,r in enumerate(q):
                if i in entry:init.append(v[entry.index(i)]);continue
                j=min(entry,key=lambda j:abs(i-j)+3*(abs(i-j)%2))
                t=v[entry.index(j)]
                init.append(place(r,t['base'],t['root'],t['length'],r['length']-q[j]['length']))
            q=init
        par=dict(tight,depth_window=505.,midrange=True,depth_cost=.00009,soft=.0005,control=.0005,
          tilt=.0006,prior_scale=.035,damping=.017,trust=26.,steps=34)
        par.pop('strict',None)
        v,r,b=optimize(e,ids,q,**par)
        p=v or r
        val=quality_test(e,ids,p)
        print('FULL',name,round(b,6),round(val,6),flush=True)
        if val<.72 and not v:
            p,_,val=refine(e,ids,p,steps=43,safety=.65,spread=506.,slow=.0016)
            print('CLOSE',name,round(val,6),flush=True)
    finally:e.discovery_bias=None
    if val<.01 and accept(e,ids,p,name):return True
    store(Z/'atlas'/('x'+name+'_'+short(ids)+'.npz'),ids,p)
    if val<.05:return solve_group(e,ids,p,'lip'+name,[(0,.16,.51),(1,.019,.68)])
def start(e,a=142,b=152,skip=0):
    ids=[key(str(i))for i in range(a,b+1,2)]
    choices=[
       ('alignedrimxref','',0),('joinborderR22','x',1),('joinborderR22','x',0),
       ('aligneddeepreftail166','',0),('cornerextendL0','z',0),
       ('acrossfiberL25','',0),('alignedrefpoints1','x',0),('spanfiberR21','x',0),
       ('rspan0_15,17,19,111,113,115,117,119,121,123','xz',1),
       ('link0right9_151','x',1),('aligneddeepbridges0','x',3),
       ('aligneddeepbridges0','x',1),('pulln2_13','z',0),
       ('twn0_117','xz',0),('wide0_15','xz',2)]
    for it,method in enumerate((0,1,2)):
        for j,(src,dims,which) in enumerate(choices):
            if it*len(choices)+j<skip:continue
            if any((Z/'cases').glob('*_'+short(ids)+'.npz')):return
            name=f'g{a}u{b}d{it}p{j}'
            try:
                with budget(310):
                    inp=window(e,src,dims,ids,which)
                    q,v=orient(e,*inp,factor=[1.,.83,1.08][it])
                    print('OPEN',name,src,round(v*180./np.pi,1),round(quality_test(e,ids,q),3),flush=True)
                    if fit_group(e,ids,q,name,method):return
            except (ValueError,KeyError,StopIteration,AssertionError,Cutoff,np.linalg.LinAlgError)as err:
                print('Exit',name,repr(err)[:128],flush=True)
if __name__=='__main__':start(Scene(),*map(int,sys.argv[1:]))
