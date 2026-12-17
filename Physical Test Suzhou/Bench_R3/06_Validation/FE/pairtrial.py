from fem import *
def compare(p,h):
 for v in ['R2','R3']:
  src=old if v=='R2'else top
  fn=next((src/'03_CAD/STEP').glob('P08*.step'))
  X,T,F=test_mesh(fn,h)
  x,y,z=X.T
  bc,_=constraints('P08',X,v)
  forces=[]
  for vals in ([[25,80,131],[25,80,131]] if v=='R2'else [[25,81,131],[81,131,155]]):
   z0=np.array(vals)
   mat=np.array([np.ones(3),z0])
   w=np.linalg.lstsq(mat,[10,1240],rcond=None)[0]
   load=np.zeros(len(X)*3)
   for h0,r in zip(vals,w):
    a=(abs(x)<.01)&(y*y+(z-h0)**2<8**2)
    load[::3][a]=r/a.sum()
   forces.append(load)
  L=np.array(forces).T
  vg=elasticity(X,T)
  skin=prof(v,'P08') if v=='R2'else (3,.96,.15)
  sc=np.array([.42*skin[0],skin[1],.42*skin[0]])
  bnd=X[F]/sc
  m=max(4,int(math.ceil(h*1.4)))
  dist=cKDTree(np.vstack([(bnd[:,0]*i+bnd[:,1]*j+bnd[:,2]*(m-i-j))/m for i in range(m+1)for j in range(m+1-i)])).query(X[T].mean(1)/sc,distance_upper_bound=1.01)[0]
  for mode,E in [('solid',np.ones(len(T))),('skin_core',np.where(dist<=1.,1.,skin[2]**1.5))]:
   K=stiffness(X,T,vg,E)
   U=solve(K,bc,L)
   print(v,h,mode,np.diag(U.T@L)/10,flush=True)
   yield dict(version=v,max_h=h,model=mode,part='P08',force_N=10,drive_mm=round((U[:,0]@L[:,0])/10,9),axial_mm=round((U[:,1]@L[:,1])/10,9))
if __name__=='__main__':
 Path('tasks/pairtrial.json').write_text(json.dumps([a for h in [3.4,2.45]for a in compare('P08',h)],indent=1))
