"""Common inputs for an anchored rear fixture and a feed-locked scan."""
from pathlib import Path
import os,sys,json,csv,time
from functools import lru_cache
from itertools import pairwise
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial.distance import pdist
from guards import Scene,distances,spine,box,body,probe,optics
from kinematics import get,shape,batch,rear,link_time,solve_length,equilibrium
from cast import bridge,feed,dbl,optical_test,standard
from bay import read,read_gz,save
from sequence import csvout,profile
from rod_catalog import InspectionPlant,HEAD_COM_MM,FixedWinch,make_record
from refit_loads import diff,rebuild,correct,rec,change
from train_stations import bounded_fit
from turns import supporting
from audit import optical_proof,ROPE
F=Path(__file__).resolve().parent
Z=Path(os.getenv("Z",F/"work"))
OUT=F/"results"
PRIOR=F.parent/"wing_reserve_20261212/results"
SRC=PRIOR/"in_pass"
LIM=(26.,98.,24.)
def records(f):
    with f.open() as fh:return list(csv.DictReader(fh))
@lru_cache(None)
def loaded():
    jobs=read(SRC/"sweeps.json")
    all={}
    for j in jobs:
        d=profile(j['entry']['source'],SRC/"states")
        for v in j['path']:
            if "id" not in v:continue
            r=get(d,v.get('idx',0),v['q'])
            all[v['id']]=r
    assert len(all)==168
    return all
def cap(r,lim=LIM):
    return (min(r['tension'])>=2.5 and max(r['tension'])<=lim[0]
        and np.all(r['bend'][-2:]<=lim[1:]) and max(r['bend'][:4])<=100.
        and r['residual']<=2.e-7 and r.get('K',1.)>1.e-7 and r.get('self_gap',1.)>=0)
def travel(v):
    return np.linalg.norm(np.diff(v,axis=0),axis=1).sum()
def plate(r,x):
    return dict(r,root=r['root']+x*r['base'][:,0],length=r['length']+x)
def outward(r):
    u=shape(r)
    h=max(u[1][:,1].max(),u[0][1:,1].max()+31.5)
    return (h+31.05)/r['base'][1,0]
def axial(env,r):
    f=outward(r)
    if f>=r['length']:return -100
    return bridge(env.G,shape(r),shape(plate(r,-f)))[0]
def diagnostic():
    env=Scene()
    old=read_gz(SRC/'mission.json.gz')
    homes=loaded()
    metrics=[]
    for k,run in old.items():
        z=run['result'];ids=z["ids"]
        stages=run["stages"]
        first=next(i for i,s in enumerate(stages) if s['phase']=='Settle')
        last=max(i for i,s in enumerate(stages) if s['phase']=='Heating and imaging')
        frames=[e['a'] for e in stages[first:last+1]]+[stages[last]['b']]
        P=np.array([p['support_mm'] for p in frames])
        X=np.array([p['root_mm'] for p in frames])
        V=np.array([rear(homes[key]) for key in ids])
        R=np.array([homes[key]['base'] for key in ids])
        ang=Rotation.from_matrix(R@R[0].T).magnitude()*180/np.pi
        ok=[]
        straight=[]
        for v in ids:
            r=homes[v]
            assert cap(r)
            assert optical_proof(env.w,env.g,env.t[v],shape(r))
            code=axial(env,r)
            if not code:straight.append(v)
            if (np.linalg.norm(rear(r)-V[0])<1.e-6 and np.linalg.norm(r['root']-homes[ids[0]]['root'])<1.e-6 and np.linalg.norm(r['base']-R[0])<1.e-9):ok.append(v)
        metrics.append(dict(run=k,area=z['panel'],views=len(ids),rear_max_chord_mm=pdist(P).max(),
            root_max_chord_mm=pdist(X).max(),rear_chord_travel_mm=travel(P),root_chord_travel_mm=travel(X),
            orientation_change_from_first_deg=ang.max(),unchanged_poses=len(ok),axial_as_is=len(straight),
            axial_ids=' '.join(straight)))
        print(k,z['panel'],len(ids),'spread',round(pdist(P).max(),1),round(pdist(X).max(),1),'deg',round(ang.max(),1),'unmoved',len(ok),'axial',len(straight),flush=True)
    csvout(OUT/'previous_motion.csv',metrics)
    print("Total",sum(r["rear_chord_travel_mm"] for r in metrics))
if __name__=='__main__':diagnostic()
