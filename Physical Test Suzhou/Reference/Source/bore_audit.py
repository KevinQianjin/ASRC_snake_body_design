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
                span=(turn*(math.atan2(ny-d,nx-c)-a0))%(2*math.pi)
                rad=math.hypot(x-c,y-d)
                records.append([x,y,nx,ny,w,z,turn,c,d,rad,a0,span])
            else:records.append([x,y,nx,ny,w,z,0,0,0,0,0,0])
        x,y=nx,ny
    return np.array(records)
def assess(path,j,t):
 a=extrusion(path)
 u,v,bx,by,w,z,turn,c,d,rad,a0,span=a.T
 out=[]
 for item in j['items']:
  if item['part'] not in ['N0','N1','N2','N3','B06','B07','B08','B09','MN','MB','HN','HC']:continue
  x,y=np.array(item['transform'])[:2,3]
  du,dv=bx-u,by-v;ar=np.clip(((x-u)*du+(y-v)*dv)/np.maximum(du**2+dv**2,1e-15),0,1)
  straight=np.hypot(x-u-du*ar,y-v-dv*ar)
  inarc=(((np.arctan2(y-d,x-c)-a0)*turn)%(2*np.pi))<=span
  arc=np.where(inarc,abs(np.hypot(x-c,y-d)-rad),np.minimum(np.hypot(x-bx,y-by),np.hypot(x-u,y-v)))
  dd=2*np.where(turn,arc,straight)-w
  ix=(z>0.1)&(z<=15.0001)&(w>0.01)
  zs,inv=np.unique(z[ix],return_inverse=True);mins=np.full(len(zs),np.inf)
  np.minimum.at(mins,inv,dd[ix])
  assert len(zs)==149 and np.all(mins<3),(t,len(zs),mins.max())
  n=item['part'] if t=='C8-T01' else t[-2:] if 'N' in t else 'C7'
  nominal={'N0':1.85,'N1':1.95,'N2':2.,'N3':2.05,'C7':1.85}[n]
  out.append([item['id'],item['part'],n,nominal,len(zs),round(mins[0],6),round(mins[-1],6),round(mins.min(),6),zs[mins.argmin()],round(mins.min()-1.80,6)])
  layers.extend([[item['id'],zi,round(di,6)]for zi,di in zip(zs,mins)])
 return out
def save(k,rows):
 with (folder/k).open('w',newline='')as f:csv.writer(f).writerows(rows)
folder=Path(os.environ['P'])/'Reference/Checks'
layers=[['ID','Z_mm','estimated_centered_free_D_mm']]
table=[['ID','part','option','CAD_D_mm','layers','first_layer_D_mm','last_layer_D_mm','min_centered_D_mm','worst_Z_mm','min_D_minus_nominal_1.80_mm']]
for t in ['PL08','PL11','C8-T01']+[k+n for n in ['N2','N1','N3']for k in ['PL08','PL11','JT02']]:
 p=Path(os.environ['O']) if t in ['PL08','PL11'] else Path('.')
 if not (p/'records'/(t+'.json')).exists():
  if 'partial' in sys.argv:continue
  raise ValueError(t)
 job=json.loads((p/'records'/(t+'.json')).read_text())
 rows=assess(p/'studio'/t/'plate_1.gcode',job,t)
 print(t,[r[7]for r in rows],flush=True);table.extend(rows)
save('bore_estimates.csv',table);save('bore_layers.csv',layers)
