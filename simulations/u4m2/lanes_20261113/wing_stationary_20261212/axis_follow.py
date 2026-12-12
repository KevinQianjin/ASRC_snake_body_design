"""Trace feasible branches of a selected fixed setup angle.

The prescribed guide below applies to the inverse initialization alone and is
removed before any equilibrium or route is accepted. Its purpose is to let
the inverse pass through local minima of the unconstrained merit.
"""
from pivot import *
def vary(e,k,q,goal,col=0,axis=2,steps=22,minscale=.00041):
    def bonus(l,t):
        N=l.J.shape[2]
        if t!=k[0]:return np.zeros((0,N)),np.zeros(0),np.zeros(0)
        R=l.r['base'][:,col]
        dir=infinitesimal_rotation(R)[axis]
        J=np.zeros((2,N))
        if N==18:J[:,12:15]=np.vstack([dir,-dir])
        gap=(R[axis]-goal)*100.
        return J,np.r_[gap,-gap],np.r_[1.1,1.1]
    e.discovery_bias=bonus
    try:
        v,ok,h=solve_minimax(e,k,q,time_steps=steps,init=minscale)
    finally:
        del e.discovery_bias
    return v,h
def trace_angle(e,pattern,name,axis,direction,loops=23,indices=None,step=.006):
    f=next((Z/'atlas').glob(pattern+'_*.npz'))
    keys,allq=fetch(f)
    if indices is None:indices=list(range(len(keys)))
    k=[keys[i] for i in indices];q=[allq[i] for i in indices]
    t0=time.monotonic();base=quality_test(e,k,q)
    high=base;scale=step
    axis,col=axis
    history=[];count=0
    for it in range(loops):
        if any((Z/'cases').glob('*_'+short(keys)+'.npz')):return True
        now=q[0]['base'][axis,col]
        level=now+direction*scale
        try:
            p,h=vary(e,k,q,level,col,axis,steps=24,minscale=.00068)
            dist=quality_test(e,k,p)
            travel=direction*(p[0]['base'][axis,col]-now)
            print('ARC',name,it,'base',round(now,5),'next',round(p[0]['base'][axis,col],5),'gap',round(dist,7),'best',round(high,7),'s',round(time.monotonic()-t0,1),flush=True)
            if travel<.45*scale and scale>.00085 or dist>max(.028,base*2.4) and scale>.0018:
                scale*=.54;continue
            label=name+str(it)
            if h<=.00065 or dist<=.00078:
                p,sol,v=refine(e,k,p,steps=32,safety=.25,slow=.007)
                if sol and len(k)!=len(keys):
                    B=p[0]['base'];x=p[0]['root'];t=p[0]['length']
                    init=[]
                    for j,r in enumerate(allq):
                        if j in indices:init.append(p[indices.index(j)])
                        else:
                            g=r['length']-allq[indices[0]]['length']
                            init.append(state(correction(r['z'],r['tension'],B),x+g*B[:,0],t+g))
                    p,sol,v=refine(e,keys,init,steps=54,safety=.32,slow=.003)
                if sol:
                    f=Z/'atlas'/(label+'_'+short(keys)+'.npz')
                    store(f,keys,p)
                    return connect_all(e,f)
                p=[p[j]for j in indices] if len(p)==len(keys) else p
            store(Z/'atlas'/('x'+label+'_'+short(k)+'.npz'),k,p)
            q=p;history.append(dist)
            if dist<high:count=0;high=dist
            else:count+=1
            if count>5 and dist>max(high+.016,high*1.38):break
            if dist>max(.21,base*3.7) or scale<.00026:break
            if travel>.82*scale:scale=min(step*2.,scale*1.18)
        except (ValueError,AssertionError,np.linalg.LinAlgError) as err:
            print('halt',name,repr(err)[:61],flush=True)
            scale*=.5
            if scale<.0005:break
    return False
def scan(e):
    sub=[0,1,2,3,6,9]
    for i,(axes,d,step) in enumerate([((2,0),-1.,.005),((0,1),1.,.013),((1,0),-1.,.0035),((1,0),1.,.009)]):
        if trace_angle(e,'xdensexfollowfront5','swing'+str(i)+'a',axes,d,19,sub,step):return
if __name__=='__main__':scan(Scene())
