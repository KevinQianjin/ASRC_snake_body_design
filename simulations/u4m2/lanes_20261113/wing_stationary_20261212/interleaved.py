"""Exchange the two staggered lanes of the right floor row.

Connect the outer-column visit to one upper hold while the inward column
stays on one lower visit. All four columns and both terminal positions use
original CAD targets. Each spacing extension must pass the true endpoint test.
"""
from sparse_seeds import *
from cross_family import anchor_seed
from floor_banks import graft_near
def center(e,keys,code,count=10):
    patterns=['spanfiberR21','n0_143','joinborderR22','joinborderR18','n0_153','link0right9']
    if any((Z/'cases').glob('*_'+short(keys)+'.npz')):return True
    for j in range(count):
        try:
            pr=patterns[j%len(patterns)]
            angle=[0.,-4.,4.,8.,-11.][(j//len(patterns))%5]
            k=graft_near(e,keys,pr,'',angle,[.31,.82,1.,.06][j%4],0.,5.)
            q=prepared(e,keys,k,code+'v'+str(j),'atlas',27,.6)
            if q and (connect_all(e,q) or cross(e,q,'fill'+q.stem)):
                print('INNER',short(keys),flush=True)
                return True
        except (ValueError,AssertionError,StopIteration,np.linalg.LinAlgError):continue
    return False

def outer(e,roof,hi,tag,variant=0):
    hk,v=fetch(next((Z/'atlas').glob('face01_*.npz')))
    k=[key(str(n)) for n in range(143,hi+1,4)]+[key(str(roof))]
    if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
    prev=(hk,v)
    for j,last in enumerate([hi] if variant in [1,2] else range(151,hi+1,4)):
        q=[k[0],key(str(last)),k[-1]]
        px,yy=prev
        u=anchor_seed(e,px,yy,q,False,[.44,1.,.05,.9][variant],variant!=2)
        f=prepared(e,q,u,tag+'p'+str(j),'seed',33,.64)
        if not f:return False
        prev=fetch(f)
    h,w=prev
    for mode in [1,0]:
        u=average(e,k[:-1],h[:2],w[:2],False,mode)+[w[-1]]
        f=prepared(e,k,u,tag+'f'+str(mode),'atlas',31,.44)
        if f and (connect_all(e,f) or cross(e,f,'jump'+f.stem)):
            print('OUTER',short(k),flush=True)
            return True
    return False

def explore(e):
    inward=[145,149,153,157]
    # The overlapping alternatives have a different choice of last fastener.
    def lower(hi):return [key(str(z)) for z in sorted(inward+list(range(hi+4,160,4)))]
    for i,(a,b) in enumerate([(159,230),(155,230),(151,230),(159,212),(159,221),(159,23)]):
        for v in range(4):
            try:
                if outer(e,b,a,'skip'+str(i)+'u'+str(v),v):
                    if center(e,lower(a),'center'+str(a),24):return True
                    break
                if v==0 and i==0:
                    print('Column fit',center(e,lower(159),'center159',6),flush=True)
            except (ValueError,AssertionError,np.linalg.LinAlgError,StopIteration) as err:print('gap',i,v,repr(err)[:84],flush=True)
    center(e,lower(159),'center159',23)
if __name__=='__main__':explore(Scene())
