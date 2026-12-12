"""Fill a gap in one of the floor visits when two outer-row holds move upstairs."""
from reassign import *
from floor_banks import graft_near
def fill_gap(e,targets,templates,code,start,end):
    k=[key(str(t)) for t in targets]
    if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
    for i in range(start,end):
        t=templates[i%len(templates)];v=i//len(templates)
        spec,mirror=t.split(':') if ':' in t else (t,'')
        try:
            a,u,delta,near=[(0.,.6,0.,4.5),(0.,1.,0.,1.),(0.,0.,0.,3.),(7.,.54,18.,2.2),(-7.,.4,-15.,.2),(14.,1.,8.,1.),(-11.,1.,-9.,.1)][v%7]
            p=graft_near(e,k,spec,mirror,a,u,delta,near)
            m=code+'v'+str(i)
            if v in (1,4,5):
                z=sorted(set([0,len(k)-1,len(k)//2]))
                sub=[k[j] for j in z]
                f=prepared(e,sub,[p[j] for j in z],m,'seed',21,.18)
                if not f:continue
                p=average(e,k,*fetch(f),False,1)
            sol=prepared(e,k,p,m,'atlas',26,.26)
            if not sol:continue
            print('GAP',targets,m,flush=True)
            if connect_all(e,sol):return True
        except (ValueError,AssertionError,np.linalg.LinAlgError,StopIteration) as err:print('drop',m,repr(err)[:66],flush=True)
def explore(e):
    a='link0rpcv1';b='rspan0_141,';c='joinborderR18';d='spanfiberR21';j='joinborderR22';r='rspan0_129';f='n0_143,';g='n0_153,'
    trials=[([137,139,141,145],[a,b,c,c+':z',r,'stationcols384042:x']),
         ([145,149,151,153,155,157,159,161],[d,j,'link0right9',f,g]),
         ([145,149,151,153,155,157,159],[d,j,'link0right9',f,g]),
         ([161,163,165,167,169,171,173,175,177,178],['wide1_163','link0right3_163','rspan0_15,:z','wide0_15,:z'])]
    for v in range(7):
        for i,(k,templates) in enumerate(trials):
            n=len(templates)
            if fill_gap(e,k,templates,'shift'+str(i),v*n,(v+1)*n):
                if i<2:return
                if any((Z/'cases').glob('*_'+','.join(str(j)for j in trials[5-i][0])+'.npz')):return
def move_hold(e):
    hk,v=fetch(next((Z/'seeds').glob('refalt30s2vc143p145_*.npz')))
    for t in [0,1,2]:
        growth=[0.,.19,.44,.65,.82,.92,1.]
        k=[hk[0],key('145'),hk[1],hk[2]]
        if t==0:q=[v[0],v[0],v[1],v[2]]
        if t==1:q=[v[0],v[1],v[1],v[2]]
        if t==2:q=average(e,k,hk,v,False,1)
        ix=e.t[k[1]]['owner']
        y=np.array(e.t[k[1]]['center_mm'])
        x=np.array(e.t[hk[min(t,1)]]['center_mm']) if t!=2 else .5*sum(positions(e,k)[[0,2]])
        try:
            for n,b in enumerate(growth[1:]):
                if b==1.:
                    f=prepared(e,k,q,'steer'+str(t),'atlas',26,.46)
                    if f and connect_all(e,f):return True
                else:
                    e.seed_window=SimpleNamespace(centers=e.w.centers.copy(),tri=e.w.tri,normals=e.w.normals,first_hit=e.w.first_hit)
                    e.seed_window.centers[ix*5:ix*5+5]+=(1.-b)*(x-y)
                    par=dict(tight,depth_window=450.,midrange=True,steps=14,depth_cost=.00008,prior_scale=.08,trust=22.,damping=.018)
                    par.pop('strict',None)
                    try:
                        _,q,g=optimize(e,k,q,**par)
                    finally:del e.seed_window
                    print('EXTEND',t,b,g,flush=True)
                    if g>7.:break
        except (AssertionError,ValueError,np.linalg.LinAlgError) as err:print('exit',t,repr(err)[:66],flush=True)
if __name__=='__main__':
    e=Scene()
    for name in sys.argv[1:]:globals()[name](e)
