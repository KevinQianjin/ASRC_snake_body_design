"""Target the count-sensitive gaps between long lower-skin clusters."""
from stretch import *
from contextlib import contextmanager
import signal
class Cutoff(Exception):pass
@contextmanager
def budget(seconds=14):
    def fail(signum,frame):raise Cutoff()
    prev=signal.signal(signal.SIGALRM,fail)
    signal.alarm(seconds)
    try:yield
    finally:signal.alarm(0);signal.signal(signal.SIGALRM,prev)
def reach(e,kk,start,label,right=True,multiple=True,opt=0,limit=12):
    slim=[kk[0],kk[-1]]
    init=start if isinstance(start,(str,dict)) else [start[0],start[-1]]
    param=dict(tolerance,steps=18,soft=.0015,damping=.033,control=.002,tilt=.007)
    if opt==1:param.update(spare=.021,view=.027,angle=.023,force=.02,low=2.52)
    kind='seed' if len(kk)>2 else 'atlas'
    sol,f=fit(e,slim,label,init,kind,3,**param)
    if not sol:return False
    if len(kk)>2:
        q=fill(e,slim,sol,kk)
        sol,f=fit(e,kk,label,q,'atlas',3,**param)
        if not sol:return False
    try:
        with budget(limit):
            if paths(e,f,perms(len(kk)),modes=(0,1,2) if right else (1,0),retry_rot=False):return True
    except Cutoff:print("exit budget",f.stem,flush=True)
    return False
def arrange(e,panel,start,num,jobs,label=None,angs=(0.,-12.,11.),indices=None):
    right=panel=='R'
    p=panels()[panel];kk=p[start:start+num] if indices is None else [p[i] for i in indices]
    if any((Z/'cases').glob('*_'+short(kk)+'.npz')):return True
    for a,ang in enumerate(angs):
        for j,src in enumerate(jobs):
            try:
                if isinstance(src,str) and src in kk:
                    v=seed(loaded()[src])
                    st=reset(e,kk,[src],[v],angle=ang)
                else:
                    if isinstance(src,str):label1=src;dim=''
                    else:label1,dim=src
                    z=graft(e,kk,label1,dim)
                    st=reset(e,kk,kk,z,angle=ang)
                name=label+'v%dq%d'%(j,a)
                if reach(e,kk,st,name,right,True,0 if a or j else 1):return True
            except Exception:traceback.print_exc()
    return False
def improve_R(e):
    p=panels()['R']
    front='rspan0_125,127,129,131,133,135'
    mid='rspan0_129,131,133,135,137'
    c='rspan0_141,143,145'
    left='n0_143,145,147,149,151,153'
    last='link0right9_151,153,155,157,159,161,163,165'
    if arrange(e,'R',18,5,[c,left,p[18],p[22],(mid,'z')],'rt',angs=(0.,7.,-12.,16.)):return
    if arrange(e,'R',10,7,[mid,front,p[10],p[16],(left,'z')],'rft',angs=(0.,-9.,9.)):return
    if arrange(e,'R',18,4,[c,left,p[18],p[21]],'rtt',angs=(0.,8.,-10.)):
        if arrange(e,'R',22,7,[left,last,p[28],p[22]],'rpp',angs=(0.,8.,-10.)):return
    if arrange(e,'R',16,3,[c,mid,p[16],p[18]],'rpc',angs=(0.,9.,-11.)):return
def improve_L(e):
    p=panels()['L']
    front='pulln1_13,14,16,18,110,112'
    four='n3_110,112,114,116'
    center='z0_134,136'
    mid='g1_128,130,132'
    c='z1_140,142';last='g0_158,160,162'
    test=[(6,4,[four,front]),(10,4,[four,mid]),(18,3,[c,'k1_144,146']),(17,3,[c,'k1_144,146']),(15,3,[center,mid]),(21,4,['k0_146,148,150',last]),(25,4,[last,'k0_152,154,156']),(29,5,[last,(front,'z')]),(33,5,[('pulln2_13,14,16,18,110,112','z'),(four,'z')]),(6,5,[front,four]),(11,4,[four,mid]),(14,3,[mid,center]),(19,3,[c,'k1_144,146']),(22,4,[last,'k0_152,154,156']),(26,4,[last,(four,'z')]),(30,4,[(four,'z'),last]),(34,4,[(four,'z'),(front,'z')])]
    for i,n,js in test:
        arrange(e,'L',i,n,[p[i+n-1],p[i]]+js,'ll'+str(i)+'n'+str(n),angs=(0.,8.,-8.))
if __name__=='__main__':
    e=Scene()
    for op in sys.argv[1:]:globals()['improve_'+op](e)
