"""Shift a row boundary by one bolt without claiming credit for A1-040 twice."""
from glide_shift import *

def band(ids):return [key(str(y))for y in ids]
def any_match(seq):
    return any((Z/'cases').glob('*_'+short(seq)+'.npz'))

def options(e,ids):
    # Poses solved in the same row and on stagger-matched subsets.
    first='acrossfiberL20'
    pairs=([
        (first,'',[0,1,2,4]),('stationzig2628','',[0,1,2,3]),
        ('alignedrimxref','',[0,1,2,4]),('aligneddeepreftail166','',[0,1,2,4]),
        ('joinborderL7v12','z',[0,1,2,4]),('cornerextendL0','z',[0,2,4,5]),
        ('spanfiberR21','x',[0,1,2,4]),('joinborderR18','x',[1,2,3,4]),
        ('stationlo16t19','',[0,1,2,2]),('stationcols3436','',[0,1,2,2]),
        ('stationzig3032','z',[0,1,2,3]),
        ('alignedrefpoints1','x',[0,1,2,4])]
       if len(ids)==4 else [
        ('alignedrimxref','',[1,2,3,4,5]),('joinborderL25','',[0,1,2,3,4]),
        ('acrossfiberL25','',[0,1,2,3,4]),('joinborderR22','x',[0,1,2,3,4]),
        ('joinborderL7v12','z',[0,1,2,3,4]),('aligneddeepreftail166','',[1,2,3,4,5]),
        ('joinborderR18','x',[0,1,2,3,4]),(first,'',[1,2,3,4,4]),
        ('cornerextendL0','z',[1,2,3,4,5]),('spanfiberR21','x',[2,3,4,5,6]),
        ('wide0_15','xz',[1,2,3,4,5]),('alignedrefpoints1','x',[0,1,2,3,4])])
    goal=positions(e,ids)
    for name,dims,sub in pairs:
        try:
            k,v=prior(name)
            a=positions(e,k)*np.array([-1. if u in dims else 1. for u in 'xyz'])
            s=np.argsort(-a[:,2])[sub]
            yield name,([mirror_state(v[j],dims) for j in s],a[s],goal)
        except (StopIteration,KeyError,ValueError,IndexError,AssertionError):continue

def partition(e,ids,tag):
    first=ids[0][-2:]
    for step,mode in enumerate([1,0,2]):
        for i,(name,inputs) in enumerate(options(e,ids)):
            if any_match(ids):return True
            label='diag'+tag+first+'s'+str(step)+'m'+str(i)
            try:
                with budget(250):
                    v,angle=orient(e,*inputs,factor=[.84,1.,1.12][step])
                    print('OPEN',label,name,round(quality_test(e,ids,v),4),flush=True)
                    if fit_group(e,ids,v,label,mode):return True
            except (ValueError,StopIteration,np.linalg.LinAlgError,Cutoff,AssertionError)as err:
                print('Bail',repr(err)[:109],flush=True)
    return False

def workspace(e):
    for skip in [142,144]:
        a=band([134,136,138,skip])
        b=band([i for i in (142,144,146,148,150,152)if i!=skip])
        if partition(e,a,str(skip)+'r')and partition(e,b,str(skip)+'t'):
            print('GROUP PAIR',short(a),short(b),flush=True)
            return

if __name__=='__main__':workspace(Scene())
