"""Check a saved fixed-mount inspection using only the distributed route inputs.

The quick checks require Python 3.12 and NumPy. The optional --full audit
builds the two geometric libraries and the loaded-rod tangent in a temporary
directory. It does not rely on a precomputed proof cache.
"""
from pathlib import Path
import sys, os, csv, json, gzip, argparse, hashlib, subprocess, tempfile, itertools, math, time
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMBA_NUM_THREADS'):
    os.environ[name]='1'
if not __debug__:raise RuntimeError("Do not disable assertions")
import numpy as np

HERE=Path(__file__).resolve().parent
BAY=HERE.parent/'wing_oval_20261212'/'results'/'bay'
ROOT=HERE.parents[3]
NAMES=['wing_reserve_20261212','wing_limits_20261212','wing_oval_20261212',
  'wing_tension_20261212','wing_corridors_20261212','wing_steering_20261212',
  'wing_access_20261211','wing_three_port_20261202']
read=lambda p:json.loads(p.read_text('utf8'))
def table(p):
    with (gzip.open if p.suffix=='.gz' else open)(p,'rt',newline='',encoding='ascii') as f:
        return list(csv.DictReader(f))
def compare(a,b,d=1.e-6):
    assert np.allclose(a,b,rtol=0.,atol=d),(a,b,d)
def coord(rows,base,suffix='_mm'):
    return np.array([[float(q[base+'_'+w+suffix]) for w in 'xyz'] for q in rows])
def quick(path,rank=False):
    stats=read(path/'summary.json')
    moves=table(path/'segments.csv');times=table(path/'commands.csv')
    visits=table(path/'visits.csv');transfers=table(path/'transfers.csv')
    captures=table(path/'captures.csv');comp=table(path/'reference.csv')
    case=read(path/'mission.json');bank=read(path/'catalogue.json');selection=read(path/'selection.json')
    targets={r['id']:r['center_mm'] for r in read(BAY/'targets.json')}
    unique=sorted(targets)
    assert sorted(c['id'] for c in captures)==unique and len(unique)==stats['hits']==stats['unique_targets']==168
    assert len(times)==stats['knots'] and len(moves)==stats['motion_legs']==len(times)-len(case)
    assert len(visits)==stats['visits']==len(transfers)+1==selection['trip_count']
    assert len(case)==2*len(visits)-1
    assert [len(r['targets'].split()) for r in visits]==stats['shots_per_run']
    assert stats['singles']==stats['shots_per_run'].count(1)==selection['single_visits']
    assert len(comp)==174 and sorted(r['id'] for r in comp if r['reason']=='capture')==unique
    assert all(float(r['reference_K'])>0 and float(r['relative_error'])<.005 for r in comp)
    flags=set(selection['witness_ids'])
    assert flags<=set(unique) and len(flags)==selection['witness_size']<=len(visits)
    assert selection['catalogue_count']==len(bank)
    if 'maximum_scan_stroke_mm' in selection:
        assert stats['largest_feed_range_mm']<=selection['maximum_scan_stroke_mm']+1e-6
        assert max(s['feed_range_mm'] for s in bank.values())<=selection['maximum_scan_stroke_mm']+1e-6
    for name,c in bank.items():
        assert len(flags.intersection(c['keys']))<=1
        assert set(c['keys'])<=set(unique) and len(c['keys'])==len(set(c['keys']))
        if not stats['allow_feed_between']:assert c.get('feed_range_mm',0)<1.e-6
    if len(flags)<len(visits) or rank:
        from catalog import select_ledger
        again=select_ledger(bank,unique)
        for k in ('trip_count','single_visits'):assert again[k]==selection[k]
    assert stats['resolution']==32
    assert stats['min_K']>0 and stats['max_residual']<=2.e-7
    assert stats['highest_transfer_y_mm']<-5.5 and stats['min_self_mm']>=0
    assert stats['min_in_bay_head_y_mm']>5
    assert stats['max_rear_mm']<1.e-6 and stats['max_rotation_deg']<1.e-7 and stats['max_lateral_root_mm']<1.e-6
    if not stats['allow_feed_between']:assert stats['max_scan_root_mm']<1.e-6
    n=0
    for i,v in enumerate(visits,1):
        assert int(v['visit'])==i
        ids=v['targets'].split()
        block=case[2*i-2];source=bank[block['selected_candidate']]
        assert block['targets']==ids and set(ids)<=set(source['keys'])
        assert set(block['proof'])==set(ids)
        assert float(v['exit_clearance_below_tank_mm'])>=30.99 and float(v['entry_clearance_below_tank_mm'])>=30.99
        compare(float(v['hold_s']),11.5*len(ids))
        compare(float(v['visit_s']),float(v['fully_out_s'])-float(v['start_s']))
        for j,k in enumerate(ids,1):
            r=captures[n];n+=1
            assert n==int(r['order']) and i==int(r['visit']) and j==int(r['within_visit'])
            assert k==r['id']==times[int(r['knot'])]['exposure']
            compare([float(r['target_'+w+'_mm']) for w in 'xyz'],targets[k])
            for name,value in block['proof'][k].items():compare(float(r[name]),value)
            compare(float(r['imaging_start_s']),float(r['arrival_s'])+1.5)
            compare(float(r['captured_s']),float(r['imaging_start_s'])+10.)
            assert int(r['matched_heating_rays'])==int(r['matched_camera_rays'])==5 and int(r['front_grid_rays'])==9
            assert 3<=float(r['standoff_min_mm'])<=float(r['standoff_max_mm'])<=28.
            assert float(r['max_hit_error_mm'])<=.85000001 and float(r['line_to_nonadjacent_arm_min_mm'])>0
        assert int(v['completed'])==n
        if i<=len(transfers):
            a=transfers[i-1];assert int(a['from_visit'])==i and int(a['to_visit'])==i+1
            assert float(a['below_floor_bound_mm'])>5.5
            compare(float(a['start_s']),float(v['fully_out_s']))
            compare(float(a['seconds']),float(v['transfer_after_s']))
            compare(float(a['end_s']),float(visits[i]['start_s']))
    assert n==168
    compare(float(visits[-1]['fully_out_s']),stats['total_s'])
    compare(sum(float(r['total_with_transfer_s']) for r in visits),stats['total_s'])
    compare(sum(float(r['duration_s']) for r in moves)+168*11.5,stats['total_s'])
    compare(sum(float(r['seconds']) for r in transfers),stats['transfer_s'])
    ropes=[s for s in times[0] if s.endswith('_N')]
    assert len(ropes)==12
    free=[s[:-2]+'_free_mm' for s in ropes]
    z=dict(np.load(path/'replay.npz',allow_pickle=False))
    compare(z['root'],coord(times,'root'))
    compare(z['bases'][:,:,0],coord(times,'rail',''),1.e-8)
    compare(z['bases'][:,:,1],coord(times,'rail_side',''),1.e-8)
    compare(z['tension'],np.array([[float(r[x]) for x in ropes] for r in times]))
    compare(z['rest'],np.array([[float(r[x]) for x in free] for r in times]))
    assert [x['exposure'] for x in times]==list(z['keys'])
    assert sum(int(q['loaded_interiors']) for q in moves)+len(times)==stats['frames']
    assert all(int(q['loaded_interiors']) in (0,31) for q in moves)
    assert len(moves)+stats['changes']*32==stats['checks']
    end=0;frame_count=0;travel=0.;axial=0;measures=[]
    with gzip.open(path/'samples.csv.gz','rt',encoding='ascii',newline='') as f:
        reader=csv.DictReader(f)
        for idx,c in enumerate(case):
            a,b=c['first'],c['stop']
            assert end==a and a<b and c['grid']==32 and c['visit']==idx//2+1 and c['transfer']==bool(idx%2)
            if idx:
                for q in ('z','root','rest','bases','shaft_mm'):compare(z[q][a-1],z[q][a])
            end=b
            if not c['transfer']:
                assert all(z['bases'][a:b,1,0]>0)
                for m in (a,b-1):
                    h=z['nodes'][m]@z['bases'][m].T+z['root'][m]
                    assert np.max(h[:,1])+31.5 < -30.99
            expected=b-a+sum(int(q['loaded_interiors']) for q in moves if a<=int(q['from_knot'])<b-1)
            block=list(itertools.islice(reader,expected));assert len(block)==expected
            frame_count+=len(block)
            assert all(int(r['local_step'])==j and int(r['visit'])==c['visit'] for j,r in enumerate(block))
            assert [int(r['knot']) for r in block if r['knot']!='']==list(range(a,b))
            assert [r['exposure'] for r in block if r['exposure']]==c['targets']
            forces=np.array([[float(r[n]) for n in ropes] for r in block])
            bends=np.array([[float(r[n+'_deg']) for n in ('U1','U2','U3','U4','M5','M6')] for r in block])
            vals=np.array([[float(r[n]) for n in ('min_stiffness_eigenvalue','nonlocal_gap_mm','residual_Nm')] for r in block])
            assert forces.min()>=2.5 and forces.max()<=26. and bends[:,:4].max()<=100. and bends[:,4].max()<=98. and bends[:,5].max()<=24.
            assert vals[:,0].min()>0 and vals[:,1].min()>=0 and vals[:,2].max()<=2.e-7
            measures.append([forces.min(),forces.max(),bends[:,4].max(),bends[:,5].max(),vals[:,0].min(),vals[:,1].min(),vals[:,2].max()])
            rear=coord(block,'rear');axis=coord(block,'rail','');side=coord(block,'rail_side','');root=coord(block,'root')
            depth=np.array([float(q['shaft_mm']) for q in block])
            assert depth.min()>0. and depth.max()<=1020.000001
            compare(rear+axis*depth[:,None],root)
            if not c['transfer']:
                compare(rear,rear[0]);compare(axis,axis[0],1.e-8);compare(side,side[0],1.e-8)
                l=np.flatnonzero([bool(r['exposure']) for r in block])
                draw=depth[l[0]:l[-1]+1]
                compare(np.ptp(draw),float(visits[idx//2]['feed_range_mm']))
                travel+=np.abs(np.diff(draw)).sum()
                axial+=int(np.ptp(draw)>1.e-6)
                if not stats['allow_feed_between']:compare(draw,draw[0])
            else:assert not c['targets']
        assert next(reader,None) is None
    assert end==len(times) and frame_count==stats['frames'] and axial==stats['visits_with_axial_changes']
    compare(stats['total_interior_feed_mm'],travel,5.e-5)
    ext=np.array(measures);lo=ext.min(axis=0);hi=ext.max(axis=0)
    compare([lo[0],*hi[1:4]],stats['peaks'])
    compare([lo[4],lo[5],hi[6]],[stats['min_K'],stats['min_self_mm'],stats['max_residual']],1.e-7)
    for i,r in enumerate(times):
        assert int(r['knot'])==i
        compare(float(r['release_s'])-float(r['arrival_s']),11.5 if r['exposure'] else 0.)
        if i:assert float(r['arrival_s'])>=float(times[i-1]['release_s'])-1.e-7
    for i,r in enumerate(moves,1):
        a,b=int(r['from_knot']),int(r['to_knot'])
        assert b==a+1 and i==int(r['move'])
        compare([float(r['start_s']),float(r['end_s'])],[float(times[a]['release_s']),float(times[b]['arrival_s'])])
        compare(float(r['duration_s']),float(r['end_s'])-float(r['start_s']))
    print('PASS | 168 unique holds |',len(visits),'visits |',len(transfers),'exterior changes |',frame_count,'samples |',len(flags),'witness IDs in',len(bank),'candidates',flush=True)
    return stats,case


def setup(w):
    os.environ.update(L=str(w),J=str(w),Z=str(w),ASRC_FREE_M6='1')
    (w/'cache').mkdir(exist_ok=True)
    sys.path[:0]=[str(HERE)]+[str(HERE.parent/x) for x in NAMES]
def identity(names,rows,transfer,grid):
    h=hashlib.sha256(json.dumps([names,transfer,grid]).encode())
    for v in rows:
        for key in sorted(v):
            a=np.ascontiguousarray(v[key])
            h.update(str((key,a.dtype.str,a.shape)).encode())
            h.update(a.tobytes())
    return h.hexdigest()

def loads(path,case,w,visit,compare_k=False,seen=None,changed=None,refinement=None):
    cpp=HERE/'locked_geometry'/'swept.cpp'
    if not (w/'swept.so').exists():subprocess.run(['g++','-O3','-shared','-std=c++17','-fPIC',str(cpp),'-o',str(w/'swept.so')],check=True)
    from gate_checks import Scene,fetch,audit_pass,top,fn,cap,shape,ROPE,check_ref,rear
    import compress
    compress.ALLOW_FEED = os.environ['ASRC_FEED_BETWEEN']=='1'
    t0=time.monotonic()
    e=Scene()
    k,q=fetch(path/'replay.npz')
    mins=[];diff=[];n=0;count=0;elapsed=0;active=0;hits=set();high=0
    reference={};comparisons=0;reused=0;fine=[]
    for row in table(path/'reference.csv'):
        reference.setdefault((int(row['visit']),row['stage'],int(row['sample'])),[]).append(row)
    for j,g in enumerate(case,1):
        if visit and g['visit']!=visit:continue
        if changed is not None and j not in changed:continue
        b,c=g['first'],g['stop']
        typ='change' if g['transfer'] else 'visit'
        if b:
            assert fn(q[b-1])==fn(q[b])
            compare(q[b-1]['z'],q[b]['z'])
        digest=identity(k[b:c],q[b:c],g['transfer'],g['grid'])
        if seen is not None and digest in seen:
            lab,p,ix,proof,meta=seen[digest]
            reused+=1
            if not g['transfer']:compress.route_integrity(lab,p,g['targets'])
        else:
            lab,p,ix,proof,meta=audit_pass(e,k[b:c],q[b:c],grid=g['grid'],free=g['transfer'])
            if seen is not None:seen[digest]=(lab,p,ix,proof,meta)
        assert [l for l in lab if l]==g['targets']
        assert sorted(proof)==sorted(g['proof'])
        for target,x in proof.items():
            for field,value in x.items():
                compare(value,g['proof'][target][field],.00015)
            assert target not in hits
            hits.add(target)
        compare(meta['time_s'],g['leg_seconds'],3e-5)
        n+=len(p);count+=meta['bridge_tests'];elapsed+=meta['time_s']+11.5*len(proof)
        if not g['transfer']:
            active+=1
            # Check that neither the probe nor the occupied system fully exits
            # between subscans. Count transitions in the loaded record stream.
            h=np.array([max(shape(v)[1][:,1]) for v in p])
            y=np.array([top(v) for v in p])
            assert y[0]<-30.99 and y[-1]<-30.99
            for above in (y>0.,h>0.):
                assert np.count_nonzero(above[1:]&~above[:-1])==1,('re-entry',g['visit'])
            assert np.ptp([rear(v) for v in p],axis=0).max()<1e-6
            high=max(high,np.max(np.linalg.norm(np.array([rear(v) for v in p])-rear(p[0]),axis=1)))
            for r in p:assert cap(r)
        if compare_k:
            for i,r in enumerate(p):
                ent=reference.get((g['visit'],typ,i))
                if ent is None:continue
                a=check_ref(r,legacy=True)
                assert abs(r['K']-a['K'])/a['K'] <.005
                # A single hold can be both a capture and several extrema.
                # Check every ledger row, including duplicated sample locations.
                for row in ent:
                    assert row['id']==lab[i] and abs(float(row['reference_K'])-a['K'])/a['K']<.005
                    assert abs(float(row['analytic_K'])-r['K'])/r['K']<.005
                    comparisons+=1
                diff.append(abs(r['K']-a['K'])/a['K'])
        if refinement:
            from resolution import refine_motion,checkpoint
            fine.append(refine_motion(e,g,lab,q[b:c],p,ix,meta))
            checkpoint(refinement,fine)
        mins.append(meta['min_K'])
        print('LOAD',j,typ,g['visit'],'holds',len(hits),'states',n,'checks',count,
              'time',round(time.monotonic()-t0,1),flush=True)
    assert active>0 or changed is not None
    if not visit and changed is None:
        stats=read(path/'summary.json')
        assert len(hits)==168 and n==stats['frames'] and count==stats['checks']
        compare(elapsed,stats['total_s'],1.e-4)
        if compare_k:assert len(diff)==len(reference) and comparisons==len(table(path/'reference.csv'))
    if refinement:
        assert len(fine)==len(case) and sum(v['base_states']for v in fine)==n
        assert sum(v['tests_at_double_grid']for v in fine)==count+sum(v['inserted_states']for v in fine)
        checkpoint(refinement,fine,True)
    print('PASS |',active,'visits |',len(hits),'holds |',n,'states |',count,'sweeps | min K',
          round(min(mins),7),'| max rear motion (mm)',float(high),'| reference locations',len(diff),'| reference rows',comparisons,'| identical blocks reused',reused,flush=True)
def changes(path,case,source):
    # A differential verification names exactly the segments checked here.
    # It is useful only in conjunction with a full verification of the reference.
    _,prior=quick(source)
    base=dict(np.load(source/'replay.npz',allow_pickle=False))
    data=dict(np.load(path/'replay.npz',allow_pickle=False))
    def match(arr,brr,r,s):
        return all(np.array_equal(arr[k][r['first']:r['stop']],brr[k][s['first']:s['stop']])
                   for k in arr if arr[k].ndim)
    changed=[]
    for i,r in enumerate(case,1):
        blocks=[s for s in prior if s['name']==r['name'] and s['targets']==r['targets'] and
            s['grid']==r['grid'] and s['transfer']==r['transfer'] and s['proof']==r['proof'] and
            abs(s['leg_seconds']-r['leg_seconds'])<1.e-8]
        if not any(match(data,base,r,s) for s in blocks):changed.append(i)
    print('DELTA |',len(case)-len(changed),'identical command blocks, full verification of',source.name,'also required. Recheck 1-based blocks:',changed,flush=True)
    return changed

def trace(paths):
    def keep(x):
        if not isinstance(x,(str,bytes)) or not os.fsdecode(x).startswith(str(ROOT)):return
        item=Path(os.fsdecode(x))
        if item.suffix=='.pyc':
            item=item.parents[1]/(item.name.split('.')[0]+'.py')
        if item.is_relative_to(ROOT) and item.is_file():paths.add(item.relative_to(ROOT).as_posix())
    def observe(event,args):
        if event=='open':keep(args[0])
    sys.addaudithook(observe)
    return keep
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path,nargs='?',default=HERE/'results'/'locked')
    parser.add_argument('--full',action='store_true',help='Re-solve the stored actuator commands and sweep the registered CAD')
    parser.add_argument('--legacy',action='store_true',help='Also use the original tangent routine on captures and extremes')
    parser.add_argument('--visit',type=int,help='For --full only, check one visit and its following transfer')
    parser.add_argument('--rank',action='store_true',help='Resolve the minimum-trip and tie-breaking programs')
    parser.add_argument('--also',type=Path,action='append',default=[],help='Compare an additional route folder. Only identical command blocks from this invocation can be reused.')
    parser.add_argument('--changed-from',type=Path,help='Re-solve only blocks that differ from the stated, separately verified schedule')
    parser.add_argument('--refinement',type=Path,help='Also check every intermediate half step at 64 subdivisions and write the results to a new directory.')
    parser.add_argument('--near-cover',type=Path,help='Check diagnostic 19-group assignments against the specified D route, plus the three alternate visits when combined with --full.')
    parser.add_argument('--trace',type=Path,help=argparse.SUPPRESS)
    a=parser.parse_args()
    if a.refinement:assert a.full and not a.visit and not a.also and not a.changed_from and not a.refinement.exists()
    if a.visit or a.legacy:assert a.full
    if a.changed_from:assert a.full and not a.visit and not a.also
    with tempfile.TemporaryDirectory(prefix='asrc_verify_') as tmp:
        work=Path(tmp);setup(work)
        if a.near_cover:
            assert not (a.visit or a.legacy or a.refinement or a.changed_from or a.also)
            from near_cover import summarize,check_contacts
            quick(a.path,False)
            summarize(a.near_cover,a.path)
            if a.full:
                os.environ['ASRC_FEED_BETWEEN']='1'
                check_contacts(a.near_cover,work)
            return
        if a.trace:
            paths=set();keep=trace(paths)
        try:
            memo={} if a.also else None
            for path in [a.path,*a.also]:
                print('Route',path.name,flush=True)
                d,c=quick(path,a.rank)
                os.environ['ASRC_FEED_BETWEEN']='1' if d['allow_feed_between'] else '0'
                if a.full:loads(path,c,work,a.visit,a.legacy,memo,changes(path,c,a.changed_from) if a.changed_from else None,a.refinement)
        finally:
            if a.trace:
                for m in list(sys.modules.values()):keep(getattr(m,'__file__',None))
                a.trace.write_text('\n'.join(sorted(paths))+'\n',encoding='ascii')
if __name__=='__main__':main()
