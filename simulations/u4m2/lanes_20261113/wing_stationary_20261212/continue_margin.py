"""Keep a promising nonlinear minimax solve alive while its local residual still improves."""
from first_ten import *
def longrun(e,pattern,name,batches=7):
    path=next((Z/'atlas').glob(pattern+'_*.npz'))
    k,q=fetch(path);best=1e6;old=q
    for i in range(batches):
        tag=name+'x'+str(i)
        if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
        start=time.monotonic()
        p,ok,v=solve_minimax(e,k,old,time_steps=70,init=.049 if i else .054,log=(i==0))
        print('CONTINUE',tag,int(ok),round(v,8),round(time.monotonic()-start,2),flush=True)
        report(e,k,p)
        f=Z/'atlas'/(('' if ok else 'x')+tag+'_'+short(k)+'.npz')
        store(f,k,p)
        if ok:return connect_all(e,f)
        if i and v>best-1e-6:break
        best=v;old=p
    return False
if __name__=='__main__':longrun(Scene(),*sys.argv[1:3])
