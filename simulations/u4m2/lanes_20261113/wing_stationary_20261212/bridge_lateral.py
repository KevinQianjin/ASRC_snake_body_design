"""Check the feasibility of bringing a lower center exposure into a roof column.

Consider different boundaries for each upper row. Each side still uses a single
insertion point and attitude throughout its own pass.
"""
from side_transfer import *

def columns(e,pattern,first=11,second=11):
    k,p=prior(pattern)
    step=1 if first>=11 else -1
    # Verify that the canonical row order agrees with the floor numbering.
    idx=[j for j,a in enumerate(k) if int(a[-3:])%3==1]
    q=[j for j,a in enumerate(k) if int(a[-3:])%3==2]
    assert len(idx)==len(q) and idx[0]==0
    a=[[key('2'+str(d+3*i)) for i in range(21)] for d in [1,2]]
    keys=a[0][first:]+a[1][second:][::-1]
    return k,p,keys

def expand(e,start,second,pattern,mark):
    k,p,keys=columns(e,pattern,start,second)
    t=key('140')
    ix=[0,21-start-1,21-start,len(keys)-1]
    edges=[keys[j]for j in ix]
    if start==11 and second==11:
        # The warm candidate here deliberately falls outside the search
        # window. Refit it and all real target rays before considering it.
        hk,v=fetch(next((Z/'seeds').glob('xrefacross2s2m0_*')))
        w=average(e,edges,hk[:-1],v[:-1],False,1)+[v[-1]]
    else:
        extra,z=target_fit(e,t,p[0],prior('z1_140')[1][0],0,23)
        if not extra:return
        w=average(e,edges,k,p,False,1)+[extra]
    si=[0,1,3,4] if start==second==11 else [0,1,4]
    subset=[(edges+[t])[j] for j in si]
    src=prepared(e,subset,[w[j]for j in si],mark+'p','seed',31,.61)
    if not src:return
    h,v=fetch(src)
    q=average(e,edges,h[:-1],v[:-1],False,1)+v[-1:]
    f=prepared(e,edges+[t],q,mark+'c','seed',31,.49)
    if not f:return
    h,v=fetch(f)
    print('CORNERS',start,second,short(h),flush=True)
    first=21-start
    s=average(e,keys[:first],h[:2],v[:2],False,1)+average(e,keys[first:],h[2:4],v[2:4],False,1)
    g=prepared(e,keys+[t],s+v[4:],mark+'b','atlas',32,.21)
    return g and (connect_all(e,g) or cross(e,g,'extend'+g.stem))
def cover(e):
    for start,second in [(11,11),(12,11),(12,12),(13,11),(13,13),(11,12),(14,14)]:
        try:
            if expand(e,start,second,'cr11b20v3','left'+str(start)+'q'+str(second)):
                print('SINGLE SET',start,second,flush=True)
                return True
        except (ValueError,StopIteration,AssertionError,np.linalg.LinAlgError) as err:print('Exit',repr(err)[:70],flush=True)
if __name__=='__main__':cover(Scene())
