"""Check complementary roof sectors when a lower screen moves into the other sector."""
from bridge_lateral import *
def build(e,first,second,pr,j):
    kt,p=prior(pr)
    T=[panels()['T0'],panels()['T1']]
    k=T[0][:first]+T[1][:second][::-1]
    name='fore'+str(first)+'q'+str(second)+'s'+str(j)
    if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
    selected=[0,first-1,first,len(k)-1]
    sub=[k[i]for i in selected]
    if pr.startswith('cr0'):
        q=average(e,sub,kt,p,False,j%2)
        if j>0:
            shift=(positions(e,sub)-positions(e,kt)[[0,len(kt)//2-1,len(kt)//2,-1]]).mean(axis=0)
            q=[dict(r,root=r['root']+shift)for r in q]
    else:
        # Mirror the opposite end for a separate family of starting points.
        kn=kt[:len(kt)//2][::-1]+kt[len(kt)//2:][::-1]
        v=p[:len(kt)//2][::-1]+p[len(kt)//2:][::-1]
        q=[mirror_state(v[i],'z')for i in (0,len(kt)//2-1,len(kt)//2,-1)]
        x=positions(e,kn)[[0,len(kt)//2-1,len(kt)//2,-1]]*[1,1,-1]
        center=(positions(e,sub)-x).mean(axis=0)
        q=[dict(r,root=r['root']+center)for r in q]
    f=prepared(e,sub,q,name+'c','seed',36,.8)
    if not f:return False
    hh,v=fetch(f)
    print('FRONT EDGE',name,round(np.ptp([r['length']for r in v]),1),flush=True)
    for mode in [1,0]:
        start=average(e,k[:first],hh[:2],v[:2],False,mode)+average(e,k[first:],hh[2:],v[2:],False,mode)
        out=prepared(e,k,start,name+'f'+str(mode),'atlas',39,.45)
        if not out:continue
        print('FRONT HOLDS',name,out.stem,flush=True)
        if connect_all(e,out) or cross(e,out,'visit'+out.stem):
            print('FRONT SOLVED',first,second,flush=True)
            return True
def fill(e):
    for j,src in enumerate(['cr0b10v1','cr11b20v3','cr0b9v1','cr0b10v1','cr13b20v3']):
        for f,b in [(12,11),(12,12),(12,10),(13,11)]:
            try:
                if build(e,f,b,src,j):return
            except (AssertionError,ValueError,StopIteration,np.linalg.LinAlgError,KeyError) as err:traceback.print_exc()
if __name__=='__main__':fill(Scene())
