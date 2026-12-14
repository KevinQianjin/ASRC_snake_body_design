"""Rebuild actual registered prints, U hardware, M hardware and straight gauges."""
import roster as rr
from c7 import *
from links import touch
mm.modelpath=srcpath
inp=Path(os.environ['PRE'])
crew=json.loads((inp/'scenes.json').read_text())['coverU']['objects']
refs=rr.ref7
regs=rr.read(rr.chk/'placement.json')
idx=rr.get_table('Installed_116')[1:]
@lru_cache(None)
def solid(p):
 t=tm.load_mesh(p)
 assert t.body_count==1 and t.is_volume,p
 return mesh2m(t)
def placed(key):
 q=regs[key]
 return loc(solid(refs/'STL'/q['STL']),np.asarray(q['assembly_from_stl']))
def model(m,k):
 rows=[r[2+k]for r in idx if r[1]==m]
 o={a:placed(a)for a in rows}
 if m.startswith('M'):
  parts=mm.positions(m,k)
  for label,(code,T0)in parts.items():
   if code in ['nut','screw','pin','line','rod']:o[label]=loc(mm.model(code),T0)
   else:
    ids=[key for key in rows if regs[key]['STL']==srcpath(code).name and np.allclose(regs[key]['assembly_from_stl'],T0)]
    assert len(ids)==1,(m,k,code,ids)
  assert len(rows)==22
 else:
  assert len(rows)==18
  for i,(code,p,_) in enumerate(crew):
   if code in ['uscrew','unut'] or code.startswith('leaf'):o[code+str(i)]=loc(solid(inp/'mesh'/(code+'.stl')),np.asarray(p))
  for r in (21,24,28):
   for angle in ANG:o[f'line{r}/{angle}']=loc(mm.model('line'),Rot(angle)@T(x=r))
 return o
def check(o):
 pairs=0;hits=[];peak=0.
 for (a,m),(b,n) in itertools.combinations(o.items(),2):
  v=touch(m,n);pairs+=1;peak=max(v,peak)
  if v>1e-4:hits.append([a,b,v])
 return {'objects':len(o),'pairs':pairs,'hits':hits,'max_overlap_mm3':peak}
data={}
for m in ['U1','U2','U3','U4','M5','M6']:
 for k in ([1,2,3] if m.startswith('M')else [2]):
  o=model(m,k);id0=m+('_K'+str(k)if m.startswith('M')else '')
  r=check(o);data[id0]=r
  print(id0,r,flush=True)
rr.dump(rr.chk/'Final_fit.json',data)
assert all(not o['hits']for o in data.values())
