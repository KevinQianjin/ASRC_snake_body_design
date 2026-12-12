"""Test exchange of one roof exposure for two or more lower positions on the same rail."""
from reassign import *
from flip_recover import cross
def anchor_seed(e,old,p,ks,flip=False,level=0,expand=False):
    if flip:p=[mirror_state(r,'z') for r in p]
    x=positions(e,old)*[1,1,(-1 if flip else 1)]
    target=positions(e,ks)
    offset=target[:-1].mean(axis=0)-x[:-1].mean(axis=0)
    offset=offset*np.r_[.46,1.,.82]
    offset+=.16*(target[-1]-x[-1]-offset)
    offset*=level
    xv=x+offset
    which=np.linalg.norm((target[:-1,None]-xv[None,:-1])*[1.7,1.,1.],axis=-1).argmin(axis=1).tolist()+[-1]
    v=[]
    for j,rid in enumerate(which):
        r=p[rid]
        v.append(plate(dict(r,root=r['root']+offset),np.clip((target[j]-xv[rid])@r['base'][:,0],-90,90) if expand else 0.))
    return v
def batch(e,plan,group='doors'):
    known=next((Z/'atlas').glob('face01_*'))
    old,q=fetch(known)
    done=set()
    for attempt,(flip,amt,expand) in enumerate([(False,1.,True),(True,.87,True),(False,0.,False),(True,0.,False),(False,.62,False),(True,.54,True)]):
        for idx,(a,b,roof) in enumerate(plan):
            if (a,b,roof) in done:continue
            k=[key(str(i))for i in range(a,b+1,2)]+[key(str(roof))]
            if any((Z/'cases').glob('*_'+short(k)+'.npz')):continue
            name=group+str(idx)+'q'+str(attempt)
            try:
                source=anchor_seed(e,old,q,k,flip,amt,expand)
                if len(k)>3:
                    # A three-target feasibility screen. Include inner and outer columns whenever possible.
                    test=[0,len(k)-2,len(k)-1]
                    if len(k)>4 and len(k)%2==0:test[1]-=1
                    subset=[k[i] for i in test]
                    f=prepared(e,subset,[source[i] for i in test],name,'seed',22,.35)
                    if not f:continue
                    h,v=fetch(f)
                    source=average(e,k[:-1],h[:-1],v[:-1],False,1)+[v[-1]]
                out=prepared(e,k,source,name,'atlas',29,.55)
                if not out:continue
                print('Joint poses',out.stem,flush=True)
                with budget(180):
                    if cross(e,out,'flip'+out.stem):
                        print('Joint success',a,b,roof,flush=True)
                        done.add((a,b,roof))
                        if ((a,b)in [(143,145),(137,141),(143,147),(143,151),(155,161)]) and roof in [230,23,212]:
                            return True
            except (ValueError,AssertionError,Cutoff,np.linalg.LinAlgError) as err:
                print('Skip',name,repr(err)[:85],flush=True)
def pairplan():
    return [(143,145,230),(137,141,230),(143,145,212),(143,145,23),(143,147,212),(155,161,230),
           (143,147,23),(143,145,221),(137,141,212),(155,161,221),(137,141,23),(143,145,29)]
if __name__=='__main__':batch(Scene(),pairplan())
