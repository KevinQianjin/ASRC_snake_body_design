"""Create a single chronological, non-video inspection package for the fixed base."""
from fine_path import *
from rod_catalog import LENS_PLANE_MM,COIL_PLANE_MM
from collections import Counter
import gzip,shutil
def fld(prefix,q,suffix='mm'):
    return {prefix+'_'+k+('_'+suffix if suffix else ''):float(x) for k,x in zip("xyz",q)}
def clock(x):
    return '%02d:%02d.%03d'%(int(round(x*1000))//60000,(int(round(x*1000))//1000)%60,int(round(x*1000))%1000)
def flight(r):
    u=r['base'];F=u@r['frames'][-1]
    t=r['root']+u@r['nodes'][-1]
    return dict(**fld('rear',rear(r)),**fld('root',r['root']),shaft_mm=r['length'],
                **fld('rail',u[:,0],''),**fld('rail_side',u[:,1],''),
                **fld('tip',t),**fld('lens',t+LENS_PLANE_MM*F[:,0]),**fld('front',t+66.*F[:,0]),
                **fld('look',F[:,0],''),**fld('side',F[:,1],''))
def loads(r):
    return dict(**{x+'_N':float(v) for x,v in zip(ROPE,r['tension'])},
                **{x+'_free_mm':float(v) for x,v in zip(ROPE,r['rest'])},
                **{x+'_deg':float(v) for x,v in zip(('U1','U2','U3','U4','M5','M6'),r['bend'])},
                min_stiffness_eigenvalue=float(r['K']),nonlocal_gap_mm=float(r['self_gap']),residual_Nm=float(r['residual']))
def assembly(start):
    return {k:v for k,v in flight(start).items() if k.startswith(('rail','rear','root','shaft'))}
def save_rows(path,items):
    op=gzip.open if path.suffix=='.gz' else open
    def as_str(x):return ('%.11g'%x) if isinstance(x,(float,np.floating)) else x
    with op(path,'wt',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator='\n')
        writer.writeheader()
        for r in items:writer.writerow({a:as_str(v) for a,v in r.items()})
def bound(r,env):
    # Pose-only static margins, clipped at the distance-query cutoff.
    g=distances(env.G,points(r))
    return dict(arm_pose_margin_beyond_5_mm=float(g[0]),probe_pose_margin_beyond_5_mm=float(g[1]))
def jsonfile(path,doc):
    path.write_text(json.dumps(doc,indent=2,allow_nan=False,ensure_ascii=True)+'\n',encoding='ascii')
def serial_summary(tot,shots,rows,swaps,allposes,marks,angles):
    index=extrema(allposes)
    peak={}
    for reason,i in index.items():
        r=allposes[i];j=int(np.argmin(r['tension'])) if reason=='min_tension' else int(np.argmax(r['tension']))
        station,part,t,id,seg=marks[i]
        peak[reason]=dict(visit=station,phase=part,elapsed_s=float(t),exposure=id,segment=seg,
            rope=ROPE[j] if 'tension' in reason else None,
            value=float(dict(min_tension=r['tension'][j],max_tension=r['tension'][j],M5=r['bend'][-2],M6=r['bend'][-1],stiffness=r['K'],residual=r['residual'])[reason]))
    areas=Counter(k['id'][:2] for k in shots)
    assert areas=={'A1':80,'A2':63,'A3':25}
    tot.update(extremes=peak,panel_counts=dict(areas),worst_standoff_id=max(shots,key=lambda r:r['standoff_max_mm'])['id'],
        least_arm_ray_gap_mm=min(k['line_to_nonadjacent_arm_min_mm'] for k in shots),
        largest_target_intercept_error_mm=max(k['max_hit_error_mm'] for k in shots),standoff_lower_id=min(shots,key=lambda r:r['standoff_min_mm'])['id'],
        single_ids=[r['targets'] for r in rows if r['captures']==1],
        average_per_visit=len(shots)/len(rows),peak_per_visit=max(r['captures'] for r in rows),
        peak_visit=max(rows,key=lambda r:r['captures'])['visit'],
        earliest_setup_y_mm=min(r['rear_y_mm'] for r in rows),
        min_entry_tilt_deg=min(angles),max_entry_tilt_deg=max(angles),
        cumulative_exterior_support_travel_mm=sum(r['rear_travel_mm'] for r in swaps),
        cumulative_exterior_root_travel_mm=sum(r['root_travel_mm'] for r in swaps),
        largest_exterior_switch_mm=max(r['rear_travel_mm'] for r in swaps),
        total_changes_mm=sum(r['rear_travel_mm'] for r in swaps),
        max_hit_error_mm=max(r['max_hit_error_mm'] for r in shots),
        sum_entry_s=sum(r['approach_s'] for r in rows),sum_exit_s=sum(r['withdraw_s'] for r in rows),
        max_upper_turn_deg=float(max(r['bend'][:4].max() for r in allposes)),
        min_pose_arm_spare_at_capture_mm=min(r['arm_pose_margin_beyond_5_mm'] for r in shots),
        min_pose_probe_spare_at_capture_mm=min(r['probe_pose_margin_beyond_5_mm'] for r in shots))
def emit(env,ds,base,dest,include_samples=True):
    dest.mkdir(exist_ok=True,parents=True)
    sumry=totals(ds,base);assert sumry
    xvals={k:v['center_mm'] for k,v in env.t.items()};multi=[];shots=[];swaps=[];states=[];commands=[];legs=[]
    marks=[];allp=[];chosen=[];parts=[];tags=[];poses=[];angles=[]
    t=0.;gid=0;count=0;timing=[]
    for i,free,name,rev,targets in course(ds):
        lab,p,ix,proof,meta=path_details(base,free,name,rev)
        assert not rev or abs(duration([p[j] for j in ix])-meta['time_s'])<.0001
        seq=len(parts)
        a=len(poses);poses.extend([p[j] for j in ix]);tags.extend([lab[j] for j in ix])
        parts.append(dict(visit=i,transfer=free,name=name,first=a,stop=len(poses),grid=meta['grid'],
            source_reversed=rev,targets=[k for k in lab if k],proof=proof,leg_seconds=meta['time_s'],
            selected_candidate=None if free else ds['schedule'][i-1]['src']))
        t_start=t;captured=[];start_gid=gid
        if not free:
            h0,h1=route_integrity(lab,p,targets);angle=float(np.degrees(np.arccos(np.clip(p[h0]['base'][1,0],-1,1))))
            angles.append(angle)
        ixmap=dict(zip(ix,range(len(ix))))
        tstart=[t];times={}
        for jk,j in enumerate(ix):
            if jk:
                s=ix[jk-1];gid+=1;dt=link_time(p[s],p[j])
                phase='Outside transfer' if free else 'Insertion' if j<=h0 else 'Withdrawal' if j>h1 else 'Axial steering' if abs(p[s]['length']-r['length'])>1e-7 else 'Locked steering'
                legs.append(dict(move=gid,visit=i,phase=phase,start_s=t,end_s=t+dt,duration_s=dt,from_knot=a+jk-1,to_knot=a+jk,
                              loaded_interiors=j-s-1,goal_id=lab[j],min_tension_N=min(min(v['tension']) for v in p[s:j+1]),
                              max_tension_N=max(max(v['tension']) for v in p[s:j+1]),max_M5_deg=max(v['bend'][-2] for v in p[s:j+1]),
                              max_M6_deg=max(v['bend'][-1] for v in p[s:j+1]),min_K=min(v['K'] for v in p[s:j+1])))
                for h in range(s+1,j+1):times[h]=(t+dt*(h-s)/(j-s),phase,gid)
                t+=dt
            else:
                phase='Outside transfer' if free else 'Entry ready'
                times[0]=(t,phase,gid)
            times[j]=(t,phase,gid)
            arrival=t
            k=lab[j];r=p[j]
            if k:
                count+=1;captured.append(k)
                if j==h0:scan=t
                hold=dict(order=count,visit=i,within_visit=len(captured),id=k,arrival_s=arrival,imaging_start_s=t+1.5,
                          captured_s=t+11.5,captured_at=clock(t+11.5),knot=a+jk,prior_move=gid,**fld('target',xvals[k]),**proof[k],
                          **bound(r,env),**flight(r),**loads(r))
                shots.append(hold)
                t+=11.5
                if j==h1:last=t
            commands.append(dict(knot=a+jk,visit=i,phase=phase,arrival_s=arrival,release_s=t,prior_move=gid if jk else '',exposure=k,
                                 **flight(r),**loads(r)))
        for j,r in enumerate(p):
            tm,ph,seg=times[j];k=lab[j];marks.append((i,ph,tm,k,seg));allp.append(r)
            if include_samples:
                states.append(dict(visit=i,phase=ph,elapsed_s=tm,local_step=j,move=seg,exposure=k,
                    knot=a+ixmap[j] if j in ixmap else '',**flight(r),**loads(r)))
        assert abs(t-t_start-meta['time_s']-11.5*len(captured))<.0001
        if not free:
            v=[rear(r) for r in p]
            q=compact(p)
            ids=[k for k in lab if k]
            entry=dict(visit=i,captures=len(captured),completed=count,targets=' '.join(ids),panels='+'.join(sorted(set(k[:2] for k in ids))),
                start=clock(t_start),first_hold=clock(scan),last_capture=clock(last),fully_out=clock(t),start_s=t_start,first_hold_s=scan,last_capture_s=last,
                fully_out_s=t,approach_s=scan-t_start,steer_s=last-scan-11.5*len(ids),hold_s=11.5*len(ids),withdraw_s=t-last,visit_s=t-t_start,
                transfer_after_s=0.,total_with_transfer_s=t-t_start,first_move=start_gid+1,last_move=gid,
                low_N=q[0],peak_N=q[1],M5_peak_deg=q[2],M6_peak_deg=q[3],min_K=min(x['K'] for x in p),
                entry_clearance_below_tank_mm=-top(p[0]),exit_clearance_below_tank_mm=-top(p[-1]),
                feed_range_mm=np.ptp([q0['length'] for q0 in p[h0:h1+1]]),feed_travel_mm=np.abs(np.diff([q0['length'] for q0 in p[h0:h1+1]])).sum(),
                min_in_bay_head_y_mm=min((immersion(x,y) for x,y in pairwise(p[h0:h1+1])),default=immersion(p[h0],p[h0])),
                max_lateral_root_drift_mm=max(np.linalg.norm(np.cross(r['root']-p[h0]['root'],p[h0]['base'][:,0])) for r in p[h0:h1+1]),
                max_rear_drift_mm=np.linalg.norm(np.asarray(v)-v[0],axis=1).max(),max_scan_root_drift_mm=max(np.linalg.norm(r['root']-p[h0]['root']) for r in p[h0:h1+1]),
                max_frame_change_deg=float(np.degrees(Rotation.from_matrix(np.stack([r['base']@p[0]['base'].T for r in p])).magnitude().max())),
                tilt_from_up_deg=angle,**assembly(p[h0]))
            multi.append(entry)
        else:
            q=compact(p)
            swaps.append(dict(from_visit=i,to_visit=i+1,start_s=t_start,end_s=t,seconds=t-t_start,
                         rear_travel_mm=travel(np.stack([rear(p[j]) for j in ix])),root_travel_mm=travel(np.stack([p[j]['root'] for j in ix])),
                         below_floor_bound_mm=-meta['peak_y_mm'],low_N=q[0],peak_N=q[1],M5_peak_deg=q[2],M6_peak_deg=q[3],min_K=min(x['K'] for x in p),
                         first_move=start_gid+1,last_move=gid))
            multi[-1]['transfer_after_s']=t-t_start;multi[-1]['total_with_transfer_s']+=t-t_start
    assert len(shots)==168 and sorted(x['id'] for x in shots)==sorted(xvals)
    assert len(commands)==sumry['knots'] and len(legs)==sumry['knots']-len(parts)
    assert abs(t-sumry['total_s'])<1.e-6 and abs(sum(w['steer_s'] for w in multi)-sumry['scan_s'])<1.e-6
    assert abs(sum(w['total_with_transfer_s'] for w in multi)-t)<1.e-6
    assert not include_samples or len(states)==sumry['frames']
    assert max(x['max_lateral_root_drift_mm'] for x in multi)<1.e-6
    if not ALLOW_FEED:assert max(x['max_scan_root_drift_mm'] for x in multi)<1.e-6
    sumry.update(allow_feed_between=ALLOW_FEED,
                 visits_with_axial_changes=int(sum(x['feed_range_mm']>1e-6 for x in multi)),
                 largest_feed_range_mm=max(x['feed_range_mm'] for x in multi),
                 total_interior_feed_mm=sum(x['feed_travel_mm'] for x in multi),
                 min_in_bay_head_y_mm=min(x['min_in_bay_head_y_mm'] for x in multi),
                 max_lateral_root_mm=max(x['max_lateral_root_drift_mm'] for x in multi))
    serial_summary(sumry,shots,multi,swaps,allp,marks,angles)
    sumry.update(resolution=meta['grid'],motion_legs=len(legs),settle_per_id_s=1.5,hold_per_id_s=10.,unique_targets=len(set(k for k in tags if k)),
        max_correction_mm=float(max(r['correction_mm'] for r in allp)),max_force_delta_N=float(max(r['force_delta'] for r in allp)))
    jsonfile(dest/'summary.json',sumry)
    save_rows(dest/'visits.csv',multi);save_rows(dest/'captures.csv',shots);save_rows(dest/'transfers.csv',swaps)
    save_rows(dest/'commands.csv',commands);save_rows(dest/'segments.csv',legs)
    if include_samples:save_rows(dest/'samples.csv.gz',states)
    np.savez_compressed(dest/'replay.npz',**batch(poses,'fixed_168'),keys=np.array(tags))
    jsonfile(dest/'mission.json',parts)
    print('written',dest,clock(t),len(multi),count,flush=True)
    return sumry
def export(ref,grid,dest):
    base=enhanced(Z,grid) if grid>8 else Z
    return emit(Scene(),read_route(ref),base,dest)
if __name__=='__main__':export(sys.argv[1],int(sys.argv[2]),Path(sys.argv[3]) if len(sys.argv)>3 else OUT)
