"""An independent factor-of-two refinement of a fixed-rail loaded replay.

Use the original command endpoints for the odd samples. Averaging the forces
or the already-discretized shapes would not reproduce nonlinear equilibrium.
Each supplementary point has a fresh tangent and two swept tank checks.
"""
from pathlib import Path
import csv
import json
import numpy as np


def extremes(rows):
    return dict(
        lowest_tension_N=min(min(v['tension'])for v in rows),
        highest_tension_N=max(max(v['tension'])for v in rows),
        max_U_deg=max(max(v['bend'][:4])for v in rows),
        max_M5_deg=max(v['bend'][-2]for v in rows),
        max_M6_deg=max(v['bend'][-1]for v in rows),
        min_tangent=min(v['K'] for v in rows),
        min_self_gap_mm=min(v['self_gap'] for v in rows),
        max_residual_Nm=max(v['residual']for v in rows),
    )


def refine_motion(e,tag,labels,original,loaded,ix,meta):
    from gate_checks import (shape,interior,cap,bridge,rear,top,below_bound,route_integrity,check_ref)
    free=tag['transfer']
    grid=int(tag['grid'])
    assert grid==32
    updated=[];tags=[]
    worst=np.zeros(6);where=None
    extra=0;peak=-1.e10
    for i,(beg,end)in enumerate(zip(ix,ix[1:])):
        assert end-beg in (1,grid)
        a,b=original[i:i+2]
        if end-beg==1:
            updated.append(loaded[beg]);tags.append(labels[beg])
            continue
        for j in range(beg,end):
            u=(j-beg+.5)/grid
            old,new=loaded[j:j+2]
            try:
                r=check_ref(interior(a,b,u,free=free))
                assert cap(r)
                np.testing.assert_allclose(rear(r),(1.-u)*rear(a)+u*rear(b),rtol=0.,atol=1.e-6)
                left,c,right=shape(old),shape(r),shape(new)
                for x,y in ((left,c),(c,right)):
                    result=bridge(e.G,x,y)[0]
                    if result:raise ValueError(('sweep code',result))
                if free:
                    peak=max(peak,below_bound(old,r),below_bound(r,new))
                    assert peak<=-5.50001
                k=tag['first']+i
                delta=c[0]-.5*(left[0]+right[0])
                err=np.array([
                    np.linalg.norm(delta,axis=1).max(),
                    np.linalg.norm(delta[-1]),
                    np.linalg.norm(c[1]-.5*(left[1]+right[1]),axis=1).max(),
                    np.max(abs(r['tension']-.5*(old['tension']+new['tension']))),
                    np.max(abs(r['bend']-.5*(old['bend']+new['bend']))),
                    abs(r['K']-.5*(old['K']+new['K']))])
                if err[2]>worst[2]:where=(k,2*(j-beg)+1)
                worst=np.maximum(worst,err)
                updated.extend([old,r])
                tags.extend([labels[j],''])
                extra+=1
            except (AssertionError,ValueError,np.linalg.LinAlgError)as ex:
                raise ValueError(('refinement',tag['visit'],free,i,j-beg,u,str(ex)))from ex
    updated.append(loaded[-1]);tags.append(labels[-1])
    assert extra==grid*meta['changes'] and len(updated)==len(loaded)+extra
    if not free:
        route_integrity(tags,updated,tag['targets'])
        for extent in ([top(v)for v in updated],[shape(v)[1][:,1].max()for v in updated]):
            above=np.array(extent)>0
            assert np.count_nonzero(above[1:]&~above[:-1])==1
            assert np.count_nonzero(~above[1:]&above[:-1])==1
    results=extremes(updated)
    return dict(visit=tag['visit'],stage='transfer' if free else 'visit',base_states=len(loaded),
        inserted_states=extra,total_states=len(updated),extra_half_interval_tests=2*extra,
        tests_at_double_grid=meta['bridge_tests']+extra,**results,
        midpoint_node_error_mm=worst[0],midpoint_tip_error_mm=worst[1],
        midpoint_corner_error_mm=worst[2],midpoint_force_difference_N=worst[3],
        midpoint_bend_difference_deg=worst[4],midpoint_tangent_difference=worst[5],
        corner_error_from_knot=where[0] if where else '',fraction_over_64=where[1] if where else '',
        highest_added_transfer_bound_mm=peak if free and extra else '')


def checkpoint(folder,rows,finished=False):
    folder=Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    p=folder/'subdivisions.csv'
    with p.open('w',newline='',encoding='ascii') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    s=dict(complete=finished,subdivisions=64,blocks=len(rows),visit_count=sum(r['stage']=='visit'for r in rows))
    for k in ['base_states','inserted_states','total_states','extra_half_interval_tests','tests_at_double_grid']:
        s[k]=sum(r[k]for r in rows)
    for k in list(rows[0])[7:-3]:
        op=min if k.startswith(('min_','lowest_')) else max
        s[k]=float(op(r[k]for r in rows))
    (folder/'refinement.json').write_text(json.dumps(s,indent=2,allow_nan=False)+'\n',encoding='ascii')
    if finished:print('REFINEMENT |',s['total_states'],'states |',s['tests_at_double_grid'],'sweeps | max midpoint corner error (mm)',s['midpoint_corner_error_mm'],flush=True)
