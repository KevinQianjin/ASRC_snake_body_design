"""Follow the fixed-winch gravity branch when adding the floor pair to the end-wall pass."""
from expand_rail import *
def place(r,b,center,length0=0,feed=0):
    # A gravity update must not silently leave the old force solution at a new attitude.
    w=Rotation.from_matrix(b@r['base'].T).as_rotvec()
    for n in (1,4,16):
        try:
            v=r
            for i in range(n):
                B=Rotation.from_rotvec(w*((i+1)/n)).as_matrix()@r['base']
                sol=correction(v['z'],v['tension'],B,iterations=20,eps=2e-11,winch=r['rest'])
                v=state(sol,center+feed*b[:,0],length0+feed)
            return dict(v,base=b)
        except (ValueError,np.linalg.LinAlgError):
            if n==16:raise
def ends(e):
    g0,h0=load_views('endee1')
    g,h=fetch(Z/'seeds/same2_11,12,180,179.npz')
    sub=[2,12,13,-1]
    t0,t1=h0[0],h[0]
    k=g+g0[2:]
    sk=g+[g0[j] for j in sub]
    for i,(u,offset,oldcorner) in enumerate([(1,0,False),(.55,0,False),(.26,0,True),(.85,25,False),(.45,17,True),(1,-28,True),(.1,-10,True),(.85,-48,False)]):
        try:
            B=Rotation.from_rotvec(u*Rotation.from_matrix(t1['base']@t0['base'].T).as_rotvec()).as_matrix()@t0['base']
            center=(1-u)*t0['root']+u*t1['root']
            start=[place(v,B,center,950.,v['length']-t1['length']) for v in h]
            if oldcorner:start[:2]=[place(v,B,center,950.) for v in h0[:2]]
            start+=[place(h0[j],B,center,950.,offset) for j in sub]
            opt=dict(tolerance,steps=38,depth_window=163.,depth_cost=.00055,trust=32.,damping=.022,soft=.0012,tilt=.003,control=.001)
            label='roundwall'+str(i)
            q,f=fit(e,sk,label,start,'seed',3,**opt)
            if not q:
                if not f.exists():continue
                _,v=fetch(f)
                q,f=fit(e,sk,label+'r',v,'seed',3,**dict(tight,steps=30,depth_window=163.,depth_cost=.0002))
                if not q:continue
            print('EDGE',f.stem,'depth spread',np.ptp([r['length'] for r in q]),flush=True)
            for variant in range(3):
                if variant==0:
                    w=average(e,k[4:15],sk[4:6],q[4:6],False,1)+average(e,k[15:],sk[6:],q[6:],False,1)
                elif variant==1:
                    w=[place(v,q[4]['base'],q[4]['root'],q[4]['length']) for v in h0[2:]]
                else:
                    w=average(e,k[4:],sk[4:],q[4:],False,1)
                for j,x in enumerate(sub):w[(x%len(h0))-2]=q[j+4]
                sol,f=fit(e,k,label+'v'+str(variant),q[:4]+w,'atlas',3,**dict(opt,steps=21))
                if sol:
                    print('WALL',f.stem,flush=True)
                    if do_course(e,k,sol,label+'v'+str(variant)):return
                    break
        except (ValueError,AssertionError,np.linalg.LinAlgError) as exc:
            print('skip',i,repr(exc)[:95],flush=True)
def do_course(e,k,sol,label):
    for j,pick in enumerate([[2,3,0,1],[3,2,1,0],[0,1,2,3],[1,0,3,2]]):
        ix=pick+list(range(4,len(sol)))
        f=Z/'atlas'/('near'+str(j)+label+'.npz')
        store(f,[k[a] for a in ix],[sol[a] for a in ix])
        if trycourse(e,f,cap=65,opts=(0,1,3,5),save='wrap'):return True
if __name__=='__main__':ends(Scene())
