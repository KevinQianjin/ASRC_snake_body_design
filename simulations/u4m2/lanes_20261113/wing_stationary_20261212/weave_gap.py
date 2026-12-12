"""Transfer one alternating hold from the short inboard group to a neighbour.

Search the combined row boundaries jointly. Track lower-panel visits
and diagnostic subsets by target labels rather than relying on a filename.
"""
from shift_boundary import *
from beam_branches import search as strike
def corner(e):
    h=targets([138,142,144])
    ok=lambda: any((Z/'cases').glob('*_'+short(h)+'.npz'))
    candidates=['xzig384244s0','xalt18d21s0','xzig384244s6','xalt18d21s1']
    for name in candidates:
        if ok():return True
        f=next((Z/'atlas').glob(name+'_*.npz'),None)
        if not f:continue
        k,q=fetch(f)
        if k!=h:continue
        if solve_group(e,k,q,'split'+name,[(0,.015,.66),(1,.004,.27)]):return True
    for i,name in enumerate(candidates[:2]):
        if ok():return True
        for j in [0,2,1]:
            try:
                if strike(e,name,[j],'firstzig'+str(i)+'i'+str(j)):return True
            except (ValueError,StopIteration,KeyError,np.linalg.LinAlgError):pass
    return False

def match(e,k,style):
    if any((Z/'cases').glob('*_'+short(k)+'.npz')):return True
    trials=[]
    # Vary the choice of end row and its parity.
    for j,(source,dims)in enumerate([
        ('aligneddeepspot10',''),('acrossfiberL25',''),('cornerextendL0',''),('acrossfiberL20','z'),
        ('alignedrimxref','z'),('alignedrimxref',''),('aligneddeepreftail166',''),('joinborderL7v12',''),
        ('spanfiberR21','x'),('wide0_15','x'),('stationlo13t17',''),('joinborderR22','xz')]):
        try:
            with budget(220):
                a,b=prior(source)
                if len(a)<len(k):
                    # Repeat the posture from the same stagger when extrapolating.
                    need=len(k)-len(a)
                    if need>2:continue
                    ind=list(range(len(a)))+list(range(len(a)-2,len(a)-2+need))
                    q,v=project_from(e,k,style,source,ind,dims)
                else:q,v=orient(e,*window(e,source,dims,k))
                name=style+'p'+str(j)
                if fit(e,k,name,q,rounds=33):return True
                f=next((Z/'atlas').glob('x'+name+'_*.npz'),None)
                if f:
                    _,y=fetch(f)
                    trials.append((quality_test(e,k,y),name,y))
        except (AssertionError,Cutoff,ValueError,KeyError,np.linalg.LinAlgError,StopIteration,IndexError)as err:print('SKIP',repr(err)[:89],flush=True)
    for j,(_,name,q)in enumerate(sorted(trials,key=lambda a:a[0])[:3]):
        for i,ids in enumerate(([0,-1],[0],[-1],[1],[-2])):
            try:
                with budget(200):
                    if strike(e,'x'+name,ids,'edge'+name+'i'+str(i)):return True
            except (AssertionError,Cutoff,ValueError,KeyError,np.linalg.LinAlgError,StopIteration,IndexError)as err:print('SKIP',repr(err)[:89],flush=True)
    return False

def run(e):
    try:
        with budget(750):corner(e)
    except (ValueError,Cutoff,AssertionError):pass
    for ks in ([126,128,130,132,134,136],[116,118,120,122,124,126],[128,130,132,134,136]):
        k=targets(ks)
        if match(e,k,'wider'+str(ks[0])):
            print('NEW COVER',short(k),flush=True)
            if ks[0]==126:return
if __name__=='__main__':run(Scene())
