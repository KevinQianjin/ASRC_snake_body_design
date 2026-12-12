"""Rail-feasible scan IK with a second restoration QP on trial geometry.

Generate candidates only. Restrict each move to the very same rigidly anchored
line of motion and re-solve the gravity-loaded equilibrium at every evaluation.
The complete fixed-winch path is accepted separately.
"""
from joint_slack import *
from first_ten import connect_all, report
def refine(e,k,q,steps=100,verbose=False,locked=False,spread=220.,safety=1.,slow=.002):
    q=[seed(x) for x in q]
    m=len(q);n=12*m+(0 if locked else m)+6
    ix=[np.r_[np.arange(12*i,12*i+12),np.arange(n-6,n)] for i in range(m)]
    assert max(np.linalg.norm(r['base']-q[0]['base'])+np.linalg.norm(rear(r)-rear(q[0])) for r in q)<2e-6
    if locked:assert np.ptp([r['length']for r in q])<1.e-7
    aim=np.array(LIM)-safety*np.array([.0013,.001,.00072]);low=2.5+.0013*safety
    def props(p):return cov(e,k,p,aim,.00091*safety,.00116*safety,4.,3.2,True)
    def quality(data,rows):return level(data,rows,aim[0],low)
    def step(data,rows,scale,radius=1.):
        b=rows[0]['base'];t=np.array([r['length']for r in rows])
        t-=.5*(max(t)+min(t))
        A=[];v=[];w=[];P=[]
        for i,(l,J,h,c,s) in enumerate(data):
            def calc(Y):return map_pose(Y,ix[i],n,12*m+i,t[i],b,not locked)
            A.append(calc(J));v.append(h);w.append(c)
            P.append(calc(l.J[[1,17,33,41,49,50,54,57]].reshape(-1,18))*.048)
        f=np.array([r['tension']for r in rows]).ravel()
        reg=np.r_[np.full(12*m,.105),np.full(n-6-12*m,.032),np.full(3,.103),np.full(3,.02)]
        P=np.vstack(P+[np.diag(reg)])
        rad=radius*np.r_[np.full(n-6-12*m,22.),np.full(3,6.),np.full(3,20.)]
        lo=np.r_[np.maximum(-4.5*radius,np.minimum(low-f,.3*radius)),-rad]
        hi=np.r_[np.minimum(4.5*radius,np.maximum(aim[0]-f,-.3*radius)),rad]
        if not locked:
            lo[12*m:-6]=np.maximum(lo[12*m:-6],-spread/2.-t)
            hi[12*m:-6]=np.minimum(hi[12*m:-6],spread/2.-t)
        if np.any(hi<lo):raise ValueError('out of range')
        z,pred=qp(np.vstack(A),np.concatenate(v),P,lo,hi,np.concatenate(w),scale)
        def move(a):
            pp=[]
            for i,(l,*_) in enumerate(data):
                u=delta(z,ix[i],12*m+i,t[i],b,a,not locked)
                pp.append(update(l,u,weight=a,feed_delta=0 if locked else a*z[12*m+i],eps=1.e-10))
            return pp
        return move,pred,np.linalg.norm(P@z)
    def reset(rows):
        adj=1020.-max(u['length']for u in rows)
        return [dict(u,length=u['length']+adj)for u in rows]
    def achieved(q,value):
        return value<.00055*safety and all(check_static(e,r,t)for r,t in zip(q,k))
    data=props(q);val=quality(data,q);start=time.monotonic();inert=0
    for it in range(steps):
        if achieved(q,val):return reset(q),True,val
        try:move,pred,size=step(data,q,slow)
        except ValueError:break
        new=val;alt=None;rs=0;probe=[];r0=val
        for frac in [1.,.45,.166]:
            try:
                p=move(frac);table=props(p);g=quality(table,p);r0=g
                for i in range(4):
                    probe.append(round(g,6))
                    if g<new:alt=(p,table);new=g;rs=frac
                    if g<=.0003*safety or g<val-.38*frac*(val-pred) or i==3:break
                    # Project onto the nonlinear rim and ray constraints at the new pose.
                    # A much larger damping term avoids building up tangential drift.
                    ns,bad,l=step(table,p,max(.13,slow*6.)*(2.**i),.12)
                    p=ns(1.);table=props(p);g=quality(table,p)
                if new<val-.3*frac*(val-pred) or new<=.0003*safety:break
            except (np.linalg.LinAlgError,ValueError,AssertionError):continue
        if verbose or it%10==0 or new<.0005:
            print('RESTORE',it,round(val,8),round(pred,8),round(new,8),round(size,4),round(slow,6),rs,probe,round(time.monotonic()-start,1),flush=True)
        if alt is not None:q,data=alt;val=new
        if new<.0006*safety and achieved(q,val):return reset(q),True,val
        if r0-new<.00000003 and size<1e-4:break
        if new>r0+3. and rs<.1:break
        if rs<.2:slow*=3.4;inert+=1
        elif rs<.8:slow*=1.58;inert=max(0,inert-1)
        else:
            slow=max(.000007,slow*(.56 if len(probe)<3 else .97))
            inert=0
        if slow>4. or inert>=6:break
    return reset(q),False,val
def improve(e,name,source,count=110,verbose=False,lock=False):
    src=next((Z/'atlas').glob(source+'_*.npz'))
    k,q=fetch(src);s=short(k)
    if any((Z/'cases').glob('*_'+s+'.npz')):return True
    ok=False;t=time.monotonic()
    for j,scale in enumerate([1.,.73]):
        p,sol,v=refine(e,k,q,steps=count,verbose=verbose,locked=lock,safety=scale)
        print('REFIT',name,s,int(sol),round(v,8),round(time.monotonic()-t,1),flush=True)
        f=Z/'atlas'/(('' if sol else 'x')+name+'a'+str(j)+'_'+s+'.npz')
        store(f,k,p)
        if sol:
            return connect_all(e,f)
        if v>.0016:break
        q=p
    return False
if __name__=='__main__':
    e=Scene()
    for i,x in enumerate(sys.argv[1:]):
        try:
            if improve(e,'rs'+x[:17],x,111,i==0,os.getenv("ASRC_FEED_BETWEEN")!='1'):break
        except (ValueError,StopIteration,AssertionError,np.linalg.LinAlgError):traceback.print_exc()
