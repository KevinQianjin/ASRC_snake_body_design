from bottom_span import *
def belt(env):
    work=[(19,7),(26,7),(25,7),(0,8),(8,8),(0,10),(9,7),(12,5),(17,3),(30,8),(29,9),(0,7),(7,7),(14,5),(12,6),(13,5),(15,4),(18,3),(17,4),(0,9),(10,6),(12,7)]
    for i,m in work:
        try:
            k=version(env,'R',i,m)
            seek_span(env,k,tries=2 if m<=7 else 1,tag='rspan',damping=.035)
        except Exception:traceback.print_exc()
def cross(env):
    for i,m in [(0,10),(5,8),(12,6),(19,8),(24,8),(29,9),(22,10),(0,12)]:
        ks=version(env,'R',i,m)
        for j in [0,-1]:
            p=loaded()[ks[j]]
            sol,f=fit(env,[ks[0],ks[-1]],'wide'+str(j+1),p,prec=1,steps=27,trust=25.)
            if sol:
                kk=[ks[u] for u in (0,1,-2,-1)]
                start=fill(env,[ks[0],ks[-1]],sol,kk)
                q,g=fit(env,kk,'wide'+str(j+1),start,prec=2,steps=19)
                if q:
                    b=fill(env,kk,q,ks)
                    v,w=fit(env,ks,'wide'+str(j+1),b,'atlas',prec=2,steps=20,strict=0)
                    if v and route_or_reorder(env,w,ks,v):break
if __name__=="__main__":
    e=Scene()
    for x in sys.argv[1:]:globals()[x](e)
