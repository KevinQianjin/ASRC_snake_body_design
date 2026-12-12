"""Test sparse subsets with interleaved lateral positions on the lower panel."""
from reassign import *
from floor_banks import graft_near
from flip_recover import cross
def reinforce(e,keys,vectors,abbr,support):
    target=[keys[i]for i in support]
    sample=[vectors[i] for i in support]
    f=prepared(e,target,sample,abbr,'seed',26,.51)
    if not f:return False
    k,q=fetch(f)
    print('Anchor set',abbr,short(k),flush=True)
    for i in (0,1):
        p=average(e,keys,k,q,False,i)
        f=prepared(e,keys,p,abbr+'d'+str(i),'atlas',30,.33)
        if not f:continue
        print('Available',f.stem,flush=True)
        if connect_all(e,f) or cross(e,f,'accept'+f.stem):return True
    return False
def block(e,g,lo,hi,patterns,title,stop=30):
    k=panels()[g][lo:hi]
    n=len(k)
    start=time.monotonic()
    for j in range(stop):
        if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
        try:
            source=patterns[j%len(patterns)]
            px,dim=source.split(':') if ':'in source else(source,'')
            i=j//len(patterns)
            angle,frac,delta,near=[(.0,.35,0.,3.), (0.,.91,0.,.8),(2.1,.26,-3.,4.),(-5.9,.47,14.,0.),(7.4,.27,-6.,2.),(-12.,.79,0.,.1),(14.,.67,25.,.8),(0.,0.,0.,4.)][i%8]
            p=graft_near(e,k,px,dim,angle,frac,delta,near)
            sub=[[0,n-1],[0,n-2,n-1],[0,1,n-1],[0,1,n-2,n-1]][i%4]
            if reinforce(e,k,p,title+'q'+str(j),sub):return True
        except (ValueError,AssertionError,StopIteration,np.linalg.LinAlgError) as err:
            print('Gap',title,j,str(err)[:79],flush=True)
    print('Search time',round(time.monotonic()-start,1),flush=True)
def go(e):
    jobs=[('L',25,32,['acrossfiberL25v31','aligneddeepreftail166','joinborderL25v30','swiftre4t4','rspan0_155,:x'],'stair'),
          ('L',19,22,['stationcols384042','acrossfiberL20v25','stationlo16t19:z','link0rpcv1:xz'],'near144'),
          ('L',22,26,['acrossfiberL20v25','cornerborderL22'],'over152')]
    for job in jobs:
        if block(e,*job):
            print('Completed',job[:3],flush=True)
            if job[2]==32:return
            break
    block(e,'L',26,32,['acrossfiberL25v31','joinborderL25v30','swiftre4t4','n0_153:x','aligneddeepreftail166'],'split164',24)
if __name__=='__main__':go(Scene())
