"""Enumerate alternate standoff intercepts without changing the actual CAD gate.

Range is discontinuous where a ray just misses a raised head. During inverse
search replace selected range constraints with the inequalities that put
that ray inside a specified bolt at a fixed slice of its CAD body. All five
camera and heating samples still refer to the original required target.
The unmodified nine-ray / surface replay remains the sole acceptance test.
"""
from lip_guard import *
from contextlib import contextmanager
import inverse

def profile(e,t):
    p=np.array(e.t[t]['center_mm'])
    pts=e.w.tri[e.w.part_ids==e.t[t]['owner']].reshape(-1,3)-p
    skin=np.unique(np.round(np.c_[pts[:,1],np.linalg.norm(pts[:,::2],axis=1)],3),axis=0)
    assert abs(p[1]-23.5)<.0001 and np.allclose(skin,[[-5.,5.],[-2.,5.],[-1.,4.],[0.,3.]],atol=.002),t
    return p

def starts(e,r):
    y=points(r)
    A=frame(y)
    pat=aw.GRID*np.r_[0.,e.g.probe.span]+aw.FRONT
    src=y[49]+pat@A.T
    return src,A[:,0]

def nominate(e,k,r,slot=-1,offset=0):
    src,a=starts(e,r)
    reach=(18.5-src[:,1])/a[1]
    if slot<0:slot=int(np.argmax(reach))
    spot=src[slot]+a*((21.5-src[slot,1])/a[1])
    candidates=[]
    for t,row in e.t.items():
        if t.startswith('A1-') and abs(row['center_mm'][1]-23.5)<1.e-5:
            candidates.append((np.linalg.norm((spot-row['center_mm'])[::2]),t))
    rt,other=sorted(candidates)[offset]
    return slot,other,rt

@contextmanager
def pilot(e,keys,goals,y=21.43,margin=.06,gain=1.):
    pat=aw.GRID*np.r_[0.,e.g.probe.span]+aw.FRONT
    pts={k:[(i,profile(e,t))for i,t in slots]for k,slots in goals.items()}
    before=inverse.optics
    bias=getattr(e,'discovery_bias',None)
    rim=lip(e,keys,0,.013,.76)
    def guess(w,g,t,p,dp,spare,buf):
        key=t['id']
        if key not in goals:return before(w,g,t,p,dp,spare,buf)
        # Replace only the linearized row: these ranges are supplied by
        # exact ray/slice inequalities in apply(), not by the support plane.
        def hit(s,end):
            d,h=w.first_hit(s,end)
            for slot,_ in pts[key]:
                d[slot]=13.
                if h[slot]<0:h[slot]=0
            return d,h
        view=SimpleNamespace(centers=w.centers,normals=w.normals,tri=w.tri,first_hit=hit)
        return before(view,g,t,p,dp,spare,buf)
    def apply(l,k):
        M,h,w=rim(l,k)
        for i,target in pts.get(k,[]):
            o=frame(l.P);d=frame(l.J)
            s=l.P[49]+o@pat[i]
            g=l.J[49]+np.einsum('ijk,j->ik',d,pat[i])
            a=o[:,0];t=(y-s[1])/a[1]
            v=(s+t*a-target)[::2]
            r=np.linalg.norm(v)
            j=g+t*d[:,0]
            dt=-j[1]/a[1];dx=(j+np.outer(a,dt))[::2]
            h=np.r_[h,28.-t-.001,5.-max(0.,y-21.5)-margin-r]
            M=np.vstack((M,-dt,-v@dx/max(r,1.e-9)))
            w=np.r_[w,.85,gain]
        return M,h,w
    try:
        inverse.optics=guess
        e.discovery_bias=apply
        yield
    finally:
        e.discovery_bias=bias
        inverse.optics=before

def test(e,k,q,config,tag,options=(21.43,.038,.93)):
    label='predict'+tag
    goals={}
    text=[]
    for index,ray,other in config:
        i,n,r=nominate(e,k[index],q[index],ray,other)
        text.append((index,i,n,round(r,2)))
        goals.setdefault(k[index],[]).append((i,n))
    print('TRY',label,short(k),text,flush=True)
    with pilot(e,k,goals,*options):
        p,ok,v=refine(e,k,q,steps=21,safety=.44,spread=480.,slow=.0007)
        if not ok and .0001<v<.15:
            p,ok,v=refine(e,k,p,steps=32,safety=.28,spread=480.,slow=.002)
    print('FIELD',label,short(k),round(v,6),ok,flush=True)
    store(Z/'seeds'/(('' if ok else 'x')+label+'_'+short(k)+'.npz'),k,p)
    if ok and all(check_static(e,x,t) for x,t in zip(p,k)):
        return p
    if v<.07:
        e.discovery_bias=lip(e,k,0,.019)
        try:z,ok,y=refine(e,k,p,steps=28,safety=.48,spread=506.,slow=.0028)
        finally:e.discovery_bias=None
        print('RETEST',label,y,ok,flush=True)
        if ok:return z

def join(e,ids,raw,ks,core,name):
    q=[]
    for i,(t,row)in enumerate(zip(ids,raw)):
        if t in ks:q.append(core[ks.index(t)]);continue
        d=min(range(len(ks)),key=lambda j:abs(ids.index(ks[j])-i))
        origin=core[d]
        offset=row['length']-raw[ids.index(ks[d])]['length']
        q.append(place(row,origin['base'],origin['root'],origin['length'],offset))
    e.discovery_bias=lip(e,ids,0,.02)
    try:
        opts=dict(tight,depth_window=500.,midrange=True,soft=.00065,damping=.009,tilt=.00059,control=.00039,depth_cost=.00012,prior_scale=.02,steps=25)
        opts.pop('strict',None)
        good,r,_=optimize(e,ids,q,**opts)
        if good:r=good
        y,ok,b=refine(e,ids,r,steps=44,safety=.56,spread=500.,slow=.0016)
    finally:e.discovery_bias=None
    print('UNION',name,short(ids),round(b,6),ok,flush=True)
    store(Z/'atlas'/((''if ok else 'x')+name+'_'+short(ids)+'.npz'),ids,y)
    return ok and accept(e,ids,y,name)

def search(e):
    jobs=[('xjunction1n0p','xg142u152d1p3'),('xjunction0n0p','xjunction2n1'),
          ('xjunction6n0p','xjunction6n1'),('xjunction5n0p','xjunction5n2')]
    for i,(name,full)in enumerate(jobs):
        try:
            k,q=fetch(next((Z/'seeds').glob(name+'_*.npz')))
            h,r=fetch(next((Z/'atlas').glob(full+'_*.npz')))
        except StopIteration:continue
        attempts=[[(1,-1,0)],[(0,-1,0)],[(1,-1,1)],[(0,-1,1)],[(0,-1,0),(1,-1,0)],[(0,-1,1),(1,-1,0)],[(1,0,0)],[(0,6,0)]]
        seen=set()
        for m,c in enumerate(attempts):
            tag=str(i)+'s'+str(m)
            x=tuple((j,*nominate(e,k[j],q[j],s,v)[:2])for j,s,v in c)
            if x in seen:continue
            seen.add(x)
            try:
                with budget(180):
                    v=test(e,k,q,c,tag)
                    if v:
                        print('END PAIR',tag,short(k),flush=True)
                        if join(e,h,r,k,v,'join'+tag):
                            print('CONFIRMED',tag,short(h),flush=True)
                            if i!=1:return
            except (AssertionError,ValueError,Cutoff,KeyError,np.linalg.LinAlgError)as err:
                print('REJECT',tag,repr(err)[:130],flush=True)
if __name__=='__main__':search(Scene())
