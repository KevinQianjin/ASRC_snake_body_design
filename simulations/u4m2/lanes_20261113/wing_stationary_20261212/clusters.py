"""Small local windows for regions where reduced-margin multi-view seeds are needed."""
from fixed_sweep import *
def seek(env,keys,stem,start,attempt=0,hard=False,ev=2,debug=0,steps=18,**kw):
    nm=stem+'_'+short(keys)
    path=Z/'trial'/(nm+'.npz')
    if (Z/'cases'/path.name).exists():return True
    if path.exists():
        k,q=fetch(path)
        assert k==keys
    else:
        opts=[dict(spare=.115,view=.13,angle=.091,force=.09,low=2.59,damping=.06),
              dict(spare=.047,view=.052,angle=.05,force=.042,low=2.545,damping=.038),
              dict(spare=.018,view=.02,angle=.026,force=.034,low=2.538,damping=.037),
              dict(spare=.007,view=.009,angle=.009,force=.019,low=2.53,damping=.017)][attempt]
        opts.update(soft=.005,tilt=.014,stop=2,control=.007)
        opts.update(kw)
        q,b=test(env,keys,stem,start,debug=debug,steps=steps,**opts)
        if not q:return False
    if ev:return complete(env,path,mode_ids=range(ev),allviews=hard)
    return True
def trial_top(env):
    T=panels()['T2']
    for a,n in [(2,4),(0,2),(12,4),(16,3),(19,2),(10,4),(14,4),(18,3),(2,2),(0,3),(3,3),(12,3),(15,3)]:
        kk=T[a:a+n]
        if any((Z/'cases').glob('*_'+short(kk)+'.npz')):continue
        template='d_221,224,227,230'
        mirror='z' if a>=10 else ''
        high='d_215,218,221,224'
        for j,(src,scale) in enumerate([(template,2),(high,2),(template,3)]):
            init=graft(env,kk,src,mirror)
            if seek(env,kk,"h"+str(j),init,scale,ev=1):break
            if (j==1 and n>2):break
def trial_lower(env):
    p=panels()
    starts=[("L",9,3),('L',11,2),("L",15,2),("L",17,2),("L",19,2),("L",21,2),('L',22,3),('L',25,3),("L",28,3),("R",16,3),
            ('L',8,3),('L',14,3),('L',18,3),('L',21,3),('L',24,3),('L',26,3),('L',29,3)]
    for side,a,n in starts:
        kk=p[side][a:a+n]
        if any((Z/'cases').glob('*_'+short(kk)+'.npz')):continue
        back=a>=18
        for j in range(3):
            try:
                if j==0:
                    ref=loaded()[closest_seed(kk)]
                else:
                    src=(("a_143,145,147,149" if a<24 else "m2_153,155,157,159") if back else ("m3_121,123,125,127" if a<=10 else 'm3_129,131,133,135'))
                    if j==2:src=("g0_158,160,162" if back else "g1_128,130,132")
                    dims='x' if (j==1)==(side=='L') else ''
                    ref=graft(env,kk,src,dims)
                if seek(env,kk,"k"+str(j),ref,1+(j==2),ev=2,steps=17):break
            except Exception:traceback.print_exc()
if __name__=='__main__':
    env=Scene()
    if sys.argv[1]=='T':trial_top(env)
    else:trial_lower(env)
