"""Overlap lead-in and withdrawal feed with steering, keeping the end poses.

The LP is a proposal generator. Fixed-visit tank coordinates between the first
and last exposure, all winch commands, all exterior positions and the rear
mount are unchanged. Added outward displacements are constrained by the CAD
sweep at the endpoints and at all saved loaded subdivisions of each move.
Any proposed route must still pass a separate complete replay.
"""
from fine_path import *
from scipy.optimize import linprog
import warnings

def translate(s, delta):
    if np.max(abs(delta))<1e-11:return s
    a,b,c=s
    ar=a+delta
    ar[0]=a[0]
    return [ar,b+delta,c]

def estimate(e,states,indices,trace=False):
    m=len(indices)
    seq=[states[i]for i in indices]
    if m<=2:return seq,0.
    assert aligned(seq)
    travel=duration(seq)
    original=np.array([s['length'] for s in seq])
    winch=np.maximum(.03,np.max(abs(np.diff(np.stack([s['rest']for s in seq]),axis=0)),axis=1)*2.5)
    room=original-original.min()
    room[0]=room[-1]=0.
    # n outward offsets followed by n-1 leg times in equivalent mm of feed.
    bounds=list(zip(np.zeros(m),room))+[(v,None)for v in winch]
    c=np.r_[np.full(m,.000065),np.ones(m-1)]
    M=[];H=[]
    for i in range(m-1):
        for sign in (-1,1):
            row=np.zeros(2*m-1);row[i:i+2]=[sign,-sign];row[i+m]=-1.
            M.append(row)
            H.append(sign*(original[i]-original[i+1]))
    path=[shape(r) for r in states]
    axis=seq[0]['base'][:,0]
    history={}
    def edge(i,u,v):
        a,b=indices[i:i+2]
        if max(abs(u),abs(v))<1.e-8:return True
        tok=(i,u,v)
        if tok in history:return history[tok]
        start=translate(path[a],-axis*u)
        stop=translate(path[b],-axis*v)
        if bridge(e.G,start,stop)[0]:
            history[tok]=False
            return False
        x=start
        for j in range(a+1,b+1):
            f=(j-a)/(b-a)
            y=stop if j==b else translate(path[j],-axis*((1.-f)*u+f*v))
            if b>a+1 and bridge(e.G,x,y)[0]:
                history[tok]=False
                return False
            x=y
        history[tok]=True
        return True
    best,best_cost=seq,travel
    for it in range(14):
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',message='Unrecognized options detected.*')
            opt=linprog(c,np.array(M),H,bounds=bounds,method='highs',options={'threads':1})
        assert opt.success, opt.message
        x=opt.x[:m]
        trial=[plate(r,-d) if d>1e-8 else r for d,r in zip(x,seq)]
        cost=duration(trial)
        if cost>best_cost-.018:break
        bad=[]
        for j,(u,v) in enumerate(pairwise(x)):
            if not edge(j,u,v):bad.append(j)
        if trace:print('SHIFT',it,round(travel-cost,4),bad,flush=True)
        if not bad:
            best,best_cost=trial,cost
            break
        for j in bad:
            low,high=0.,1.
            u,v=x[j:j+2]
            for _ in range(7):
                mid=(low+high)*.5
                if edge(j,u*mid,v*mid):low=mid
                else:high=mid
            # Conservative local cap. It may cut off other feasible LP
            # optima but cannot qualify an unswept arm motion.
            for i in (j,j+1):
                if x[i]>.0000001:bounds[i]=(0.,max(0.,x[i]*low*.985-.001))
    assert best_cost<=travel+1e-5
    return best,travel-best_cost

def run_trial(e,old,keys,grid=32,detail=False):
    name=suggested_keys(old,keys)
    label,p,ix,_,_=path_details(enhanced(Z,grid),False,name)
    exposed=[j for j,i in enumerate(ix) if label[i]]
    before,after=exposed[0],exposed[-1]
    k=[label[i]for i in ix]
    original=[p[i]for i in ix]
    a,b,c=ix[before],ix[after],ix[-1]
    prev,g1=estimate(e,p[:a+1][::-1],[a-j for j in ix[:before+1][::-1]],detail)
    post,g2=estimate(e,p[b:c+1],[j-b for j in ix[after:]],detail)
    path=prev[::-1][:-1]+original[before:after+1]+post[1:]
    route_integrity(k,path,keys)
    assert fn(path[0])==fn(original[0]) and fn(path[-1])==fn(original[-1])
    assert all(np.array_equal(r['rest'],s['rest']) for r,s in zip(path,original))
    assert abs(duration(original)-duration(path)-(g1+g2))<1.e-6
    return k,path,dict(parent=old,saving_s=g1+g2,gain_first_s=g1,gain_last_s=g2,
        max_axial_difference_mm=max(abs(r['length']-s['length'])for r,s in zip(path,original)),peak_slew_mm=max(abs(r['length']-s['length'])for r,s in pairwise(path)))
def optimize_leads(src,tag,pat=''):
    e=Scene()
    plan=read(Z/(src+'.json'))
    choices={};info={}
    dest=Z/'sync'
    dest.mkdir(exist_ok=True)
    for old,keys in plan.items():
        if pat and not old.startswith(pat):continue
        key=suggested_keys(old,keys)
        token='sync'+hashlib.sha256(key.encode()).hexdigest()[:13]
        report=dest/(token+'.json')
        if not (enhanced(Z,32)/'proof'/(key+'.npz')).exists():
            print("WAIT",key,flush=True);continue
        if report.exists():data=read(report)
        else:
            start=time.perf_counter()
            k,p,data=run_trial(e,old,keys,detail=bool(pat))
            if data['saving_s']>.01:
                store(Z/'cases'/(token+'.npz'),k,p)
                store(Z/'trim'/(suggested_keys(token,keys)+'.npz'),k,p)
            data['elapsed_s']=time.perf_counter()-start
            save(report,data)
        key=old if data['saving_s']<=.01 else token
        choices[key]=keys;info[key]=data
        print("RETIME",old[:24],round(data['saving_s'],3),round(data['max_axial_difference_mm'],2),round(data['elapsed_s'],1),flush=True)
    print("Savings before recheck",sum(x['saving_s']for x in info.values()),flush=True)
    if len(choices)==len(plan):
        save(Z/(tag+'.json'),choices)
        save(Z/(tag+'_timing.json'),info)
if __name__=='__main__':optimize_leads(*sys.argv[1:])
