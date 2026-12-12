"""Diagnose unresolved arms with actual standoffs and individual active constraints."""
from lip_guard import *
from guards import box
def info(e,k,q):
    data=cov(e,k,q,np.array(LIM),0.,0.,4.,1.,False)
    out=[]
    l=lip(e,k,0,.0)
    for i,(t,r,(u,A,h,w,m))in enumerate(zip(k,q,data)):
        v=frame(u.P)
        source=u.P[49]+(aw.GRID*np.r_[0.,e.g.probe.span]+aw.FRONT)@v.T
        hit,ids=e.w.first_hit(source,source+70.*v[:,0])
        hit[ids<0]=70.
        rim=l(u,t)[1]
        cap=min(min(r['tension'])-2.5,26.-max(r['tension']))
        fs=np.r_[cap,m,min(h),rim.min(initial=5.),28.-max(hit)]
        out.append(dict(id=t,spares=fs,axis=v[:,0],narrow=int(np.argmax(hit)),distances=hit.copy(),
           offset=r['length']-q[0]['length'],peak=r['bend'][-2:],rot=np.degrees(Rotation.from_matrix(v).as_rotvec())))
    return out
def diagnose(e,ids,limit=3):
    trials=[]
    for f in (Z/'atlas').glob('*_'+ids+'.npz'):
        k,q=fetch(f)
        values=info(e,k,q)
        loss=-min(r['spares'].min()for r in values)
        trials.append((loss,f.name.split('_')[0],values,q[0]))
    trials.sort(key=lambda u:u[:2])
    print('CANDIDATES',ids,len(trials))
    for loss,n,v,x in trials[:limit]:
        print('BEST',n,round(loss,6),np.round(x['base'][:,0],3),'roll',np.round(x['base'][:,1],3),np.round(x['root'],1))
        for r in v:
            print(r['id'],np.round(r['spares'],4),'beam',r['narrow'],np.round(r['axis'],3),'L',round(r['offset'],1))
if __name__=='__main__':
    e=Scene()
    for i in sys.argv[1:]:diagnose(e,i,1)
