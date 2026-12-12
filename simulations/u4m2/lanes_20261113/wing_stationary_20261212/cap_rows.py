"""Join two parallel upper rows with one rail lock and recover the best cross-over."""
from side_groups import *
def extended(e,indices,skip=(),label='top',limit=5):
    a,b,c,d=indices
    k=panels()
    rows=[k['T0'][a:b+1],k['T1'][c:d+1][::-1]]
    ks=rows[0]+rows[1];sk=[ks[0],ks[b-a],ks[b-a+1],ks[-1]]
    templates=['v1_21,24,27,210,213,216,217,214,211,28,25,22','v0_27,210,213,216,219,222,225,226,223,220,217,214,211,28',
               'v2_27,210,213,216,219,222,225,226,223,220,217,214,211,28',
               'v0_246,249,252,255,258,261,262,259,256,253,250,247',
               'v1_246,249,252,255,258,261,262,259,256,253,250,247','v2_246,249,252,255,258,261,262,259,256,253,250,247',
               'v3_21,24,27,210,213,216,217,214,211,28,25,22','v1_222,225,228,231,234,237,240,241,238,235,232,229,226,223']
    take=[0,2,6,1,4,3,7,5] if a<8 else [3,4,5,0,1,2,6,7]
    for j in take[:limit]:
        if j in skip:continue
        try:
            dim='z' if (j in (3,4,5))==(a<8) else ''
            src=templates[j];name=label+'v'+str(j)
            init=graft(e,sk,src,dim)
            v,f=fit(e,sk,name,init,'seed',1,steps=20,strict=0,damping=.035,soft=.004,control=.005,trust=36.)
            if not v:continue
            start=average(e,rows[0],sk[:2],v[:2],False,1)+average(e,rows[1],sk[2:],v[2:],False,1)
            allv,g=fit(e,ks,name,start,'atlas',2,steps=20,strict=0,damping=.05,trust=31.)
            if not allv:continue
            with budget(21):
                if complete(e,g,mode_ids=[0,1]):return True
                for left1,right1 in [(1,1),(0,1),(1,0)]:
                    u=list(range(len(rows[0])))[::(-1 if left1 else 1)]+list(range(len(rows[0]),len(ks)))[::(-1 if right1 else 1)]
                    if complete(e,([ks[i] for i in u],[allv[i] for i in u]),mode_ids=[0],save_as='re'+str(left1)+str(right1)+g.stem):return True
        except Cutoff:print('budget',name,flush=True)
        except Exception:traceback.print_exc()
    return False
if __name__=='__main__':
    e=Scene()
    for a,b in [(0,6),(14,20),(0,10),(10,20),(0,9),(11,20),(0,7),(13,20),(6,13)]:
        extended(e,[a,b,a,b],label='cr'+str(a)+'b'+str(b),limit=6 if b-a==6 else 4)
