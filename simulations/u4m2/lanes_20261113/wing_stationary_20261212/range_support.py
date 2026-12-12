"""Surface-aware continuation for near-tangent range rays.

Use the CAD levels of the two rows and the chamfer/cylinder profile of their
fasteners to maintain continuous trial inequalities through changes of the
first intercept. All accepted exposures use the original CAD ray engine.
"""
from contextlib import contextmanager
from roof_recut import *
import inverse
def samples(w,raw):
    # A smooth search surrogate for the upper distance bound is added below.
    # Retain the exact optics code for focus, incidence and field of view.
    def hit(p,q):
        return np.full(len(p),14.),np.full(len(p),raw,dtype=int)
    return SimpleNamespace(first_hit=hit,tri=w.tri,centers=w.centers,normals=w.normals)

class Features:
    def __init__(self,e):
        self.e=e
        self.pat=aw.GRID*np.r_[0.,e.g.probe.span]+aw.FRONT
        self.groups={}
        for region,height in [('A1',23.50),('A2',271.78)]:
            p={key:np.array(t['center_mm']) for key,t in e.t.items() if key.startswith(region)and abs(t['center_mm'][1]-height)<.00001}
            self.groups[region]=np.vstack(list(p.values()))
        self.level=np.flatnonzero(np.ptp(e.w.tri[:,:,1],axis=1)<1.e-6)[0]
    def distances(self,l,key,pad,baseline=0.):
        up=key.startswith('A2')
        sign=1. if up else -1.
        faces=self.groups[key[:2]]
        height=faces[0,1]
        plate=height+sign*(4. if up else 5.)
        radius=4.8 if up else 5.
        taper=1. if up else 2.
        O=frame(l.P);F=frame(l.J);a=O[:,0];b=F[:,0]
        assert a[1]*sign>.48
        src=l.P[49]+self.pat@O.T
        grad=l.J[49]+np.einsum('ij,kjl->ikl',self.pat,F)
        def window(plane):
            z=(plane-src[:,1])/a[1]
            return z,-(grad[:,1]+z[:,None]*b[1])/a[1]
        panel,jpanel=window(plate+sign*baseline)
        cap,jcap=window(height)
        ridge,jridge=window(height+sign*taper)
        maximum=27.99946
        sep=maximum-panel;g=-jpanel.copy()
        rr=a[::2];J=b[::2]
        axes=src+ridge[:,None]*a
        near=np.linalg.norm(axes[:,None,::2]-faces[None,:,::2],axis=-1).argmin(axis=1)
        extra=[]
        for i in np.flatnonzero(sep<1.6):
            s=src[i,::2]-faces[near[i],::2]
            js=grad[i,::2]
            # On the initial taper the allowed radius grows faster than
            # the ray moves sideways. On the cylindrical wall choose the
            # closest point of the ray in the admissible depth interval.
            u=-(s@rr)/max(rr@rr,1.e-11)
            end=min(u,panel[i])
            if max(ridge[i],end)>=maximum:
                z=maximum;dz=np.zeros_like(jpanel[i])
            elif ridge[i]>=end:z=ridge[i];dz=jridge[i]
            elif u>panel[i]:z=panel[i];dz=jpanel[i]
            else:z=u;dz=np.zeros_like(jpanel[i])
            v=s+z*rr;d=np.linalg.norm(v)
            r=radius-pad-d
            j=-(v@(js+z*J+np.outer(rr,dz)))/max(1.e-9,d)
            con=r+(z-ridge[i])*a[1]*sign
            jc=j+sign*((z-ridge[i])*b[1]+a[1]*(dz-jridge[i]))
            candidates=[(r,j),(con,jc),(maximum-cap[i],-jcap[i])]
            # The union is feasible on the local plate or inside a fastener.
            # Include all active constraints of the more favorable branch.
            if min(q[0]for q in candidates)>sep[i]:
                sep[i]=candidates[0][0];g[i]=candidates[0][1]
                extra+=candidates[1:]
        vals=np.r_[sep,[r for r,_ in extra]]
        G=np.vstack([g]+[j[None]for _,j in extra])
        keep=vals<5.
        return G[keep],vals[keep],np.full(keep.sum(),.82)
    @contextmanager
    def smooth(self,k,padding=.032,plane=0.):
        e=self.e;old=inverse.optics;saved=getattr(e,'discovery_bias',None)
        floor=[t for t in k if t.startswith('A1')]
        rim=lip(e,floor,0,.021,.92)
        def condition(l,t):
            a,v,z=rim(l,t)
            b,u,x=self.distances(l,t,padding,plane)
            return np.vstack([a,b]),np.r_[v,u],np.r_[z,x]
        sample=samples(e.w,self.level)
        try:
            inverse.optics=lambda w,*args:old(sample,*args)
            e.discovery_bias=condition
            yield
        finally:inverse.optics=old;e.discovery_bias=saved

def find_face(e,tool,tag,k,q):
    attempts=[(.045,.61),(.012,.4),(.002,.21)]
    for j,(p,w) in enumerate(attempts):
        with tool.smooth(k,p):
            z,ok,val=refine(e,k,q,steps=34,safety=w,spread=550.,slow=.00084)
        actual=quality_test(e,k,z)
        print('LIFT',tag,j,round(val,6),round(actual,7),ok,flush=True)
        if ok and all(check_static(e,r,t)for t,r in zip(k,z)):
            store(Z/'seeds'/('smart'+tag+'_'+short(k)+'.npz'),k,z)
            return z
        store(Z/'seeds'/('xsmart'+tag+'v'+str(j)+'_'+short(k)+'.npz'),k,z)
        if val>.15:return
        if (val<.003 or actual<.03)and actual<1.:
            e.discovery_bias=lip(e,[t for t in k if t.startswith('A1')],0,.006)
            try:
                u,passed,b=refine(e,k,z,steps=28,safety=.21,spread=531.,slow=.0031)
            finally:e.discovery_bias=None
            print('MATCH',tag,j,round(b,6),passed,flush=True)
            if passed:
                store(Z/'seeds'/('smart'+tag+'_'+short(k)+'.npz'),k,u)
                return u
        q=z

def solve(e):
    tool=Features(e)
    names=['xrearbias14','xrearbias15','xrhs13s11x1','xtwofloor0v0a','xinside140a0','xrearbias16','xrhs13s10x1','xrhs13s11x0','xinside140a2']
    for name in names:
        f=next((Z/('atlas'if 'inside'in name else 'seeds')).glob(name+'_*.npz'),None)
        if not f:continue
        k,q=fetch(f)
        try:
            with budget(370):
                z=find_face(e,tool,name,k,q)
                if not z:continue
                print('QUALIFIED EDGE',name,short(k),flush=True)
                if len(k)==4:
                    if accept(e,k,z,'liftedinside'):return
        except (AssertionError,KeyError,ValueError,IndexError,Cutoff,np.linalg.LinAlgError)as ex:print('ERROR',name,repr(ex)[:126],flush=True)
if __name__=='__main__':solve(Scene())
