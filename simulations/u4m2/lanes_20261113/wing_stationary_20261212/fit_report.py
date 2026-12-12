"""Inspect local active sets and the true shift derivatives of a candidate."""
from tube_search import *
from guards import aw
def audit(e,prefix,detail=1):
    path=max((Z/'atlas').glob(prefix+'_*.npz'),key=lambda f:f.stat().st_mtime)
    k,q=fetch(path)
    q=[seed(x) for x in q]
    print('LOOK',path.stem,len(k),'rail',q[0]['base'][:,0].round(4),flush=True)
    for t,r in zip(k,q):
        l=linear(r)
        P=l.P;F=frame(P)
        A,h,c,m=view_constraints(e,l,t,0.,0.)
        B=spine(e.G,P[:50],49.)[:,0]-37.
        H=box(e.G,P,10.)
        z=optics(e.w,e.g,e.t[t],P,l.J,0.,1.e8)[1]
        assert len(z)==53
        R=['footMin'+str(i)for i in range(9)]+['footMax'+str(i)for i in range(9)]+['lensMin'+str(i)for i in range(5)]+['lensMax'+str(i)for i in range(5)]
        R+=[p+str(i//2)+str(i%2) for p in ('low','high')for i in range(10)]+['inc'+str(i) for i in range(5)]
        assert len(R)==len(z)
        print(t,round(r['length'],2),'s',m.round(4),'view',','.join(R[i] for i in np.flatnonzero(z<.05)),'arm',np.flatnonzero(B<.05).tolist(),'fn',F[:,0].round(3),flush=True)
        if detail:
            print('   ',np.round(r['tension'],2),'box',H[H[:,0]<5.52,1:4][:2].round(3))
        if detail>=2:
            vs=np.random.default_rng(45).normal(size=18)*.01
            y=update(l,vs,1.e-5,eps=1.e-12)
            D=(points(y)-P)/1.e-5
            print('error',t,'P',np.max(abs(D-l.J@vs)),'bend',np.max(abs((r['bend'][-2:]-y['bend'][-2:])/1.e-5-l.B@vs)))
if __name__=='__main__':
    e=Scene()
    for f in sys.argv[1:]:audit(e,f,2)
