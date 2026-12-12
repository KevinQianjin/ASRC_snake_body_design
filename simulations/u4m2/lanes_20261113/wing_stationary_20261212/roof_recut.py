"""Move A2-037 to the preceding upper traverse to relieve the A1-036/040 pair.

Each cut is tested against upper and lower anchors simultaneously. Restore
all intervening IDs and check the order from entry to retraction separately.
"""
from alternate_floor import *
from tradeoff import binding

def near(e,k,q,name):
    low=[t for t in k if t.startswith('A1')]
    e.discovery_bias=lip(e,low,0,.015,.86)
    try:
        cfg=dict(tight,depth_window=515.,midrange=True,soft=.00056,control=.00053,tilt=.00078,
          damping=.011,depth_cost=.0001,prior_scale=.018,trust=25.,steps=24)
        cfg.pop('strict',None)
        good,r,cost=optimize(e,k,q,**cfg)
        z=good or r
        print('FITTING',name,round(cost,6),flush=True)
        if cost>11.:return
        out,ok,val=refine(e,k,z,steps=42,safety=.50,spread=515.,slow=.0012)
        print('EDGE',name,short(k),ok,round(val,6),flush=True)
        store(Z/'seeds'/((''if ok else 'x')+name+'_'+short(k)+'.npz'),k,out)
    finally:e.discovery_bias=None
    if ok:return out
    if val<.7:binding(e,k,out,quiet=True)

def one(e,n,m,rear,variant):
    cols=panels()
    a=cols['T0'][n:] if rear else cols['T0'][:n]
    b=cols['T1'][m:][::-1] if rear else cols['T1'][:m][::-1]
    low=targets([136,140]) if rear else []
    keys=a+b+low
    label=('rhs'if rear else 'lhs')+str(n)+'s'+str(m)+'x'+str(variant)
    if any((Z/'cases').glob('*_'+short(keys)+'.npz')):return True
    k=[a[0],a[-1],b[0],b[-1]]+low
    if rear:
        p,q=fetch(next((Z/'seeds').glob('xtwofloor0v0a_*')))
        raw=[q[0],q[1],q[2],q[3],q[4],q[5]]
        if variant:
            old,r=prior('movedupperto136')
            prev=prior('extendleft12q11')[1]
            raw=[r[old.index(k[0])],r[8],r[9],r[18],r[19],place(prev[-1],r[0]['base'],r[0]['root'],r[0]['length'],prev[-1]['length']-prev[0]['length'])]
    else:
        p,q=prior('alignedfore12q11')
        raw=[q[0],q[11],q[p.index(k[2])] if k[2]in p else q[12],q[-1]]
        if variant==1:
            old,r=prior('cr0b10')
            raw=average(e,k,old,r,False,1)
        if variant==2:
            old,r=prior('cr11b20')
            raw=[mirror_state(r[i],'z') for i in (9,0,19,10)]
            ofs=positions(e,k)-positions(e,[old[i]for i in (9,0,19,10)])*[1,1,-1]
            raw=[dict(t,root=t['root']+ofs.mean(axis=0))for t in raw]
    y=near(e,k,raw,label)
    if not y:return False
    for opt in [1,0]:
        start=average(e,a,k[:2],y[:2],False,opt)+average(e,b,k[2:4],y[2:4],False,opt)+y[4:]
        name=label+'extra'+str(opt)
        f=prepared(e,keys,start,name,'atlas',38,.47)
        if not f:continue
        if connect_all(e,f) or cross(e,f,'recut'+f.stem):
            print('NEW SET',name,short(keys),flush=True)
            return True
    return False
def study(e):
    def run(n,m,u,i):
        try:
            with budget(445):return one(e,n,m,u,i)
        except (KeyError,IndexError,StopIteration,AssertionError,ValueError,Cutoff,np.linalg.LinAlgError)as ex:
            print('REJECT',n,m,u,i,repr(ex)[:110],flush=True)
    for n,m in [(13,11),(13,10),(13,12),(13,9),(14,11)]:
        good=run(n,m,True,0)
        ready=run(n,m,False,0)
        if not good and ready:good=run(n,m,True,1)
        if good and not ready:ready=run(n,m,False,1) or run(n,m,False,2)
        if good and ready:
            print('COUPLED',n,m,flush=True)
            return
if __name__=='__main__':study(Scene())
