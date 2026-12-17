"""Comparative compliance screen on individual CAD solids. mm and N."""
from pathlib import Path
import sys,os,ctypes as c, json, time, csv, math, hashlib
import numpy as np
from scipy import sparse as sp
from scipy.spatial import cKDTree
import cvxopt as co
from cvxopt import cholmod
Path('tasks').mkdir(exist_ok=True)
cache=Path('cache');cache.mkdir(exist_ok=True)
top=Path('ASRC_Bench_R3')
old=Path('ASRC_Bench_R2')
def mesh(step,h):
 l=c.CDLL('libgmsh.so.4.13')
 def call(n,*v):
  i=c.c_int();getattr(l,'gmsh'+n)(*v,c.byref(i));assert not i.value,(n,i.value)
 def opt(k,v):call('OptionSetNumber',k.encode(),c.c_double(v))
 call('Initialize',0,None,0,0)
 try:
  opt('General.Terminal',0);opt('General.NumThreads',1)
  call('Open',os.fsencode(step))
  for k,v in [('MeshSizeMin',h*.44),('MeshSizeMax',h),('MeshSizeFromCurvature',12),('MshFileVersion',2.2),('Binary',0),('Algorithm3D',1),('Optimize',1)]:opt('Mesh.'+k,v)
  call('ModelMeshGenerate',3)
  tmp=cache/('%s.msh'%os.getpid())
  call('Write',os.fsencode(tmp))
  d=tmp.read_text();tmp.unlink()
 finally:call('Finalize')
 n=np.fromstring(d.split('$Nodes\n')[1].split('\n',1)[1].split('$EndNodes')[0],sep=' ').reshape(-1,4);assert (n[:,0]==np.arange(1,len(n)+1)).all()
 e=d.split('$Elements\n')[1].split('\n',1)[1].split('$EndElements')[0].strip().splitlines()
 tet=np.array([i.split()[-4:]for i in e if i.split(' ',2)[1]=='4'],int)-1
 face=np.array([i.split()[-3:]for i in e if i.split(' ',2)[1]=='2'],int)-1
 return n[:,1:].copy(),tet,face
def test_mesh(step,h):
 tmp=cache/(hashlib.sha256(step.read_bytes()).hexdigest()[:12]+'_%g.npz'%h)
 if not tmp.exists():np.savez_compressed(tmp,*mesh(step,h))
 with np.load(tmp) as q:return [q[f]for f in q.files]
def constraints(p,X,ver):
 x,y,z=X.T
 def eq(a,v):return abs(a-v)<.002
 def disk(x,y,r):return x*x+y*y<r*r
 def ar(x,m):return abs(x)-m
 def pads(x,y,a,b,r):return disk(ar(x,a),ar(y,b),r)
 if p=='P02':
  bc=eq(z,0)&pads(x,y,43,60,8)
  a=eq(z,10)&pads(x,y,37,37,7)
  return bc,[('moment_X',a&(x>0),a&(x<0),2,10*102/74),('moment_Y',a&(y>0),a&(y<0),2,10*102/74)]
 if p=='P07' and ver=='R3':
  bc=eq(z,0)&(abs(ar(y,60))<=8)&(np.minimum.reduce([abs(x-v)for v in [43,-7,-31]])<=8)
  return bc,[('axial',eq(z,10)&pads(x,y,37,37,8),None,2,10)]
 if p in ('P07','P19'):
  bc=eq(x,-96 if p=='P07' else 316)&(abs(ar(y,60))<=8)&(np.minimum.reduce([abs(z-v)for v in [25,80 if ver=='R2'else 81,131]])<=8)
  a=(eq(x,-84)&pads(y,z-124,37,37,8))if p=='P07'else(eq(x,323)&disk(y,z-124,8))
  return bc,[('axial',a,None,0,10)]
 if p=='P08':
  bc=eq(z,0)&(disk(abs(x+30)-10,y,8)if ver=='R2'else disk(abs(x+29.5)-13.5,y,8))
  return bc,[('top',eq(x,0)&disk(y,z-131,8),None,0,10)]
 if p in ('P10','P11'):
  if p=='P10':
   bc=eq(z,0)&(pads(x,y,69,60,8)|((ver=='R3')&pads(x,y,43,60,8)));a=eq(z,10)&pads(x,y,56,23,7)
  else:
   bc=eq(z,0)&disk(ar(x,56),y,7);a=eq(z,58)&disk(ar(x,56),y,7)
  return bc,[('shear',a,None,0,10),('vertical',a,None,2,10)]
 if p=='P13':
  bc=eq(z,0)&(np.abs(x)<=22.7)&(np.abs(y)<=13.5)
  a=eq(x,72)&(abs(y)<=26)&(abs(z-33)<=15)
  return bc,[('feed',a,None,0,10),('fork',eq(x,82)&disk(ar(y,23),z-33,7),a,0,10)]
 if p=='P23':
  bc=eq(x,-8)&(z<=16.001)
  return bc,[('stylus',disk(y,z-124,4.2)&(z>119.80),None,0,.5)]
 raise ValueError(p)
def elasticity(X,T):
 x=X[T];a=x[:,1:]-x[:,:1]
 vol=abs(np.linalg.det(a))/6;assert vol.min()>0.
 g=np.linalg.inv(a).transpose((0,2,1))
 g=np.concatenate((-g.sum(1,keepdims=True),g),axis=1)
 nu=.35;mu=2000/(2*(1+nu));lam=2*mu*nu/(1-2*nu)
 return vol,g,lam,mu
def stiffness(X,T,vg,E):
 vol,g,lam,mu=vg;n=3*len(X);gd=(T[:,:,None]*3+np.arange(3)).reshape(-1,12)
 a,b=np.tril_indices(12);R=gd[:,a];C=gd[:,b]
 M=[]
 for i in range(0,len(T),12000):
  w=g[i:i+12000];v=(vol*E)[i:i+12000]
  k=np.einsum('nia,njb->niajb',w,w)*lam+np.einsum('nib,nja->niajb',w,w)*mu
  d=np.einsum('nia,nja->nij',w,w)*mu
  for u in range(3):k[:,:,u,:,u]+=d
  M.append(k.reshape(-1,12,12)[:,a,b]*v[:,None])
 return sp.coo_matrix((np.concatenate(M).ravel(),(np.maximum(R,C).ravel(),np.minimum(R,C).ravel())),shape=(n,n)).tocsc()
def solve(K,bc,loads):
 sel=np.flatnonzero(~np.repeat(bc,3))
 a=K[sel][:,sel].tocoo();v=co.spmatrix(a.data,a.row,a.col,a.shape)
 rhs=co.matrix(np.ascontiguousarray(loads[sel]));cholmod.linsolve(v,rhs)
 out=np.zeros_like(loads);out[sel]=np.array(rhs)
 return out
def run(ver,p,h,profile):
 folder=old if ver=='R2' else top
 actual='P02' if ver=='R3'and p=='P07'else p
 ss=next((folder/'03_CAD/STEP').glob(actual+'_*.step'))
 meta=json.loads((folder/'03_CAD/Parts.json').read_text())[actual]
 X,T,F=test_mesh(ss,h)
 bc,cond=constraints(p,X,ver)
 v=elasticity(X,T);vol=v[0]
 assert abs(vol.sum()/meta['volume_mm3']-1)<.02
 loads=np.zeros((len(X)*3,len(cond)))
 for k,(_,a,b,d,f) in enumerate(cond):
  assert a.sum()>1 and bc.sum()>4,(p,a.sum(),bc.sum())
  loads[d::3,k][a]=f/a.sum()
  if b is not None:
   assert b.sum()>1
   loads[d::3,k][b]=-f/b.sum()
 # Approximate perimeter/skin band in print frame. Nearest surface points sampled on a triangular lattice.
 nw,t,rho=profile;pr=np.asarray(meta['STL_to_design'])[:3,:3]
 scale=1/(abs(pr)@np.array([nw*.42,nw*.42,t]))
 bnd=X[F]*scale
 steps=max(4,int(math.ceil(h*1.4)))
 cloud=np.vstack([(bnd[:,0]*i+bnd[:,1]*j+bnd[:,2]*(steps-i-j))/steps for i in range(steps+1)for j in range(steps+1-i)])
 dist=cKDTree(cloud).query(X[T].mean(1)*scale,distance_upper_bound=1.01)[0]
 skin=dist<=1.
 allres=[]
 for m,E in [('solid',np.ones(len(T))),('skin_core',np.where(skin,1.,rho**1.5))]:
  K=stiffness(X,T,v,E)
  U=solve(K,bc,loads)
  for k,(case,a,b,d,f)in enumerate(cond):
   disp=U[:,k]@loads[:,k]/f
   allres.append(dict(version=ver,part=p,load=case,max_h=h,model=m,force_N=round(f,6),nodes=len(X),tets=len(T),mm=round(float(disp),10),fix_nodes=int(bc.sum()),load_nodes=int(a.sum()),skin_vol_fraction=round(float(vol[skin].sum()/vol.sum()),5),walls=nw,skin_mm=t,infill=rho,volume_mm3=meta['volume_mm3']))
 print(ver,p,h,len(X),len(T),[f"{a['mm']:.7f}"for a in allres],flush=True)
 return allres
def prof(ver,p):
 if ver=='R2' or p in ('P23','P12'):return 5,1.,.35
 if p=='P13':return 5,.96,.18
 if p=='P10':return 4,.96,.18
 if p in ('P02','P07','P10','P08','P19'):return 4,.96,.18
 return 3,.96,.15
if __name__=='__main__':
 for p in sys.argv[3:]:
  h=float(sys.argv[2]);ver=sys.argv[1]
  data=run(ver,p,h,prof(ver,p))
  Path('tasks/%s_%s_%g.json'%(ver,p,h)).write_text(json.dumps(data))
