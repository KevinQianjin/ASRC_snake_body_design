"""Minimize a travel surrogate jointly over group choices and reversible open tours.

First obtain an exact finite-bank bound and prove the secondary number of
single-target visits. When there is a same-size incompatibility witness, each
chosen setup must contain exactly one witness. This permits cuts across groups,
even when different candidates are chosen on successive branch-and-bound solves.
Always re-run the selected nonlinear paths. New transfers have estimated costs.
"""
from below_tank import *
from catalog import select_ledger,indices
from collections import defaultdict
from scipy.optimize import milp,Bounds,LinearConstraint
import warnings
def prune(bank,wit,unique,allow_one):
    groups={h:[key for key,x in bank.items() if h in x['keys'] and (allow_one or len(x['keys'])>1)]for h in wit}
    while True:
        n=sum(map(len,groups.values()))
        for h,l in list(groups.items()):
            rest=set(k for t in groups if t!=h for s in groups[t] for k in bank[s]['keys'])
            groups[h]=[s for s in l if unique-rest<=set(bank[s]['keys'])]
            assert groups[h]
        if n==sum(map(len,groups.values())):break
    return groups
def tour(bank,unique,labels,limit_single=0,max_time=35,prefer=0.,debug=False):
    candidates=prune(bank,labels,set(unique),limit_single)
    g={name:i for i,k in enumerate(labels)for name in candidates[k]}
    assert sum(map(len,candidates.values()))==len(g)
    chosen=sorted(g);m=len(chosen)
    owners=[g[r] for r in chosen]
    nv=len(labels)
    nodes=[];edges=[];parent=[];link=[]
    cost=[];touched=0
    for j,name in enumerate(chosen):
        r=bank[name]
        cost.append(r['duration']+prefer*r['feed_range_mm']+.0001*r['n'])
        with np.load(Z/'cases'/(name+'.npz'))as d:
            args={k:d[k] for k in ['bases','shaft_mm','rest','root']}
            def end(x):return dict(base=args['bases'][x],root=args['root'][x],length=args['shaft_mm'][x],rest=args['rest'][x])
            a,b=end(0),end(-1)
        nodes.append(a);parent.append(j);link.append(g[name])
        if fn(a)!=fn(b):
            nodes.append(b);parent.append(j);link.append(g[name])
    depot=len(nodes);nodes.append(None);parent.append(-1);link.append(nv)
    incident=defaultdict(list)
    for u,v in itertools.combinations(range(len(nodes)),2):
        if link[u]==link[v]:continue
        if v==depot:val=0.
        else:
            code,_=identifier(nodes[u],nodes[v])
            path=Z/'verified_moves'/(code+'.npz')
            detour=Z/'verified_moves'/(code+'-recenter0.npz')
            if detour.exists() and (Z/'dense32'/'verified_moves'/detour.name).exists():path=detour
            if path.is_file():
                with np.load(path)as d:val=json.loads(str(d['meta']))['time_s']
                touched+=1
            else:val=link_time(nodes[u],nodes[v])
        incident[u].append(len(cost));incident[v].append(len(cost))
        edges.append((u,v));cost.append(val)
    pair=[];by_id=defaultdict(list);by_name=defaultdict(list)
    for j,s in enumerate(chosen):
        for k in bank[s]['keys']:
            by_id[k].append(len(cost));by_name[j].append(len(cost))
            pair.append((j,k,len(cost)))
            cost.append(0.)
    y=len(cost);cost.extend([0.]*m)
    limits=[];lo=[];hi=[]
    n=len(cost)
    def add(ids,coeff,l,u):
        limits.append((ids,coeff));lo.append(l);hi.append(u)
    for a,t in enumerate(labels):
        h=[i for i,q in enumerate(owners)if q==a]
        add(h,[1.]*len(h),1.,1.)
    for j,group in by_name.items():
        for idx in group:add([idx,j],[1.,-1.],-1.,0.)
        add([j,y+j]+group,[-2.,1.]+[1.]*len(group),0.,np.inf)
    for k in unique:
        add(by_id[k],[1.]*len(by_id[k]),1.,1.)
    add(list(range(y,y+m)),[1.]*m,0.,limit_single)
    for a,h in enumerate(parent):
        ix=incident[a]
        if a==depot:add(ix,[1.]*len(ix),2.,2.)
        else:add(ix+[h],[1.]*len(ix)+[-2. if parent.count(h)==1 else -1.],0.,0.)
    tight=set();tt=time.perf_counter()
    print('graph',len(candidates),'groups',m,'choices',len(edges),'edges',touched,'measured',flush=True)
    for it in range(85):
        row=[];col=[];aa=[]
        for j,(sel,weights) in enumerate(limits):
            row.extend([j]*len(sel));col.extend(sel);aa.extend(weights)
        A=sparse.coo_matrix((aa,(row,col)),shape=(len(limits),n)).tocsc()
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',message='Unrecognized options detected.*')
            result=milp(cost,bounds=Bounds(0.,1.),integrality=np.ones(n),constraints=LinearConstraint(A,lo,hi),
                options=dict(threads=1,time_limit=max_time,mip_rel_gap=1e-6))
        assert result.x is not None,result.message
        h=result.x
        connected=[x for b,x in zip(h[m:m+len(edges)],edges) if b>.5]
        assert len(connected)==nv+1
        r,c=np.array([(link[u],link[v]) for u,v in connected]).T
        count,components=connected_components(sparse.coo_matrix((np.ones(len(r)),(r,c)),shape=(nv+1,nv+1)),directed=False)
        if debug or count==1:print('step',it,'components',count,'elapsed',round(time.perf_counter()-tt,2),'estimate',round(result.fun,3),'gap',result.mip_gap,flush=True)
        if count==1:break
        for i in range(count):
            idx=[m+j for j,(u,v) in enumerate(edges)if (components[link[u]]==i)!=(components[link[v]]==i)]
            if tuple(idx) in tight:continue
            tight.add(tuple(idx));add(idx,[1.]*len(idx),2.,np.inf)
    else:raise ValueError('subtour limits')
    plan={chosen[j]:[k for a,k,x in pair if a==j and h[x]>.5] for j in range(m) if h[j]>.5}
    assert len(plan)==nv and sorted(sum(plan.values(),[]))==sorted(unique)
    assert sum(len(s)==1 for s in plan.values())==limit_single
    return plan
def search(out,old,cap=2000.,weight=0.):
    bank=indices(sorted((Z/'cases').glob('*.npz')))
    b={k:v for k,v in bank.items() if v['feed_range_mm']<=cap+.0001}
    unique=sorted(read(Z/'centers.json'));cert=select_ledger(b,unique)
    assert cert['witness_size']==cert['trip_count']
    plan=tour(b,unique,cert['witness_ids'],cert['single_visits'],prefer=weight,debug=True)
    prior=read(Z/(old+'.json'))
    print('prior/displaced',[(s[:26],short(v))for s,v in prior.items() if s not in plan or set(plan[s])!=set(v)],flush=True)
    print('new',[(s[:32],short(v))for s,v in plan.items() if s not in prior or set(prior[s])!=set(v)],flush=True)
    save(Z/(out+'.json'),plan)
if __name__=='__main__':search(*sys.argv[1:3],*map(float,sys.argv[3:]))
