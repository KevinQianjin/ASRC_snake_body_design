"""Search common setups over neighboring spots, retaining accepted alternatives."""
from access import *
def panels():
    d=read(Z/'centers.json')
    parts={}
    parts['L']=[k for k,p in d.items() if k.startswith("A1") and p[0]<-140]
    parts['R']=[k for k,p in d.items() if k.startswith("A1") and p[0]>140]
    for i in range(3):parts['T'+str(i)]=[key("2"+str(j)) for j in range(i+1,64,3)]
    parts["B"]=[key(u) for u in "101 102 180 179".split()]
    for g,sign in [('E',1),('W',-1)]:
        parts[g]=[k for k,p in d.items() if k.startswith('A3') and p[0]*sign>0.]
    return parts
def short(keys):return ','.join(map(tag,keys))
def group_test(env,keys,variant="a",record=Z/"trial",start=None,**opts):
    name=short(keys);t=time.monotonic()
    try:
        sol,b,score=bundle(env,keys,start,**opts)
        print("FIT",variant,name,int(bool(sol)),round(score,2),compact(sol or b).round(3),'time',round(time.monotonic()-t,2),flush=True)
        store(record/((variant if sol else 'x'+variant)+'_'+name),keys,sol or b)
        return sol,b
    except Exception:
        traceback.print_exc()
        return None,None
def combo(env,panel):
    groups=panels()
    for g in panel:
        part=groups[g]
        if g in ('R','L'):lengths=[[5,5,5,4,4,5,5,5],[4,4,4,4,3,3,4,4,4,4],[3,3,3,3,3,4,4,3,3,3,3,3]]
        if g.startswith('T'):lengths=[[7,7,7],[5,5,6,5],[4,4,4,4,5]]
        if g=='B':lengths=[[4],[2,2]]
        if g=='E':lengths=[[len(part)],[8,len(part)-8]]
        if g=='W':lengths=[[len(part)],[5,len(part)-5]]
        for sizes in lengths:
            assert sum(sizes)==len(part)
            n=0
            for m in sizes:
                keys=part[n:n+m];n+=m
                name=short(keys)
                if any((Z/'trial').glob('*a_'+name+'.npz')):continue
                group_test(env,keys,steps=18,stop_after=2)
if __name__=='__main__':
    e=Scene()
    combo(e,sys.argv[1:])
