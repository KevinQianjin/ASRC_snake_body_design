"""Stress the timing assumptions and measure slack without replacing the replay.

All scenarios keep the archived quasi-static paths. The extra rate cap and
normalized trapezoids are diagnostics. They do not represent a motor model.
No recapture time or uncertainty distributions are inferred.
"""
from pathlib import Path
import csv
import numpy as np


def exposure_margins(m):
    records=[]
    for row in m.captures:
        forces=[(x[:-2], float(v))for x,v in row.items() if x.endswith('_N') and x[0:2] in ('A_','B_','C_')]
        assert len(forces)==12
        tight=min(forces,key=lambda u:min(26.-u[1],u[1]-2.5))
        a=dict(mode=m.code,order=int(row['order']),id=row['id'],visit=int(row['visit']),
          limiting_tendon=tight[0],nearest_tension_boundary_N=2.5 if tight[1] < 14.25 else 26.,
          reserve_tension_N=min(26.-tight[1],tight[1]-2.5),
          reserve_M5_deg=98.-float(row['M5_deg']),reserve_M6_deg=24.-float(row['M6_deg']),
          reserve_U_deg=100.-max(float(row['U%d_deg'%j]) for j in range(1,5)),
          reserve_arm_mm=float(row['arm_pose_margin_beyond_5_mm']),
          reserve_probe_mm=float(row['probe_pose_margin_beyond_5_mm']),
          reserve_grid_mm=min(28.-float(row['standoff_max_mm']),float(row['standoff_min_mm'])-3.))
        assert min(v for k,v in a.items()if k.startswith('reserve_'))>=-1.e-6
        records.append(a)
    assert len(records)==168
    return records


def guard_counts(m,levels=(0.,.001,.01,.05,.1)):
    records=exposure_margins(m)
    def series(col):return np.array([r['reserve_'+col]for r in records])
    channels=dict(tension=series('tension_N'),bend=np.minimum.reduce([series(k+'_deg')for k in ('M5','M6','U')]),
                  geometry=np.minimum(series('arm_mm'),series('probe_mm')),grid=series('grid_mm'))
    def screen(h):
        low={k:v<h-1.e-8 for k,v in channels.items()}
        bad=np.logical_or.reduce(list(low.values()))
        return dict(mode=m.code,guard_size=h,below_tension_N=int(low['tension'].sum()),
          below_bend_deg=int(low['bend'].sum()),below_geometry_mm=int(low['geometry'].sum()),
          below_grid_mm=int(low['grid'].sum()),below_any=int(bad.sum()),all_four_spares=int((~bad).sum()))
    return [screen(h)for h in levels]


def slowing(m,ramps=(.1,.25,.5),resets=(0.,30.,60.)):
    a=m.state
    arm=a['bases'][:,:,0]*a['shaft_mm'][:,None]
    start=np.array([int(s['from_knot']) for s in m.segments])
    end=np.array([int(s['to_knot']) for s in m.segments])
    times=np.array([float(s['duration_s']) for s in m.segments])
    assert np.all(end==start+1) and np.all(times>0.)
    dv=arm[end]-arm[start]
    # The derivative of norm(u+t*dv) is monotone for nonzero length.
    bound=np.maximum.reduce([np.abs((dv*a['bases'][i,:,0]).sum(axis=1)) for i in [start,end]])
    dwell=m.s['settle_s']+m.s['imaging_s']
    assert abs(times.sum()+dwell-m.s['total_s'])<.00001
    base=np.maximum(times,bound/30.)
    peak=float((bound/times).max())
    cases=[]
    for r in [None,0.,*ramps]:
        dt=times if r is None else np.where(base>r,base+r,2.*np.sqrt(r*base))
        assert np.all(dt>=times-1.e-8)
        for u in resets:
            added=m.s['transfers']*u
            cases.append(dict(mode=m.code,visits=m.s['visits'],full_stops=len(dt) if r else 0,
                ramp_s=r if r is not None else '',shaft_rate_limit_mm_s=30 if r is not None else '',
                outside_overhead_per_change_s=u,additional_setup_s=added,
                peak_shaft_rate_mm_s_on_original_clock=peak,
                moves_above_30_mm_s_on_original_clock=int(np.sum(bound>30.*times+1.e-6)),
                motion_s=float(dt.sum()),hold_s=dwell,total_s=float(dt.sum()+dwell+added)))
    return cases


def tabulate(path,plans):
    for f,fn in [('clock_scenarios',slowing),('additional_guards',guard_counts),('pose_reserves',exposure_margins)]:
        rows=[r for m in plans for r in fn(m)]
        with (Path(path)/(f+'.csv')).open('w',encoding='ascii',newline='') as fp:
            w=csv.DictWriter(fp,fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
