"""Retract a selected scan by following an admissible clearance corridor from a neighboring rail."""
from side_groups import *

def follow(e,r,guide,offset,feed=0.,debug=False,steps=9,spare=.51,stiff=1.,aim=None):
    """Retarget a nearby pose under gravity, with the shaft line and rear point locked."""
    if aim is None:aim=np.r_[25.86,97.82,23.84]
    B=r['base'];T=r['tension'];L=r['length'];q=r
    u=points(guide)+offset
    goal=guide['length']+feed
    best=None;merit=1e8
    ids=np.r_[17,25,31,33,36,38,41,45,49,50,53,54,55,56,57]
    W=np.r_[.024,.035,.059,.071,.054,.058,.074,.077,.138,.069,.069,.105,.105,.105,.105]
    W=np.repeat(W,3).reshape(-1,3)
    W[:,2]*=.68
    for it in range(steps):
        l=linear(q,False,aim);J=l.J[:,:,:13].copy()
        J[:,:,12]=B[:,0]
        A,h=basic(e,l.P,J,spare,7.)
        G=np.vstack([np.pad(l.B[:,:12],((0,0),(0,1))),A])
        gaps=np.r_[l.b,h]
        f=q['tension']
        if it>0 and cap(q) and (np.min(gaps)>=-spare-1.e-4) and check_static(e,q):
            error=np.linalg.norm((l.P[ids]-u[ids])*W)
            m=error+np.linalg.norm(np.minimum(gaps,0.))*1.25
            if m<merit:
                merit=m;best=q
            if error<1.85 or it>=4 and min(gaps)>-.14:break
        if debug:print('fit',it,np.round(l.P[49],1),'front',l.P[54:].mean(axis=0).round(1),'loss',round(np.linalg.norm(np.minimum(0.,gaps)),2),'f',round(1020-q['length'],1))
        M=[(J[ids]*W[:,:,None]).reshape(-1,13),np.diag(np.r_[[.093]*12,.036*stiff]),np.diag(np.r_[[.034]*12,.018])]
        v=[((l.P[ids]-u[ids])*W).ravel(),np.r_[(f-T)*.093,(q['length']-goal)*.036*stiff],np.r_[(f-guide['tension'])*.034,(q['length']-L)*.018]]
        lower=np.r_[np.maximum(np.minimum(2.63-f,1.),-6.),max(-33.,L-65.-q['length'])]
        upper=np.r_[np.minimum(np.maximum(aim[0]-f,-1.),6.),min(26.,1020.-q['length'])]
        try:d=bounded_fit(np.vstack(M),np.concatenate(v),lower,upper,G,-gaps,loss=np.r_[[27.]*len(l.b),[18.]*len(h)],damping=.021)
        except ValueError:break
        if np.linalg.norm(d)<1e-4:break
        rt=min(1.,22./(np.max(np.linalg.norm(J@d,axis=1))+1.e-7))
        for scale in [1.,.5,.25,.1]:
            try:
                q=update(l,np.r_[d[:12],0.,0.,0.],rotate=False,weight=scale*rt,feed_delta=scale*rt*d[-1])
                break
            except (ValueError,np.linalg.LinAlgError):pass
        else:break
    return best
def get_plan(src,side=0):
    mask,v=fetch(Z/'cases'/(src+'.npz'))
    if side:mask=mask[::-1];v=v[::-1]
    first=next(i for i,k in enumerate(mask) if k)
    s=v[first:0:-1]
    # Skip steering holds on the same rail, keep a comparable low target and its departure.
    p0=next((j for j,r in enumerate(s) if 1020.-r['length']>.75),0)
    s=s[max(0,p0-1):]
    return s
def transfer_exit(e,r,src,side=0,debug=0,scale=1.,stiff=1.,**kw):
    s=get_plan(src,side)
    offset=points(r)[49]-points(s[0])[49]
    offset*=np.r_[.1,0.,scale]
    u=[r];q=r;failed=0
    for i,t in enumerate(s[1:]):
        delta=np.linalg.norm(points(t)[49]-points(s[0])[49])
        if i<len(s)-2 and np.linalg.norm(points(t)[49]-points(q)[49]+offset)<12:continue
        off=offset*(1.-.17*i/len(s))
        p=follow(e,q,t,off,stiff=stiff,**kw)
        if p is None:
            failed+=1
            if failed>2:return None
            continue
        if debug:print('via',i,points(p)[49].round(1),round(1020-p['length'],1),compact([p]).round(2),distances(e.G,points(p)).round(2),flush=True)
        h=link(e,q,p,grid=4,bank=[10],spare=.8)
        if not h:
            failed+=1
            if failed>2:return None
            continue
        u+=h[1:];q=p;failed=0
        err=projection(e,q,points(q),None,spare=0,fast=True)
        if debug:print('step',len(u),round(err,1),flush=True)
        if err>=-2. and straight(e,q):
            return u+[plate(q,-outward(q))]
    if len(u)>=3:
        for opt in [dict(mode=0,dt=22.,depth=4.6,spare=.57,bend=.04),options()[2],dict(mode=0,dt=19.,depth=.9)]:
            ok,v=release(e,u[-1],validate=False,**opt)
            if ok:
                tail=through(e,v)
                if tail:return u+tail[1:]
    return None
def rescue(e,f,refs,debug=0,limit=16,**kw):
    kk,q=fetch(f)
    case=Z/'cases'/('hop'+f.name)
    if case.exists():return True
    p,issues=scan_path(e,q)
    if issues:print('missed',f.stem,issues);return False
    labels=[next((k for k,u in zip(kk,q) if u is r),'') for r in p]
    for src in refs:
        orient=positions(e,[kk[0],kk[-1]])
        probe=points(get_plan(src)[0])[49];ix=np.linalg.norm(orient-probe,axis=1).argmin()
        for j in [ix,1-ix]:
            i=[0,len(p)-1][j]
            t=time.perf_counter()
            try:
                with budget(limit):
                    print('depart',f.stem,src,i,flush=True)
                    v=transfer_exit(e,p[i],src,debug=debug,**kw)
                    if not v:continue
                    sec,v=route_pack(case,p,labels,{i:v})
                    print('ACCEPT',case.stem,len(kk),src,round(sec,3),round(time.perf_counter()-t,2),flush=True)
                    return True
            except (ValueError,AssertionError,np.linalg.LinAlgError,Cutoff) as err:
                print('skip',type(err).__name__,str(err)[:88])
    return False
if __name__=='__main__':
    e=Scene()
    i0=['g0_116,118,120','k0_118,120,122','n3_110,112,114,116','pulln1_13,14,16,18,110,112']
    for i,name in enumerate(['ll6n4v2q0_114,116,118,120','n3_118,120,122,124','ll6n4v0q0_114,116,118,120','n1_118,120,122,124']):
        f=Z/'atlas'/(name+'.npz')
        if any((Z/'cases').glob('*_'+name.split('_')[1]+'.npz')):continue
        rescue(e,f,i0[:2]+[i0[2+i//2]],debug=(i==0),limit=15)
    for k in [1,0,2,3]:
        if rescue(e,Z/'atlas'/('n%d_170,172,174,176.npz'%k),['a_172,174,176','n0_164,166,168,170'],limit=15):break
