"""Refine the open tour with cost feedback from exterior actuator maneuvers."""
from fine_path import *
def endpoint(i,ends,v):
    if fn(ends[v['path']][0])==fn(ends[v['path']][1]):return 0
    return int(v['reverse'])^i
def arcs(ds,ends):
    y=ds['schedule']
    for a,b in pairwise(y):
        left=(a['path'],endpoint(1,ends,a));right=(b['path'],endpoint(0,ends,b))
        yield tuple(x for side in sorted([left,right]) for x in side)
def cost(ds):
    return sum(k['seconds'] for k in ds['exchanges']) if not ds['errors'] else np.inf
def run(e,ref,out,laps=10):
    plan=read(Z/(ref+'.json'));ds=read_route(ref)
    ends,_=bank_frame(plan);best=ds;seen={};visits=set();rec=[]
    first=cost(ds)
    for i in range(laps):
        assert not ds['errors']
        for k,v in zip(arcs(ds,ends),ds['exchanges']):
            seen[k]=float(v['seconds'])
        sec=cost(ds)
        if sec<cost(best)-.0001:best=ds
        rec.append(dict(round=i,complete_time_s=sec,predicted_s=ds['clock']['objective_s'],checked_pairs=len(seen)))
        print('CYCLE',i,round(sec,4),len(seen),flush=True)
        visits.add(tuple(sorted(arcs(ds,ends))))
        prop=make_order(plan,out+'_order',seen,debug=0)
        if tuple(sorted(arcs(prop,ends))) in visits:break
        if i==laps-1:break
        ds=exchange(e,prop,grid=8)
        if ds['errors']:break
    best['ordering']=dict(start_s=first,used_s=cost(best),passes=rec,
        note='Optimizes sampled exterior costs for this assignment. Unused alternatives rely on estimates.')
    save(Z/(out+'.json'),plan)
    save(Z/(out+'_journey.json'),best)
    validate_exterior(e,best)
    assert totals(best)
    print('SAVED',ref,out,round(first-cost(best),4),flush=True)
if __name__=='__main__':run(Scene(),*sys.argv[1:3])
