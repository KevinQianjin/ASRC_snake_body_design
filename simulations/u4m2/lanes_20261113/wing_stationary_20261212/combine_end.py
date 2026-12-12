"""Try to join the lower end and the two end-wall columns at a single mount."""
from interchange import *
def extend_env(e):
    p=panels()
    corners=p['B'][:2]
    other=p['B'][2:]
    rows=p['W'][::-1]+p['E']
    for j in [3,1,0,2]:
        if j in (1,3):
            k,v=fetch(next((Z/'atlas').glob('end%d_31,*325,*.npz'%j)))
            P=dict(zip(k,v))
            z=interior(P[rows[0]],P[rows[-1]],.57)
        else:
            z=seed(loaded()[corners[j//2]])
        edge=[rows[0],rows[10],rows[11],rows[-1]]
        kk=corners+edge
        init=[z,z]+[P[a] for a in edge] if j in (1,3) else z
        code='ee'+str(j)
        sol,f=fit(e,kk,code,init,'seed',2,strict=0,trust=31.,steps=30)
        if not sol:continue
        whole=corners+rows
        start=sol[:2]+average(e,rows[:11],edge[:2],sol[2:4],False,1)+average(e,rows[11:],edge[2:],sol[4:],False,1)
        allsol,g=fit(e,whole,code,start,'atlas',2,strict=0,steps=21)
        if allsol:
            for a in [0,1]:
                for b in [False,True]:
                    seq=[a,1-a]+(list(range(2,27))[::-1] if b else list(range(2,27)))
                    if complete(e,([whole[i] for i in seq],[allsol[i] for i in seq]),mode_ids=[0,1],save_as='end'+code,allviews=True):
                        return True
    for j,k in enumerate(corners+other):
        sol,f=fit(e,corners+other,'corners%d'%j,k,'atlas',2,strict=0,steps=30,trust=36.)
        if sol and complete(e,f,mode_ids=[0,1],allviews=True):return True
if __name__=='__main__':extend_env(Scene())
