"""Build the cross-panel assignment using the first upper-row cut as a variable.

Read only the reviewed 20-visit membership and the traversal bank. Every
selected new group still needs motion certification and reference checks.
"""
from pathlib import Path
import os,json,numpy as np
import sys
from collections import Counter

def read(path):return json.loads(path.read_text())
def a1(*ns):return [f'A1-{i:03d}' for i in ns]
def a2(seq):return [f'A2-{i:03d}' for i in seq]
def group_targets(cut,other=11):
    left=a2(range(1,64,3));middle=a2(range(2,64,3))
    return [left[:cut]+middle[:other][::-1],
            left[cut:]+middle[other:][::-1]+a1(36,40),
            a1(26,28,30,32,34),a1(38,42,44),a1(46,48,50,52),a1(54,56,58,60,62,64),a1(66,68,70,72,74,76)]
def build(z,cut,other=11,folder='roundjoined',tag='split19',partial=False):
    plan=read(z/(folder+'.json'))
    root=z/'cases'
    prior={t for row in plan.values()for t in row}
    assert len(prior)==168 and len(plan)==20
    sections=group_targets(cut,other)
    reset={t for line in sections for t in line}
    changes={k:v for k,v in plan.items()if reset.intersection(v)}
    assert {t for v in changes.values()for t in v}==reset
    assert len(changes)==8
    stay={k:v for k,v in plan.items() if k not in changes}
    new={}
    missing=[]
    for i,trial in enumerate(sections):
        suffix=','.join(t[1]+str(int(t[3:]))for t in trial)
        exact=[]
        for f in root.glob('*_'+suffix+'.npz'):
            with np.load(f)as data:
                labels=list(map(str,filter(bool,data['keys'])))
                if set(labels)==set(trial):exact.append((len(data['keys']),f.stem,labels))
        if not exact:
            print('NO PLAN',i,trial[0],trial[-1],len(trial),flush=True)
            missing.append(i);continue
        count,name,labels=min(exact)
        new[name]=labels
        print('SELECT',i,name[:26],labels[0],labels[-1],len(labels),count,flush=True)
    result={**stay,**new}
    observed=Counter(t for seq in result.values()for t in seq)
    assert max(observed.values())==1 and set(observed)<=prior
    if not missing:
        assert len(result)==19 and set(observed)==prior
    elif partial:result={k:w for k,w in new.items()if k not in read(z/'shiftparts.json') and k not in read(z/'newarch.json')}
    else:raise ValueError(missing)
    print('TOTAL',len(observed),len(stay),len(new),'pending',missing,flush=True)
    out=z/(tag+'.json')
    if out.exists():assert read(out)==result
    else:out.write_text(json.dumps(result,indent=1)+'\n',encoding='ascii')
    return result
if __name__=='__main__':build(Path(os.environ['Z']),int(sys.argv[1]),int(sys.argv[2]),tag=sys.argv[3],partial=len(sys.argv)>4)
