"""Solve for extremal positions at one fixed anchor before filling the interior targets."""
from turn_seeds import *
import itertools
from scipy.spatial.distance import cdist
dirs={'seed':Z/'seeds','atlas':Z/'atlas'}
def positions(env,keys):
    return np.array([env.t[k]['center_mm'] for k in keys])
def posebank(ks,rows,t):
    return dict(zip(ks,rows))[t]
def reroot(q,d):
    return dict(q,root=q['root']+d)
def average(env,keys,cols,prior,center=True,mode=0):
    X=positions(env,keys);A=positions(env,cols)
    h=X.mean(axis=0)-A.mean(axis=0) if center else np.zeros(3)
    # Local equilibrium at a weighted blend of neighboring controls.
    w=[]
    for x in X:
        D=np.linalg.norm(x[None]-A-h,axis=1)
        idx=np.argsort(D)
        a=prior[idx[0]]
        if len(idx)==1 or D[idx[0]]<.1 or not mode:
            s=a
        else:
            b=prior[idx[1]]
            t=D[idx[0]]/(D[idx[0]]+D[idx[1]])
            if mode==2:t=.5
            try:s=interior(a,b,t)
            except (ValueError,np.linalg.LinAlgError):s=a
        w.append(reroot(s,h))
    return w
def fit(env,ks,label,start=None,region="seed",prec=0,improve=False,strict=1,**opts):
    f=dirs[region]/(label+'_'+short(ks)+'.npz')
    fail=f.with_name('x'+f.name)
    if f.exists() and not improve:return fetch(f)[1],f
    if fail.exists() and not improve:return None,fail
    t=time.perf_counter()
    low,force,ang,spare,view=[(2.564,.058,.065,.072,.094),(2.545,.041,.041,.042,.058),(2.53,.024,.025,.018,.026),(2.53,.02,.013,.008,.013)][prec]
    par=dict(steps=21,low=low,force=force,angle=ang,spare=spare,view=view,control=.009,soft=.007,damping=.046,tilt=.037,
         trust=32.,stop=1)
    par.update(opts)
    try:
        sol,b,val=optimize(env,ks,start,**par)
        if not sol and strict==0 and val<.24:
            par.update(steps=11,low=2.534,force=.024,angle=.023,spare=.018,view=.021,damping=.16,control=.006,soft=.002)
            sol,b,val=optimize(env,ks,b,**par)
        f=f if sol else fail
        store(f,ks,sol or b)
        print('SPAN',label,short(ks),len(ks),int(bool(sol)),round(val,4),'s',round(time.perf_counter()-t,3),'bd',compact(sol or b)[1:].round(2),flush=True)
        return sol,f
    except (ValueError,np.linalg.LinAlgError,AssertionError) as ex:
        print('SEARCH_ERR',short(ks),repr(ex)[:170],flush=True)
        return None,fail
def towers(env):
    p=panels()
    for i,g in enumerate(['T1','T0','T2']):
        K=p[g];n=len(K)
        for a,b in [(0,10),(10,20),(0,9),(11,20),(4,16),(0,13),(7,20),(2,18)]:
            if g=='T2' and a in [0,2] and b>=9:continue
            ks=[K[a],K[b]]
            template=(['a_22,25,28,211,214,217,220','b_235,238,241,244,247,250,253,256,259,262'] if i==0 else ['a_21,24,27,210,213,216,219','b_234,237,240,243,246,249,252,255,258,261'] if i==1 else ['d_221,224,227,230','tr2v1_245,248,251'])
            for j in [int(b>12),int(b<=12),2]:
                if j<2:init=graft(env,ks,template[j])
                else:init=loaded()[K[(a+b)//2]]
                sol,f=fit(env,ks,'u'+str(j),init,strict=0,steps=22,trust=40.)
                if sol:
                    allks=K[a:b+1]
                    mids=average(env,allks,ks,sol,False,1)
                    sol2,f2=fit(env,allks,'u'+str(j),mids,'atlas',1,strict=0,steps=20)
                    if sol2:
                        if complete(env,f2,mode_ids=[0,1]):break
def combine(env):
    p=panels();a,b,c=[p[g] for g in ['T0','T1','T2']]
    for L,R,temps in [(a,b,['a_21,24,27,210,213,216,219','a_22,25,28,211,214,217,220','b_234,237,240,243,246,249,252,255,258,261']),
                      (b,c,['d_221,224,227,230','a_22,25,28,211,214,217,220','tr2v1_245,248,251'])]:
        for m in [5,15,10,2,18]:
            ks=[L[m],R[m]]
            for j in range(4):
                if j<3:
                    flip='z' if ((m>10) != (j==2)) else ''
                    init=graft(env,ks,temps[j],flip)
                else:init=ks[0]
                sol,f=fit(env,ks,'v'+str(j),init,strict=0,steps=18,trust=33.)
                if sol:
                    for step in [3,2,1]:
                        i=max(m-step,0);t=min(m+step,20)
                        testks=[L[i],L[t],R[t],R[i]]
                        warm=[sol[0],sol[0],sol[1],sol[1]]
                        ans,fg=fit(env,testks,'v'+str(j),warm,prec=1,steps=22,strict=0)
                        if ans:
                            allks=L[i:t+1]+R[i:t+1][::-1]
                            seq=[]
                            for u in [0,2]:
                                seq+=average(env,allks[u//2*(t-i+1):(u//2+1)*(t-i+1)],testks[u:u+2],ans[u:u+2],False,1)
                            final,ff=fit(env,allks,'v'+str(j),seq,'atlas',2,strict=0,steps=16)
                            if final and complete(env,ff,mode_ids=[0,1]):break
def endwall(env):
    p=panels()
    A=p['W'];B=p['E']
    for ks in [[A[5],B[7]],[A[1],B[0]],[A[-1],B[-2]],[A[0],A[-1]],[A[0],A[-1],B[-3],B[0]]]:
        for j,s in enumerate(['a_31,34,35,310,311','b_32,33,36,37,38,39,312,313,316,317,320,321,322,323','a_314,315,318,319,324,325','a_316,317,320,321,322,323']):
            init=graft(env,ks,s)
            sol,f=fit(env,ks,'end'+str(j),init,strict=0,steps=21,trust=42.)
            if sol:
                whole=A if all(k in A for k in ks) else A+B
                mids=average(env,whole,ks,sol,False,1)
                allsol,g=fit(env,whole,'end'+str(j),mids,'atlas',1,steps=20,strict=0)
                if allsol:
                    if complete(env,g,mode_ids=[0,1]):break
if __name__=='__main__':
    env=Scene()
    for a in sys.argv[1:]:globals()[a](env)
