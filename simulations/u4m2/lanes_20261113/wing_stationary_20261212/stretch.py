"""Search alternative headings and tighten nearly admissible scan spans."""
from tighten import *
def reset(e,kk,sol,st,weight=1.,angle=0.,stretch=0.,roll=0.):
    # Use the pre-existing gravity-preserving yaw about a height-adjusted centroid.
    idx=np.array([0,len(st)-1])
    if stretch==1:idx=idx[::-1]
    if stretch==2:idx=np.array([0,0])
    if stretch==3:idx=np.array([len(st)-1]*2)
    a=matrix(angle)
    pts=positions(e,sol)
    center=positions(e,kk).mean(axis=0)
    c=pts[idx].mean(axis=0)
    h=center-a@c
    return [dict(st[i],root=a@st[i]['root']+h,base=a@st[i]['base']) for i in idx]
def pair(e,kk,src,tag,angles,mirror='',trial='cases',opt=0,order=0,full=None):
    k0,v=load_views(src,trial)
    if mirror:
        v=[mirror_state(r,mirror) for r in v]
        x=positions(e,k0)*np.r_[1.,1.,-1.]
        delta=positions(e,kk).mean(axis=0)-x.mean(axis=0)
        v=[reroot(q,delta) for q in v[::-1]]
        shift=positions(e,k0).mean(axis=0)-positions(e,kk).mean(axis=0)
        v=[reroot(q,shift) for q in v]
    small=[kk[0],kk[-1]]
    for i,angle in enumerate(angles):
        label=tag+'k'+str(i)
        init=reset(e,kk,k0,v,angle=angle,stretch=order)
        p=dict(tolerance,steps=22,trust=24.,tilt=.0095,soft=.002,damping=.025,control=.0025,hard=1.8)
        if opt:p.update(dict(low=2.525,force=.021,angle=.018,spare=.015,view=.019))
        try:
            sol,f=fit(e,small,label,init,'seed',3,**p)
            if not sol:continue
            if len(kk)>2:
                start=average(e,kk,small,sol,False,1)
                sol,f=fit(e,kk,label,start,'atlas',3,**p)
            if sol and paths(e,f,perms(len(kk)),modes=(0,2,1),retry_rot=False):return True
        except Exception:traceback.print_exc()
    return False
def top_windows(e):
    p=panels()['T2']
    names0=['link0w0v0_29,212,215,218,221','e0_26,29','e5_260,263','tr2v1_245,248,251','s_23','d_221,224,227,230','h0_233,236,239,242','h0_212,215,218','s_254']
    for a,n,js in [(0,2,[0,2,1,3,4,7,5]),(17,2,[0,2,3,6,8,1,4,5]),(14,4,[0,3,7,6]),(18,3,[3,2,0,6]),(16,3,[3,0,6]),(1,5,[0,7,1]),(14,5,[0,3,6]),(5,5,[0,7,5]),(10,5,[0,6,5]),(4,6,[0,5]),(8,6,[0,6]),(0,3,[0,2,7])]:
        for j in js:
            k=p[a:a+n];flip=(a<10)!=(j in [0,1,4,5,7])
            if pair(e,k,names0[j],'tp'+str(j),[0.,8.,-9.,18.,-18.],'z' if flip else '',opt=0):break
if __name__=="__main__":top_windows(Scene())
