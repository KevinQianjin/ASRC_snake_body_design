"""Opposite-skin roof initial guesses preserving gravity and the common axis.

A reflection is only a starting guess. Use the original registration and the
target coordinates on the right for every constraint, ray and pass test.
"""
from reassign import *
from flip_recover import cross
def reflect(e,pattern,l,h,rot=0.,move=1.,flip=False):
    old,v=prior(pattern)
    if pattern.startswith('cr'):
        keep=[i for i,t in enumerate(old) if int(t[-3:])%3==1]
        old=[old[i] for i in keep];v=[v[i] for i in keep]
    v=[mirror_state(s,'xz' if flip else 'x') for s in v]
    if flip:v=v[::-1]
    kk=panels()['T2'][l:h]
    assert len(kk)<=len(v)
    oldpos=positions(e,old)*[-1.,1.,-1. if flip else 1.]
    if flip:oldpos=oldpos[::-1]
    dst=positions(e,kk)
    start=min(range(len(v)-len(kk)+1),key=lambda i:np.linalg.norm(dst-oldpos[i:i+len(kk)]))
    x=oldpos[start:start+len(kk)]
    v=v[start:start+len(kk)]
    c=x.mean(axis=0);delta=(dst-x).mean(axis=0)
    R=Rotation.from_rotvec(np.r_[0.,np.deg2rad(rot),0.]).as_matrix()
    g=c+move*delta
    v=[dict(r,base=R@r['base'],root=g+R@(r['root']-c)) for r in v]
    return kk,v
def deepen(e,pattern,lo,hi,tag,scheme):
    axes,angle,move,inv=scheme
    k,p=reflect(e,pattern,lo,hi,angle,move,inv)
    good=quality_test(e,k,p)
    print('Reflected',tag,short(k),pattern,round(good,4),compact(p).round(2),flush=True)
    n=len(k)
    if axes:
        selected=sorted(set([0,n-1]+([n//2,n//3] if axes==2 else [1,n-2] if axes==3 else [])))
        sub=[k[i]for i in selected]
        f=prepared(e,sub,[p[i]for i in selected],tag+'s','seed',29,.43)
        if not f:return
        sub,v=fetch(f)
        p=average(e,k,sub,v,False,1)
    dest=prepared(e,k,p,tag,'atlas',34,.35)
    if not dest:return False
    print('Window',tag,flush=True)
    return connect_all(e,dest) or cross(e,dest,'pass'+tag+'_'+short(k))
def work(e):
    f,b='cr0b10v1','cr11b20v3'
    specs=[(f,0,10,False),(b,16,21,False),(b,9,17,False),(b,0,10,True),
           (f,16,21,True),(f,9,17,True),(f,0,11,False),('u1_231',0,10,True)]
    for j,option in enumerate([(0,0.,1.),(2,2.,.24),(1,-6.,.3),(2,-8.,.92),(3,7.,.78),(0,12.,0.),(3,-11.,.1)]):
        for a,(src,start,stop,flip) in enumerate(specs):
            try:
                with budget(240):
                    if deepen(e,src,start,stop,'reflect'+str(a)+'b'+str(j),(*option,flip)):
                        print('COVER',src,start,stop,flush=True);return
            except (StopIteration,ValueError,AssertionError,np.linalg.LinAlgError,Cutoff) as err:print('stop',src,repr(err)[:112],flush=True)
if __name__=='__main__':work(Scene())
