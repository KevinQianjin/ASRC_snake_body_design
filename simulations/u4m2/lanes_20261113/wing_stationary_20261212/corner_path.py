"""Follow a narrow passage using fractional-length steps and re-solved interior controls."""
from stitch import *
def cushion(e,a,b,alpha,clearance=.3,lock=False):
    w=interpolate(a,b,alpha)
    k=back_off(e,w,space=clearance,keep=min(.12,clearance*.21),steps=15,depth=0)
    return k
def branch(e,a,b,gap=.14,level=0,grid=4,cost=None,verbose=False,loose=.35):
    if cost is None:cost=[42]
    ready,tag,pos=fastcheck(e,a,b,grid=grid)
    if verbose:print('  '*level,repr(tag),np.max(abs(a['rest']-b['rest'])).round(2),round(a['length'],2),round(b['length'],2),cost,flush=True)
    if ready:return [a,b]
    if not cost[0] or level>=10:return None
    cost[0]-=1
    amount=max(.0025,gap*(.64**level))
    for t in [.5,.24,.78]:
        try:x=interpolate(a,b,t)
        except (ValueError,np.linalg.LinAlgError):continue
        if check_static(e,x) and distances(e.G,points(x)).min()>amount:
            s=x
        else:
            s=back_off(e,x,space=amount,keep=min(.10,amount*loose),steps=10)
            if s is None:
                for scale in [.22,2.4,.04]:
                    s=back_off(e,x,space=amount*scale,keep=min(.1,amount*loose*scale),steps=8)
                    if s:break
        if not s:continue
        y=branch(e,a,s,gap,level+1,grid,cost,verbose,loose)
        if not y:continue
        z=branch(e,s,b,gap,level+1,grid,cost,verbose,loose)
        if z:return y[:-1]+z
        if cost[0]<=0:break
    return None
def bypass(e,a,b,verbose=False,intervals=(.23,.08,.65,.043)):
    for j,c in enumerate(intervals):
        x,y=(b,a) if j%2==0 else (a,b)
        p=branch(e,x,y,c,grid=5,cost=[16],verbose=verbose and j==0)
        if p:return p[::-1] if j%2==0 else p
    return None
def run(e,f,tag,dbg=False):
    k,q=fetch(f)
    p=[q[0]];lab=[k[0]]
    for i,(a,b) in enumerate(pairwise(q)):
        r,bad=scan_path(e,[a,b])
        if bad:
            print('corner',tag,i,flush=True)
            r=bypass(e,a,b,verbose=dbg)
            if not r:return
            print('bypass',len(r),flush=True)
        p.extend(r[1:]);lab+=['']*(len(r)-2)+[k[i+1]]
    assert [s for s in lab if s]==k
    print('arranged',tag,len(p),flush=True)
    store(Z/'stand'/(tag+'.npz'),lab,p)
    order=list(dict.fromkeys([0,len(p)-1,lab.index(k[len(k)//2]),lab.index(k[1]),lab.index(k[-2])]))
    for i in [0,2,1,3,4,5,6,7,8]:
        kw=[dict(mode=0,depth=1.3,dt=21.),*options(),dict(mode=0,dt=18.,depth=28.,spare=.47,angle=.18,bend=.2),dict(mode=1,dt=15.,depth=14.,spare=.7,angle=.18,bend=.2)][i]
        for j in order:
            try:
                ok,v=release(e,p[j],validate=False,**kw)
                if ok:
                    w=through(e,v,limit=19,grid=4)
                    if w:
                        sec,out=route_pack(Z/'cases'/(tag+'.npz'),p,lab,{j:w})
                        print('LAUNCH',tag,len(k),i,j,len(out),round(sec,2),flush=True)
                        return True
            except (AssertionError,ValueError,np.linalg.LinAlgError):continue
def main(e):
    for prefix in ['extendL0u7a1b','borderL22v26h3','borderL26v30h2','borderL33v38h2']:
        try:
            f=next((Z/'atlas').glob(prefix+'_*.npz'))
            if any((Z/'cases').glob('*_'+f.stem.split('_')[1]+'.npz')):continue
            run(e,f,'corner'+f.stem,True)
        except (ValueError,np.linalg.LinAlgError,StopIteration):traceback.print_exc()
if __name__=='__main__':main(Scene())
