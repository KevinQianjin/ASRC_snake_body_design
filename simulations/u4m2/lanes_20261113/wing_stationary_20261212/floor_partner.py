"""Search longer feed moves to cover a roof hold without a separate insertion."""
from reassign import *
def span_floor(e,source,clip,a2,no,target_code='alt'):
    h,q=prior(source)
    if clip:
        ix=[j for j,k in enumerate(h) if clip[0]<=int(k[-3:])<=clip[1]]
        h=[h[j] for j in ix];q=[q[j] for j in ix]
    assert len(h)>=2
    target=key('2'+str(a2));kk=h+[target]
    if any((Z/'cases').glob('*_'+short(kk)+'.npz')):return True
    if no==0:v='rangeskyT29u16'
    elif no==1:v='joinroof1T20v9'
    elif no==2:v='advaz7q13s0'
    elif no==3:v='stationup17t21'
    elif no==4:v='cr11b20v3'
    elif no==5:v='cr0b10v1'
    else:v='stationup13t18'
    r,s=initial_roof(e,target,q[len(q)//2],[-.2,.12,-.34,.34,-.06,-.43,.4][no],v,steps=18)
    print('APPROX',short(kk),source,no,round(s,4),round(r['length']-q[0]['length'],2),flush=True)
    if s>68.:return
    name=target_code+str(a2)+'s'+str(no)+'v'+source[:9].replace(',','p').replace('_','')
    n=[0,len(h)-1]
    tkey=[h[0],h[-1],target];tq=[q[0],q[-1],r]
    f=prepared(e,tkey,tq,name,'seed',28,escalate=.52)
    if not f:return
    k,p=fetch(f)
    print('SUBSET',f.stem,flush=True)
    # Refit intermediate lower holds at the actual individual optical targets.
    for j in [1,0]:
        init=average(e,h,k[:2],p[:2],False,j)+[p[-1]]
        ans=prepared(e,kk,init,name+'r'+str(j),'atlas',32,.34)
        if not ans:continue
        print('MATCH',ans.stem,flush=True)
        if connect_all(e,ans):return True
    return False
def focus_partner(e):
    jobs=[('n0_153,155,157',(55,61),21),('n0_143,145',(43,47),12),('n0_143,145',(43,47),21),
        ('c_143,145,147',None,12),('c_143,145,147',None,21),
        ('n0_153,155,157',(55,61),12),('n0_143,145',(43,51),21),('n0_143,145',(43,51),12),
        ('n0_153,155,157',None,21),('n0_153,155,157',None,12),('n0_143,145',(43,47),9),
        ('n0_153,155,157',(55,61),30),('c_143,145,147',None,30),
        ('link0rpcv1',None,51),('rspan0_125,',None,51),('link0rpcv1',None,63),
        ('wide1_163',None,30),('wide1_163',None,21),('wide1_163',None,12)]
    for no in [0,2,1,3,6,4,5]:
        for a,b,c in jobs:
            try:
                if span_floor(e,a,b,c,no):
                    print('SUCCESS',a,b,c,flush=True);return
            except (ValueError,AssertionError,np.linalg.LinAlgError) as err:print('skip',a,b,c,repr(err)[:65],flush=True)
if __name__=='__main__':focus_partner(Scene())
