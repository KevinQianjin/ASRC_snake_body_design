from fixed_sweep import *
from guards import aw
from collections import Counter
def explain(env,k,r):
    l=linear(r)
    A,h,w,m=view_constraints(env,l,k,0.,0.)
    p=l.P;H=shape(r)
    c=Counter()
    ix,test=aw.optical(env.w,env.g.probe,env.t[k]['owner'],p[49:50],frame(p)[None],c)
    code=bridge(env.G,H,H)[0]
    status=check_static(env,r,k)
    print(k, 'ok' if status else 'X',m.round(4),compact([r])[:2].round(4),'hit',code,list(c.values()),'tip',p[49].round(1),'axis',frame(p)[:,0].round(2))
def run(env,patterns):
    for patt in patterns:
        for f in sorted((Z/'trial').glob(patt+'.npz')):
            keys,v=fetch(f)
            print(f.stem, v[0]['root'].round(1),v[0]['base'][:,0].round(3))
            for k,r in zip(keys,v):
                explain(env,k,r)
if __name__=="__main__":run(Scene(),sys.argv[1:])
