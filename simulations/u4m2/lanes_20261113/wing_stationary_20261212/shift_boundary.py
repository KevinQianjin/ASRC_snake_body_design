"""Cross the stagger near A1-040 after the A1-026 visit gains A1-034.

Alternate A1-040 and A1-044 as the one position transferred to the upper
visit. Only a strict match to all 168 IDs can appear in a mission.
"""
from glide_shift import *
from feature_switch import test as switch
def targets(ids):return [key(str(t)) for t in ids]
def project_from(e,seq,name,ref,idx,reflect='',factor=1.):
    k,q=prior(ref)
    diag=np.array([-1. if i in reflect else 1. for i in 'xyz'])
    pos=positions(e,k)*diag
    ix=np.argsort(-pos[:,2])[idx]
    samples=[mirror_state(q[i],reflect) if reflect else q[i] for i in ix]
    return orient(e,samples,pos[ix],positions(e,seq),factor)
def fit(e,seq,name,rows,params=(0,.67,.2),rounds=31):
    e.discovery_bias=lip(e,seq,0,.017,.86)
    try:
        trial=dict(tight,depth_window=520.,steps=rounds,midrange=True,soft=.00057,damping=.013,control=.0004,depth_cost=.0001,tilt=.00087,prior_scale=.036,trust=23.)
        trial.pop('strict',None)
        p,x,u=optimize(e,seq,rows,**trial)
        q=p or x
        val=quality_test(e,seq,q)
        print('NEAR',name,short(seq),round(val,6),flush=True)
        if val>.98:return False
        if not p:
            for weight in params[1:]:
                q,ok,val=refine(e,seq,q,steps=36,safety=weight,spread=504.,slow=.0012)
                print('STEP',name,short(seq),round(val,6),ok,flush=True)
                if ok or val>.06:break
    finally:e.discovery_bias=None
    if val<.002 and accept(e,seq,q,name):return True
    store(Z/'atlas'/('x'+name+'_'+short(seq)+'.npz'),seq,q)
    if val<.02:return solve_group(e,seq,q,'alt'+name,[(0,.006,.37),(1,.012,.13)])
    return False
def around(e,spec,tag):
    seq=targets(spec)
    source=[
      ('aligneddeepspot10','',[1,2,4,4]),('stationcols384042','',[1,0,2,1]),
      ('acrossfiberL20','',[0,1,3,4]),('aligneddeepspot10','',[0,1,3,4]),
      ('stationlo16t19','',[1,2,2,1]),('joinborderL7v12','z',[0,1,3,4]),
      ('cornerextendL0','z',[0,1,3,4]),('spanfiberR21','x',[1,2,4,5]),
      ('joinborderR18','x',[0,1,3,4]),('alignedrimxref','',[1,2,4,5]),
      ('aligneddeepreftail166','',[1,2,4,5]),('wide0_15','xz',[3,4,6,7]),
      ('stationlo21','',[0,1,3,4]),('joinborderL25','',[0,1,3,4]),
      ('alignedrefpoints1','x',[0,1,3,4]),('stationzig2628','',[0,1,3,4])]
    if spec[-1]-spec[0]==6:source=[(x,t,[0,1,2,3] if max(a)>=3 else a)for x,t,a in source]
    attempted=[]
    for j,(src,ref,p)in enumerate(source):
        if any((Z/'cases').glob('*_'+short(seq)+'.npz')):return True
        name=tag+'r'+str(j)
        try:
            with budget(185):
                q,v=project_from(e,seq,name,src,p,ref)
                if fit(e,seq,name,q):return True
                attempted.append(name)
        except (IndexError,StopIteration,ValueError,KeyError,Cutoff,AssertionError,np.linalg.LinAlgError) as err:print('FAILED',name,repr(err)[:90],flush=True)
    candidates=[]
    for name in attempted:
        try:
            k,q=fetch(next((Z/'atlas').glob('x'+name+'_*.npz')))
            candidates.append((quality_test(e,k,q),name,q))
        except StopIteration:pass
    for j,(_,name,q)in enumerate(sorted(candidates,key=lambda u:u[0])[:4]):
        for r,i in enumerate([0,3,1,2]):
            sid=name+'h'+str(r)
            try:
                with budget(180):
                    row=switch(e,seq,q,[(i,-1,0)],sid)
                    if row and accept(e,seq,row,sid):return True
            except (KeyError,Cutoff,AssertionError,ValueError,np.linalg.LinAlgError)as err:print('SKIP',sid,repr(err)[:66],flush=True)
    return False

if __name__=='__main__':
    e=Scene()
    for i,skip in enumerate((140,144,136,142,138)):
        spec=[j for j in range(136,146,2)if j!=skip]
        print('ASSIGN',spec,'upper trial',skip,flush=True)
        if around(e,spec,'span'+str(skip)+'k'):
            print('NEW STAGGER',spec,skip,flush=True)
            if skip==140:break
