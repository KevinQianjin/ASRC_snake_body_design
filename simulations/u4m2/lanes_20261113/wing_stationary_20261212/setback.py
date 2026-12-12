"""Select the distance between the fixed rear point and the arm at each setup.

Shortening the exposed support by a constant for the entire visit keeps every
head and body command at its old tank coordinates. It moves the chosen fixed
rear station closer to the entrance. New exterior moves require a fresh sweep.
Only the search uses endpoint costs. The report counts re-solved transfers.
"""
from journey import *
from scipy.optimize import minimize_scalar

def endpoint_options(plan,grid=32,retimed=False):
    table={}
    for name,h in plan.items():
        key=suggested_keys(name,h)
        if retimed and name.startswith('sync'):
            label,p=fetch(Z/'trim'/(key+'.npz'))
        else:
            label,p=knots(enhanced(Z,grid) if grid>8 else Z,False,key)
        route_integrity(label,p,h)
        l=min(q['length'] for q in p)
        table[key]=(l,[p[0],p[-1]],name,label,p)
    return table

def relocate(table,span):
    return {name: [dict(r,length=r['length']+(span[name]-low)) for r in states]
        for name,(low,states,*_) in table.items()}

def pair(a,b):
    return float(link_time(a,b))
def polish_span(table,lo,span,tour):
    # Solve a bounded one-dimensional problem at each station. During this
    # step neither the previous fixture nor the next one changes.
    fixed=relocate(table,span)
    def cost(j):
        name,rev=tour[j]
        u,v=fixed[name][::(-1 if rev else 1)]
        return sum([pair(fixed[tour[j-1][0]][1-tour[j-1][1]],u) if j>0 else 0.,
                pair(v,fixed[tour[j+1][0]][tour[j+1][1]]) if j<len(tour)-1 else 0.])
    for sweep in range(5):
        change=0.
        for j in (range(len(tour)) if sweep%2==0 else reversed(range(len(tour)))):
            name=tour[j][0]
            bound,p,*_=table[name]
            def at(x):
                fixed[name]=[dict(r,length=r['length']+(x-bound)) for r in p]
                return cost(j)
            last=span[name]
            was=at(last)
            opt=minimize_scalar(at,bounds=(lo,bound),method='bounded',options=dict(xatol=1.2))
            rlist=sorted(set([lo,bound,last,max(lo,min(bound,np.rint(opt.x)))]))
            best=min(rlist,key=lambda z:(round(at(z),6),z))
            span[name]=float(best)
            change+=was-at(best)
        if change<.007:break
    return span

def plan_setback(source,dest,lo=120.,emit=True):
    plan=read(Z/(source+'.json'))
    bank=endpoint_options(plan,retimed=(Z/(source+"_timing.json")).exists())
    best=1e6
    scores=[]
    for start in [1e6,lo,lo+60.,lo+130.,lo+225.,lo+320.]:
        spans={name:min(r[0],start) for name,r in bank.items()}
        ends=relocate(bank,spans)
        tour,info=physical_order(ends)
        val=info['objective_s']
        print('MINIMUM',start,'approx',round(val,4),flush=True)
        scores.append(dict(minimum=start if start<1000. else None,predicted_s=val))
        if val<best:
            winner=spans.copy()
            best=val
    for j in range(4):
        order,metric=physical_order(relocate(bank,winner))
        improved=polish_span(bank,lo,winner.copy(),order)
        order,metric=physical_order(relocate(bank,improved))
        print('PASS',j,'estimated',round(metric['objective_s'],4),flush=True)
        if metric['objective_s']>=best-.001:break
        winner=improved
        best=metric['objective_s']
    summary=dict(parent=source,method='One constant offset in exposed shaft length per visit',floor_mm=lo,reference=scores,estimate_s=float(best),visits=[])
    out={}
    for key,value in winner.items():
        low,endpoints,n,label,states=bank[key]
        delta=float(value-low)
        tag='set'+hashlib.sha256((key+'@'+repr(delta)).encode()).hexdigest()[:13]
        seq=[dict(r,length=r['length']+delta) for r in states]
        assert delta<1.e-7 and min(r['length']for r in seq)>=lo-1.e-7
        assert max(rear(r)[1] for r in seq)<-50.
        assert all(np.array_equal(a['root'],b['root']) and np.array_equal(a['rest'],b['rest']) for a,b in zip(states,seq))
        assert all(np.linalg.norm(rear(a)-delta*a['base'][:,0]-rear(b))<1.e-6 for a,b in zip(states,seq))
        route_integrity(label,seq,plan[n])
        summary['visits'].append(dict(new=tag,original=key,minimum_mm=float(value),offset_mm=delta))
        out[tag]=plan[n]
        if emit:
            store(Z/'cases'/(tag+'.npz'),label,seq)
            # Keep the original steering and any earlier added safety knots.
            store(Z/'trim'/(suggested_keys(tag,plan[n])+'.npz'),label,seq)
    print('WON',round(scores[0]['predicted_s']-best,3),'s endpoint estimate',flush=True)
    save(Z/(dest+'_setback.json'),summary)
    if emit:save(Z/(dest+'.json'),out)
    return summary
if __name__=='__main__':
    plan_setback(sys.argv[1],sys.argv[2],float(sys.argv[3]) if len(sys.argv)>3 else 120.,'--preview' not in sys.argv)
