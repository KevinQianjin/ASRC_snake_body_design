"""Restore the two upper visits after a successful shared-fixture pressure test."""
from range_support import *
def complete(e,tool,name,version):
    h,v=fetch(next((Z/'seeds').glob(name+'_*.npz')))
    rear=len(h)>4
    x=panels()
    i=x['T0'].index(h[0])if rear else x['T0'].index(h[1])+1
    j=x['T1'].index(h[3])if rear else x['T1'].index(h[2])+1
    a=x['T0'][i:]if rear else x['T0'][:i]
    b=x['T1'][j:][::-1]if rear else x['T1'][:j][::-1]
    k=a+b+h[4:]
    assert [a[0],a[-1],b[0],b[-1]]==h[:4]
    if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
    if not all(check_static(e,r,t)for t,r in zip(h,v)):
        print('REJECTED anchor',name,flush=True);return
    q=average(e,a,h[:2],v[:2],False,version)+average(e,b,h[2:4],v[2:4],False,version)+v[4:]
    tag='complete'+name+str(version)
    f=prepared(e,k,q,tag,'atlas',34,.58)
    if not f:
        try:
            seed=next((Z/'atlas').glob('x*'+tag+'_*.npz'));_,rows=fetch(seed)
            trial=find_face(e,tool,tag,k,rows) if quality_test(e,k,rows)<1.33 else None
            if not trial:return
            f=Z/'atlas'/('ready'+tag+'_'+short(k)+'.npz')
            store(f,k,trial)
        except StopIteration:return
    if connect_all(e,f)or cross(e,f,'turnface'+f.stem):
        print('FULL SET',tag,short(k),flush=True)
        return True

def work(srcs):
    e=Scene()
    tool=Features(e)
    for name in srcs:
        for i in [1,0]:
            try:
                with budget(800):
                    if complete(e,tool,name,i):break
            except (ValueError,Cutoff,AssertionError,IndexError,KeyError,StopIteration,np.linalg.LinAlgError)as ex:print('FAILED',name,repr(ex)[:95],flush=True)
if __name__=='__main__':work(sys.argv[1:])
