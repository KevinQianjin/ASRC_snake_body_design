"""Pass the folder containing <plate>/plate_1.gcode. Estimated clear diameter, not a pin fit test."""
from pathlib import Path
import numpy as np,re, math, os,json,csv,hashlib,sys
def extrusion(path):
    records=[]
    z=w=x=y=None
    for s in path.read_text().splitlines():
        if s.startswith("; Z_HEIGHT:"):z=float(s.split(":")[1])
        if s.startswith("; LINE_WIDTH:"):w=float(s.split(":")[1])
        if z is None or not s.startswith(("G1 ","G2 ","G3 ","G0 ")):continue
        a={k:float(v) for k,v in re.findall(r" ([XYEIJK])(-?[0-9.]+)",s.split(";")[0])}
        if 'X' not in a and 'Y' not in a:continue
        nx,ny=a.get("X",x),a.get("Y",y)
        if a.get("E",0)>0 and x is not None and y is not None:
            if s[:2] in ("G2","G3"):
                c,d=x+a.get("I",0),y+a.get("J",0)
                a0=math.atan2(y-d,x-c);turn=1 if s[:2]=='G3' else -1
                span=(turn*(math.atan2(ny-d,nx-c)-a0))%(2*math.pi) or 2*math.pi
                rad=math.hypot(x-c,y-d)
                records.append([x,y,nx,ny,w,z,turn,c,d,rad,a0,span])
            else:records.append([x,y,nx,ny,w,z,0,0,0,0,0,0])
        x,y=nx,ny
    return np.array(records)
ds={'5':1.48}
def centres(k):
 return [(0,0)] if k[0]=='Q' else [(-24,13.6425),(-12,19.229),(12,19.229),(24,13.6425)]
ev=Path(__file__).parent
def assess(path,j,t):
 a=extrusion(path)
 u,v,bx,by,w,z,turn,c,d,rad,a0,span=a.T
 out=[]
 for item in j['items']:
  if item['part'] not in ('K5','Q5'):continue
  for n,(cx,cy) in enumerate(centres(item['part'])):
   x,y=(np.array(item['transform'])@[cx,cy,0,1])[:2]
   du,dv=bx-u,by-v
   ar=np.clip(((x-u)*du+(y-v)*dv)/np.maximum(du**2+dv**2,1e-15),0,1)
   straight=np.hypot(x-u-du*ar,y-v-dv*ar)
   inarc=(((np.arctan2(y-d,x-c)-a0)*turn)%(2*np.pi))<=span
   arc=np.where(inarc,abs(np.hypot(x-c,y-d)-rad),np.minimum(np.hypot(x-bx,y-by),np.hypot(x-u,y-v)))
   dd=2*np.where(turn,arc,straight)-w
   ix=(z>0.1)&(z<=3.0001)&(w>0.01)
   zs,inv=np.unique(z[ix],return_inverse=True);mins=np.full(len(zs),np.inf)
   np.minimum.at(mins,inv,dd[ix])
   assert len(zs)==29 and np.min(mins)>1.0 and np.max(mins)<2.0,(t,len(zs),mins.max(),mins.min())
   nom=ds[item['part'][1]]
   loc='single' if item['part'][0]=='Q' else str(cx)
   out.append([item['id'],item['part'],loc,nom,len(zs),round(mins[0],5),round(mins[-1],5),round(mins.min(),5),zs[mins.argmin()],round(mins.min()-1.,5)])
   layers.extend([[item['id'],item['part'],loc,zi,round(di,6)]for zi,di in zip(zs,mins)])
 return out
if __name__=='__main__':
 summary=[];layers=[]
 for f in sorted((ev/'Slices').glob('*.json')):
  if f.stem not in ('T02','PL09K5','PL12K5'):continue
  j=json.loads(f.read_text())
  data=assess(Path(sys.argv[1])/f.stem/'plate_1.gcode',j,f.stem)
  print(f.stem,len(data),min(q[7]for q in data),max(q[7]for q in data))
  summary.extend(data)
 for name,table,cols in [('Bore_summary',summary,'id,part,Z_station_mm,CAD_throat_mm,layer_count,bed_mm,top_mm,minimum_estimate_mm,min_at_height_mm,clearance_over_1mm'),('Bore_layers',layers,'id,part,Z_station_mm,height_mm,estimated_diameter_mm')]:
  with (ev/(name+'.csv')).open('w')as f:
   w=csv.writer(f);w.writerow(cols.split(','));w.writerows(table)
def assess_rod(path,j,t):
 a=extrusion(path)
 u,v,bx,by,w,z,turn,c,d,rad,a0,span=a.T
 out=[]
 for item in j['items']:
  if item['part'] not in ['N8','B06','B07','B08','B09','MN','MB','HN','HC']:continue
  x,y=np.array(item['transform'])[:2,3]
  du,dv=bx-u,by-v;ar=np.clip(((x-u)*du+(y-v)*dv)/np.maximum(du**2+dv**2,1e-15),0,1)
  straight=np.hypot(x-u-du*ar,y-v-dv*ar)
  inarc=(((np.arctan2(y-d,x-c)-a0)*turn)%(2*np.pi))<=span
  arc=np.where(inarc,abs(np.hypot(x-c,y-d)-rad),np.minimum(np.hypot(x-bx,y-by),np.hypot(x-u,y-v)))
  dd=2*np.where(turn,arc,straight)-w
  ix=(z>0.1)&(z<=15.0001)&(w>0.01)
  zs,inv=np.unique(z[ix],return_inverse=True);mins=np.full(len(zs),np.inf)
  np.minimum.at(mins,inv,dd[ix])
  assert len(zs)==149 and np.all(mins<3.30) and np.min(mins)>2.0,(t,len(zs),mins.max())
  n=item['part'] if t=='C9-N8' else t[-2:] if 'N' in t else 'C7'
  nominal={'N8':2.30}[n]
  out.append([item['id'],item['part'],n,nominal,len(zs),round(mins[0],6),round(mins[-1],6),round(mins.min(),6),zs[mins.argmin()],round(mins.min()-1.80,6)])
  layers.extend([[item['id'],zi,round(di,6)]for zi,di in zip(zs,mins)])
 return out

if __name__=='__main__':
 rows=[];layers=[]
 for t in ['C9-N8','JT02N8','PL08N8','PL11N8']:
  jj=json.loads((ev/'Slices'/(t+'.json')).read_text())
  rows.extend(assess_rod(Path(sys.argv[1])/t/'plate_1.gcode',jj,t))
 print(len(rows),min(r[7] for r in rows))
 assert len(rows)==10 and len(summary)==37
 for name,table,cols in [('Rod_summary',rows,'ID,part,option,CAD_D_mm,layers,first_layer_D_mm,last_layer_D_mm,min_centered_D_mm,worst_Z_mm,min_D_minus_nominal_1.80_mm'),('Rod_layers',layers,'id,height_mm,estimated_diameter_mm')]:
  with (ev/(name+'.csv')).open('w')as f:
   w=csv.writer(f);w.writerow(cols.split(','));w.writerows(table)
