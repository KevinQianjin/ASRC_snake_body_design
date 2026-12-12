"""Identify possible single omissions in a finite fixed-mount catalogue.

Supersets are sufficient for set-cover bounds. For every witness, require
coverage of all other targets and minimize the number of candidate sets.
Subsetting may still require new physical trajectories. A witness for this
relaxation is also a lower bound for the corresponding exact assignment.
"""
import json
import sys
import warnings
from pathlib import Path
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


def report(root):
    bank=json.loads((root/'catalogue.json').read_text())
    ledger=json.loads((root/'selection.json').read_text())
    witness=set(ledger['witness_ids'])
    opt=ledger['trip_count']
    assert len(witness)==opt and opt>1
    subsets={frozenset(v['keys']):name for name,v in bank.items()}
    keys=sorted(set().union(*subsets))
    assert set(keys)>=witness and len(keys)==168
    assert all(len(witness & v)<=1 for v in subsets)
    cols=[col for col in subsets if not any(col<other for other in subsets)]
    active=np.array([[int(k in v) for v in cols] for k in keys])
    proof={}
    for missing in sorted(witness):
        seen=np.array([int(k!=missing) for k in keys])
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',message='Unrecognized options detected.*')
            sol=milp(np.ones(len(cols)),integrality=1,bounds=Bounds(0.,1.),constraints=LinearConstraint(active,seen,np.inf),
                     options=dict(threads=1,mip_rel_gap=1.e-10,time_limit=30.))
        assert sol.success and abs(sol.fun-sol.mip_dual_bound)<1e-6
        n=round(sol.fun)
        assert opt-1<=n<=opt
        chosen=np.rint(sol.x).astype(int)
        assert chosen.sum()==n and np.all(active@chosen>=seen)
        proof[missing]=n
    viable=[k for k,n in proof.items() if n==opt-1]
    return dict(catalogue_rows=len(bank),distinct_memberships=len(subsets),maximal_sets=len(cols),target_count=len(keys),
                witness_count=opt,budget_visits=opt-1,cover_count_by_omission=proof,
                possible_omissions_for_all_but_one=viable,
                maximum_covered=len(keys)-1 if viable else None,
                scope='Set-cover relaxation on this frozen finite bank. An omission outside the witness leaves the full witness intact. A subset may require a new route. No continuous optimality or test result is implied.')


if __name__=='__main__':
    p=Path(sys.argv[1])
    info=report(p)
    print(info['catalogue_rows'],info['budget_visits'],info['possible_omissions_for_all_but_one'])
    if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(info,indent=2)+'\n',encoding='ascii')
