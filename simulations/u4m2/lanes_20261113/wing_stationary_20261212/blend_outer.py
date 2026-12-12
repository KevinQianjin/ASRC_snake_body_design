"""Interpolate between two solved frames, importing the complementary exposures.

A trial inherits the posture of each disputed fastener from a route on which
it really passed. Forces, every pose, and the common axis are then solved
together. Reuse of two different axes within one pass is forbidden.
"""
from follow_stagger import *
from scipy.spatial.transform import Rotation
def merge_seed(e,left,right,u,collate=0):
    k,p=prior(left);j,v=prior(right)
    a,b=p[0]['base'],v[0]['base']
    R=Rotation.from_rotvec(Rotation.from_matrix(b@a.T).as_rotvec()*u).as_matrix()@a
    def xzero(state):
        z=state['root']
        return z-state['base'][:,0]*z[1]/state['base'][1,0]
    z1=xzero(p[0])
    z2=xzero(v[0])
    base=z1*(1-u)+z2*u
    l=dict(zip(k,p));r=dict(zip(j,v));ks=sorted(set(k+j))
    anchors=[]
    for label in ks:
        p0,p1=l.get(label,r.get(label)),r.get(label,l.get(label))
        g=u if collate==0 else 0. if collate==1 else 1.
        x=p0['root']*(1-g)+g*p1['root']
        d=float((x-base)@R[:,0])
        q=correction(p0['z']*(1-g)+p1['z']*g,p0['tension']*(1-g)+p1['tension']*g,R,iterations=24)
        anchors.append(state(q,base+d*R[:,0],880.+d))
    L=max(y['length']for y in anchors)
    return ks,[dict(y,length=y['length']+1020.-L)for y in anchors]

def partners(e):
    left,right='alignedrefshift3v11','alignedpoints4s0'
    order=[(0.47,0),(0.,0),(1.,0),(.65,1),(.24,2)]
    for i,(u,c)in enumerate(order):
        try:
            k,q=merge_seed(e,left,right,u,c)
            if any((Z/'cases').glob('*_'+short(k)+'.npz')):return
            print("BRIDGE",u,quality_test(e,k,q),flush=True)
            for subset in ([0,1,2,9,10],list(range(len(k))),[0,1,2,6,8,10]):
                label='bridges'+str(i)+'a'+str(len(subset))
                small=[k[j] for j in subset];v=[q[j]for j in subset]
                n=prepared(e,small,v,label,'seed' if len(small)<len(k) else 'atlas',26,.38)
                if not n:continue
                if len(small)<len(k):
                    sk,h=fetch(n)
                    print("SUPPORT POSES",label,flush=True)
                    trial=[]
                    for j,r in enumerate(q):
                        if j in subset:trial.append(h[subset.index(j)]);continue
                        piv=min(subset,key=lambda i:abs(i-j))
                        a=h[subset.index(piv)]
                        trial.append(place(r,a['base'],a['root'],a['length'],r['length']-q[piv]['length']))
                    n=prepared(e,k,trial,label+'f','atlas',42,.53)
                    if not n:continue
                print('TAIL POSES',n.name,flush=True)
                if connect_all(e,n)or cross(e,n,'adv'+n.stem):
                    print('TAIL SOLVED',n.name,flush=True);return
        except (AssertionError,ValueError,KeyError,StopIteration,np.linalg.LinAlgError)as err:print("Exit",i,repr(err)[:95],flush=True)
if __name__=='__main__':partners(Scene())
