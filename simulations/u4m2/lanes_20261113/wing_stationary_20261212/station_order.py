"""Open tour over fixed-frame visits with reversible scans and no free in-tank teleportation."""
from compress import *
from scipy.optimize import milp,LinearConstraint,Bounds
from scipy import sparse
from scipy.sparse.csgraph import connected_components
import warnings,itertools
def physical_order(ends,overrides=None,debug=0):
    names=sorted(ends)
    n=len(names)
    node=[];owner=[];fixtures=[[] for k in range(n+1)];deg=[];which=[]
    for i,name in enumerate(names):
        a,b=ends[name]
        for k,r in enumerate([a,b]):
            if k and fn(a)==fn(b):break
            fixtures[i].append(len(node))
            node.append(r);owner.append(i);deg.append(1);which.append(k)
        if len(fixtures[i])==1:deg[-1]=2
    fixtures[n]=[len(node)]
    node.append(None);owner.append(n);deg.append(2);which.append(0)
    edges=[];cost=[];source=overrides or {}
    for i,j in itertools.combinations(range(len(node)),2):
        u,v=owner[i],owner[j]
        if u==v:continue
        if v==n:d=0.
        else:
            d=source.get((names[u],which[i],names[v],which[j]))
            if d is None:d=link_time(node[i],node[j])
        edges.append((i,j));cost.append(d)
    m=len(edges);a,b=np.array(edges).T;degrees=np.asarray(deg)
    row=np.asarray(owner)
    owners_a,owners_b=row[a],row[b]
    A=sparse.coo_matrix((np.ones(2*m),(np.r_[a,b],np.tile(np.arange(m),2))),shape=(len(node),m)).tocsc()
    base=LinearConstraint(A,degrees,degrees)
    cuts=[];known=set();start=time.perf_counter()
    for lap in range(180):
        cons=[base]
        if cuts:cons.append(LinearConstraint(sparse.csc_matrix(np.stack(cuts)),2.,np.inf))
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',message='Unrecognized options detected.*')
            res=milp(np.array(cost),integrality=np.ones(m),bounds=Bounds(0.,1.),constraints=cons,
                options=dict(time_limit=20.,threads=1,mip_rel_gap=2.e-6))
        if res.x is None:raise ValueError(res.message)
        idx=np.flatnonzero(res.x>.5)
        x,y=owners_a[idx],owners_b[idx]
        count,label=connected_components(sparse.coo_matrix((np.ones(len(idx)),(x,y)),shape=(n+1,n+1)),directed=False)
        if debug:print('order',lap,count,len(cuts),round(res.fun,3),round(time.perf_counter()-start,2),flush=True)
        if count==1:break
        for setid in range(count):
            cut=(label[owners_a]==setid)!=(label[owners_b]==setid)
            code=np.packbits(cut).tobytes()
            if code not in known:known.add(code);cuts.append(cut)
    assert count==1 and len(idx)==n+1
    adjacency=[[] for i in range(n+1)]
    for h in idx:
        u,v=edges[h]
        adjacency[owner[u]].append((owner[v],which[u],which[v]))
        adjacency[owner[v]].append((owner[u],which[v],which[u]))
    before=n
    current,_,entered=min(adjacency[n])
    result=[];estimated=0.
    while current!=n:
        nxt,left,arrive=next(z for z in adjacency[current] if z[0]!=before)
        assert left!=entered or len(fixtures[current])==1
        name=names[current]
        result.append((name,entered))
        if nxt!=n:
            estimated+=link_time(ends[name][left],ends[names[nxt]][arrive])
        before,current,entered=current,nxt,arrive
    assert len(result)==len(names)
    return result,dict(objective_s=float(res.fun),raw_time_s=estimated,endpoint_options=len(edges),rounds=lap+1,
           final_gap=float(res.mip_gap),cuts=len(cuts),solver_status=str(res.message))
def bank_frame(plan):
    ends={};names={}
    for n,selected in plan.items():
        key=suggested_keys(n,selected)
        path=Z/'cases'/(n+'.npz')
        d=dict(np.load(path))
        ends[key]=(get(d,0),get(d,-1))
        names[key]=n
    return ends,names
def make_order(plan,label,overrides=None,debug=1):
    ends,names=bank_frame(plan)
    path,obj=physical_order(ends,overrides,debug)
    ordered=[dict(path=k,reverse=bool(v),src=names[k],targets=plan[names[k]]) for k,v in path]
    entry=dict(schedule=ordered,clock=obj)
    save(Z/(label+'.json'),entry)
    return entry
if __name__=='__main__':
    name=sys.argv[1]
    plan=read(Z/(name+'.json'))
    q=make_order(plan,name+'_order')
    print(q['clock'])
