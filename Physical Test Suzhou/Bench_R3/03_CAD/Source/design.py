"""R3 • Cartesian coordinates in mm. Right-handed, on top of both beams."""
from pathlib import Path
import cadquery as c, math,os,sys,json,time
import numpy as np,trimesh as tm
ROOT=Path('ASRC_Bench_R3')
S=ROOT/'03_CAD/STL';D=ROOT/'03_CAD/STEP';A=ROOT/'03_CAD';V=ROOT/'06_Validation'
for f in [S,D,A,V,ROOT/'04_Hardware',ROOT/'01_Connection_Tests',ROOT/'02_Final_Print',ROOT/'05_Assembly_Guide',ROOT/'07_Physical_Test']:f.mkdir(parents=True,exist_ok=True)
one=[-1,1]
def four(x,y=None):return [(i*x,j*(x if y==None else y))for i in one for j in one]
def box(x,y,z,w,l,h,r=0):
 s=c.Workplane().box(w,l,h)
 if r:s=s.edges('|Z').fillet(r)
 return s.translate((x,y,z))
def cy(a,b,u,v,d,ax='z',hex=False):
 # u,v = (x,y) for z, (y,z) for x, (x,z) for y.
 wp=c.Workplane({'z':'XY','x':'YZ','y':'XZ'}[ax]).center(u,v)
 obj=wp.circle(d/2) if not hex else wp.polygon(6,d/math.cos(math.pi/6))
 return obj.extrude((b-a)*(-1 if ax=='y' else 1)).translate({'x':(a,0,0),'y':(0,a,0),'z':(0,0,a)}[ax])
def cut(s,coords,a,b,d,ax='z',hex=False):
 for x,y in coords:s=s.cut(cy(a,b,x,y,d,ax,hex))
 return s
def xz(y1,y2,points):return c.Workplane('XZ').polyline(points).close().extrude(y1-y2).translate((0,y1,0))
def yz(x1,x2,points):return c.Workplane('YZ').polyline(points).close().extrude(x2-x1).translate((x1,0,0))
def R(axis='z',a=0):return tm.transformations.rotation_matrix(math.radians(a),np.eye(3)['xyz'.index(axis)]).round(10)
def shift(x,y,z):return tm.transformations.translation_matrix([x,y,z])
data={}
def save(id,name,q,r=None,qty=1):
 file=id+'_'+name
 if r is None:r=np.eye(4)
 s=q.val()
 assert s.isValid() and len(q.solids().vals())==1,(id,len(q.solids().vals()))
 s=s.Solids()[0]
 if not sys.argv[1:] or id in sys.argv[1:] or not (S/(file+'.stl')).exists():
  c.exporters.export(s,str(D/(file+'.step')))
  re=c.importers.importStep(str(D/(file+'.step')));assert re.val().isValid() and len(re.solids().vals())==1
  assert abs(re.val().Volume()/s.Volume()-1)<.00002
  c.exporters.export(s,str(S/(file+'.stl')),tolerance=.024,angularTolerance=.108)
  m=tm.load_mesh(S/(file+'.stl')); m.apply_transform(r);m.apply_translation(-m.bounds[0]);m.export(S/(file+'.stl'))
 m=tm.load_mesh(S/(file+'.stl')); assert m.is_volume and m.body_count==1 and m.is_watertight and m.is_winding_consistent, (id,m)
 # Use true STEP extents in the print frame for translation, then compensate tessellation drift at extrema
 b=s.BoundingBox();center=np.array([(b.xmin+b.xmax)/2,(b.ymin+b.ymax)/2,(b.zmin+b.zmax)/2])
 # exact transformation based on tessellated vertices
 vs=np.array([v.toTuple()for v in s.tessellate(.024,.108)[0]])
 lo=(vs@r[:3,:3].T).min(0)
 inv=np.linalg.inv(r)@shift(*lo)
 assert np.max(np.abs(m.extents-np.ptp(vs@r[:3,:3].T,axis=0)))<.03
 assert max(m.extents)<165.001
 data[id]=dict(file=file,qty=qty,size=np.round(m.extents,4).tolist(),volume_mm3=round(s.Volume(),3),STL_to_design=inv.tolist(),triangles=len(m.faces))
 print(id,name,qty,m.extents.round(2),flush=True)
# Through-windows with tangent inside corners, defined in the plane of each printed part.
def window(p,ax,points,l,h,r):
 if ax=='x':tool=yz(l,h,points)
 elif ax=='y':tool=xz(l,h,points)
 else:tool=c.Workplane('XY').polyline(points).close().extrude(h-l).translate((0,0,l))
 if r:tool=tool.edges('|'+ax.upper()).fillet(r)
 return p.cut(tool)
def slot(p,ax,u,v,w,h,r):
 return window(p,ax,[(u+i*w/2,v+j*h/2)for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],-400,400,r)
def frame(b,w,m,t):return b.cut(box(0,0,0,w,m,t*3,4))

def boreplate(kind):
 w=86 if kind=='base'else 72
 s=box(0,0,6,w,w,12,5)
 if kind=='axial':
  s=s.union(box(0,0,6,26,148,12,5))
  s=s.edges('|Z').fillet(2)
  pts=[(-21,0),(21,0)]
  s=cut(s,pts,-1,13,4.65);s=cut(s,pts,-1,4.2,7.6,hex=True)
 # Blind relief at the rod end. The disk lands and original interfaces stay intact.
 s=cut(s,[(0,0)],-1,3,10)
 t=[(0,-12.5),(0,12.5)]+four(26.8)
 s=cut(s,t,-1,13,2.55);s=cut(s,t,9.6,13,5)
 if kind=='base':s=cut(s,four(37),-1,13,4.7)
 return s
def ring(d):
 a=box(0,0,1.3,71.6,71.6,2.6,5)
 a=cut(a,[(0,0)],-1,4,d);a=cut(a,four(26.8),-1,4,2.55)
 return a.intersect(box(0,18.2,1,76,35.2,8))
def crossbar(w,x):
 return cut(box(0,0,5,w,144,10,3),four(x,60) if x else [(0,60),(0,-60)],-1,11,4.7)
# One alignment bridge also serves as the extrusion coupon.
p=crossbar(16,0)
p=slot(p,'z',0,0,8,99,3)
save('P01','Rail_tie',p)
# Dual base. Local positive Z points up in lateral mode and to the right when axial.
p=crossbar(104,43)
p=slot(p,'z',0,0,39,62,7)
for j in one:
 p=p.union(box(j*36,0,-6,30,96,12,3))
 p=slot(p,'z',j*36,0,15,49,5)
 p=slot(p,'z',0,j*42,27,7,3)
 for a in one:
  p=p.cut(box(a*36,j*37,-7.2,15,15,14.6,1))
p=cut(p,four(37),-15,11,4.65)
p=cut(p,four(37),-14,4.2,7.55,hex=True)
p=cut(p,[(i,60*j) for i in (-31,-7) for j in one],-2,11,4.70)

save('P02','Index_base',p,R('x',180))
save('P03','Index_flange',boreplate('base'))
save('P04','Side_cap',boreplate('side'))
save('P05','Axial_cap',boreplate('axial'))
save('P06','Rim_half_637',ring(63.7),qty=4)
save('A01','Rim_half_635',ring(63.5),qty=4)
save('A02','Rim_half_639',ring(63.9),qty=4)
# Panel and universal right-angle feet. Uprights attach along X at y = +/-60.
footH=[25,81,131]
# rearwards feet. Fit outside rib on the outboard face of each side.
for key,j in [('P08',1),('P09',-1)]:
 # Print on the outboard face. The vertical T rib stays between the two bolt driver lines.
 foot=box(-25,1*j,5,50,22,10).union(box(-5,2*j,86,10,20,152))
 out=xz(*sorted([6*j,12*j]),[(-43,10),(-34,155),(-28,162),(-10,162),(-10,10)])
 for z in [34,82,131]:
  out=slot(out,'y',-19.5,z,13,33,4)
 foot=foot.union(out)
 foot=foot.union(box(-31,1*j,81,5,22,142))
 foot=foot.union(xz(*sorted([-7*j,6*j]),[(-33.5,152),(-28.5,152),(-28.5,159)]))

 foot=foot.union(c.Workplane('XY').polyline([(x,j*y) for x,y in [(-33,-5),(-29,-5),(-25,-10),(-37,-10)]]).close().extrude(114).translate((0,0,10)))
 foot=cut(foot,[(-43,0),(-16,0)],-1,12,4.7)
 foot=cut(foot,[(0,h)for h in footH+[155]],-11,1,4.7,'x')
 save(key,'Brace_'+('North'if j==1 else 'South'),foot,R('x',-j*90),2)
# rail fixed stack, height 10 + 58 + 10 = 78. MGN12 stack 13.
# Two cheek beams and a thin spacing tie. The pair of anchors on each rail end straddles each web.
p=box(0,0,8,90,7,4)
for j in one:
 arm=box(j*56,0,5,40,136,10,4)
 for b in one:
  arm=arm.union(box(j*56+b*11,0,-5,8,95,10,2))
  arm=arm.union(box(j*56,b*40,-6,22,12,12,2))
  arm=cut(arm,[(j*56+13*b,60*k)for k in one],-2,12,4.7)
 arm=slot(arm,'z',j*56,0,10,25,4)
 p=p.union(arm)
p=cut(p,four(56,23),-1,11,4.65)
p=cut(p,four(56,23),-1,4.2,8.4)
save('P10','Rail_sole',p,R('x',180))
p=box(0,0,29,134,13,58)
for j in one:
 p=slot(p,'y',j*55,29,16,38,1)
 p=window(p,'y',[(j*43,8),(j*43,50),(j*6,29)],-12,12,1.4)
 p=window(p,'y',[(-33,29+j*22),(33,29+j*22),(0,29+j*3.75)],-12,12,1.6)
p=cut(p,[(-56,0),(56,0)],-1,59,4.7)
save('P11','Rail_web',p,R('x',90),2)
p=cut(box(0,0,5,160,64,10,4),four(56,23),-1,11,4.7)
p=cut(p,[(x*25,0)for x in [-2.5,-1.5,-.5,.5,1.5,2.5]],-1,11,3.55)
for x,span in [(-45,18),(29,16)]:
 for y in [-10,10]:p=p.cut(box(x,y,5,span,3.6,12,1.78))
save('P12','Rail_deck',p)
# Carriage base 160 mm. MGN12H is 20 x 20. M3x10 sits in a 3.2 mm recessed seat.
p=box(1,0,5,162,98,10,4).union(box(77,0,31,10,68,42))
p=cut(p,four(10),-1,11,3.55);p=cut(p,four(10),6.8,11,6.4)
for x,y in four(52,42):
 p=p.cut(box(42 if x>0 else -59,y,5,32 if x>0 else 34,4.8,14,2.3))
p=cut(p,[(-23,33),(23,33)],71,83,4.7,'x');p=cut(p,[(-23,33),(23,33)],71,78,7.55,'x',True)
for j in one:
 p=slot(p,'z',j*42,0,38,47,7)
 p=slot(p,'z',0,j*29,41,13,4)
 p=p.union(box(77,j*37.25,31,10,6.5,42))
 p=p.union(box(1,j*38.4,20,142,2.0,20,.7))
 p=p.union(xz(*sorted([37.3*j,39*j]),[(60,17),(72,17),(72,50)]))
p=p.union(box(82.8,0,31,1.6,26,42))
# Two pairs of vertical vents next to the fork seats draw continuous skins through the depth.
p=cut(p,[(77,j) for j in [-31,-14,14,31]],-1,53,2.4)
save('P13','Gauge_carriage',p)
p=cut(box(0,0,4,14,98,8,3),[(0,42),(0,-42)],-1,9,4.7)
save('P14','Gauge_strap',p,qty=2)
for i,h in enumerate([1,2,4]):
 save('P'+str(i+15),'Shim_'+str(h)+'mm',frame(box(0,0,h/2,128,54,h,3),102,36,h),qty=1)
# Captive spindle thrust block. 22 mm chamber, 10 mm web. Straight M8, four metal jam nuts and washers.
p=box(109,0,124,10,64,30)
for s in one:p=p.union(box(93,s*23,124,22,18,30))
p=cut(p,[(-23,124),(23,124)],81,115,4.75,'x');p=cut(p,[(0,124)],103,115,9.1,'x')
save('P18','Thrust_fork',p,R('y',90))
p=box(323,0,124,14,140,48)
for j in one:
 p=p.union(box(323,j*60,55,14,16,90))
 p=p.union(yz(325,330,[(j*52,26),(j*52,32),(0,110),(0,104)]))
 p=p.union(box(309,j*36,124,14,21,38))
 p=slot(p,'x',j*36,124,12,24,4)
for z in [105,143]:p=p.union(box(308,0,z,16,96,9))
p=cut(p,[(j*60,z)for j in one for z in footH],315,331,4.7,'x')
p=cut(p,[(0,124)],315,331,9.2,'x');p=cut(p,[(0,124)],315,323,13.65,'x',True)
p=cut(p,[(j*16,124)for j in one],315,331,4.65,'x')

save('P19','Feed_tower',p,R('y',90))
p=cut(box(314,0,124,4,46,25),[(0,124)],311,317,9.1,'x')
p=cut(p,[(j*16,124)for j in one],311,317,4.65,'x')
save('P20','Nut_cover',p,R('y',90))
p=cy(-10,6,0,0,27).union(cy(-6,6,0,0,54))
for a in range(0,360,30):p=p.cut(cy(-8,8,29*math.cos(math.radians(a)),29*math.sin(math.radians(a)),8))
p=cut(p,[(0,0)],-11,7,9);p=cut(p,[(0,0)],0,7,13.55,hex=True)
# print from outer flat face, small hex bridges at central hole
save('P21','Drive_wheel',p,R('x',180))
# universal crossbar and offset indicator, tip 28..46 from bracket centre.
p=box(0,0,8,14,156,16)
p=cut(p,[(0,-60),(0,60)],-1,17,4.75)
p=cut(p,[(a+b,8) for a in [-62,0,62]for b in [-9,9]],-8,8,4.7,'x')
p=cut(p,[(0,-60),(0,60)],10,17,8.4)
save('P22','Indicator_beam',p)
p=yz(-8,8,[(-18,0),(18,0),(18,19),(7,35),(7,103),(18,103),(18,123.6),(-18,123.6),(-18,103),(-7,103),(-7,35),(-18,19)])
p=cut(p,[(-9,8),(9,8)],-9,9,4.7,'x');p=cut(p,[(0,124)],-9,9,8.35,'x')
p=cut(p,[(0,11.5),(0,-11.5)],102,125,4.7)

p=p.union(xz(-4,4,[(8,25),(16,38),(16,84),(8,94)]))
save('P23','Indicator_mast',p,R('y',-90))
p=box(0,0,130.2,16,36,11.6)
p=cut(p,[(0,124)],-9,9,8.35,'x')
p=cut(p,[(0,11.5),(0,-11.5)],123,137,4.7)
save('P24','Stem_jaw',p,R('y',-90))

# axial accessory
p=box(0,0,4,56,22,8)
for j in one:p=p.union(box(0,7*j,16,17,6,16))
p=cut(p,[(-21,0),(21,0)],-1,9,4.7)
p=cut(p,[(0,16)],-12,12,4.7,'y')
save('P25','Pull_eye_dry_fit',p)
# contact witness and reference for approximate station dimensions
# 3 mm witness faces like the specimen. Local seats retain the original 8 mm mounting envelope.
p=cy(0,3,0,0,63.3).cut(cy(-1,4,0,0,58.1))
for j in one:p=p.union(box(0,16.5*j,1.5,54,10,3,3))
p=p.union(box(0,0,1.5,10,40,3,2)).intersect(cy(0,3,0,0,63.3))
for a,b in four(16.5):p=p.union(cy(0,8,a,b,13.4))
p=cut(p,[(0,-12.5),(0,12.5)],-1,9,2.55)
p=cut(p,four(16.5),-1,9,4.7)
p=cut(p,four(16.5),-1,4.9,8.8)
save('P26','Witness_disk',p,qty=2)
p=cut(box(0,0,40,8.4,8.4,80,1),[(0,0)],-1,81,4.8)
save('P27','Witness_post',p,R('x',90),qty=4)
p=box(0,0,5.5,18,28,11).cut(box(0,0,4,22,13.2,9.6))
p=cut(p,[(0,-10),(0,10)],-1,12,3.5)
p=cut(p,[(0,-10),(0,10)],7.6,12,6.3)
save('P28','Rail_stop',p,R('y',90),qty=2)
save('P29','Length_pad_6',frame(box(0,0,3,50,40,6,1),35,24,6),qty=1)
save('P30','Length_pad_12',frame(box(0,0,6,50,40,12,1),35,24,12),qty=2)
# P31 low profile nut carrier. The underside is flat against the build plate.
# Outer tip 5.7. With a 1.60 thick nut the boss starts 0.8 behind the disk.
p=cy(0,6.2,0,0,5.7).union(box(0,15,1,4.8,30,2)).union(box(0,39,1,13,22,2,3))
p=cut(p,[(0,0)],-1,7,2.8);p=cut(p,[(0,0)],5.4,7,4.25,hex=True)
p=cut(p,[(0,43)],-1,4,5)
save('P31','M2_carrier',p)
# Coupons replicate operating clearances, indicate diameters with outside notches.
for i,d in enumerate([63.5,63.7,63.9]):
 p=ring(d).union(ring(d).rotate((0,0,0),(0,0,1),180)).union(box(-34.1,0,1.3,3.2,4,2.6)).union(box(34.1,0,1.3,3.2,4,2.6))
 for n in range(i+1):p=p.cut(cy(-1,4,-5+5*n,35.8,3))
 save('T0'+str(i+1),'Rim_test_'+str(int(d*10)),p)
p=box(0,0,5,64,20,10,2)
for a,d,f in [(-24,2.55,4.5),(-10,3.55,6), (4,4.7,7.55),(22,9.1,13.55)]:
 p=cut(p,[(a,0)],-1,11,d);p=cut(p,[(a,0)],5.5,11,f,hex=True)
save('T04','Thread_clearances',p)

p=cut(box(0,0,5,36,30,10,3),four(10),-1,11,3.55)
p=cut(p,four(10),6.8,11,6.4);p=cut(p,[(12.5,0),(-12.5,0)],-1,11,3.55)
save('T06','MGN_H_and_track',p)
p=box(0,0,113.3,16,36,20.6);p=cut(p,[(0,124)],-9,9,8.35,'x')
p=cut(p,[(0,11.5),(0,-11.5)],102,125,4.7)
save('T07','Stem_sample',p,R('y',-90))
p=cut(box(0,0,7,42,21,14),[(0,0)],-1,15,9.2);p=cut(p,[(0,0)],7,15,13.65,hex=True)
p=cut(p,[(16,0),(-16,0)],-1,15,4.65)
save('T08','Nut_sample',p)
(A/'Parts.json').write_text(json.dumps(data,indent=1))
