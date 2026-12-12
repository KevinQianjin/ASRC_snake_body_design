"""Re-fit the 29-hold combined end wall and two floor pairs with a shorter rail excursion."""
from boundary_span import *
from pursuit import resize
from corner_path import run as connect
def wall(e,source,windows=(64.,54.,46.,39.5),job=0):
    k,q=fetch(Z/'atlas'/(source+'.npz'))
    assert k[:4]==['A1-080','A1-079','A1-001','A1-002']
    for j,req in enumerate(windows):
        mark='close'+str(job)+'v'+str(j)
        def solve(ids,rows,group,tag,final=False):
            return fit(e,[k[i] for i in ids],mark+group+tag,rows,group,3,
                **dict(tight if final else tolerance,steps=25 if final else 24,
                 depth_window=req,midrange=True,depth_cost=.0003 if final else .002,prior_scale=.2,
                 control=.0006,tilt=.0012,soft=.00047,damping=.014))
        edges=[0,1,2,3,4,14,15,28]
        edgeq=resize([q[i] for i in edges],req*.99)
        v,f=solve(edges,edgeq,'seed','')
        if not v and f.exists():
            _,x=fetch(f)
            v,f=solve(edges,x,'seed','r',True)
        if not v:continue
        print('CORNER STROKE',mark,np.round([s['length'] for s in v],1),flush=True)
        fixed=average(e,k[4:15],k[4:15:10],v[4:6],False,1)+average(e,k[15:],k[15::13],v[6:],False,1)
        for i,m in enumerate(edges[4:]):fixed[m-4]=v[4+i]
        allrows=list(range(len(k)))
        sol,f=solve(allrows,v[:4]+fixed,'atlas','')
        if not sol and f.exists():
            sol,f=solve(allrows,fetch(f)[1],'atlas','r',True)
        if not sol:continue
        q=sol
        print('ALL STROKE',f.stem,round(np.ptp([s['length'] for s in sol]),3),flush=True)
        try:
            with budget(110):
                hit=wallroute(e,f.stem)
                if not hit:hit=connect(e,f,'join'+f.stem)
                if hit:print('REDUCED',f.stem,flush=True)
        except (AssertionError,ValueError,np.linalg.LinAlgError,Cutoff) as err:
            print('skip path',repr(err)[:97],flush=True)
if __name__=='__main__':
    e=Scene()
    for i,s in enumerate(['near0roundwall7v0','near0roundwall1v0','near0roundwall3v0']):
        wall(e,s,(67.,55.,45.,39.) if i==0 else (58.,48.,39.,72.),i)
