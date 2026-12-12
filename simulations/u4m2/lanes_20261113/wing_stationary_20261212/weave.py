"""Cover alternating rows without requiring adjacent addresses in the same scan."""
from rigid_mount import *
def sparse_left(e):
    for xs in [[30,32,36],[28,30,32,36],[36,40,42],[32,34,38],[30,34,38],[36,40,42,44],[30,32,34,38],[32,36],[30,36],[34,38,42],[30,32,34],[38,42,44],[38,40,42,44],[26,28,30,32]]:
        ks=[key("1"+str(i)) for i in xs]
        opts=[2,3,0,1,8,4,7,6,9] if 36 in xs else [1,3,0,4,5,6,2,8]
        flag=min(xs)>=36
        span_choice(e,ks,0,opts,'zig'+''.join(map(str,xs)),flip=flag,limit=54.)
def end_group(e):
    an,aa=load_views('endee1')
    bn,bb=load_views('a_180,179')
    cut=[2,12,13,-1]
    endpoints=[an[i] for i in cut]
    at=[aa[i] for i in cut]
    k=an[:2]+bn
    target=k+endpoints
    variants=[(0,.3,26.),(1,.26,24.),(0,.15,15.),(2,.38,30.),(0,.38,21.)]
    for i,(mode,c,t) in enumerate(variants):
        try:
            p=aa[:2]+bb
            if mode==1:p=aa[:2]+aa[:2][::-1]
            if mode==2:p=bb[::-1]+bb
            if not mode:
                if i==4:p[2:]=[plate(w,45.) for w in p[2:]]
                if i!=4:p=fold(e,k,p,steps=16,blend=c,limit=t)
                else:
                    x=aa[0]['root']
                    p=aa[:2]+[plate(w,38.) for w in aa[:2][::-1]]
            opt=dict(tolerance,steps=40,depth_window=145.,depth_cost=.0008,trust=29.,damping=.032,soft=.002)
            tag='same'+str(i)
            q,f=fit(e,k,tag,p,'seed',3,**opt)
            if not q:continue
            tilt=q[0]['base']@aa[0]['base'].T
            init=[]
            for w in at:
                init.append(dict(w,base=q[0]['base'],length=q[0]['length'],root=q[0]['root']))
            s,g=fit(e,target,tag,q+init,'seed',3,**opt)
            if not s:continue
            group=k+an[2:]
            mid=s[:4]+average(e,group[4:15],endpoints[:2],s[4:6],False,1)+average(e,group[15:],endpoints[2:],s[6:],False,1)
            v,z=fit(e,group,tag,mid,'atlas',3,**dict(opt,steps=29))
            if not v:continue
            for j,pick in enumerate([[2,3,0,1],[3,2,1,0],[0,1,2,3]]):
                idx=pick+list(range(4,len(group)))
                loc=Z/'atlas'/('seq'+str(j)+tag+'.npz')
                store(loc,[group[i] for i in idx],[v[i] for i in idx])
                if trycourse(e,loc,cap=38,opts=(0,1,2)):return True
        except (ValueError,AssertionError,np.linalg.LinAlgError) as exc:print('end issue',repr(exc)[:95])
def targeted(e):
    for xs in [[30,32,36],[36,40,42],[34,36,38],[38,40,42],[30,32,34,36],[30,32,34,36,38]]:
        k=[key("1"+str(v)) for v in xs]
        labels='cols'+''.join(map(str,xs))
        opts=[(2,18,8),(4,24,-5),(8,12,15),(3,9,0),(2,14,-10),(0,15,-14),(1,6,5),(6,-19,-14),(9,-20,8)]
        span_choice(e,k,0,opts,labels,limit=75.,flip=min(xs)>=36)
if __name__=='__main__':
    e=Scene()
    for name in sys.argv[1:]:globals()[name](e)
