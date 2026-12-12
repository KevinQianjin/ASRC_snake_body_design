"""Apply a bounded axial trim only to captures that remain close to a constraint."""
from recenter_holds import *
def improve(plan,src,dest,allow=True):
    e=Scene()
    out=Z/dest;out.mkdir(exist_ok=True)
    accepted=0
    margins=[]
    for tag,ids in read(Z/(plan+'.json')).items():
        file=suggested_keys(tag,ids)+'.npz'
        labels,a=fetch(Z/'trim'/file)
        h,b=fetch(Z/src/file)
        assert labels==h
        for j,k in enumerate(labels):
            if not k:continue
            old=b[j]
            best=score(e,k,old)
            original=score(e,k,a[j])
            if best<.10001:
                row,_,value=refine_target(e,k,a[j],goal=.117,feed=allow,steps=12,slew=.50)
                if value>best+.000075 and max(abs(row['rest']-a[j]['rest']))<.5001:
                    best=value
                    b[j]=row
                    accepted+=1
            if best<.011:
                v=distances(e.G,points(b[j]))
                print('LOW',k,round(original,6),round(best,6),np.round(v,5),flush=True)
            margins.append(best)
        store(out/file,h,b)
        print('ADJUST',tag,len(margins),accepted,[int(np.sum(np.array(margins)>=a))for a in [.001,.01,.05,.1]],flush=True)
    assert len(margins)==168
if __name__=='__main__':improve(*sys.argv[1:4])
