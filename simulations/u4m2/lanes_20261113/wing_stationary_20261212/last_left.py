"""Promote five- or six-position visits on the far left strip by following a known departure."""
from stitch import *
from trace_exit import transfer_exit, get_plan
def track_ref(e,f,refs,tag):
    k,q=fetch(f)
    ok=capture_chain(e,k,q,limit=20)
    if not ok:return False
    labels,p=ok
    for ref in refs:
        for side,sh in [(0,.91),(1,.15),(0,0)]:
            try:
                u=get_plan(ref,side)
                ix=sorted([0,len(p)-1,labels.index(k[len(k)//2])],key=lambda i:np.linalg.norm(points(u[0])[49]-points(p[i])[49]))
                for j in ix:
                    with budget(26):
                        print('follow',f.stem,ref,side,j,flush=True)
                        s=transfer_exit(e,p[j],ref,side=side,scale=sh,stiff=.47,spare=.38)
                        if s:
                            cost,h=route_pack(Z/'cases'/(tag+f.name),p,labels,{j:s})
                            print('SUCCESS',tag+f.stem,j,round(cost,1),flush=True)
                            return True
            except (Cutoff,ValueError,AssertionError,np.linalg.LinAlgError):continue
    return False
def steer(e,ks,ref,code,bias=.06,its=21):
    k,r=load_views(ref);B=r[0]['base'];X=np.mean([t['root'] for t in r],axis=0)
    init=crop(e,ks,k,r,0)
    c=dict(tolerance,steps=its,tilt=.012,control=.0019,soft=.0013,damping=.022,bias=(B,X,np.r_[np.full(3,bias),np.full(3,.21*bias)]),depth_window=113.,depth_cost=.001)
    for t in range(2):
        v,f=fit(e,ks,code+'v'+str(t),init,'atlas',3,**c)
        if v:
            if trycourse(e,f,cap=42,opts=(5,0,1,6),save='edge'):return True
            return False
        if not f.exists():return False
        _,init=fetch(f)
        c=dict(tight,depth_window=124.,depth_cost=.00034,steps=26)
    return False
def run(e):
    f=Z/'atlas/borderL33v38h2_168,170,172,174,176.npz'
    goal=panels()['L']
    a='joinborderL34v38h0_170,172,174,176'
    b='n0_164,166,168,170';c='a_172,174,176'
    k,q=fetch(f)
    if not any((Z/'cases').glob('*_168,170,172,174,176.npz')):
        print('exit test',f.stem)
        if trycourse(e,f,cap=50,opts=(6,1,4),save='depart'):return
        if steer(e,k,a,'continued5',.07):return
        if track_ref(e,f,[a,c,b],'follow'):return
    for i,j in [(29,34),(32,38),(33,38)]:
        ks=goal[i:j]
        if any((Z/'cases').glob('*_'+short(ks)+'.npz')):return
        for r,ref in enumerate([a,b,'swiftre1t4_160,162,164,166',c]):
            try:
                if steer(e,ks,ref,'settled'+str(i)+'s'+str(r),.021):return
            except (ValueError,AssertionError,np.linalg.LinAlgError):continue
if __name__=='__main__':run(Scene())
