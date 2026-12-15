"""Create only the selected K5 and Q5 from archived parent STEP files.
Supply the archived STEP folder and an empty, separate output directory.
"""
from pathlib import Path
import sys,math,numpy as np
ds={'5':1.48}
def centres(k):
 return [(0,0)] if k=='Q5' else [(-24,13.6425),(-12,19.229),(12,19.229),(24,13.6425)]
import cadquery as cq
from shapely.geometry import Point,Polygon
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
def volume(a):
 p=GProp_GProps();BRepGProp.VolumeProperties_s(a.wrapped,p,1e-8,True,False);return p.Mass()
def cutter(d):
 # Map the original C7 throat profile onto a larger centre, leaving each mouth fixed.
 a=np.linspace(0,math.atan(.16),5)
 base=[(.66+1-math.cos(q),math.sin(q))for q in a]
 mouth=base[-1][0]+.16*(1.5-base[-1][1]);base.append((mouth+.16*.2,1.7))
 half=[(mouth-(mouth-x)*(mouth-d/2)/(mouth-.66),y) for x,y in base]
 prof=[(0,-.2)]+[(x,1.5-y)for x,y in half[::-1]]+[(x,1.5+y)for x,y in half[1:]]+[(0,3.2)]
 return cq.Workplane('XZ').polyline(prof).close().revolve().val()
def shape(p,k):
 tool=cutter(ds[k[1]])
 cutters=[tool.translate((x,y,0))for x,y in centres(k)]
 if k[0]=='Q':
  # Two side scallops only on the sacrificial handle.
  for i in range(2):
   xx=7.1+i*1.45
   notch=cq.Workplane('XY',origin=(0,0,-.1)).polyline([(xx-.65,3.36),(xx,2.28),(xx+.65,3.36)]).close().extrude(3.2).val()
   cutters.append(notch.rotate((0,0,0),(0,0,1),math.degrees(math.atan(1.4706))))
 return p.cut(*cutters).clean()

if __name__=='__main__':
 src,out=map(Path,sys.argv[1:])
 out.mkdir(parents=True,exist_ok=False)
 for k,fn,name in [('K5','C7_K_Four_132.step','C10_K_Four_148'),('Q5','C7_Q3_132.step','C10_Q5_148')]:
  old=cq.importers.importStep(str(src/fn)).val()
  item=shape(old,k)
  assert item.isValid() and len(item.Solids())==1
  cq.exporters.export(item,str(out/(name+'.step')))
  item.exportStl(str(out/(name+'.stl')),tolerance=.001,angularTolerance=.048,relative=False)
  print(name,volume(item))
