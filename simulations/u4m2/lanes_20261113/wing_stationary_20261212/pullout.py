from bottom_span import *
def tests(env,f,opts):
    ks,v=fetch(f)
    print('START',f.stem,flush=True)
    for i,kw in enumerate(opts):
        for j in [0,len(ks)-1]:
            t0=time.monotonic()
            at=kw.copy()
            r=v[j]
            ok,rows=release(env,r,**at,validate=False,debug=int(os.getenv("DEBUG",0)))
            last=rows[-1]
            print('out',i,j,int(ok),len(rows),'F',round(r['length']-last['length'],1),'err',round(projection(env,last,points(last),None,spare=0.,fast=True),1),'t',round(time.monotonic()-t0,2),flush=True)
            if not ok:continue
            w=through(env,rows)
            if w:
                if (Z/'stand'/f.name).is_file():
                    labels,p=fetch(Z/'stand'/f.name)
                else:
                    p,miss=scan_path(env,v)
                    if miss:return
                    labels=[next((l for l,idx in zip(ks,v) if idx is y),'') for y in p]
                idx=labels.index(ks[j])
                out=Z/'cases'/('pull'+f.name)
                cost,allq=route_pack(out,p,labels,{idx:w})
                print('ACCEPT',out.stem,round(cost,2),len(allq),flush=True);return True
    return False
def options():
    return [
     dict(mode=0,depth=9.,spare=.73,dt=16.,sharpness=.06),
     dict(mode=3,depth=5.,spare=.79,dt=19.,bend=.047),
     dict(mode=0,depth=17.,spare=.42,dt=14.,bend=.09),
     dict(mode=1,depth=4.2,spare=.5,dt=20.,bend=.11),
     dict(mode=0,depth=5.,dt=21.,spare=.59,bend=.30),
     dict(mode=0,depth=.7,dt=22.,spare=.38,bend=.15,expand=40.)]
if __name__=="__main__":
    e=Scene()
    for name in sys.argv[1:]:
        q=Z/('atlas' if not '/' in name else '')/(name+'.npz')
        tests(e,q,options())
