"""Prioritize visit count first, then plan an efficient open tour without a short-feed cap."""
from bundle_tour import *
from compress import suggested_keys,compress_selected
def search_again(out,before):
    bank=indices(sorted((Z/'cases').glob('*.npz')))
    unique=sorted(read(Z/'centers.json'))
    cert=select_ledger(bank,unique)
    assert cert['witness_size']==cert['trip_count']
    labels=cert['witness_ids']
    options=prune(bank,labels,set(unique),cert['single_visits'])
    names=sorted(n for g in options.values() for n in g)
    print('all',len(bank),'after cover screen',len(names),'visit bound',len(labels),flush=True)
    # Estimate every plausible group's motion after control reduction.
    # Retain all its observations when estimating cost, then re-audit
    # the actual assignment, including groups where overlap was removed.
    e=None;measured=[];cost={}
    for n in names:
        keys=bank[n]['keys']
        path=suggested_keys(n,keys)+'.npz'
        for p in (Z/'dense32'/'proof'/path,Z/'proof'/path):
            if p.is_file():
                with np.load(p)as d:cost[n]=json.loads(str(d['meta']))['time_s']
                measured.append(n)
                break
        else:
            dst=Z/'trim'/path
            if not dst.is_file():
                if not e:e=Scene()
                try:compress_selected(e,n,keys,Z/'trim')
                except (AssertionError,ValueError,np.linalg.LinAlgError):
                    print('raw motion estimate',n);cost[n]=bank[n]['duration'];continue
            cost[n]=duration(fetch(dst)[1])
    for s,c in cost.items():bank[s]['duration']=c
    print('measured',len(measured),'timed',len(cost),flush=True)
    plan=tour(bank,unique,labels,cert['single_visits'],prefer=0.,debug=True,max_time=60.)
    prior=read(Z/(before+'.json'))
    dropped=[s for s in prior if s not in plan or set(plan[s])!=set(prior[s])]
    added=[s for s in plan if s not in prior or set(prior[s])!=set(plan[s])]
    print('dropped',[(s[:19],short(prior[s])) for s in dropped],flush=True)
    print('added',[(s[:19],short(plan[s]))for s in added],flush=True)
    for n,keys in plan.items():assert set(keys)<=set(bank[n]['keys'])
    save(Z/(out+'.json'),plan)
    return len(added)
if __name__=='__main__':search_again(*sys.argv[1:3])
