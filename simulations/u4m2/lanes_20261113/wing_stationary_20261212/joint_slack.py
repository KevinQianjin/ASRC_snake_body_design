"""Shared-anchor feasibility search. Maximize the worst linearized margin at every step.

This is an alternative candidate generator. The independent route replay is
still mandatory. Neither trial slacks nor steering hints enter acceptance.
"""
from redivide import *
from inverse import left as infinitesimal_rotation
import clarabel
from scipy import sparse

def map_pose(mat,ix,n,k,t,b,allow):
    u=project(mat,ix,n)
    if allow:
        u[:,k]=mat[:,-3:]@b[:,0]
        u[:,-6:-3]+=.01*t*(mat[:,-3:]@infinitesimal_rotation(b[:,0]))
    return u

def delta(x,ix,k,t,b,u,allow):
    d=x[ix].copy()
    if allow:d[-3:]+=t*(change(b,d[12:15]*u)[:,0]-b[:,0])/u
    return d
def qp(A,v,B,lo,hi,w,scale,bias=None):
    # Minimax phase-I with a bounded trust step and a single slack.
    m,n=A.shape
    slack=np.column_stack([A*w[:,None],np.ones(m)])
    zero=sparse.csc_matrix((n,1))
    box=sparse.hstack((sparse.eye(n),zero))
    rise=np.zeros((1,n+1));rise[0,-1]=-1.
    G=sparse.vstack([-sparse.csc_matrix(slack),box,-box,rise],format='csc')
    h=np.r_[v*w,hi,-lo,0.]
    c=np.r_[np.zeros(n) if bias is None else bias,1.]
    H=sparse.block_diag([sparse.triu(sparse.csc_matrix(B.T@B)*scale),sparse.csc_matrix((1,1))],format='csc')
    conf=clarabel.DefaultSettings()
    conf.max_threads=1;conf.verbose=False;conf.max_iter=65
    conf.tol_gap_rel=1e-8;conf.tol_gap_abs=1e-9;conf.tol_feas=1e-9
    z=clarabel.DefaultSolver(H,c,G,h,[clarabel.NonnegativeConeT(len(h))],conf).solve()
    if str(z.status) not in ['Solved','AlmostSolved']:raise ValueError(str(z.status))
    qp.prices=np.array(z.z[:m])
    return np.array(z.x[:-1]),z.x[-1]
def level(table,rows,ceiling,low):
    worst=-1e4
    for (_,A,h,q,m),r in zip(table,rows):
        worst=max(worst,max(-h*q),low-min(r['tension']),max(r['tension'])-ceiling)
    return worst
def solve_minimax(e,k,q,lock=False,time_steps=35,log=False,init=.0015,tilt=None):
    q=[seed(x)for x in q];m=len(q);n=12*m+(0 if lock else m)+6
    ix=[np.r_[np.arange(12*i,12*i+12),np.arange(n-6,n)]for i in range(m)]
    margins=np.array([.0013,.001,.00072])
    aim=np.array(LIM)-margins;low=2.5013
    def props(q,need):
        return cov(e,k,q,aim,.00091,.00116,6.,3.2,need=need)
    base=q[0]['base']
    assert max(np.linalg.norm(r['base']-base)+np.linalg.norm(rear(r)-rear(q[0])) for r in q)<1e-6
    leng=np.array([r['length'] for r in q])
    if lock:assert np.ptp(leng)<1.e-7
    def pack(rows):
        shift=1020.-max(r['length'] for r in rows)
        return [dict(r,length=r['length']+shift) for r in rows]
    best=q;err=1e5;scale=init;inert=0
    for it in range(time_steps):
        data=props(q,True);old=level(data,q,aim[0],low)
        if old<err:best=q;err=old
        if old<.00054 and all(check_static(e,r,t)for r,t in zip(q,k)):
            return pack(q),True,old
        A=[];v=[];w=[];P=[]
        b=q[0]['base']
        t=np.array([r['length'] for r in q]);t-=.5*(t.min()+t.max())
        for i,(r,(l,J,h,c,s))in enumerate(zip(q,data)):
            def calc(Y):return map_pose(Y,ix[i],n,12*m+i,t[i],b,not lock)
            A.append(calc(J));v.append(h);w.append(c)
            P.append(calc(l.J[[1,17,33,41,49,50,54,57]].reshape(-1,18))*.055)
        A=np.vstack(A);v=np.concatenate(v);w=np.concatenate(w)
        f=np.array([r['tension'] for r in q]).ravel()
        reg=np.r_[np.full(12*m,.11),np.full(n-6-12*m,.033),np.full(3,.109),np.full(3,.025)]
        P=np.vstack(P+[np.diag(reg)])
        rad=np.r_[np.full(n-6-12*m,24.),np.full(3,5.),np.full(3,23.)]
        lo=np.r_[np.maximum(-4.5,np.minimum(low-f,.3)),-rad]
        hi=np.r_[np.minimum(4.5,np.maximum(aim[0]-f,-.3)),rad]
        if not lock:
            lo[12*m:-6]=np.maximum(lo[12*m:-6],-110.-t)
            hi[12*m:-6]=np.minimum(hi[12*m:-6],110.-t)
        if np.any(hi<lo):break
        bias=None
        if tilt is not None and it<8:
            axis,amt=tilt
            bias=np.zeros(n);bias[-6:-3]=-amt*(b[:,axis])
        try:step,y=qp(A,v,P,lo,hi,w,scale,bias)
        except ValueError:break
        def move(alpha):
            res=[]
            for i,(l,*_) in enumerate(data):
                z=delta(step,ix[i],12*m+i,t[i],b,alpha,not lock)
                res.append(update(l,z,weight=alpha,feed_delta=0. if lock else step[12*m+i]*alpha,eps=2.e-10))
            return res
        if log:print('pass',it,'true',round(old,7),'model',round(y,7),'norm',round(np.linalg.norm(step),4),round(scale,6),flush=True)
        if np.linalg.norm(step)<2e-5:break
        best2=None;val=1e9;frac=0
        for r in [1.,.47,.19,.071,.027]:
            try:
                alt=move(r)
                a=level(props(alt,False),alt,aim[0],low)
                if a<val:best2=alt;val=a;frac=r
                if a<old-max(0.,old-y)*r*.3 or a<=.0003 or (bias is not None and a<old+.045):break
            except (ValueError,AssertionError,np.linalg.LinAlgError):pass
        if best2 is None:break
        if val>old and (bias is None or val>old+.08):
            scale*=5.;inert+=1
            if scale>80:break
            continue
        if old-val<.000004:inert+=1
        else:inert=0
        if inert>4 and bias is None:break
        if frac<.45:scale=min(6.,scale*2.1)
        elif frac>.99:scale=max(.00002,scale*.53)
        q=best2
    return pack(best),False,err

def seek(e,glob,tag,locked=False,spin=None,verbose=False):
    src=sorted((Z/'atlas').glob(glob+'_*.npz'))
    if not src:return
    k,q=fetch(src[0])
    if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
    t=time.monotonic()
    try:
        p,sol,dist=solve_minimax(e,k,q,lock=locked,log=verbose,tilt=spin)
        print('MARGIN',tag,short(k),int(sol),round(dist,6),round(np.ptp([s['length'] for s in p]),2),round(time.monotonic()-t,1),flush=True)
        path=Z/'atlas'/(('' if sol else 'x')+tag+'_'+short(k)+'.npz')
        store(path,k,p)
        if sol:return runpass(e,path)
    except (ValueError,AssertionError,np.linalg.LinAlgError) as ex:
        print('SKIP',tag,repr(ex)[:112],flush=True)
    return False
def study(e,lock):
    if lock:seeds=['xexact7','xix3n1b','xholdup13t18s2z4','xexact8','xix4n0b','xix6n0a','xix5n0a']
    else:seeds=['xskyT210u17a0b','xarcT20t10i0k','xskyT216u21a2','xarcT29t17i0','xskyT20u10a7',
        'xskyT210u17a2b','xroof1T216v21h0','xroof0T215v21h0','xborderR19v26h1','xborderL19v23h3']
    for n,d in enumerate([None,(0,.003),(0,-.003),(1,.002),(1,-.002),(2,.002),(2,-.002)]):
        for j,src in enumerate(seeds):
            won=seek(e,src,'mini'+str(n)+'p'+str(j),lock,d,verbose=not n and j==0)
            if won and not lock and j in (2,3,6,7):return
if __name__=='__main__':study(Scene(),not os.getenv('ASRC_FEED_BETWEEN')=='1')
