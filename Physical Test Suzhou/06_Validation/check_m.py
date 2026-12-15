"""Run from 06_Validation with Python, NumPy, trimesh and manifold3d."""
from pathlib import Path
import json,itertools,math
import numpy as np
import trimesh as tm,manifold3d as md
from functools import lru_cache
root=Path(__file__).parent
models=json.loads((root/'M_check_inputs.json').read_text())
poses=json.loads((root.parent/'03_Assembly/Placement.json').read_text())
@lru_cache(None)
def raw(label):
 if label in models['hardware']:
  ob=models['hardware'][label]
  m=tm.Trimesh(ob['v'],ob['t'])
 else:m=tm.load_mesh(root.parent/'05_CAD/STL'/label)
 assert m.is_volume and m.body_count==1
 obj=md.Manifold(md.Mesh64(np.ascontiguousarray(m.vertices),np.ascontiguousarray(m.faces,dtype=np.uint64)))
 assert obj.volume()>0 and obj.status()==md.Error.NoError
 return obj
@lru_cache(None)
def place(label,mat):
 return raw(label).transform(np.array(mat).reshape(4,4)[:3])
def boxgap(a,b):
 x=a.bounding_box();y=b.bounding_box()
 return max(max(x[i]-y[3+i],y[i]-x[3+i])for i in range(3))
def overlap(a,b):
 if boxgap(a,b)>=-1e-6:return 0.
 return abs((a^b).volume())
@lru_cache(None)
def pair(a,b):
 return overlap(place(*a),place(*b))
results={'scope':'Unloaded, straight, faceted, nominal. Local rotation of a detached Q5 about pin 1 only. No retention, force or printed tolerance model.','limit_mm3':1e-4,'box_epsilon_mm':1e-6}
for m,objs in models['models'].items():
 g={};ids={}
 for name,(tag,t) in objs.items():
  if tag in poses:
   assert m==poses[tag]['module'] and np.allclose(t,poses[tag]['assembly_from_stl'])
  ids[name]=tag
  g[name]=(poses[tag]['STL']if tag in poses else tag,tuple(np.array(t).ravel()))
 assert len(g)==(111 if m=='M5' else 107) and len(set(ids.values())&set(poses))==22
 hits=[];peak=0;count=0;gaps={'rod_to_disk':[],'leaf_to_pin':[],'leaf_to_station':[]}
 for a,b in itertools.combinations(g,2):
  v=pair(g[a],g[b]);count+=1;peak=max(peak,v)
  if v>1e-4:hits.append([a,b,v])
  key=None
  if a in ('B06','B07','B08','B09')and b=='rod':key='rod_to_disk'
  if 'K_Four' in g[a][0]and ('/' in b and b[-1] in 'AB' or ids[b]=='pin' and int(b[-1])==int(a[-1])//2):
   key='leaf_to_pin' if ids[b]=='pin' else 'leaf_to_station'
  if key:
   x,y=[place(*g[i]) for i in (a,b)]
   gaps[key].append([ids[a],b,float(x.min_gap(y,1.0))])
 assert len(gaps['leaf_to_pin'])==16 and len(gaps['rod_to_disk'])==2
 low={k:min(row[-1] for row in v)for k,v in gaps.items()}
 results[m]=dict(objects=len(g),pairs=count,max_overlap_mm3=peak,hits=hits,min_mm=low,gaps_capped_at_1mm=gaps)
 print(m,count,peak,hits[:3],low,flush=True)
 if m=='M5':
  swings={}
  for z in (-24,-12,12,24):
   sta={k:place(*v) for k,v in g.items()if k.startswith(str(z)+'/')}
   T=np.array(objs['rib0'][1]);T[:3,3]+=T[:3,:2]@[z,13.6425 if abs(z)==24 else 19.229]
   p=place(*g[str(z)+'/p0'])
   assert np.linalg.norm(np.array(p.bounding_box()).reshape(2,3).mean(0)-(T@[0,0,1.5,1])[:3])<.001
   col=[]
   for deg in range(-12,13):
    tf=T@tm.transformations.rotation_matrix(math.radians(deg),[0,0,1])
    q=raw('C10_Q5_148.stl').transform(tf[:3])
    for k,v in sta.items():
     vol=overlap(q,v)
     if vol>1e-4:col.append([deg,k,vol])
   print(z,len(col),col[:2],flush=True)
   swings[str(z)]=dict(angles_deg=[-12,12],step_deg=1,positions=25,pairs=25*len(sta),hits=col)
  results['local_Q5']=swings
(root/'M_straight_and_local.json').write_text(json.dumps(results,indent=2)+'\n')
