"""Fit the last two staggered lower tracks jointly after a three-panel exchange.

The starting poses here use a fixed-depth trial or a plan that omitted the
second staggered target. Give every exposure its own feed coordinate and solve
the shared axis again before attempting to connect the sequence.
"""
from lane_transfer import *

def full_tail(e):
    k=[key(str(i))for i in list(range(159,178,2))+[178]]
    for j,pat in enumerate(['xright0_159','xright2_159','points4s0','xrspan0_157','refshift3v11']):
        if any((Z/'cases').glob('*_'+short(k)+'.npz')):return
        files=sorted((Z/'atlas').glob(pat+'*.npz'))
        if not files:continue
        h,y=fetch(files[0])
        for m in ([0,1,2] if j==2 else [0]):
            try:
                start=average(e,k,h,y,False,m)
                if j==2 and m==0:start[1]=y[h.index(key('165'))]
                label='jointend'+str(j)+'v'+str(m)
                with budget(360):
                    path=prepared(e,k,start,label,'atlas',37,.48)
                    if not path:
                        print("Unsolved",label,flush=True)
                        continue
                    print("Complete poses",path.name,flush=True)
                    if connect_all(e,path) or cross(e,path,'around'+path.stem):
                        print("Tail complete",path.name,flush=True)
                        return
            except (AssertionError,Cutoff,ValueError,np.linalg.LinAlgError) as err:
                print('Skip',j,m,repr(err)[:92],flush=True)
if __name__=='__main__':full_tail(Scene())
