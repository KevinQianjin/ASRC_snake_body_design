"""Straight axial slide of a nominal diameter 1.80 rod without rotation or side travel.
Requires Reference/Lists/Part_index.csv, Installed_116.csv and the registered printed meshes.
Run from anywhere with this script in Reference/Source. No files are modified.
"""
import numpy as np, trimesh as tm, manifold3d as md
import csv,math,sys,json
from pathlib import Path
from functools import lru_cache
R=Path(__file__).resolve().parents[1]
def read(n):
 with (R/'Lists'/(n+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
idx=read('Installed_116')
poses=json.loads((R/'Checks/placement.json').read_text())
rows=read('Part_index')
stls={r['part_id']:r['STL']for r in rows}
# Circumscribe the physical circle so that the polygonal gauge is conservative.
gauge=md.Manifold.cylinder(130,.90/math.cos(math.pi/192),circular_segments=192,center=True)
@lru_cache(None)
def single(part):
 p=poses[part];assert stls[part]==p['STL']
 solid=tm.load_mesh(R/'STL'/p['STL']).apply_transform(np.asarray(p['assembly_from_stl']))
 assert solid.is_volume and solid.body_count==1
 assert solid.bounds[0,2]>-65 and solid.bounds[1,2]<65
 m=md.Manifold(md.Mesh64(vert_properties=np.array(solid.vertices),tri_verts=np.array(solid.faces,dtype=np.uint64)))
 assert m.status()==md.Error.NoError
 blocked=abs((gauge^m).volume())
 return float(blocked),float(gauge.min_gap(m,.4))
out={}
for m in ['M5','M6']:
 for n in [1,2,3]:
  for k in [1,2,3]:
   ids=[p['choice_'+str(n if p['choice_1'].startswith(('PL08N','PL11N'))else k)]for p in idx if p['module']==m]
   assert len(set(ids))==22
   vals=[single(p)for p in ids]
   max_hit=max(a for a,b in vals)
   gap=min(b for a,b in vals)
   name=f'{m}_N{n}_K{k}'
   out[name]={'printed_parts':len(ids),'overlap_mm3':max_hit,'lower_mesh_gap_mm':gap,'limiting_parts':[p for p,(a,b)in zip(ids,vals)if b<gap+.0001]}
   assert max_hit<1.e-6 and gap>.07
print(json.dumps(out,indent=2))
