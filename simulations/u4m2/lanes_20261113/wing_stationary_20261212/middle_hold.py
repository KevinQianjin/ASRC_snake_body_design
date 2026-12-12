"""Insert the missing intermediate A1-040 view into a solved stagger."""
from shift_boundary import *
from feature_switch import join
def work(e):
    source=next((Z/'atlas').glob('splitxzig384244s0s0_*'))
    k,q=fetch(source)
    h=targets([138,140,142,144])
    assert k==h[:1]+h[2:]
    at=1
    def row(r):return [q[0],r,*q[1:]]
    samples=[q[2],q[1],q[0]]
    try:
        a,b=prior('stationcols384042')
        samples.append(place(b[a.index(h[1])],q[0]['base'],q[0]['root'],q[0]['length'],b[a.index(h[1])]['length']-b[0]['length']))
    except (ValueError,KeyError,IndexError,AssertionError):pass
    for alpha in [.55,.33,.75]:
        try:
            samples.append(interior(q[0],q[1],alpha))
        except (ValueError,AssertionError):continue
    for i,seed0 in enumerate(samples):
        try:
            with budget(240):
                label='inside140a'+str(i)
                if any((Z/'cases').glob('*_'+short(h)+'.npz')):return
                print('MIDDLE',label,flush=True)
                if fit(e,h,label,row(seed0),rounds=35):return True
                f=next((Z/'atlas').glob('x'+label+'_*.npz'),None)
                if f:
                    _,p=fetch(f)
                    for j in [1,0,3]:
                        x=switch(e,h,p,[(j,-1,0)],label+'v'+str(j))
                        if x and accept(e,h,x,label+'t'+str(j)):return True
        except (ValueError,KeyError,AssertionError,Cutoff,np.linalg.LinAlgError)as err:print('SKIP',repr(err)[:111],flush=True)
if __name__=='__main__':
    from gate_checks import interior
    work(Scene())
