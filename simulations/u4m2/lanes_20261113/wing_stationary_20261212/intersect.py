"""Resolve opposed constraints using complementary, independently reachable holds.

First fit the bracket pair alone to a single line. Then add all omitted
targets and restore their poses with that line free to move as one body.
"""
from glide_shift import *
def bracket(e,tag,left,right,targets,attempts=(.47,0.,1.,.25,.75)):
    ids=[key(str(t)) for t in targets]
    for cnt,frac in enumerate(attempts):
        full=Z/'cases'
        if any(full.glob('*_'+short(ids)+'.npz')):return True
        try:
            k,q=merge_seed(e,left,right,frac,0)
            q=[q[k.index(t)]for t in ids]
            name=tag+'n'+str(cnt)
            e.discovery_bias=lip(e,ids,0,.08)
            try:
                if cnt in [0,3,4]:
                    j=[0,len(ids)-1]
                    if cnt==4:j.insert(1,1)
                    h=[ids[i]for i in j];v=[q[i] for i in j]
                    u,ok,val=refine(e,h,v,steps=22,safety=.42,spread=500.,slow=.0017)
                    print('ENDPOINTS',name,short(h),ok,round(val,6),flush=True)
                    store(Z/'seeds'/(('' if ok else 'x')+name+'p_'+short(h)+'.npz'),h,u)
                    if val>.051:continue
                    for i,y in enumerate(q):
                        if i in j:continue
                        b=min(j,key=lambda b:abs(i-b))
                        home=u[j.index(b)]
                        q[i]=place(y,home['base'],home['root'],home['length'],y['length']-q[b]['length'])
                    for i,y in zip(j,u):q[i]=y
                y,ok,val=refine(e,ids,q,steps=48,safety=.62,spread=500.,slow=.0012)
            finally:
                e.discovery_bias=None
            print('MERGE',name,short(ids),ok,round(val,6),flush=True)
            if ok and accept(e,ids,y,name):return True
            store(Z/'atlas'/('x'+name+'_'+short(ids)+'.npz'),ids,y)
            if val<.02 and solve_group(e,ids,y,'g'+name):return True
        except (AssertionError,StopIteration,KeyError,Cutoff,np.linalg.LinAlgError,ValueError)as err:print('SKIP',repr(err)[:103],flush=True)
    return False

def run(e):
    a,b,c,d='acrossfiberL20','rangeextendL21','cornerborderL22','stationlo21'
    for i,(left,right,sub) in enumerate([(b,c,[144,146,148,150,152]),(a,c,[142,144,146,148,150,152]),
        (d,c,[144,146,148,150,152]),(a,c,[142,146,148,150,152]),(a,c,[142,144,148,150,152]),
        ('acrossfiberL25','alignedrimxref',[152,154,156,158,160,162,164]),
        ('alignedrimxref','aligneddeepreftail166',[164,166,168,170,172,174,176])]):
        try:
            with budget(750):
                if bracket(e,'junction'+str(i),left,right,sub)and len(sub)>=6:return
        except Cutoff:continue
if __name__=='__main__':run(Scene())
