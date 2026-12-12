"""Recycle full equilibrium templates by a gravity-preserving yaw and translation. Re-fit in CAD."""
from series import *
from corridor import evaluate
def matrix(angle):
    return Rotation.from_rotvec(np.array([0.,np.deg2rad(angle),0.])).as_matrix()
def load_views(name,src='cases'):
    k,v=fetch(Z/src/(name+'.npz'))
    return [x for x in k if x],[r for x,r in zip(k,v) if x]
def tune(env,kk,prior,origins,angle=0.,order=None,shift=None,offset=None,single=False):
    R=matrix(angle)
    P=np.array([env.t[k]['center_mm'] for k in prior])@R.T
    Q=np.array([env.t[k]['center_mm'] for k in kk])
    if shift is None:shift=Q.mean(axis=0)-P.mean(axis=0)
    if offset is not None:shift+=offset
    if order is None:
        order=np.linalg.norm(Q[:,None]-P[None]-shift,axis=2).argmin(axis=1)
    def move(r):return dict(r,base=R@r['base'],root=R@r['root']+shift)
    return [move(origins[j]) for j in order]
def from_reference(env,kk,name,angle=0.,src='cases',**kw):
    prior,origins=load_views(name,src)
    return tune(env,kk,prior,origins,angle,**kw)
def bottom(env,tg,variant,sz,off=0):
    p=panels()
    A=['a_15,17,19,111,113','a_143,145,147,149','b_157,159,161,163','a_113,115,117,119','a_129,131,133','a_166,168,170','a_13,14,16','a_172,174,176']
    for which in tg:
        table=p[which]
        for i in range(off,len(table)-sz+1,sz):
            kk=table[i:i+sz]
            isleft=which=='L'
            isback=(i+sz/2>len(table)/2)
            tar='L' if isleft else 'R'
            order=([2,1,4,5,3] if not isback else [0,3,4,5]) if isleft else ([0,3,4,5] if not isback else [2,1,5,6])
            name=short(kk)
            for j in order:
                code=variant+str(j)
                sample=A[j];ang=180. if ((j<5)==isleft) else 0.
                if any((Z/'trial').glob('*'+code+'_'+name+'.npz')):continue
                if not (Z/'cases'/(sample+'.npz')).exists():continue
                start=from_reference(env,kk,sample,ang)
                sol,b=group_test(env,kk,code,start=start,steps=18,spare=.12,view=.15,low=2.58,force=.07,angle=.07,regular=.12,soft=.028,stop_after=2)
                if sol:
                    evaluate(env,Z/'trial'/(code+'_'+name+'.npz'),trycount=1)
                    if (Z/'cases'/(code+'_'+name+'.npz')).exists():break
def top(env,variant):
    p=panels();T=p["T2"];opt=dict(steps=20,spare=.10,view=.16,low=2.58,force=.07,angle=.09,stop_after=2)
    for start,n in [(0,7),(14,7),(7,7),(0,5),(16,5),(5,5),(10,6),(0,10),(10,11)]:
        kk=T[start:start+n];name=short(kk)
        for j,(sample,ang) in enumerate([('a_21,24,27,210,213,216,219',180),('b_234,237,240,243,246,249,252,255,258,261',180),('a_21,24,27,210,213,216,219',0),('b_234,237,240,243,246,249,252,255,258,261',0)]):
            code=variant+str(j)
            if not (Z/'cases'/(sample+'.npz')).exists():continue
            init=from_reference(env,kk,sample,ang)
            sol,_=group_test(env,kk,code,start=init,**opt)
            if sol:
                evaluate(env,Z/'trial'/(code+'_'+name+'.npz'),trycount=2)
                if (Z/'cases'/(code+'_'+name+'.npz')).exists():break
if __name__=='__main__':
    env=Scene()
    if sys.argv[1]=='T':top(env,'t')
    else:bottom(env,sys.argv[1],*([sys.argv[2]]+list(map(int,sys.argv[3:]))))
