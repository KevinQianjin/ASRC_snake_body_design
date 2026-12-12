"""Use geometric symmetries as initial guesses only, then solve the original CAD again."""
from polish import *
def mirror_state(a,dims):
    W=np.diag([(-1. if axis in dims else 1.) for axis in "xyz"])
    if np.linalg.det(W)>0:
        return dict(a,root=W@a['root'],base=W@a['base'])
    L=np.diag([1.,1.,-1.])
    p=a['z'].reshape(-1,4)*[-1.,1.,-1.,1.]
    f=a['tension'].reshape(-1,4)[:,[0,3,2,1]]
    u=state(correction(p.ravel(),f.ravel(),W@a['base']@L),W@a['root'],a['length'])
    if np.max(abs(u['nodes']-a['nodes']@L))>.1:raise ValueError('asymmetric')
    return u
def graft(env,keys,sample,dims='',src="cases",off=0.,keep_x=1.,idx=None):
    k,rows=load_views(sample,src)
    W=np.diag([-1. if axis in dims else 1. for axis in 'xyz'])
    Q=np.array([env.t[t]['center_mm'] for t in keys])
    X=np.array([env.t[t]['center_mm'] for t in k])@W.T
    rows=[mirror_state(r,dims) for r in rows]
    shift=Q.mean(axis=0)-X.mean(axis=0)+off;shift[0]*=keep_x
    if idx is None:idx=np.linalg.norm(Q[:,None]-X[None]-shift,axis=2).argmin(axis=1)
    return [dict(rows[i],root=rows[i]['root']+shift) for i in idx]
def right_top(env):
    T=panels()['T2'];source='xc_221,224,227,230'
    for j,(a,n) in enumerate([(6,4),(2,4),(0,4),(0,3),(4,4),(8,4),(10,4),(12,5),(17,4),(18,3),(14,4),(6,6),(0,6),(15,6)]):
        kk=T[a:a+n]
        ds='z' if a+n*.5>10 else ''
        init=graft(env,kk,source,ds,'trial')
        test(env,kk,'d',init,ev=2,steps=22,spare=.058,view=.067,angle=.06,force=.06,low=2.55,soft=.004,tilt=.012,damping=.035,stop=1)
def left_bottom(env):
    p=panels()
    for a,n,kind in [(4,4,0),(8,4,0),(12,4,0),(16,3,0),(19,3,0),(22,4,0),(26,4,0),(30,4,0),(34,4,0),
              (10,3,0),(13,3,0),(19,3,1),(22,3,1),(25,3,1),(28,3,1),(4,3,0),(7,3,0)]:
        kk=p['L'][a:a+n]
        if any((Z/'cases').glob('*_'+short(kk)+'.npz')):continue
        fore=(a<19)
        A=[('a_113,115,117,119' if a<6 else 'm3_121,123,125,127' if a<11 else 'm3_129,131,133,135','x'),
           ('a_143,145,147,149' if a<24 else 'm2_153,155,157,159' if a<29 else 'm2_161,163,165,167','x')]
        if not fore:A=A[::-1]
        for j,(name,d) in enumerate(A):
            if j:d='xz'
            start=graft(env,kk,name,d)
            if a<=17 and a>11 and j==0:
                # Use the solution nearest the central segment when available.
                start=graft(env,kk,'m3_129,131,133,135','x')
            v="g"+str(j)
            s,b=test(env,kk,v,start,ev=1,steps=17,spare=.081,view=.098,angle=.069,force=.07,low=2.571,soft=.005,tilt=.03,damping=.055)
            if s and (Z/'cases'/(v+'_'+short(kk)+'.npz')).is_file():break
if __name__=='__main__':
    e=Scene()
    if sys.argv[1]=='T':right_top(e)
    else:left_bottom(e)
