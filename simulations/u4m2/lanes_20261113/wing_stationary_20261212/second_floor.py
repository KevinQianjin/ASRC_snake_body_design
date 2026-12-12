"""Exchange the left inner targets against both two-column upper visits.

Use one CAD target for each final exposure. During seeding the row ordering,
roll and feed may differ from that of the proposed final solution.
"""
from bridge_lateral import *
from itertools import chain

def hypothesis(e,front,aa,bb,lower,version):
    k,p=prior('alignedfore12q11' if front else 'extendleft12q11')
    kr,q=prior('extendleft12q11')
    if not front:k,p=k[:-1],p[:-1]
    t0,t1=panels()['T0'],panels()['T1']
    upper=t0[:aa]+t1[:bb][::-1] if front else t0[aa:]+t1[bb:][::-1]
    n=aa if front else 21-aa
    anchors=[upper[i]for i in [0,n-1,n,-1]]
    clips=[key(str(i))for i in lower]
    label=('first' if front else 'last')+'double'+str(aa)+'y'+str(bb)+'g'+str(version)+'u'+'v'.join(map(str,lower))
    if any((Z/'cases').glob('*_'+short(upper+clips)+'.npz')):return True
    if front and version==0:
        # Reflect the rear assembly's orientation towards the approach end.
        ids=kr[:9][::-1]+kr[9:-1][::-1]
        v=[mirror_state(r,'z')for r in q[:9][::-1]+q[9:-1][::-1]]
        r=[v[j]for j in [0,8,9,-1]]
        h=positions(e,anchors)-positions(e,[ids[j]for j in [0,8,9,-1]])*[1.,1.,-1.]
        step=h.mean(axis=0)*[.8,1.,.9]
        init=[dict(a,root=a['root']+step)for a in r]
        src=mirror_state(q[-1],'z')
        bottom=[dict(src,root=src['root']+step)for _ in clips]
    else:
        init=average(e,anchors,k,p,False,1)
        bottom=[]
        for t in clips:
            if t=='A1-040' and not front:bottom.append(q[-1]);continue
            if not front and int(t[-3:])<=48 and version==0:bottom.append(q[-1]);continue
            if int(t[-3:])>=56:
                ks,v=prior('z0_162')
                x=v[min(range(len(ks)),key=lambda i:abs(int(ks[i][-3:])-int(t[-3:])))]
            elif front and version==1:x=mirror_state(q[-1],'z')
            else:x=q[-1]
            w,val=target_fit(e,t,p[0],x,0 if version<=1 else 2,26)
            print('FLOOR',label,t,round(val,5),flush=True)
            if not w or val>178.:return
            bottom.append(w)
    pair=[0,1,-1]
    trio=[anchors[i]for i in pair]+clips
    f=prepared(e,trio,[init[i]for i in pair]+bottom,label+'t','seed',31,.45)
    if not f:return
    h,v=fetch(f)
    a=[0,1,2,3]
    edge=average(e,anchors,h[:3],v[:3],False,0)
    edge[2]=place(init[2],edge[0]['base'],edge[0]['root'],edge[0]['length'],init[2]['length']-init[0]['length'])
    f=prepared(e,anchors+clips,edge+v[3:],label+'c','seed',35,.3)
    if not f:return
    print('FOUR CORNERS',label,flush=True)
    ks,q=fetch(f)
    for how in [1,0]:
        v=average(e,upper[:n],ks[:2],q[:2],False,how)+average(e,upper[n:],ks[2:4],q[2:4],False,how)+q[4:]
        f=prepared(e,upper+clips,v,label+'x'+str(how),'atlas',35,.5)
        if not f:continue
        print('PAIRED LOWER',label,flush=True)
        if connect_all(e,f) or cross(e,f,'panel'+f.stem):return True

def wider(e):
    pending=[(False,12,11,[140,164]),(True,12,11,[140]),(False,12,11,[140,142]),(False,12,11,[140,144]),(False,12,11,[164]),(True,12,11,[164]),(True,12,11,[136]),(False,12,11,[140,152]),(False,12,11,[140,142,144]),(False,12,12,[140,142]),(False,13,12,[140,142,144]),(True,12,11,[138]),(False,12,11,[142,144]),(False,12,11,[142]),(True,12,11,[142])]
    for j in [0,1,2]:
        for i,hyp in enumerate(pending):
            if j==2 and not hyp[0] and 164 not in hyp[-1]:continue
            try:
                with budget(420):
                    if hypothesis(e,*hyp,j):
                        print('AVAILABLE',hyp,flush=True)
                        if i==0 or i==5 or i==8:return
            except (ValueError,AssertionError,KeyError,np.linalg.LinAlgError,Cutoff,StopIteration)as err:
                print('Exit',i,j,repr(err)[:130],flush=True)
if __name__=='__main__':wider(Scene())
