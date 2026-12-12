"""Diagnose local conflicts in a collection of fixed-rail views and seek alternate active sets."""
from rail_continuation import *
from fit_report import audit
def loads_qp(e,k,q,safety=.09,scale=.00013,lock=False):
    q=[seed(x)for x in q]
    aim=np.array(LIM)-safety*np.array([.0013,.001,.00072]);low=2.5+.0013*safety
    table=cov(e,k,q,aim,.00091*safety,.00116*safety,3.,3.2,True)
    m=len(q);n=12*m+(0 if lock else m)+6
    A=[];V=[];W=[];S=[];P=[]
    b=q[0]['base']
    t=np.array([r['length']for r in q]);t-=np.mean(t)
    for i,(l,J,h,c,s) in enumerate(table):
        ix=np.r_[np.arange(i*12,i*12+12),np.arange(n-6,n)]
        def calc(v):return map_pose(v,ix,n,12*m+i,t[i],b,not lock)
        A.append(calc(J));V.append(h);W.append(c)
        P.append(calc(l.J[[1,17,33,41,49,50,54,57]].reshape(-1,18))*.045)
    reg=np.r_[np.full(12*m,.1),np.full(n-6-12*m,.03),np.full(3,.08),np.full(3,.018)]
    P=np.vstack(P+[np.diag(reg)])
    f=np.array([r['tension'] for r in q]).ravel()
    rr=np.r_[np.full(n-6-12*m,23.),np.full(3,8.),np.full(3,19.)]
    lo=np.r_[np.maximum(-4.5,low-f),-rr];hi=np.r_[np.minimum(4.5,aim[0]-f),rr]
    z,pred=qp(np.vstack(A),np.concatenate(V),P,lo,hi,np.concatenate(W),scale)
    d=np.split(qp.prices,np.cumsum(list(map(len,V)))[:-1])
    return np.array([sum(v)for v in d]),pred,np.linalg.norm(P@z),z
def report_loads(e,k,q):
    for s in [0.,.04,.2,1.]:
        p,y,m,z=loads_qp(e,k,q,s)
        print('PRESS',s,round(y,8),round(m,5),list(zip([k[i]for i in range(len(k))if p[i]>.0005],[round(float(u),5)for u in p if u>.0005])),flush=True)
    print('threshold',k[0],k[-1],q[0]['base'][:,0].round(4))
def likely(e,pat,name,num=120,safety=.062):
    src=max((Z/'atlas').glob(pat+'_*.npz'),key=lambda f:f.stat().st_mtime)
    k,q=fetch(src)
    report_loads(e,k,q)
    t0=time.monotonic()
    r,sol,v=refine(e,k,q,steps=num,safety=safety,slow=.0025)
    print('RESET',name,sol,round(v,7),round(time.monotonic()-t0,1),flush=True)
    report_loads(e,k,r)
    g=Z/'atlas'/(('' if sol else 'x')+name+'_'+short(k)+'.npz')
    store(g,k,r)
    if sol:return connect_all(e,g)
    return False
if __name__=='__main__':
    e=Scene()
    for n in sys.argv[1:]:
        try:
            if likely(e,n,'pivot'+n[:18]):break
        except (ValueError,AssertionError,np.linalg.LinAlgError):traceback.print_exc()
