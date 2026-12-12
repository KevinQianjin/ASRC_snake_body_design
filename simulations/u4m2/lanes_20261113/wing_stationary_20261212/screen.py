"""Choose a non-repeating set of exposures from complete fixed-fixture passes."""
from pathlib import Path
import os,numpy as np,collections,json,sys,warnings
from scipy.optimize import Bounds,LinearConstraint,milp
from scipy import sparse
Z=Path(os.environ["Z"])
def indices(names):
    banks={}
    for f in names:
        d=np.load(f)
        keys=[str(k) for k in d['keys'] if k]
        assert len(set(keys))==len(keys)>0
        q=d['rest']
        rear=d['root']-d['shaft_mm'][:,None]*d['bases'][:,:,0]
        assert np.ptp(rear,axis=0).max()<1.e-6 and np.ptp(d['bases'],axis=0).max()<1.e-9
        ix=np.flatnonzero(d['keys']!='')
        scan=slice(ix[0],ix[-1]+1)
        feed=float(np.ptp(d['shaft_mm'][scan]))
        if os.getenv('ASRC_FEED_BETWEEN')=='1':
            assert np.max(abs(d['root'][scan]-d['root'][ix[0]]-(d['shaft_mm'][scan]-d['shaft_mm'][ix[0]])[:,None]*d['base'][:,0]))<1e-6
        else:assert np.ptp(d['root'][scan],axis=0).max()<1.e-6 and feed<1e-6
        t=np.maximum.reduce([np.full(len(q)-1,.001),np.max(abs(np.diff(q,axis=0)),axis=1)/12.,np.linalg.norm(np.diff(d['root'],axis=0),axis=1)/30.]).sum()
        force=d['tension'];b=d['bend'][:,-2:]
        banks[f.stem]=dict(keys=keys,feed_range_mm=feed,duration=float(t),n=len(q),rear=rear[0].tolist(),R=d['base'].tolist(),
            peaks=[float(force.min()),float(force.max()),float(b[:,0].max()),float(b[:,1].max())])
    return banks
def find(banks,exact=False,single_cost=500.,minimize_trips=True,travel=None,targets=None,certificate=None):
    allkeys=sorted(list(targets or json.loads((Z/'centers.json').read_text())))
    y=list(banks)
    nx=len(y)
    pairs=[(i,k) for i,name in enumerate(y) for k in banks[name]['keys'] if k in allkeys]
    M=2*nx+len(pairs)
    val=np.zeros(M)
    val[:nx]=np.array([banks[s]['duration']+.0011*banks[s]['n']+.002*max(0.,banks[s]['peaks'][1]-25.) for s in y])+(0. if minimize_trips else 7.)
    if travel is not None: val[:nx]+=np.array([travel.get(s,0.) for s in y])
    val[nx:2*nx]=single_cost
    con=[];lo=[];hi=[]
    def add(ix,coef,lb,ub):
        a=np.zeros(M);a[ix]=coef
        con.append(a);lo.append(lb);hi.append(ub)
    assigned=collections.defaultdict(list);bykey=collections.defaultdict(list)
    for j,(i,k) in enumerate(pairs,2*nx):
        add([j,i],[1,-1],0. if exact else -1.,0.)
        assigned[i].append(j)
        bykey[k].append(j)
    for k in allkeys:add(bykey[k],1,1.,1.)
    for i,grp in assigned.items():
        add(grp+[nx+i,i],[1.]*len(grp)+[1.,-2.],0.,1000.)
    candidates=sparse.csc_matrix(np.stack(con))
    constraints=[LinearConstraint(candidates,lo,hi)]
    def solve(cost):
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',message='Unrecognized options detected.*')
            return milp(cost,integrality=np.ones(M),bounds=Bounds(0.,1.),constraints=constraints,
                    options=dict(time_limit=45.,mip_rel_gap=1.e-9,threads=1))
    if minimize_trips:
        # Solve each integral priority to proof before using the next criterion.
        for name,start in [('visits',0),('singles',nx)]:
            if start==nx and not single_cost:continue
            cost=np.zeros(M);cost[start:start+nx]=1
            optimum=solve(cost)
            if optimum.x is None:return None
            assert optimum.success and optimum.mip_gap<1.e-8
            best=int(round(optimum.fun))
            if certificate is not None:certificate[name]=dict(optimum=best,lower_bound=float(optimum.mip_dual_bound),status=optimum.message)
            constraints.append(LinearConstraint(cost,best,best))
        val[nx:2*nx]=0.
    m=solve(val)
    if m.x is None:return None
    if certificate is not None:certificate['tiebreak']=dict(gap=float(m.mip_gap),score=float(m.fun),note='Unshortened visit time with small knot and near-limit penalties. Exterior changes ordered separately.')
    out={name:[pairs[j-2*nx][1] for j in assigned[i] if m.x[j]>.5] for i,name in enumerate(y) if m.x[i]>.5}
    assert sorted(k for v in out.values() for k in v)==allkeys
    return out
def screen(banks,record=None,**opts):
    certificate=dict(candidates=len(banks))
    out=find(banks,certificate=certificate,**opts)
    if out is None:print('infeasible');return
    t=sum(banks[n]['duration'] for n in out)
    print('visits',len(out),'sizes',sorted(collections.Counter(len(k) for k in out.values()).items()),'in',round(t,1),'total without changes',round(1932+t,1),'knots',sum(banks[n]['n'] for n in out))
    for area in ('A1','A2','A3'):
        order=sorted([name for name,v in out.items() if v[0].startswith(area)],key=lambda n:out[n][0])
        print(area,len(order),' '.join((name.split('_')[0] if '_' in name else 'v')+'-' +'.'.join(str(int(k[3:])) for k in out[name]) for name in order),flush=True)
    if record:
        (Z/(record+'.json')).write_text(json.dumps(out,indent=2))
        (Z/(record+'_choice.json')).write_text(json.dumps(certificate,indent=2))
    return out
if __name__=='__main__':
    b=indices(sorted((Z/'cases').glob('*.npz')))
    screen(b,'provisional')
    if len(sys.argv)>1:screen(b,exact=True)
