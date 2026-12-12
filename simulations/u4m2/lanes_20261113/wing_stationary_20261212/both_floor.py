"""Try the new downward anchor together with the previous one on the same upper fixture."""
from alternate_floor import *
def fit_many(e,L,slot,option=.0):
    k,q=prior('movedupperto136')
    h,r=prior('extendleft12q11')
    originals=[0,8,9,18,19]
    sp=[k[i] for i in originals]
    t=key('140')
    src=[q[i]for i in originals]+[q[-1]]
    other=[r[i]for i in originals]+[r[-1]]
    m=slot
    if slot==2:other[-2]=place(q[-1],r[-1]['base'],r[-1]['root'],r[-1]['length'])
    if slot==3:src[-1]=place(r[-1],q[-1]['base'],q[-1]['root'],q[-1]['length'])
    w=[src,other,other,src][m]
    label='twofloor'+str(L)+'v'+str(m)
    z=sp+[t]
    if L==1:
        z=z[:-2]+[t]+z[-2:-1]
        w=w[:-2]+[w[-1],w[-2]]
    tag=label+'a'
    e.discovery_bias=lip(e,z[-2:],0,.018,1.)
    try:
        cfg=dict(tight,depth_window=550.,midrange=True,soft=.00056,control=.00047,damping=.009,
             depth_cost=.00009,tilt=.00084,prior_scale=.023,trust=24.,steps=30)
        cfg.pop('strict',None)
        p,v,a=optimize(e,z,w,**cfg)
        print('COST',tag,round(a,5),flush=True)
        u,ok,b=refine(e,z,p or v,steps=39,spread=520.,safety=.45,slow=.0012)
        print('BOTH',tag,round(b,6),ok,flush=True)
        store(Z/'seeds'/((''if ok else 'x')+tag+'_'+short(z)+'.npz'),z,u)
        if not ok:return
    finally:e.discovery_bias=None
    for j in [1,0]:
        w=average(e,k[:9],z[:2],u[:2],False,j)+average(e,k[9:19],z[2:4],u[2:4],False,j)+u[-2:]
        out=prepared(e,k[:19]+z[-2:],w,label+'f'+str(j),'atlas',40,.6)
        if out and (connect_all(e,out) or cross(e,out,'two'+out.stem)):return True
if __name__=='__main__':
    e=Scene()
    for j in [0,1,2,3]:
        try:
            with budget(285):
                if fit_many(e,j%2,j):
                    print("DOUBLE GROUP COMPLETE",flush=True)
                    break
        except (KeyError,AssertionError,Cutoff,np.linalg.LinAlgError,ValueError) as ex:print('SKIP',str(ex)[:158])
