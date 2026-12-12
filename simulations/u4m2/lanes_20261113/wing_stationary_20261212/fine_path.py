"""Verify a selected mission at higher winch resolution and keep every failing leg explicit."""
from gate_checks import *
from recover_edges import fix_leg
from held_rod import check_ref

def enhanced(folder,grid):
    return folder/('dense%d'%grid)
def read_route(ref):return read(Z/(ref+'_journey.json'))
def course(ds):
    assert not ds.get('errors')
    for index,x in enumerate(ds['schedule'],1):
        yield index,False,x['path'],x['reverse'],x['targets']
        if index<len(ds['schedule']):
            y=ds['exchanges'][index-1]
            assert y['seq']==index
            yield index,True,y['key'],y['reverse'],[]
def path_details(base,free,key,rev=False):
    dest=base/('verified_moves' if free else 'proof')/(key+'.npz')
    k,p,ix,o,m=checked(dest)
    if rev:
        k=k[::-1];p=p[::-1];ix=[len(p)-1-i for i in ix[::-1]]
    return k,p,ix,o,m
def knots(base,free,key):
    k,p,ix,o,m=path_details(base,free,key)
    return [k[i] for i in ix],[p[i] for i in ix]
def finer_leg(e,a,b,grid,free=False):
    ok,code,ex=fastcheck(e,a,b,grid=grid,free=free)
    if ok and (not free or all(below_bound(u,v)<-5.50001 for u,v in pairwise([a]+(ex or [])+[b]))):return [a,b]
    print('refine',code,link_time(a,b),flush=True)
    if free:return [a]+split(e,a,b,grid)
    return fix_leg(e,a,b,grid=grid)
def repair_knots(e,labels,p,grid,free=False):
    result=[p[0]];mask=[labels[0]]
    for i,(a,b) in enumerate(pairwise(p)):
        seq=finer_leg(e,a,b,grid,free)
        if not seq:raise ValueError(('unresolved segment',i))
        if len(seq)>2:print('refined',i,'extra',len(seq)-2,flush=True)
        result+=seq[1:];mask+=['']*(len(seq)-2)+[labels[i+1]]
    return mask,result
def densify(e,free,key,base,grid,source=Z):
    target=base/('verified_moves' if free else 'proof')/(key+'.npz')
    if target.exists():return True
    target.parent.mkdir(parents=True,exist_ok=True)
    label,p=knots(source,free,key)
    t=time.perf_counter()
    try:
        *_,meta=audit_pass(e,label,p,target,grid=grid,free=free)
    except (ValueError,np.linalg.LinAlgError,AssertionError) as ex:
        print('EARLY FAILURE',key,repr(ex)[:230],flush=True)
        label,p=repair_knots(e,label,p,grid,free)
        *_,meta=audit_pass(e,label,p,target,grid=grid,free=free)
    print('DENSE',key,meta['knots'],meta['states'],round(meta['min_K'],4),round(time.perf_counter()-t,2),flush=True)
    return True
def certify(e,ref,grid=32,subset=None):
    ds=read_route(ref);out=enhanced(Z,grid);fail=[]
    for i,free,key,rev,ids in course(ds):
        if subset and not subset(i,free,key):continue
        try:densify(e,free,key,out,grid)
        except Exception as ex:
            fail.append([key,repr(ex)[:240]])
            print('INCOMPLETE',key,repr(ex)[:240],flush=True)
            traceback.print_exc()
    if fail:print('GAPS',fail)
    if not subset and not fail:
        s=totals(ds,out)
        assert s
        save(out/(ref+'_totals.json'),s)
def extrema(p):
    flags={'min_tension':np.argmin([min(r['tension']) for r in p]),'max_tension':np.argmax([max(r['tension']) for r in p]),
           'M5':np.argmax([r['bend'][-2] for r in p]),'M6':np.argmax([r['bend'][-1] for r in p]),
           'stiffness':np.argmin([r['K'] for r in p]),'residual':np.argmax([r['residual'] for r in p])}
    return flags
def legacy_audit(ref,grid):
    ds=read_route(ref);base=enhanced(Z,grid) if grid>8 else Z
    folder=Z/'legacy';folder.mkdir(exist_ok=True)
    picked=[];rows=[]
    for i,free,key,rev,ids in course(ds):
        lab,p,ix,proof,meta=path_details(base,free,key,rev)
        for j,r in enumerate(p):
            rows.append((i,free,key,j,r,lab[j]))
            if lab[j]:picked.append((len(rows)-1,'capture'))
    for reason,idx in extrema([v[4] for v in rows]).items():picked.append((int(idx),reason))
    t=time.perf_counter()
    result=[]
    for idx,why in picked:
        i,free,key,j,r,k=rows[idx]
        dest=folder/(kinid(r)+'.json')
        if dest.exists():comp=read(dest)
        else:
            x=check_ref(r,legacy=True)
            comp=dict(reference_K=float(x['K']),analytic_K=float(r['K']),relative_error=float(abs(x['K']-r['K'])/x['K']),
                   same_pose_delta_mm=float(x['correction_mm']),force_delta_N=float(x['force_delta']),residual_Nm=float(x['residual']))
            save(dest,comp)
        assert comp['relative_error']<.005 and comp['reference_K']>0.
        result.append(dict(visit=i,stage='change' if free else 'visit',sample=j,id=k,reason=why,**comp))
        if len(result)%20==0:print('reference',len(result),round(time.perf_counter()-t,1),flush=True)
    assert len(set(v['id'] for v in result if v['id']))==168
    csvout(base/(ref+'_reference.csv'),result)
    print('Legacy',len(result),max(v['relative_error'] for v in result),min(v['reference_K'] for v in result))
if __name__=='__main__':
    ref=sys.argv[1];grid=int(sys.argv[2])
    if len(sys.argv)>3 and sys.argv[3]=='compare':legacy_audit(ref,grid)
    else:certify(Scene(),ref,grid)
