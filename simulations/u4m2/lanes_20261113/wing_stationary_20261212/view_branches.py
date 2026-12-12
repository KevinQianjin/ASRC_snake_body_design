"""Seed different instrument headings before restoring the unmodified acceptance gates."""
from left_reach import *
def prefer(keys,u,v,component,weight=.75):
    i,j=component
    values=dict(zip(keys,np.linspace(u,v,len(keys))))
    def guidance(l,k):
        F=frame(l.P);df=frame(l.J)
        x=np.r_[F[i,j]-values[k]]*78.
        a=df[i,j][None]*78.
        return np.vstack([a,-a]),np.r_[x,-x]+.2,np.r_[weight,weight]
    return guidance
def directed(e,ks,start,u,v,component=(2,0),steps=13,w=.75):
    e.discovery_bias=prefer(ks,u,v,component,w)
    try:
        _,ini,score=optimize(e,ks,start,steps=steps,low=2.52,force=.022,angle=.021,spare=.01,view=.012,
             trust=27.,control=.003,damping=.035,soft=.002,tilt=.009,stop=9)
    finally:e.discovery_bias=None
    return ini,score
def force_branch(e,allks,sources,params,tag,angles=(2,0),tune=True):
    slim=[allks[0],allks[-1]]
    for index,(s,u,v) in enumerate(params):
        name=tag+str(index)
        try:
            src=sources[s]
            if src.startswith('A'):q=loaded()[src]
            else:
                dim='z' if src.startswith('z:') else ''
                if dim:src=src[2:]
                if src.startswith('/'):q=fetch(Z/(src[1:]+'.npz'))[1]
                else:q=graft(e,slim,src,dim)
            warm,val=directed(e,slim,q,u,v,angles)
            print('proposal',name,round(val,3),flush=True)
            opts=dict(tolerance,steps=27,trust=30.,low=2.506,force=.005,spare=.002,angle=.003,view=.003,damping=.019)
            if len(allks)>2:
                sol,f=fit(e,slim,name,warm,'seed',3,**opts)
                if not sol:continue
                start=average(e,allks,slim,sol,False,1)
            else:start=warm
            ans,f=fit(e,allks,name,start,'atlas',3,**opts)
            if ans and strong(e,f,'adv',modes=(0,2,1),cap_s=8):return True
        except (ValueError,AssertionError,np.linalg.LinAlgError) as ex:print('abort',repr(ex)[:100])
    return False
def upper(e):
    keys=panels()['T2']
    src=['s_254','e5_260,263','z:link0tp0k2_23,26','z:link0w0v0_29,212,215,218,221','tr2v1_245,248,251','h0_233,236,239,242','z:e0_26,29','z:d_221,224,227,230']
    pars=[(2,.13,-.13),(5,.2,.05),(3,.06,-.16),(4,.15,-.11),(2,-.02,-.21),(0,-.31,-.49),(1,-.45,-.55),(6,.21,.19),(4,.29,.12),(2,.25,.08),(1,-.25,-.24),(4,-.04,-.23),(3,-.15,-.4),(0,.26,.12),(2,.48,.44),(4,-.48,-.51)]
    for i,j in [(17,19),(14,18),(16,18),(12,17),(13,17),(15,18),(7,13),(4,10)]:
        prefix='az'+str(i)+'q'+str(j)+'s'
        g=keys[i:j]
        if len(g)>2:
            trials=[(s,x,y) for s,x,y in [(4,.14,-.11),(3,.16,-.13),(4,.23,-.13),(2,.21,-.12),(7,.16,-.08),(6,.13,-.13),(3,.25,-.18),(0,-.19,-.43)]]
        else:trials=pars
        if force_branch(e,g,src,trials,prefix):
            if i==17:break
def floor(e):
    keys=panels()['L']
    src=['r0_134,138','z0_134,136','z1_140,142','z:k1_144,146','s_136','z:s_136','k1_144,146','s_138']
    for a,b in [(16,19),(18,21),(17,19),(18,20)]:
        sg=1 if a<18 else -1
        want=[(j,sg*x,sg*y) for j,x,y in [(0,.54,.42),(1,.47,.41),(4,.52,.4),(5,.41,.32),(3,.5,.36),(2,.48,.38),(6,.4,.29),(7,.37,.23),(2,.54,.48)]]
        force_branch(e,keys[a:b],src,want,'bl'+str(a)+'q'+str(b)+'s')
if __name__=='__main__':
    e=Scene()
    for name in sys.argv[1:]:globals()[name](e)
