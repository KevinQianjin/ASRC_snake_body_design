"""Challenge the first ten outboard roof holds without changing the inspection windows."""
from escape_well import *
from joint_slack import solve_minimax
from free_return import departure,options_exit

def connect_all(e,f):
    k,q=fetch(f)
    try:
        if trycourse(e,f,cap=82,opts=(0,5,3,2),save='aligned'):return True
        path='aligneddeep'+f.stem
        try:
            with budget(160):
                if connect(e,f,path):return True
        except Cutoff:pass
        saved=Z/'stand'/(path+'.npz')
        if saved.exists():return departure(e,saved,'through'+f.stem,options_exit(),slots=4,maxtries=25)
    except (AssertionError,ValueError,np.linalg.LinAlgError):traceback.print_exc()
    return False

def report(e,k,q):
    table=cov(e,k,q,np.array(LIM),0.,0.,3.,2.,False)
    print('ACTIVE',[(t[3:],x[-1][:4].round(4).tolist())for t,x in zip(k,table) if min(x[-1])<.0005],flush=True)
    print('direction',q[0]['base'][:,0].round(4),'range',np.ptp([x['length'] for x in q]).round(2),flush=True)

def attempt(e,k,q,name,guide=None,debug=False):
    f=Z/'atlas'/(name+'_'+short(k)+'.npz')
    if f.exists():return connect_all(e,f)
    now=time.monotonic()
    q,ok,v=solve_minimax(e,k,q,time_steps=39,init=.00048,log=debug,tilt=guide)
    print('PHASE',name,int(ok),round(v,6),round(time.monotonic()-now,1),flush=True)
    if v<.033 or debug:report(e,k,q)
    if not ok:
        if v<.085:
            cfg=dict(tight,soft=.00008,tilt=.0001,control=.00006,depth_window=213.,depth_cost=.00008,
                midrange=True,prior_scale=.01,steps=23,damping=.008)
            sol,p=fit(e,k,name+'sq',q,'atlas',3,**cfg)
            if sol:return connect_all(e,p)
        store(f.with_name('x'+f.name),k,q)
        return False
    store(f,k,q)
    return connect_all(e,f)
def focus(e):
    k=panels()['T2'][:10]
    def source(s):
        p=next((Z/'atlas').glob(s+'_*.npz'))
        kk,z=fetch(p)
        assert kk==k
        return z
    seeds=['xfiberT20v10f0s0','xarcT20t10i0k','xyawtop0v0','xskyT20u10a7','xarcT20t10i3','xskyT20u10a4']
    for i,s in enumerate(seeds):
        if any((Z/'cases').glob('*_'+short(k)+'.npz')):return
        try:
            if attempt(e,k,source(s),'reachfront'+str(i),debug=i==0):return
        except (StopIteration,ValueError,np.linalg.LinAlgError,AssertionError):traceback.print_exc()
    for it,(idx,dim,y) in enumerate([([3],(2,0),.12),([3,5,6],(0,1),-.18),([9],(0,1),.22),([0,9],(2,0),-.15),
                        ([3,5,6],(2,0),-.09),([5],(0,1),.15),([9],(2,0),.21),([3],(0,1),.3),
                        ([5,6],(0,1),.29),([3,5],(2,0),.15),([9],(2,1),-.18),([9],(2,1),.16),
                        ([0],(2,0),-.195),([3],(0,1),-.33),([3],(2,0),-.15)]):
        if any((Z/'cases').glob('*_'+short(k)+'.npz')):return
        try:
            q=source('xreachfront0')
            target=ray_hint(k,q,y,dim,.6,indices=idx)
            e.discovery_bias=target
            cfg=dict(tight,depth_window=210.,midrange=True,depth_cost=.00035,damping=.025,steps=13,trust=23.)
            cfg.pop('strict')
            try:_,u,_=optimize(e,k,q,**cfg)
            finally:e.discovery_bias=None
            if attempt(e,k,u,'radial'+str(it)):return
        except (ValueError,AssertionError,np.linalg.LinAlgError):traceback.print_exc()
    for i in range(3):
        for j,s in enumerate([-.012,.012,-.03,.03]):
            if attempt(e,k,source('xreachfront0'),'way'+str(i)+'v'+str(j),guide=(i,s)):return
if __name__=='__main__':focus(Scene())
