"""Check and, if needed, subdivide a length-commanded maneuver on one rail."""
from access import *
from kinematics import frame_rule
from scipy.linalg import eigvalsh
def tangent(r):
    h=impulse(r['z'],r['tension'],r['base'])
    return h.H+h.C.T@((1000.*plant().ea/r['rest'])[:,None]*h.C)
def interior(a,b,t=.5,free=False):
    blend=lambda k:(1.-t)*a[k]+t*b[k]
    B,L=frame_rule(a,b)[0](t) if free else (a['base'],blend('length'))
    x=blend('root')
    if not free:
        assert np.max(np.abs(B-b['base']))<1.e-9 and np.linalg.norm(rear(a)-rear(b))<1.e-6
        if np.max(np.abs(b['z']-a['z']))<1.e-10:return dict(a,root=x,length=L)
    r=state(correction(blend('z'),blend('tension'),B,winch=blend('rest'),iterations=14,eps=1.e-10),x,L)
    if np.max(abs(blend('rest')-r['rest']))>1e-7:raise ValueError('slack')
    return r

def report_segment(env,a,b,debug=False):
    reason=[];p=[a]
    if (c:=bridge(env.G,shape(a),shape(b))[0]):reason.append('s'+str(c))
    for t in [.25,.5,.75]:
        try:
            s=interior(a,b,t)
            if not cap(s):reason.append('T' if min(s['tension'])<2.5 or max(s['tension'])>26 else 'M')
            if (c:=bridge(env.G,shape(s),shape(s))[0]):reason.append('static'+str(c))
            if (c:=bridge(env.G,shape(p[-1]),shape(s))[0]):reason.append('s'+str(c))
            p.append(s)
        except (ValueError,np.linalg.LinAlgError):reason.append('noquilibrium')
    if bridge(env.G,shape(p[-1]),shape(b))[0]:reason.append('end')
    p.append(b)
    return ''.join(sorted(set(reason))),compact(p),p
def show(env,q):
    print("PASS",len(q),round(sum(link_time(x,y) for x,y in pairwise(q)),2),'s',compact(q).round(3))
    for i,(x,y) in enumerate(pairwise(q)):
        h,c,d=report_segment(env,x,y)
        if h:print(i,h,c.round(3),round(link_time(x,y),3))
if __name__=='__main__':
    e=Scene()
    for p in sys.argv[1:]:
        k,q=fetch(Z/(p+'.npz'))
        print(p)
        show(e,q)
