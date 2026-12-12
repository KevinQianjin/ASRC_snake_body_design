"""Audit a complete set of visits, actual exterior changes and distinct exposure ownership."""
from below_tank import *
from recover_edges import repair
def compute(env,ref,grid=8,rides=True,only=None):
    choices=read(Z/(ref+'.json'))
    if only:choices={k:v for k,v in choices.items() if k.startswith(only)}
    simplify(env,choices)
    paths=ordered(choices)
    prog=Z/'proof';cache=Z/'fixed'
    cache.mkdir(exist_ok=True);prog.mkdir(exist_ok=True)
    process(env,paths,prog,grid)
    for p in paths:
        if not (prog/p.name).is_file():
            try:repair(env,p,prog,cache,grid)
            except Exception:traceback.print_exc()
    if not rides:return
    if (Z/(ref+'_journey.json')).exists():
        ds=read(Z/(ref+'_journey.json'))
    else:
        ds=make_order(choices,ref+'_order')
        ds=exchange(env,ds,grid=grid,debug=1)
        save(Z/(ref+'_journey.json'),ds)
    validate_exterior(env,ds,grid)
    totals(ds)
def totals(ds,base=None):
    frames=[];shots=[];unresolved=[];trs=0.;ins=0.;visits=[];turns=0;roles={};internal=0.;max_angle=0.;max_root=0.;max_rear=0.;min_step=99.;n_shots=[];zone=0;exits=[];y_hold=-1.e8
    if base is None:base=Z
    prefix=['proof','verified_moves']
    last=None
    for idx,x in enumerate(ds['schedule']):
        seq=[(False,x['path'],x['reverse'],x['targets'])]
        if idx<len(ds['schedule'])-1:
            y=next((f for f in ds['exchanges'] if f['seq']==idx+1),None)
            if not y:unresolved.append('transfer '+str(idx+1));last=None
            else:seq.append((True,y['key'],y['reverse'],None))
        for free,key,rev,targets in seq:
            dest=base/prefix[int(free)]/(key+'.npz')
            if not dest.exists():
                unresolved.append(key);last=None;continue
            lab,p,ix,proof,info=checked(dest)
            assert info['free']==free and info['grid']>=8
            if rev:
                lab=lab[::-1];p=p[::-1];ix=[len(p)-1-j for j in ix[::-1]]
            if last is not None:
                assert fn(p[0])==fn(last),('break',key,targets)
                assert np.linalg.norm(p[0]['z']-last['z'])<1.e-6
            last=p[-1]
            assert all(cap(r) and r['geometry']>=-1e-7 and r['extension']<=.05 and r['self_gap']>=0. for r in p)
            assert max(abs(info['time_s']-duration([p[i] for i in ix])),0.)<2.e-6
            if not free:
                a,b=route_integrity(lab,p,targets);shots.extend([k for k in lab if k]);n_shots.append(len(targets))
                assert sorted(proof)==sorted(targets)
                for k,item in proof.items():
                    assert item['matched_camera_rays']==item['matched_heating_rays']==5 and item['front_grid_rays']==9
                    assert item['standoff_min_mm']>=3. and item['standoff_max_mm']<=28.
                visits.append(key);ins+=info['time_s']
                V=np.stack([rear(r) for r in p]);X=np.stack([r['root'] for r in p[a:b+1]])
                R=Rotation.from_matrix(np.stack([r['base']@p[0]['base'].T for r in p])).magnitude()*180/np.pi
                max_angle=max(max_angle,np.max(R));max_root=max(max_root,np.linalg.norm(X-X[0],axis=1).max());max_rear=max(max_rear,np.linalg.norm(V-V[0],axis=1).max())
                internal+=duration([p[j] for j in ix if a<=j<=b])
                zone+=int(len(set(k[:2] for k in targets))>1)
            else:
                assert not any(lab) and info['peak_y_mm']<-5.5
                trs+=info['time_s'];turns+=1
                y_hold=max(y_hold,info['peak_y_mm'])
            frames.append((info,p,proof))
    if unresolved:
        print('UNRESOLVED',unresolved,flush=True)
        return
    active=list(itertools.chain.from_iterable(v for _,v,_ in frames))
    assert len(shots)==len(set(shots))==168 and len(visits)==turns+1
    result=dict(visits=len(visits),hits=len(shots),shots_per_run=n_shots,singles=n_shots.count(1),transfers=turns,within_s=ins,transfer_s=trs,scan_s=internal,
        motion_s=ins+trs,settle_s=len(shots)*1.5,imaging_s=len(shots)*10,total_s=ins+trs+len(shots)*11.5,peaks=compact(active).tolist(),frames=len(active),
        checks=sum(m['bridge_tests'] for m,_,_ in frames),knots=sum(m['knots'] for m,_,_ in frames),
        changes=sum(m['changes'] for m,_,_ in frames),max_rear_mm=float(max_rear),max_scan_root_mm=float(max_root),
        max_rotation_deg=float(max_angle),highest_transfer_y_mm=float(y_hold),min_K=float(min(r['K'] for r in active)),
        min_self_mm=float(min(r['self_gap'] for r in active)),max_residual=float(max(r['residual'] for r in active)),
        max_chord_mm=max(m['maximum_chord_mm'] for m,_,_ in frames),
        low_window=min(i['standoff_min_mm'] for _,_,w in frames for i in w.values()),high_window=max(i['standoff_max_mm'] for _,_,w in frames for i in w.values()))
    print('COMBINED',json.dumps(result),flush=True)
    return result
if __name__=="__main__":
    if len(sys.argv)>2 and sys.argv[2]=='stats':totals(read(Z/(sys.argv[1]+'_journey.json')))
    else:compute(Scene(),sys.argv[1])
