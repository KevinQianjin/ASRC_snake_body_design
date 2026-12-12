"""Reassign the sole downward hold in the two-row upper visit before fixing the row cuts."""
from under_roof import *
from shift_boundary import targets

def upper(e,lower,mode,first=12,second=11):
    tag=f'upperto{lower}a{first}b{second}v{mode}'
    src,base=prior('extendleft12q11')
    col=panels()
    left=col['T0'][first:];right=col['T1'][second:][::-1]
    main=left+right
    t=targets([lower])[0]
    if any((Z/'cases').glob('*_'+short(main+[t])+'.npz')):return True
    few=[left[0],left[-1],right[0],right[-1],t]
    positions0=average(e,few[:2],src[:9],base[:9],False,mode%2)+average(e,few[2:4],src[9:-1],base[9:-1],False,mode%2)+base[-1:]
    # Keep the known near and far corners of both rows active at the same time.
    # Avoid a two-row solution with the opposite rear corner still unobserved.
    q=positions0
    if mode==2:
        k,r=fetch(next((Z/'seeds').glob('cover142x12y11b0h_*')))
        for i,u in enumerate(few):
            if i==2:
                q[i]=place(q[i],r[0]['base'],r[0]['root'],r[0]['length'],base[9]['length']-base[0]['length'])
            elif u in k:q[i]=r[k.index(u)]
            else:q[i]=r[-1]if lower in [142,144]else r[-2]
    e.discovery_bias=lip(e,[t],0,.018,.86)
    try:
        a=5*e.t[t]['owner']
        offset=positions(e,[src[-1]])[0]-positions(e,[t])[0]
        for w in ([.22,.45,.69,.87,1.] if mode==1 else [1.]):
            if w!=1.:
                view=SimpleNamespace(centers=e.w.centers.copy(),normals=e.w.normals,tri=e.w.tri,first_hit=e.w.first_hit)
                view.centers[a:a+5]+=(1.-w)*offset
                e.seed_window=view
            try:
                args=dict(tight,damping=.012,trust=28.,depth_window=480.,control=.00061,depth_cost=.00007,midrange=True,
                    soft=.00049,tilt=.00083,prior_scale=.021,steps=16 if w<1. else 28)
                args.pop('strict',None)
                p,q,v=optimize(e,few,q,**args)
                if p:q=p
            finally:
                if hasattr(e,'seed_window'):del e.seed_window
            print("AIM",tag,w,round(v,5),flush=True)
            if v>8. and w<1.:return
        z,ok,s=refine(e,few,q,steps=36,spread=520.,safety=.49,slow=.0011)
        print('EDGESET',tag,short(few),ok,round(s,5),flush=True)
        store(Z/'seeds'/(('' if ok else 'x')+tag+'_'+short(few)+'.npz'),few,z)
        if not ok:return
    finally:e.discovery_bias=None
    for variant in [1,0]:
        guess=average(e,left,few[:2],z[:2],False,variant)+average(e,right,few[2:4],z[2:4],False,variant)+z[4:]
        row=prepared(e,main+[t],guess,tag+'g'+str(variant),'atlas',39,.47)
        if row and (connect_all(e,row) or cross(e,row,'moved'+row.stem)):
            if (first,second)==(12,11):return True
            for j,source in enumerate(['cr0b10','cr0b9','cr11b20']):
                if build(e,first,second,source,j):return True

def work(e):
    for a,b,m in [(12,11,0),(12,11,1),(12,11,2),(12,12,0),(13,11,0),(11,11,0)]:
        for lo in ([144,136,142,138] if m!=1 else [136,144]):
            name=f'upperto{lo}a{a}b{b}v{m}'
            try:
                with budget(270):
                    if upper(e,lo,m,a,b):
                        print('FOUND DOWNWARD',name,flush=True)
                        if lo in (136,144):return
            except (ValueError,StopIteration,IndexError,AssertionError,Cutoff,np.linalg.LinAlgError,KeyError)as ex:print('FAILED',name,repr(ex)[:110],flush=True)
if __name__=='__main__':work(Scene())
