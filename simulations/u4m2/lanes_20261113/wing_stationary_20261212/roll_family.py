"""Look for other solutions by selecting a different roll of the entire fixture before entry."""
from patches import *
def roll_about_axis(r,deg):
    # Rotate the two bending components and paired antagonists in local coordinates.
    # Rebalance because the U modules are not isotropic.
    W=Rotation.from_rotvec(np.r_[np.deg2rad(deg),0.,0.]).as_matrix()
    c=plant().model.scale
    q=(r['z']/c).reshape(-1,4).copy()
    q[:,1:3]=q[:,1:3]@W[1:,1:]
    f=r['tension'].reshape(3,4)
    delta=(f[:,:2]-f[:,2:])@W[1:,1:]*.5
    preload=.5*(f[:,:2]+f[:,2:])@(W[1:,1:]**2)
    preload=np.minimum(25.92-abs(delta),np.maximum(2.58+abs(delta),preload))
    ff=np.clip(np.hstack([preload+delta,preload-delta]),2.57,25.93)
    B=r['base']@W
    z=q.ravel()*c
    return state(correction(z,ff.ravel(),B,iterations=18),r['root'],r['length'])
def aim(start,targets,focus=.07,steps=9,angle=1.,radius=1.):
    # Bring instrument and the backbone close to the intended corridor without forcing a roll.
    r=start;u=targets
    p0=points(start);B=start['base'];best=None;be=1e10
    for i in range(steps):
        try:l=linear(r,True,np.array([25.94,97.85,23.91]))
        except (ValueError,np.linalg.LinAlgError):break
        ids=np.r_[0,9,17,25,31,33,38,42,46,49]
        w=np.r_[.006,.01,.012,.014,.02,.022,.025,.028,.03,focus*2.]
        M=(l.J[ids]*w[:,None,None]).reshape(-1,18)
        e=((l.P[ids]-u[ids])*w[:,None]).ravel()
        t=np.r_[[.025]*12,[.05]*3,[.01]*3]
        f=r['tension']
        A,e=np.vstack([M,l.J[54:].mean(axis=0)*focus*1.5,np.diag(t)]),np.r_[e,(l.P[54:].mean(axis=0)-u[54:].mean(axis=0))*focus*1.5,t*np.r_[f-start['tension'],Rotation.from_matrix(r['base']@B.T).as_rotvec()*100,r['root']-start['root']]]
        v=np.r_[[8.]*3,[48.]*3]*radius
        lo=np.r_[np.maximum(2.58-f,-6.),-v];hi=np.r_[np.minimum(25.90-f,6.),v]
        try:dy=bounded_fit(A,e,lo,hi,l.B,l.b*-1.,loss=1.7,damping=.01)
        except ValueError:break
        cost=np.linalg.norm(e)+2.*np.linalg.norm(np.minimum(0.,l.b))
        if cost<be:be=cost;best=r
        for wgt in (1.,.46,.2,.11):
            try:s=update(l,dy,wgt);break
            except (ValueError,np.linalg.LinAlgError):continue
        else:break
        r=s
    return best,be
def roll_starts(env,ks,k0,src,deg):
    seq=graft(env,ks,k0,'' if (ks[0]<'A2-032')==(src=='pos') else 'z')
    r=seq[len(seq)//2]
    u=points(r)
    s=roll_about_axis(r,deg)
    vv,be=aim(s,u)
    return vv,be
def experiment(env,ks,tag,opts,theta=(90,-65,-32,55,25,-90,-15,12),nsteps=23):
    for j,(sample,sgn) in enumerate(opts):
        for i,deg in enumerate(theta):
            try:
                v,be=roll_starts(env,ks,sample,sgn,deg)
                if v is None:continue
                print('ROLL',sample,deg,round(be,2),'ft',compact([v]).round(2),flush=True)
                if be>12.:continue
                name=tag+str(j)+'v'+str(i)
                if seek(env,ks,name,v,2,steps=nsteps,ev=1,trust=29.,damping=.038):return True
            except ValueError:continue
            except Exception:traceback.print_exc()
    return False
def angles(env):
    g=[('h0_233,236,239,242','neg'),('e5_260,263','neg'),('d_221,224,227,230','pos')]
    for group in ['245,248,251','23,26','254,257','245,248']:
        experiment(env,list(map(key,group.split(','))),'f',g)
if __name__=='__main__':angles(Scene())
