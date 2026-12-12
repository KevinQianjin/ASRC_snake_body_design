"""Reassign an interior roof target rather than forcing a contiguous roof run.

Pivotal shots are selected from the diagnostic linearized multipliers. Test each
remaining scan sequence in its own right, and independently search the partner
visit on the opposite side of the bay. No exposure is awarded to a transition.
"""
from turnover import initial_roof
from pivot import *
from borrow_view import prior
def prepared(e,k,v,name,phase='atlas',iter=24,escalate=.12,verbose=False):
    par=dict(tight,depth_window=485.,midrange=True,depth_cost=.000055,soft=.00045,control=.00065,tilt=.00043,prior_scale=.06,damping=.012,trust=29.,steps=iter)
    init=quality_test(e,k,v)
    if init<.12:q=v;f=None
    else:
        good,f=fit(e,k,name,v,phase,3,**par)
        if good:return f
        if not f.exists():return
        q=fetch(f)[1]
    base=quality_test(e,k,q)
    if base>escalate:return
    q,ok,v=refine(e,k,q,steps=36,spread=485.,safety=.56,slow=.003)
    print('REFINE',name,short(k),round(init,5),round(base,5),round(v,7),int(ok),flush=True)
    f=Z/('seeds' if phase=='seed' else 'atlas')/(('' if ok else 'x')+'ref'+name+'_'+short(k)+'.npz')
    store(f,k,q)
    if ok:return f
def skip(e):
    k,q=fetch(next((Z/'atlas').glob('xdensexfollowfront1_*.npz')))
    hits=[]
    for j in [6,3,0,2]:
        active=[v for v in range(10) if v!=j]
        kk=[k[i]for i in active]
        if any((Z/'cases').glob('*_'+short(kk)+'.npz')):continue
        p=[q[i]for i in active]
        try:
            data=loads_qp(e,kk,p)
            print('REMOVE',k[j],data[1],flush=True)
            if data[1]>.001:continue
            f=prepared(e,kk,p,'omit'+str(j))
            if f:hits.append((j,f))
        except (ValueError,AssertionError,np.linalg.LinAlgError):traceback.print_exc()
    for j,f in hits:
        try:print('ACCESS',k[j],connect_all(e,f),flush=True)
        except (ValueError,AssertionError,np.linalg.LinAlgError):traceback.print_exc()
def mix_seed(e,target,a,b,src,label,mode=0):
    h=[key(str(i))for i in range(a,b+1,2)]
    if any((Z/'cases').glob('*_'+short(h+[target])+'.npz')):return True
    ks,q=fetch(next((Z/'atlas').glob(src+'_*.npz')))
    v=average(e,h,ks[:-1],q[:-1],False,1)
    t=q[-1]
    if mode==1:
        p,val=initial_roof(e,target,t,-.19,1,steps=18)
        if val<18.:t=p
    if mode==2:
        t=plate(t,(positions(e,[target])[0]-positions(e,[ks[-1]])[0])@t['base'][:,0])
    name='ac'+str(a)+'j'+str(b)+'v'+str(mode)+label
    m=[0,len(h)-1];sk=[h[i]for i in m]+[target];start=[v[i]for i in m]+[t]
    out=prepared(e,sk,start,name,'seed',31,.5)
    if not out:return False
    w,r=fetch(out);fp=average(e,h,w[:-1],r[:-1],False,1)+r[-1:]
    print('EXTREMES',out.stem,flush=True)
    path=prepared(e,h+[target],fp,name,'atlas',35,.19)
    if not path:return False
    print('MIXED',path.stem,flush=True)
    return connect_all(e,path)
def combine(e):
    cells=panels()['T2']
    assignments=[(155,161),(153,161),(149,161),(147,161),(143,147),(143,151),(143,153)]
    for mode in (0,1,2):
        for j in (9,6,3,2,0):
            for a,b in assignments:
                if a==153 and j==9:continue
                if j==0 and a<149:continue
                if mode==2 and j==9:continue
                src='xmrmixn0153,155,1030v3' if a>=147 else 'xmrmixn0143,145,1030v3'
                try:
                    if mix_seed(e,cells[j],a,b,src,'orig',mode):
                        print('MIX SUCCESS',a,b,cells[j],flush=True);return
                except (ValueError,AssertionError,np.linalg.LinAlgError,StopIteration) as err:print('skip',a,b,cells[j],repr(err)[:66],flush=True)
if __name__=='__main__':
    e=Scene()
    for name in sys.argv[1:]:globals()[name](e)
