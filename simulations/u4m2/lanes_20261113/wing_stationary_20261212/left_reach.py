"""Retune count-critical left and upper spans with alternative entry and exit choices."""
from trace_exit import *
from contextlib import nullcontext
def strong(e,f,save='swift',modes=(0,1,2),cap_s=13):
    keys,q=fetch(f)
    if not all(check_static(e,r,k) for k,r in zip(keys,q)):return False
    p,fail=scan_path(e,q)
    if fail:
        print('scan_fail',f.stem,fail,flush=True)
        return False
    tag=[next((k for k,y in zip(keys,q) if y is r),'') for r in p]
    store(Z/'stand'/('path'+f.name),tag,p)
    variants=[dict(mode=0,dt=23,depth=1.45),options()[2],dict(mode=0,dt=19.,depth=4.,spare=.7,bend=.16),
              dict(mode=0,dt=21.,depth=.7,spare=.39,bend=.04),dict(mode=3,depth=2.1,dt=16.,spare=.59,bend=.1),
              dict(mode=0,dt=16.,depth=16.,spare=.75,bend=.13,settle=.009),dict(mode=0,dt=17.,depth=28.,spare=.19,bend=.19,angle=.18,sharpness=.1)]
    for i in modes:
        for jj in [0,len(p)-1]:
            try:
                with (budget(cap_s) if cap_s else nullcontext()):
                    u,v=release(e,p[jj],**variants[i],validate=False)
                    if u:
                        s=through(e,v,grid=4,limit=14)
                        if s:
                            cost,h=route_pack(Z/'cases'/(save+f.name),p,tag,{jj:s})
                            print('GOOD',save+f.stem,jj,i,round(cost,1),flush=True)
                            return True
                    print('pull miss',f.stem,i,jj,len(v),int(u),round(projection(e,v[-1],points(v[-1]),None,None,0,fast=True),2),round(1020.-v[-1]['length'],1),flush=True)
            except (Cutoff,ValueError,AssertionError,np.linalg.LinAlgError) as ex:
                if not cap_s and isinstance(ex,Cutoff):raise
                print('skipped',f.stem,i,jj,type(ex).__name__)
    return False
def warm(e,labels,sources,ntry=7,angles=(0.,-6.,6.,-16.,16.),modes=(0,1)):
    kk=list(map(key,labels.split(',')))
    for it in range(ntry):
        sample=sources[it%len(sources)]
        yaw=angles[(it//len(sources))%len(angles)]
        label='re'+str(it)+'t'+str(len(kk))
        if sample.startswith('/'):init=fetch(Z/(sample[1:]+'.npz'))[1]
        elif sample.startswith('A'):init=[seed(loaded()[sample])]*len(kk)
        else:
            dim='z' if sample.startswith('z:') else ''
            src=sample[2:] if dim else sample
            init=graft(e,kk,src,dim)
        if yaw:init=tune(e,kk,kk,init,angle=yaw)
        param=dict(tolerance,steps=27,tilt=.003,control=.0014,soft=.0014,damping=.026)
        if it%2:param.update(low=2.502,angle=.002,force=.002,spare=.0015,view=.0018)
        v,f=fit(e,kk,label,init,'atlas',3,**param)
        if v and strong(e,f,modes=modes):return True
    return False
def left_back(e):
    center='k0_146,148,150';extreme='n0_164,166,168,170';mid='g0_158,160,162'
    p=panels()['L']
    for tag1,templates in [
        ('144,146,148',['/trial/xk0_144,146,148','/trial/xk1_144,146,148',center,'k1_144,146','z1_140,142']),
        ('156,158,160,162',['/atlas/xn0_156,158,160,162',mid,extreme,'z:link0ll6n4v2q2_114,116,118,120','z:link0ll10n4v2q2_122,124,126,128']),
        ('154,156,158,160',[mid,extreme,center]),('160,162,164,166',[mid,extreme,center]),
        ('142,144',['k1_144,146','z1_140,142']),('138,140',['z1_140,142','z:z0_134,136','z0_134,136','k1_144,146'])]:
        try:warm(e,tag1,templates,ntry=len(templates)*2,modes=(0,1,3))
        except Exception:traceback.print_exc()
def late(e):
    for sample in ['ll25n4v2q2_152,154,156,158','ll30n4v2q0_162,164,166,168','n1_170,172,174,176','n3_170,172,174,176']:
        f=Z/'atlas'/(sample+'.npz')
        if f.is_file() and not any((Z/'cases').glob('*_'+sample.split('_')[1]+'.npz')):
            strong(e,f,modes=(0,1,5,3,6),cap_s=7)
if __name__=='__main__':
    e=Scene()
    for name in sys.argv[1:]:globals()[name](e)
