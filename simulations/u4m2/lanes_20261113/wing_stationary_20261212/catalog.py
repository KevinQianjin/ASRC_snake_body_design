"""Independent lower bound for the number of locked visits in a finite catalogue."""
from screen import *
import warnings
def incompatibility(candidates,allkeys):
    # Each selected witness target needs a separate visit in this catalogue.
    C=np.asarray([[int(k in data['keys']) for k in allkeys] for data in candidates.values()])
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore',message='Unrecognized options detected.*')
        mip=milp(-np.ones(len(allkeys)),integrality=np.ones(len(allkeys)),bounds=Bounds(0.,1.),
                 constraints=LinearConstraint(sparse.csc_matrix(C),-np.inf,1.),
                 options=dict(time_limit=30.,threads=1,mip_rel_gap=1.e-9))
    assert mip.success
    chosen=[k for k,h in zip(allkeys,mip.x) if h>.5]
    assert max(len(set(v['keys']) & set(chosen)) for v in candidates.values())<=1
    return chosen
def select_ledger(banks,targets):
    metrics=dict(candidates=len(banks))
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore',message='Unrecognized options detected.*')
        choice=find(banks,targets=targets,certificate=metrics)
    lower=incompatibility(banks,targets)
    assert len(lower)<=len(choice)
    return dict(catalogue_count=len(banks),trip_count=len(choice),single_visits=sum(len(t)==1 for t in choice.values()),
         witness_ids=lower,witness_size=len(lower),scope='Finite catalogue only. A certificate excludes fewer visits within this bank, not globally.',
         solver=metrics,example_assignment=choice)
def catalog(folder,maximum_scan_stroke=None):
    cases=indices(sorted((Z/'cases').glob('*.npz')))
    if maximum_scan_stroke is not None:
        cases={k:r for k,r in cases.items() if r["feed_range_mm"]<=maximum_scan_stroke+1e-6}
    targets=sorted(json.loads((Z/'centers.json').read_text()))
    folder.mkdir(parents=True,exist_ok=True)
    doc=select_ledger(cases,targets)
    if maximum_scan_stroke is not None:
        doc['maximum_scan_stroke_mm']=maximum_scan_stroke
        doc['scope']+=f' Candidate first-to-last-hold stroke capped at {maximum_scan_stroke:g} mm, including steering knots.'
    print('candidates',len(cases),'minimum',doc['trip_count'],'witness',doc['witness_size'],'singles',doc['single_visits'])
    print(' '.join(doc['witness_ids']))
    (folder/'catalogue.json').write_text(json.dumps(cases,indent=1,ensure_ascii=True,allow_nan=False)+'\n')
    (folder/'selection.json').write_text(json.dumps(doc,indent=2,ensure_ascii=True,allow_nan=False)+'\n')
if __name__=='__main__':catalog(Path(sys.argv[1]),float(sys.argv[2]) if len(sys.argv)>2 else None)
