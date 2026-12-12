"""Test reach on a fixed rail, with an optional internal axial actuator between stationary holds."""
from narrow import *
from coanchor import fold
def presets(e,x):
    if x==2:
        return ['s_254','s_257','e5_260,263','tr2v1_245,248,251','solmx1p_242,245,248,251','z:link0tp0k2_23,26','z:link0w0v0_29,212,215,218,221','h0_233,236,239,242','z:e0_26,29','advaz7q13s0_224,227,230,233,236,239']
    if x==0:
        return ['g1_128,130,132','r0_134,138','s_136','z0_134,136','z:z1_140,142','link0ll10n4v2q2_122,124,126,128','s_138','link0ll6n4v2q2_114,116,118,120','z:k1_144,146','z:swiftre0t3_144,146,148','pulln2_13,14,16,18,110,112']
    return ['link0right7_125,127,129,131,133,135','link0rpcv1q0_137,139,141','rspan0_15,17,19,111,113,115,117,119,121,123','z:n0_143,145,147,149,151','z:n0_153,155,157,159,161','z:wide1_163,165,167,169,171,173,175,177,178','rspan0_129,131,133,135,137']
def initial(e,k,a,flip=0,dx=0,y0=0):
    dim='z' if a.startswith('z:') else ''
    if dim:a=a[2:]
    if flip:dim='' if dim else 'z'
    r=graft(e,k,a,dim)
    if y0:r=yaw(e,r,y0)
    if dx:r=[plate(p,t) for p,t in zip(r,np.linspace(-dx*.5,dx*.5,len(r)))]
    return r
def span_choice(e,k,cat,seq,mark,limit=70.,flip=0,small=False,shortcut=0):
    options=presets(e,cat)
    for i,run in enumerate(seq):
        j,ad,y0=run if isinstance(run,tuple) else (run,0,0)
        try:
            qs=[k[0],k[-1]] if small else k
            a=initial(e,qs,options[j],flip,ad,y0)
            kwargs=dict(tolerance,depth_window=limit,depth_cost=.001,tilt=.003,control=.001,damping=.024,soft=.00115,
                        steps=27,trust=34.)
            tag=mark+'s'+str(i)
            q,f=fit(e,qs,tag,a,'seed' if small else 'atlas',3,**kwargs)
            if not q:
                if not f.exists():continue
                t,st=fetch(f)
                val=merit(cov(e,t,st,np.r_[LIM],0,0,3.,2.,False),st,np.r_[LIM],2.5)
                if val>.084:continue
                q,f=fit(e,t,tag+'b',st,'seed' if small else 'atlas',3,**dict(tight,depth_window=limit,depth_cost=.0003,steps=22))
            if not q:continue
            if small:
                init=average(e,k,qs,q,False,1)
                q,f=fit(e,k,tag,init,'atlas',3,**kwargs)
                if not q:continue
            print('STATION',f.stem,'spread',round(np.ptp([a['length'] for a in q]),2),flush=True)
            if trycourse(e,f,cap=18+shortcut,opts=(0,2,3,1),save='station'):return True
        except (AssertionError,ValueError,np.linalg.LinAlgError) as err:
            print('miss',mark,i,str(err)[:50],flush=True)
    return False
def upper(e):
    p=panels()['T2']
    for i,j in [(17,19),(18,21),(13,18),(0,7),(16,19),(14,18),(17,21),(12,18),(0,6)]:
        order=[0,2,3,5,6,4,1,8,7,9] if i>=16 else [4,3,9,6,2,0,7,5,8]
        seq=order+[(2,33,0),(3,23,12),(6,-20,-12),(0,-26,-6)]
        span_choice(e,p[i:j],2,seq,'up'+str(i)+'t'+str(j),flip=i==0,small=j-i>=5)
def low(e):
    p=panels()['L']
    for a,b in [(16,19),(14,18),(18,21),(13,17),(21,25),(21,26),(0,8),(6,11),(27,32),(30,36),(10,15),(24,29),(19,23),(33,38)]:
        flip=a>=18
        seq=[0,1,2,3,4,5,8,7,6] if (13<=a<=18) else [5,7,8,0,10,4,1,9]
        if a<12:seq=[10,7,5,0,8,4]
        span_choice(e,p[a:b],0,seq,'lo'+str(a)+'t'+str(b),flip=flip,small=b-a>4)
def side(e):
    p=panels()['R']
    for a,b in [(16,23),(16,22),(0,12),(17,23),(10,18),(15,21),(19,26),(26,38)]:
        seq=[3,1,0,4,5,2,6] if a>=10 else [2,5,0,4,1,3]
        for flip in ([True,False] if a>=16 else [False,True]):
            span_choice(e,p[a:b],1,seq,'rside'+str(a)+'t'+str(b)+'f'+str(int(flip)),flip=flip,small=True)
if __name__=='__main__':
    assert os.getenv('ASRC_FEED_BETWEEN')=='1'
    e=Scene()
    for s in sys.argv[1:]:globals()[s](e)
