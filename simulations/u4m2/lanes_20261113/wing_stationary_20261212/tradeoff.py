"""Quantify which holds support a local minimax conflict.

Dual weights describe one tangent model only. They cannot certify global
infeasibility. Drops test hypotheses for inter-visit reassignment.
"""
from lip_guard import *
from joint_slack import qp,map_pose

def binding(e,k,q,quiet=False):
    aim=np.r_[LIM]-np.r_[.0013,.001,.00072]*.45
    l=lip(e,[t for t in k if t.startswith('A1')],0,.016,.86)
    e.discovery_bias=l
    try:data=cov(e,k,q,aim,.0004,.00052,4.,3.2)
    finally:e.discovery_bias=None
    n=len(q)*13+6;m=len(q)
    b=q[0]['base']
    t=np.array([r['length']for r in q]);t-=(t.max()+t.min())*.5
    A=[];u=[];w=[];ids=[];M=[]
    for i,(x,J,h,c,slack) in enumerate(data):
        ix=np.r_[np.arange(i*12,i*12+12),np.arange(n-6,n)]
        def project_(S):return map_pose(S,ix,n,12*m+i,t[i],b,True)
        A.append(project_(J));u.append(h);w.append(c);ids.extend([i]*len(c))
        M.append(project_(x.J[[1,17,33,41,49,50,54,57]].reshape(-1,18))*.048)
    f=np.r_[[z['tension']for z in q]].ravel()
    lo=np.r_[np.maximum(-3.,2.50058-f),np.full(m+6,-8.)]
    hi=np.r_[np.minimum(3.,aim[0]-f),np.full(m+6,8.)]
    B=np.vstack(M+[np.eye(n)*.041])
    x,y=qp(np.vstack(A),np.concatenate(u),B,lo,hi,np.concatenate(w),.00145)
    prices=qp.prices
    shares=np.bincount(ids,weights=prices,minlength=m)
    print('SUPPORT',short(k),round(y,6),np.round(shares,4),flush=True)
    if not quiet:
        for (t,r,d,wt)in zip(k,q,data,shares):
            if wt<.00001:continue
            print(t,'p',round(wt,4),'gaps',np.round(d[-1],3),'bend',np.round(r['bend'][-2:],3),'f',np.round([min(r['tension']),max(r['tension'])],4),flush=True)
    return shares
def run(e):
    for name,sub in [('xtwofloor0v0a','seeds'),('xinside140a0','atlas'),('xspan144kr4','atlas')]:
        k,v=fetch(next((Z/sub).glob(name+'_*.npz')))
        binding(e,k,v)
if __name__=='__main__':run(Scene())
