"""Handle isolated fine-grid convergence and reach failures with an additional command."""
from fine_path import *
from corridor import interpolate
def intervention(env,source,free,grid=32,base=None,maximum=13):
    # The underlying collision radius, winch limits and residual cutoff never change.
    if base is None:base=enhanced(Z,grid)
    dest=base/('verified_moves' if free else 'proof')/(source+'.npz')
    if dest.is_file():return
    dest.parent.mkdir(exist_ok=True,parents=True)
    k,v=knots(Z,free,source)
    fixed=[];names=[]
    for j,(a,b) in enumerate(pairwise(v)):
        subk=[k[j],k[j+1]]
        h=finer_leg(env,a,b,grid,free)
        if not h:raise ValueError(('unrepaired',source,j))
        if len(h)>2:print('refined',j,len(h)-2,flush=True)
        fixed+=h[:-1]
        names+=[k[j]]+['']*(len(h)-2)
    fixed+=[v[-1]];names+=[k[-1]]
    for adjust in range(maximum):
        try:
            result=audit_pass(env,names,fixed,dest,grid,free)
            print('SUCCESS',source,len(v),'to',len(fixed),'knots',round(result[-1]['time_s'],2),flush=True)
            return
        except (ValueError,AssertionError) as ex:
            print('extra controls',source,repr(ex)[:200],flush=True)
            flag=ex.args[0]
            if isinstance(flag,tuple) and flag[0]=='at':idx=flag[1];time=flag[2]/grid
            elif isinstance(flag,tuple) and flag[0]=='sweep':idx=flag[1][0];time=.5
            else:raise
        a,b=fixed[idx:idx+2]
        for t,spare in [(time,.86),(.47,.54),(.54,1.3),(.39,.26),(.65,.11)]:
            try:
                if free:
                    c=ready(mixed(a,b,t))
                    h1=split(env,a,c,grid);h2=split(env,c,b,grid)
                    path=[a]+h1+h2
                else:
                    c=interpolate(a,b,t)
                    q=refine(env,c,spare=spare,margins=[.24,.21,.25],steps=12)
                    if not q:continue
                    check_ref(q)
                    p1=fix_leg(env,a,q,grid=grid)
                    if not p1:continue
                    p2=fix_leg(env,q,b,grid=grid)
                    if not p2:continue
                    path=p1[:-1]+p2
                fixed[idx+1:idx+1]=path[1:-1];names[idx+1:idx+1]=['']*(len(path)-2)
                print('split',idx,'at',t,'into',len(path)-1,'parts',flush=True)
                break
            except (ValueError,np.linalg.LinAlgError,AssertionError):continue
        else:raise ValueError(('no intermediate',idx))
    raise ValueError(('too many interventions',source))
if __name__=='__main__':
    e=Scene()
    for keyarg in sys.argv[1:]:
        intervention(e,keyarg,(Z/'verified_moves'/(keyarg+'.npz')).exists())
