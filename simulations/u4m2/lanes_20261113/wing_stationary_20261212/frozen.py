"""Project new rail solutions to the more restrictive fixed-root mode and solve again."""
from narrow import *
from reduce_stroke import lock
def redo(e,k,q,name):
    print('LOCK TEST',name,short(k),round(np.ptp([r['length'] for r in q]),4),flush=True)
    v,f=fit(e,k,name+'a',lock(q),'atlas',3,**dict(tolerance,steps=25))
    if not v and f.exists():
        _,w=fetch(f)
        val=merit(cov(e,k,w,np.r_[LIM],0.,0.,3.,2.,False),w,np.r_[LIM],2.5)
        if val>.3:return False
        v,f=fit(e,k,name+'b',w,'atlas',3,**dict(tight,steps=31))
    if v:
        print('FROZEN',f.stem,flush=True)
        if trycourse(e,f,cap=54,opts=(0,5,3,2,1,6),save='reset'):return True
        if strong(e,f,'reset',modes=(1,6),cap_s=10):return True
    return False
def run(e):
    idx=[
    ('stationup0t7',[(0,7),(0,5),(0,4)]),
    ('rangeskyT20u8',[(0,7),(0,6),(0,4)]),
    ('stationlo16t19',[(0,3),(1,3)]),('stationcols3436',[(0,3),(1,3)]),('rangeextendL17u19',[(0,2)]),
    ('stationup17t21',[(0,2),(1,3),(1,4),(0,4)]),
    ('stitch0up12t18',[(1,6),(3,6),(4,6)]),
    ('stationup16t19',[(1,3),(0,3)]),
    ('cornerextendL0u7',[(0,7)]),('stationzig262830',[(0,4)]),('joinborderL7v12',[(0,5)]),('stationlo6t11',[(0,5)]),
    ('joinborderL25v29',[(0,4)]),('joinborderL25v30',[(0,5)]),('rangeextendL30u34',[(0,4)]),('stationlo21t25',[(0,4)]),
    ('cornerborderL33v38',[(0,5),(1,5)]),('joinborderL34v38',[(0,4)]),('stationlo13t17',[(0,4)]),
    ('stationup18t21',[(0,3),(0,2)]),('stationcols384042',[(0,3)]),('joinborderR22v29',[(0,7)]),
    ('outer0near0roundwall7',[(0,4)]),('wallnear0roundwall1',[(0,4)])]
    for i,(ref,sets) in enumerate(idx):
        for f in sorted((Z/'axial/cases').glob(ref+'*.npz'))[:1]:
            y,w=fetch(f);ids=[j for j,s in enumerate(y) if s];ks=[y[j] for j in ids];q=[w[j] for j in ids]
            for j,(a,b) in enumerate(sets):
                if any((Z/'cases').glob('*_'+short(ks[a:b])+'.npz')):continue
                try:redo(e,ks[a:b],q[a:b],'ix'+str(i)+'n'+str(j))
                except Exception:traceback.print_exc()
if __name__=='__main__':
    assert os.getenv('ASRC_FEED_BETWEEN','0')=='0'
    run(Scene())
