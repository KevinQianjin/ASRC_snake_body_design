"""Continue a pair of upper cut locations from the multipliers of the six-pose fit."""
from roof_recut import *
def slice_pair(e):
    x,r=fetch(next((Z/'seeds').glob('xrhs13s11x0_*.npz')))
    u,w=fetch(next((Z/'seeds').glob('lhs13s11x0_*.npz')))
    firsts=[]
    for i in range(14,18):
        for phase in [True,False]:
            if not phase and i>=16 and len(firsts) and not firsts[-1]:continue
            tag=('rearbias' if phase else 'frontbias')+str(i)
            h=(x if phase else u).copy()
            h[0 if phase else 1]=panels()['T0'][i if phase else i-1]
            seed=r if phase else w
            old=(x if phase else u)
            old0=0 if phase else 1
            shift=positions(e,[old[old0]])[0]-positions(e,[h[old0]])[0]
            ta=e.t[h[old0]]['owner']*5
            view=SimpleNamespace(centers=e.w.centers.copy(),tri=e.w.tri,normals=e.w.normals,first_hit=e.w.first_hit)
            view.centers[ta:ta+5]+=.52*shift
            e.seed_window=view
            try:
                cfg=dict(tight,depth_window=535.,midrange=True,soft=.00034,control=.00044,tilt=.0005,damping=.011,prior_scale=.017,steps=12,depth_cost=.00009)
                cfg.pop('strict',None)
                p,init,err=optimize(e,h,seed,**cfg)
            finally:del e.seed_window
            y=near(e,h,p or init,tag)
            if not phase:firsts.append(y is not None)
            best=fetch(next((Z/'seeds').glob(('*'if not y else '')+tag+'_*.npz')))[1]
            if phase:r=best;x=h
            else:w=best;u=h
            if phase and y:
                print('POTENTIAL',tag,flush=True)
        if y and (Z/'seeds'/('rearbias'+str(i)+'_'+short(x)+'.npz')).exists():
            print('SUPPORT PAIR',i,flush=True)
            return
        if not y and i>=15:return
if __name__=='__main__':slice_pair(Scene())
