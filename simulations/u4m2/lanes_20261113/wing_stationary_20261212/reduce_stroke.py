"""Drive a candidate toward an entirely locked scan without credit for unresolved holds."""
from rigid_mount import *
def lock(v):
    d=1020.-np.mean([x['length'] for x in v])
    return [dict(x,length=1020.,root=rear(x)+(1020.-d)*x['base'][:,0]) for x in v]
def converge(e,f,desc,tag='anchor',costs=(.03,.08,.2,.68,2.),store_aux=True):
    k,q=fetch(f)
    best=q
    if desc:print('start',f.stem,'depth',np.round([a['length'] for a in q],3),flush=True)
    for i,c in enumerate(costs):
        if c:
            sol,trial,score=optimize(e,k,best,depth_window=max(94.,np.ptp([a['length'] for a in q])*2.),depth_cost=c,
                      **{a:v for a,v in dict(tolerance,steps=21,trust=21.,damping=.022,tilt=.004,stop=8).items() if a!='strict'})
            candidate=sol or trial
            delta=np.ptp([r['length'] for r in candidate])
            if desc:print('fixed trial',tag,i,round(score,5),int(bool(sol)),round(delta,4),flush=True)
            if sol:
                if delta<np.ptp([r['length'] for r in best]):best=sol
                if store_aux:store(Z/'axial'/'atlas'/(tag+'t'+str(i)+'_'+short(k)+'.npz'),k,sol)
            if score>.2:break
            if not sol and score<.008:best=candidate
            if sol and delta>.07 and i!=len(costs)-1:continue
        sol,g=fit(e,k,tag+'z'+str(i),lock(best),'atlas',3,**dict(tight,steps=33,trust=18.))
        if sol:
            print('fully locked',tag,g.stem,flush=True)
            if trycourse(e,g,cap=30,opts=(0,3,2,1),save='lock'):return True
        if c and g.exists() and not sol:
            describe(e,k,fetch(g)[1])
            return False
    return False
if __name__=='__main__':
    e=Scene()
    for name in sys.argv[1:]:
        for f in sorted((Z/'axial'/'atlas').glob(name+'*.npz')):
            try:converge(e,f,1,tag='hold'+f.stem.split('_')[0])
            except Exception:traceback.print_exc()
