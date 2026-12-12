"""Try absorbing upper-panel edge targets into the existing end-wall, roof or floor visit.

Every candidate is reconstructed under one exact mount, unlimited by an artificial
short scan span. Initial tests with few target IDs cannot establish coverage.
"""
from pivot import *
from wrap_wall import place
def prior(prefix):
    return load_views(max((Z/'cases').glob(prefix+'*.npz'),key=lambda a:len(a.name)).stem)
def compatible(p,R):
    # Gravity is re-solved; choose a half-turn at initialization only.
    mats=[p,mirror_state(p,'x'),mirror_state(p,'z'),mirror_state(p,'xz')]
    return min(mats,key=lambda x:np.linalg.norm(x['base']-R))
def make_joint(e,k,p,h,q,u,strategy=0,initroll=0.):
    # Blend the frame, then project both roots to one inclined axis.
    a=p[0]['base'];b=q[0]['base']
    v=Rotation.from_matrix(b@a.T).as_rotvec()
    A=Rotation.from_rotvec(u*v).as_matrix()@a
    if initroll:A=A@Rotation.from_rotvec(np.r_[np.radians(initroll),0.,0.]).as_matrix()
    d=A[:,0]
    c=np.mean([r['root']for r in p],axis=0)
    f=np.mean([r['root']for r in q],axis=0)
    x=(1.-u)*c+u*f
    if strategy==1:x+=.34*410.*((1.-u)*a[:,0]+u*b[:,0]-d)
    acc=[]
    for j,r in enumerate(p+q):
        t=(r['root']-x)@d
        if strategy==2:
            t=(r['root']-(c if j<len(p) else f))@d
        if strategy==3:
            # Rotate both groups around the tip to favor the original distance.
            t=(r['root']+r['base']@r['nodes'][-1]-A@r['nodes'][-1]-x)@d
        acc.append(place(r,A,x,864.,t))
    return acc
def challenge(e,a1,a2,tags,variants,scope,headfirst=False):
    ka,pa=prior(a1);kb,pb=prior(a2)
    data=dict(zip(kb,pb))
    if any(k not in data for k in tags):return False
    b=[data[t]for t in tags]
    if scope=='wall':edges=[[0,14],[0,4,14,15],[0,1,2,3,4,14,15,28]]
    elif scope=='roof':edges=[[0,len(ka)//2-1],[0,len(ka)//2-1,len(ka)//2,-1]]
    else:edges=[[0,len(pa)-1]]
    opts=dict(tight,depth_window=480.,midrange=True,trust=41.,depth_cost=.00009,damping=.019,prior_scale=.1,steps=27)
    for j,(u,mode,rot) in enumerate(variants):
        label='cross'+str(round(u*100))+scope+tags[0][-3:]+a1.split('_')[0][:9]+'v'+str(j)
        try:
            for i,idx in enumerate(edges+[list(range(len(pa)))]):
                k=[ka[x] for x in idx];g=[pa[x] for x in idx]
                active=[tags[-1]] if i==0 else tags
                if not i:
                    v=make_joint(e,k,g,active,[b[-1]],u,mode,rot)
                else:
                    v=average(e,k,l,sol[:len(l)],False,1)+average(e,active,h,sol[len(l):],False,1)
                allk=k+active
                sol,f=fit(e,allk,label,v,'atlas' if i==len(edges) else 'seed',3,**opts)
                if not sol:
                    if not f.exists():break
                    row=fetch(f)[1]
                    z=quality_test(e,allk,row)
                    if z>.36:break
                    row,ok,slack=refine(e,allk,row,steps=21)
                    if not ok:break
                    sol=row;f=f.with_name('real'+f.name)
                    store(f,allk,sol)
                l=k;h=active
                print('EDGE-PAIR',scope,short(k),active,'shaft',round(np.ptp([r['length'] for r in sol]),1),flush=True)
            else:
                if connect_all(e,f):return True
        except (ValueError,AssertionError,np.linalg.LinAlgError,IndexError) as err:print('drop',label,repr(err)[:86],flush=True)
    return False
def run(e):
    A=panels()['T2']
    tests=[('wallclose2v3','stationup17t21',A[19:],'wall'),
        ('cr0b10v1','joinroof1T20v9',A[:1],'roof'),('cr11b20v3','stationup17t21',A[-1:],'roof'),
        ('cr0b10v1','rangeskyT29u16',A[9:10],'roof'),
        ('link0rpcv1','rangeskyT29u16',A[9:10],'floor'),
        ('n0_143,145,147,149,151','rangeskyT29u16',A[9:10],'floor')]
    for initial in [[(.48,0,0.),(.22,3,0.),(.75,1,0.)],[(.4,2,0.),(.25,0,-22.),(.58,0,22.)]]:
        for a,b,t,s in tests:
            if challenge(e,a,b,t,initial,s):return True
if __name__=='__main__':run(Scene())
