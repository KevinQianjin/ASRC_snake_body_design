"""Certify the two partial 19-group assignments, including the repaired edge-ray case.

Neither near-cover is an inspection mission. Shared groups refer to the
fully replayed D schedule. Three substituted groups have separate replays.
Exterior connections for incomplete assignments are intentionally unscored.
"""
from pathlib import Path
import sys,os,json,csv,shutil
import numpy as np
from one_missing import report
from recheck import read,table

BASES=('acrossfiberL25v31','alignedrimxrefsheet6m2s0','aligneddeepreftail166')
NAMES=('strip_052','strip_054','strip_066')
def save(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='ascii')
def prepare(folder):
    z=Path(os.environ['Z'])
    folder.mkdir(exist_ok=True,parents=True)
    from fine_path import checked,store
    for src,new in [('afterlip','expanded'),('sprintledger','before')]:
        dest=folder/new
        dest.mkdir(exist_ok=True)
        for filename in ('catalogue.json','selection.json'):
            shutil.copy2(z/src/filename,dest/filename)
        stats=report(dest)
        assert stats['maximum_covered']==167 and stats['budget_visits']==19
        save(dest/'gap.json',stats)
    blocks={}
    for prefix,name in zip(BASES,NAMES):
        f,=(z/'dense32'/'proof').glob(prefix+'*.npz')
        labels,p,j,proof,meta=checked(f)
        store(folder/(name+'.npz'),[labels[i]for i in j],[p[i]for i in j])
        blocks[name]=dict(targets=list(filter(bool,labels)),proof=proof,
            states=meta['states'],sweeps=meta['bridge_tests'],subdivisions=meta['grid'],
            minimum_N=min(min(r['tension']) for r in p),maximum_N=max(max(r['tension']) for r in p),
            minimum_tangent=min(r['K']for r in p))
    save(folder/'substitutions.json',blocks)
    with np.load(next((z/'atlas').glob('xrefsheet6m2_*.npz')))as ref:
        at=int(np.flatnonzero(ref['keys']=='A1-054')[0])
        np.savez_compressed(folder/'excluded_054.npz',**{k:(ref[k][[at]]if k not in ['base','id']else ref[k])for k in ref.files})
    shared={r['visit']:r['targets'].split()for r in table(z/'junction'/'visits.csv')if not any('A1-'+str(u).zfill(3) in r['targets'].split()for u in [52,64,74])}
    assert len(shared)==17
    setups={}
    for missing,first in [('A1-052','strip_054'),('A1-064','strip_052')]:
        config={'D'+str(k).zfill(2):v for k,v in shared.items()}
        for s in [first,'strip_066']:config[s]=blocks[s]['targets']
        setups[missing]=config
    save(folder/'assignments.json',setups)
    summarize(folder,z/'junction')

def summarize(folder,route):
    universe={r['id']for r in table(route/'captures.csv')}
    base={'D'+m['visit'].zfill(2):m['targets'].split() for m in table(route/'visits.csv')}
    subs=read(folder/'substitutions.json')
    sets=read(folder/'assignments.json')
    for missing,assignment in sets.items():
        combined=[]
        for slot,k in assignment.items():
            assert k==(base[slot] if slot.startswith('D')else subs[slot]['targets'])
            combined.extend(k)
        assert len(assignment)==19 and len(combined)==len(set(combined))==167
        assert set(combined)==universe-{missing}
    for d in ['before','expanded']:
        compact=read(folder/d/'gap.json')
        assert compact==report(folder/d)
        bank=[set(x['keys'])for x in read(folder/d/'catalogue.json').values()]
        for omission in compact['possible_omissions_for_all_but_one']:
            assert all(any(set(y)<=x for x in bank)for y in sets[omission].values())
        print('PARTIAL |',compact['catalogue_rows'],'candidates | 19 groups | 167 of 168 | possible single omissions',compact['possible_omissions_for_all_but_one'],flush=True)

def check_contacts(folder,work):
    import subprocess
    from recheck import HERE
    cpp=HERE/'locked_geometry'/'swept.cpp'
    if not (work/'swept.so').exists():subprocess.run(['g++','-O3','-shared','-std=c++17','-fPIC',str(cpp),'-o',str(work/'swept.so')],check=True)
    from gate_checks import Scene,fetch,audit_pass,shape,check_ref,optical_test
    from guards import aw
    e=Scene()
    evidence=read(folder/'substitutions.json')
    k,p=fetch(folder/'excluded_054.npz')
    assert k==['A1-054']
    x=shape(check_ref(p[0]))
    assert optical_test(e.w,e.g,e.t[k[0]],x)is None
    orig=x[0][-1]+(aw.GRID*np.r_[0.,e.g.probe.span]+aw.FRONT)@x[2]
    z,tri=e.w.first_hit(orig,orig+70.*x[2][0])
    assert abs(z.max()-30.65059284)<.0002
    print('NEGATIVE | A1-054 | rejected max standoff',round(z.max(),6),flush=True)
    for name,info in evidence.items():
        k,p=fetch(folder/(name+'.npz'))
        labels,q,idx,proof,meta=audit_pass(e,k,p,grid=32)
        assert list(filter(bool,labels))==info['targets']
        assert len(q)==info['states'] and meta['bridge_tests']==info['sweeps']
        for tag,item in proof.items():
            for field,v in item.items():assert abs(v-info['proof'][tag][field])<.00015
        assert abs(min(r['K']for r in q)-info['minimum_tangent'])<1.e-5
        assert abs(min(min(r['tension'])for r in q)-info['minimum_N'])<1.e-5
        assert abs(max(max(r['tension'])for r in q)-info['maximum_N'])<1.e-5
        print('SUBSTITUTION |',name,len(proof),'holds |',len(q),'states |',meta['bridge_tests'],'sweeps',flush=True)
    print('PASS | Diagnostic groups only. No 19-visit route credited.',flush=True)
if __name__=='__main__':
    prepare(Path(sys.argv[1]))
