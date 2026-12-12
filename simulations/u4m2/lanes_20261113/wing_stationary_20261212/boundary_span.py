"""Try moves that change a boundary between contiguous passes. A useful change may span three neighboring passes."""
from slew import *
def proposal(e,group,lo,hi,templates,identifier,window=120.,rot=0.,shorten=False,strict=False,old=False):
    code=identifier+group+str(lo)+'v'+str(hi)
    targets=panels()[group][lo:hi]
    for i,prefix in enumerate(templates):
        try:
            label=code+'h'+str(i)
            mirror=prefix.startswith('~')
            name=prefix.lstrip('~')
            path=max((Z/'cases').glob(name+'*.npz'),key=lambda f:len(f.name),default=None)
            if not path:continue
            before,orig=load_views(path.stem)
            init=crop(e,targets,before,orig,1. if i%2==0 else 0.,rot,[.78,.24,1.,.73][i%4],mirror)
            if strict:
                X=np.mean([r['root'] for r in init],axis=0)
                init=[dict(r,root=X,length=1020.) for r in init]
            rest=dict(depth_window=0. if strict else window,depth_cost=.00064,steps=23,trust=33.,tilt=.0025,soft=.001,control=.0013,damping=.016,hard=2.14)
            aidx=[0,len(targets)-1]
            sk=[targets[i] for i in aidx]
            pre=[init[i] for i in aidx]
            if shorten or i>=2:
                q,f=fit(e,sk,label,pre,'seed',3,**dict(tolerance,**rest))
                if not q and f.exists():
                    k,v=fetch(f)
                    val=merit(cov(e,k,v,np.r_[LIM],0.,0.,4.,2.,False),v,np.r_[LIM],2.5)
                    if val>.28:continue
                    q,f=fit(e,k,label+'r',v,'seed',3,**dict(tight,depth_window=rest['depth_window'],depth_cost=.00022,steps=25))
                if not q:continue
                init=average(e,targets,sk,q,False,1)
            q,f=fit(e,targets,label,init,'atlas',3,**dict(tolerance,**rest))
            if not q and f.exists():
                k,v=fetch(f)
                val=merit(cov(e,k,v,np.r_[LIM],0.,0.,4.,2.,False),v,np.r_[LIM],2.5)
                if val>.28:continue
                q,f=fit(e,k,label+'r',v,'atlas',3,**dict(tight,depth_window=rest['depth_window'],depth_cost=.00022,steps=27))
                if not q and f.exists():describe(e,targets,fetch(f)[1])
            if q:
                print('CANDIDATE',f.stem,round(np.ptp([r['length'] for r in q]),2),flush=True)
                if trycourse(e,f,cap=39,opts=(0,5,3,2),save='join'):return True
        except (AssertionError,ValueError,np.linalg.LinAlgError) as err:print('drop',label,repr(err)[:58],flush=True)
    return False
def left(e):
    A='stationlo6t11';B='link0ll10';C='stationzig262830';D='stationlo13t17';E='g1_128';V='stationlo16t19';G='stationcols3840'
    F='pulln2';L='link0ll6';M='swiftre4t4';N='n0_164';O='stationlo21t25';P='swiftre0t3';Q='a_172';R='k2_150';Y='z1_140'
    for a,b,templates in [
        (11,16,[C,B,D,E,A,'~'+M,'~'+R]),(10,16,[B,C,E,A,'~'+N]),(6,12,[A,L,B,F,'~'+N]),
        (0,7,[F,A,L,'~'+N,'~'+M]),(19,22,[G,Y,P,O,'~'+E,'~'+D]),(22,26,[O,P,R,M,'~'+C]),
        (26,30,[M,R,O,'~'+B]),(30,34,[N,M,Q,'~'+L]),
        (19,23,[G,Y,P,O,'~'+V]),(23,27,[O,P,R,M,'~'+E]),
        (31,35,[M,N,Q,'~'+L]),(34,38,[N,Q,'~'+F,'~'+L]),
        (25,29,[M,R,O,'~'+A,'~'+B]),(29,33,[M,N,'~'+L,'~'+A]),(33,38,[N,Q,M,'~'+F,'~'+A]),
        (7,12,[A,L,F,B,'~'+N]),(7,13,[A,L,B,F,'~'+M]),(11,15,[C,B,D,E]),
        (15,19,[V,C,D,E]),(12,16,[C,E,B]),(6,12,['~'+O,'~'+M,'~'+N]),
        (24,28,[O,R,M,'~'+A]),(27,32,[M,N,'~'+A,'~'+B]),
        (0,8,[F,L,'~'+N,'~'+M]),(8,12,[A,B,L]),(25,30,[M,R,'~'+A])]:
        if any((Z/'cases').glob('*_'+short(panels()['L'][a:b])+'.npz')):continue
        print('TRY L',a,b,flush=True)
        proposal(e,'L',a,b,templates,'border',shorten=b-a>5)
def right(e):
    A='rspan0_15,';B='link0right7_125';C='link0rpcv';D='n0_143,145';E='n0_153,155';F='link0right9';G='wide1_163';H='rspan0_141';I='rspan0_125';J='wide0_15,'
    for a,b,templates in [
        (17,23,[H,C,D,E,'~'+B]),(10,17,[B,I,C,A,'~'+E]),
        (16,22,[C,D,H,B,'~'+D,'~'+I]),(22,29,[F,E,D,G,'~'+A]),(18,23,[H,D,C,E,'~'+B]),
        (0,11,[A,J,B,'~'+G]),(11,18,[B,C,I,A,'~'+E]),(10,18,[B,I,C,'~'+D,'~'+F]),
        (0,12,[A,J,'~'+G]), (12,18,[B,C,I,'~'+E]),(12,19,[B,C,I,'~'+D]),
        (19,26,[D,E,F,G,'~'+B]), (26,38,[G,F,E,'~'+J]),
        (0,10,[J,A]),(9,17,[B,I,A,'~'+F]),(17,24,[H,D,C,F]),(24,30,[F,E,G,D]),
        (18,24,[D,C,H,E,'~'+B]),(11,17,[B,I,A,'~'+F]),(23,30,[F,G,E,'~'+A])]:
        if any((Z/'cases').glob('*_'+short(panels()['R'][a:b])+'.npz')):continue
        print('TRY R',a,b,flush=True)
        proposal(e,'R',a,b,templates,'border',shorten=b-a>6)
if __name__=='__main__':
    e=Scene()
    for s in sys.argv[1:]:globals()[s](e)
