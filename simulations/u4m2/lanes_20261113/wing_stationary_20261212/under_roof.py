"""Augment a two-column roof traverse with two separate downward exposures.

Keep the same station throughout. Match the earlier A2 partition or, where
needed, send the complementary upper visit back through the full solver.
"""
from lip_guard import *
from front_roof import build
from scipy.spatial.distance import cdist

def restoration(e,ks,initial,slot,scale,steps=50):
    low=[j for j in ks if j.startswith("A1")]
    e.discovery_bias=lip(e,low,0,.047,weight=1.2)
    try:
        q=initial
        report_loads(e,ks,q)
        for grip in [scale,.17]:
            p,ok,y=refine(e,ks,q,steps=steps,spread=530.,safety=grip,slow=.0008 if grip==scale else .018)
            print("ROOF",slot,short(ks),ok,round(y,6),flush=True)
            if ok:
                store(Z/'seeds'/(slot+'_'+short(ks)+'.npz'),ks,p)
                return p
            store(Z/'seeds'/('x'+slot+'_'+short(ks)+'.npz'),ks,p)
            if y>.06:break
            q=p
    finally:e.discovery_bias=None

def sections(e,first,second,t,version,base='extendleft12q11'):
    name='cover'+str(t)+'x'+str(first)+'y'+str(second)+'b'+str(version)
    cols=panels()
    r1=cols['T0'][first:]
    r2=cols['T1'][second:][::-1]
    extra=[key('140'),key(str(t))]
    upward=[r1[0],r1[-1],r2[0],r2[-1]]
    if version in (0,1):
        field=f'xlastdouble{first}y{second}g{version}u140v{t}t'
        h,raw=fetch(next((Z/'seeds').glob(field+'_*.npz')))
        assert h==[upward[i]for i in (0,1,3)]+extra
    else:
        k,q=prior(base)
        h=[upward[i]for i in (0,1,3)]+extra
        index=[0,k.index('A2-061'),len(k)-2,len(k)-1,len(k)-1]
        raw=[q[i]for i in index]
        if version>=3:
            # Preserve all five real sites when evaluating a candidate. These
            # intermediate windows are predictors used only in the search.
            dx=positions(e,[k[j]for j in index])-positions(e,h)
            for u in [.24,.54,.84,.98]:
                env=SimpleNamespace(centers=e.w.centers.copy(),tri=e.w.tri,normals=e.w.normals,first_hit=e.w.first_hit)
                for j,tg in enumerate(h):
                    i=e.t[tg]['owner']*5
                    env.centers[i:i+5]+=(1.-u)*dx[j]
                e.seed_window=env
                try:
                    args=dict(tight,depth_window=520.,depth_cost=.00014,soft=.00028,control=.00042,
                        damping=.007,midrange=True,tilt=.001,prior_scale=.02,steps=14)
                    args.pop('strict',None)
                    _,raw,v=optimize(e,h,raw,**args)
                finally:del e.seed_window
                print('PROJECT',name,u,round(v,6),flush=True)
                if u<.95 and v>1.8:return
    out=restoration(e,h,raw,name+'h',.57)
    if not out:return
    guide=prior(base)[1]
    deep=place(guide[9],out[0]['base'],out[0]['root'],out[0]['length'],guide[9]['length']-guide[0]['length'])
    k=upward+extra
    p=out[:2]+[deep]+out[2:]
    z=prepared(e,k,p,name+'all','seed',33,.54)
    if not z:return
    h,q=fetch(z)
    k=r1+r2+extra
    for opt in (1,0):
        q0=average(e,r1,h[:2],q[:2],False,opt)+average(e,r2,h[2:4],q[2:4],False,opt)+q[4:]
        got=prepared(e,k,q0,name+'main'+str(opt),'atlas',39,.46)
        if not got:continue
        if connect_all(e,got) or cross(e,got,'lift'+got.stem):
            print('LARGE STATION',first,second,t,flush=True)
            if first==12 and second==11:return True
            for idx,source in enumerate(['cr0b10','cr0b9','cr11b20']):
                if build(e,first,second,source,idx):return True

def work(e):
    for first,second,t,version in [
      (12,11,142,0),(12,11,136,3),(12,11,144,3),(12,12,142,0),
      (12,11,142,3),(12,11,142,2),(12,11,136,2),(12,11,144,0),
      (13,12,142,3),(12,12,136,3),(11,11,142,3),(12,11,138,3),(12,11,146,3)]:
        try:
            with budget(560):
                if sections(e,first,second,t,version):return
        except (AssertionError,Cutoff,KeyError,ValueError,StopIteration,np.linalg.LinAlgError)as err:
            print('SKIP',repr(err)[:98],flush=True)
if __name__=='__main__':work(Scene())
