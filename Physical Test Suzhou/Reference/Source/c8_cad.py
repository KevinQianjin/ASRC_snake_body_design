"""Make local C8 coupons, M disks and matching joint sections from C7. mm."""
from pathlib import Path
import os, math, hashlib, shutil, json
import cadquery as cq, manifold3d as md, trimesh as tm, numpy as np
old=Path(os.environ["C7"])/"Reference"
dst=Path(os.environ["P"])/"Reference"
st,sp=dst/"STL",dst/"STEP"
for d in [st,sp,dst/"Checks"]:d.mkdir(exist_ok=True,parents=True)
discs=dict(B06="MN",B07="MB",B08="HN",B09="HC")
sizes=[1.85,1.95,2.00,2.05]
def mesh2m(m):return md.Manifold(md.Mesh64(vert_properties=np.array(m.vertices),tri_verts=np.array(m.faces,dtype=np.uint64)))
def loadstep(p):return cq.importers.importStep(str(p)).val()
def write(stem,o,m,d,extra):
 assert len(o.Solids())==1 and o.isValid(),stem
 step=sp/(stem+'.step');stl=st/(stem+'.stl')
 cq.exporters.export(o,str(step))
 o2=loadstep(step)
 assert o2.isValid() and len(o2.Solids())==1 and abs(o2.Volume()-o.Volume())<.001
 mm=m.to_mesh64();v=tm.Trimesh(np.array(mm.vert_properties[:,:3]),np.array(mm.tri_verts))
 v.export(stl);v=tm.load_mesh(stl)
 if not (v.is_volume and v.body_count==1):
  v.update_faces(v.unique_faces()&v.nondegenerate_faces(height=0));v.remove_unreferenced_vertices();v.export(stl);v=tm.load_mesh(stl)
 assert v.is_volume and v.body_count==1 and abs(v.volume-o.Volume())/o.Volume()<.004,(stem,v.is_volume,v.body_count,v.volume,o.Volume())
 back=mesh2m(v)
 assert back.status()==md.Error.NoError
 assert np.allclose(v.bounds[:,2],[0.,15.],atol=.0001)
 dims=[]
 for z in [.005,.15,.27,1.5,7.5,14.83,14.95,14.995]:
  polys=back.slice(z).to_polygons()
  ps=min(polys,key=lambda loop:np.mean(np.linalg.norm(loop,axis=1)))
  rd=np.linalg.norm(ps,axis=1)
  intended=d+(0 if d==1.85 else 2*max(.25-z,0,z-14.85))
  assert abs(rd.max()*2-intended)<.003 and abs(rd.min()*2-intended)<(1.85*(1-math.cos(math.pi/32))+.00002 if d==1.85 else .003),(stem,z,rd.min(),rd.max(),intended)
  dims.append([z,round(2*rd.min(),6),round(2*rd.max(),6)])
 info[stem]={'bore_mm':d,'step_mm3':o2.Volume(),'stl_mm3':float(v.volume),'connected_closed':True,'slices_z_vertex_D_min_max_mm':dims,**extra}
 print(stem,'OK',round(v.volume,3),flush=True)
def source(k):
 path=next((old/"STL").glob("C7_"+k+"_*.stl"))
 return path.stem[3:],loadstep(old/"STEP"/(path.stem+'.step')),mesh2m(tm.load_mesh(path))
def box(x,y,z,w,h,t):
 return cq.Solid.makeBox(w,h,t,(x,y,z)),md.Manifold.cube((w,h,t)).translate((x,y,z))
def bore(o,m,d):
 if d==1.85:return o,m
 r=d/2
 points=[(0,-1),(r+.25,-1),(r+.25,0),(r,.25),(r,14.85),(r+.15,15),(r+.15,16),(0,16)]
 cutter=cq.Workplane('XZ').polyline(points).close().revolve().val()
 vm=md.CrossSection([np.array(points)]).revolve(192)
 assert vm.volume()>0
 return o.cut(cutter).clean(),(m-vm).simplify(1.e-6)
def sample():
 _,o,m=source("B06")
 box1,vm=box(-5,-5,-1,10,10,17);ear,em=box(4.9,-5,0,5.1,10,3)
 base=o.intersect(box1).fuse(ear).clean();v=((m^vm)+em).simplify(1e-6)
 for i,d in enumerate(sizes):
  s,t=bore(base,v,d)
  for num in range(i):
   y=2.75*(num-(i-1)*.5)
   s=s.cut(cq.Solid.makeCylinder(.92,5,(10,y,-1)))
   t=t-md.Manifold.cylinder(5,.92,.92,64).translate([10,y,-1])
  write(f'C8_N{i}_Fit_{d:.2f}mm',s.clean(),t.simplify(1e-6),d,dict(source='B06',edge_notches=i))
def plates():
 for k,code in discs.items():
  prefix,o,m=source(k)
  bb,w=box(-18.4,-5.8 if code in ['MN','HN'] else -36.2,-30,36.8,42,60)
  for i,d in enumerate(sizes[1:],1):
   s,t=bore(o,m,d)
   reduced=o.Volume()-s.Volume()
   amount=math.pi*((d*d-1.85**2)/4*15+sum(h*h*(d/2+h/3)for h in [.25,.15]))
   excess=abs((t-m).volume())
   assert abs(reduced-amount)<.001 and excess<.0001,(k,d,reduced,amount,excess)
   write(f'C8_N{i}_{prefix}',s,t,d,dict(source='C7_'+prefix,removed_mm3=reduced,added_mm3_stl=excess))
   write(f'C8_N{i}_{code}_{k}_section',s.intersect(bb).clean(),(t^w).simplify(1.e-6),d,dict(source=f'C8_N{i}_{prefix}',clip_mm=w.bounding_box()))
   (dst/'Checks'/'cad.json').write_text(json.dumps(info,indent=2))
info={}
if __name__=='__main__':
 sample()
 if not os.environ.get('ONLY_SAMPLES'):plates()
