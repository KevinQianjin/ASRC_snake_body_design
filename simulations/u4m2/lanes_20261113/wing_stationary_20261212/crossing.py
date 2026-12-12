"""Scan interior steering without changing the activation frame."""
from spanfit import *
from corridor import *

def show_link(e,a,b,steps=8):
    for t in np.linspace(0,1,steps+1):
        try:
            r=interpolate(a,b,t);p=points(r);K=compact([r])
            print('mid',round(t,2),'b',K.round(1),'p',p[49].round(1),'front',p[54:].mean(axis=0).round(1),'minz',round(p[50:,2].min(),1),'gap',distances(e.G,p).round(2),flush=True)
        except Exception as x:print(x)
def easiest(e,ks,v,jobs):
    for i,j in jobs:
        start=time.perf_counter()
        print('test',ks[i],ks[j],round(link_time(v[i],v[j]),2),flush=True)
        h=link(e,v[i],v[j],grid=4,bank=[9],spare=.94,maxlevel=7)
        if h:
            print('hit',len(h),round(time.perf_counter()-start,2),flush=True)
            return i,j,h
    return None
def wall(e,f):
    ks,v=fetch(f)
    show_link(e,v[1],v[11])
    show_link(e,v[9],v[-1])
    from itertools import product
    way=sorted(product(range(11),range(11,25)),key=lambda w:link_time(v[w[0]],v[w[1]]))
    tests=[(0,11),(10,24),(9,23),(5,17),(3,13),(8,20)]+way[:8]
    print('search')
    pick=easiest(e,ks,v,tests)
    if pick is None:return
    i,j,pickup=pick
    def walk(a,b):
        return list(range(a,b+1)) if b>a else list(range(a,b-1,-1))
    a=walk((0 if i>5 else 10),i);b=walk(j,(24 if j<18 else 11))
    if len(a)!=11:
        a=walk(a[0],10-a[0])+walk(10-a[0],i)[1:]
    if len(b)!=14:
        b=walk(j,35-b[-1])+walk(35-b[-1],b[-1])[1:]
    p=[];labels=[];visited=set()
    for n in a+b:
        if not p:p=[v[n]]
        else:
            h=pickup if n==j and n not in visited else link(e,p[-1],v[n],grid=4,bank=[15],maxlevel=6)
            if not h:print('walk not connected',n);return
            p+=h[1:]
            labels+=['']*(len(h)-2)
        labels.append(ks[n] if n not in visited else '')
        visited.add(n)
    assert len(visited)==25
    print('joined',f.stem,len(p),duration(p))
    complete(e,f,scan=(labels,p),save_as='one'+f.stem,allviews=True,mode_ids=[0,1])
if __name__=="__main__":
    e=Scene()
    for f in sorted((Z/'atlas').glob('end*_31,*.npz')):
        if len(fetch(f)[0])==25:wall(e,f)
