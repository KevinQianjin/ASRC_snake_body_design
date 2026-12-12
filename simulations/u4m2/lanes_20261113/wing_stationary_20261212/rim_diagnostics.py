"""Report the contact active sets on the staggered lower row during search."""
from probe_metric import *
def views(e,r,k):
    u=points(r)
    o=frame(u)
    x=o[:,0]
    s=u[49]+(aw.GRID*np.r_[0.,e.g.probe.span]+aw.FRONT)@o.T
    hit,ids=e.w.first_hit(s,s+70.*x)
    n=(18.5-s[:,1])/x[1]
    a=e.w.centers[5*e.t[k]['owner']:5*e.t[k]['owner']+5]
    off=(a-u[49])@o
    view=e.g.probe.effective-np.abs(off[:,1:])
    dist=spine(e.G,u[:50],38.4)[:,0]
    print(k,'act',np.argmin(dist),round(min(dist)-37.,2),'max standoff',round(max(hit),3),'offset',np.round(view.min(axis=0),2),'axis',x.round(2),'extent',np.round(off[:,0].min()-aw.LENS_PLANE_MM,1))
    floor={v:np.asarray(t['center_mm'])for v,t in e.t.items()if v.startswith('A1') and abs(t['center_mm'][1]-23.5)<1.e-5}
    for i in np.where(n>25.)[0]:
        p=s[i]+(21.5-s[i,1])/x[1]*x
        v,d=min(((v,np.linalg.norm((p-b)[::2]))for v,b in floor.items()),key=lambda y:y[1])
        print('  beam',i,'d',round(hit[i],3),'plane',round(n[i],3),'fastener',v,round(d,3),'actual face Y',round(s[i,1]+hit[i]*x[1],3))
if __name__=='__main__':
    e=Scene()
    for tag in sys.argv[1:]:
        f=next((Z/('seeds'if tag.endswith('p')else 'atlas')).glob(tag+'_*.npz'))
        k,q=fetch(f)
        print('PROFILE',tag)
        for r,t in zip(q,k):views(e,r,t)
