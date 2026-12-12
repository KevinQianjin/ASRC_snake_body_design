"""Count gains in complete linear runs or pairs of neighboring runs."""
import json,sys,os
from pathlib import Path
def panels_for(z):
    x=json.loads((z/'centers.json').read_text())
    return dict(L=[k for k,p in x.items() if k.startswith('A1') and p[0]<-140],
                R=[k for k,p in x.items() if k.startswith('A1') and p[0]>140],
                T2=['A2-%03d'%i for i in range(3,64,3)])
def graph(seq,sets):
    def ends(ks):
        d=[0]
        while d[-1]<len(ks):
            i=d[-1]
            d.append(max(j for j in range(i+1,len(ks)+1) if any(set(ks[i:j])<=y for y in sets)))
        return d
    l=ends(seq);r=[len(seq)-i for i in ends(seq[::-1])][::-1]
    assert len(l)==len(r)
    one=list(zip(l,r[2:]))
    double=[]
    for a,b in zip(l,r[3:]):
        for m in range(a+2,b-1):
            u=(a,m);v=(m,b)
            if any(u[0]<=j and u[1]>=k or v[0]<=j and v[1]>=k for j,k in one):continue
            double.append((a,m,b))
    return l,r,one,double
if __name__=='__main__':
    import numpy as np
    z=Path(os.environ['Z'])
    opt=sys.argv[1] if len(sys.argv)>1 else None
    if opt:sets=[set(v['keys'])for v in json.loads((z/opt/'catalogue.json').read_text()).values()]
    else:sets=[set(str(k)for k in np.load(v)['keys'] if k)for v in (z/'cases').glob('*.npz')]
    for a,k in panels_for(z).items():
        l,r,one,double=graph(k,sets)
        print(a,l,r)
        print('one',one)
        print('two',double)
