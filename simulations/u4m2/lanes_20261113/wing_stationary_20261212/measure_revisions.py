"""Derive comparisons from ordered exports without reading search caches."""
import csv
import json
import hashlib
from pathlib import Path
import numpy as np
from sensitivity import exposure_margins,guard_counts,slowing,tabulate
from scorecards import read_mode,clock,read,rows

def write(path,records):
    with path.open('w',encoding='ascii',newline='')as fd:
        f=csv.DictWriter(fd,fieldnames=list(records[0]))
        f.writeheader()
        f.writerows(records)

def hold_changes(root,a,origin):
    mapping={r['id']:r for r in exposure_margins(origin)}
    earlier={r['id']:r for r in origin.captures}
    current={r['id']:r for r in a.captures}
    out=[]
    for after in exposure_margins(a):
        t=after['id']
        p,q=mapping[t],after
        old,new=earlier[t],current[t]
        labels=[k for k in p if k.startswith('reserve_')]
        f=min(labels,key=p.get)
        g=min(labels,key=q.get)
        delta=lambda field:float(new[field])-float(old[field])
        payout=max(abs(delta(c))for c in new if c.endswith('_free_mm'))
        peak=max(abs(delta(c))for c in new if c.endswith('_N'))
        rear=max(abs(delta('rear_'+u+'_mm'))for u in 'xyz')
        rail=max(abs(delta(h+u))for h in ('rail_','rail_side_')for u in 'xyz')
        assert max(rear,rail)<1.e-5 and old['visit']==new['visit'] and old['order']==new['order']
        assert q[g]+1.e-5>=p[f]
        out.append(dict(id=t,order=after['order'],visit=after['visit'],peak_free_length_change_mm=payout,
          shaft_change_mm=delta('shaft_mm'),peak_tension_change_N=peak,tip_shift_mm=np.linalg.norm([delta('tip_'+u+'_mm')for u in 'xyz']),
          max_rear_change_mm=rear,max_axis_component_change=rail,old_channel=f[8:],new_channel=g[8:],
          prior_uniform_guard=p[f],new_uniform_guard=q[g],
          prior_meets_extra_001=int(p[f]>=.01-1.e-8),now_meets_extra_001=int(q[g]>=.01-1.e-8)))
    assert len(out)==len(mapping)==168
    write(root/'hold_revisions.csv',out)
    return out

def sensitivity_text(dest,path,plans,origin,selected):
    a=selected
    b=origin
    adjustments=hold_changes(path,a,b)
    tabulate(path,plans)
    entries=guard_counts(b),guard_counts(a)
    before,after=[{m['guard_size']:m['all_four_spares']for m in q}for q in entries]
    affected=[u for u in adjustments if u['peak_free_length_change_mm']>1.e-7]
    maximum=lambda field:max(abs(float(v[field]))for v in adjustments)
    z=slowing(a)
    values=lambda r,t:next(u for u in z if u['ramp_s']==r and u['outside_overhead_per_change_s']==t)
    tags=','.join(u['id']for u in adjustments if not u['now_meets_extra_001'])
    data=[f"""### Retaining the visit count while moving away from the limits

The [accelerated schedule before adjustment]({dest}/sprint/summary.json) took **{clock(b.s['total_s'],2)}**. The [retuned schedule]({dest}/{a.name}/summary.json) keeps its fixture positions, orientations, shot order and coverage. The clock changes by {a.s['total_s']-b.s['total_s']:+.3f} s. Free lengths changed at {len(affected)} captures. The largest change on any winch was {maximum('peak_free_length_change_mm'):.4f} mm. The largest additional change in shaft position at a hold was {maximum('shaft_change_mm'):.4f} mm. The largest change in the modeled arm tip was {maximum('tip_shift_mm'):.4f} mm.

The optimizer adjusted the winches and small amounts of axial feed at settled poses. A proposed change also had to preserve the adjoining loaded sweeps. When a full adjustment failed, the proposal was reduced or dropped. The engine then checked the complete route again. [Compare all 168 holds]({dest}/hold_revisions.csv).

Each extra threshold below is applied separately in N for the twelve forces, degrees for U1 through M6, mm beyond the 5.5 mm geometry screen for arm and probe, and mm inside the 3–28 mm front range. The count requires all four at once. This test examines reserves at the saved holds. It omits shaft margin, image quality, actuator error, transient tracking and detailed contact. It assigns no failure probabilities.

| Extra threshold | Prior holds | Retuned holds |
|---|---:|---:|"""]
    for h in before:data.append(f"| {h:g} | {before[h]} | {after[h]} |")
    data.append(f"""
The [per-hold margins]({dest}/pose_reserves.csv) and [constraint counts]({dest}/additional_guards.csv) locate the remaining near-limit captures. Column names ending in `_pose_margin_beyond_5_mm` in the raw capture tables already subtract the 0.5 mm CAD allowance as well as the 5 mm nominal gap. These local conservative measurements use finite distance search cutoffs, so large positive values can be clipped. A positive uniform guard records the smallest numeric spare under this simultaneous test.

Holds missing at least one +0.01 threshold on the retuned route ({168-after[.01]} in all) include the following complete list.

`{tags.replace(',',', ')}`

### Timing sensitivity on the retuned sequence

The [timing table]({dest}/clock_scenarios.csv) also considers an explicit 30 mm/s limit on the magnitude of the shaft extension rate. The peak rate on the nominal clock is {values('',0.)['peak_shaft_rate_mm_s_on_original_clock']:.6f} mm/s. Ramp examples stop at each motion knot and ramp the normalized progress rate up and down. A move whose reference duration is t takes t + r when t is at least r, and 2 sqrt(t r) otherwise. Both the stop rule and the outside delays are hypothetical. Nonlinear dynamics and settling have not been measured.

| Shaft cap | Ramp each end | Per outside change | Time with all holds |
|---|---:|---:|---:|""")
    for r,t in [('',0.),(0.,0.),(.10,0.),(.25,0.),(.25,30.),(.25,60.),(.50,60.)]:
        item=values(r,t)
        data.append(f"| {'Original clock'if r==''else '30 mm/s'} | {r or 0} s | {t:g} s | {clock(item['total_s'],2)} |")
    return '\n'.join(data)+'\n'

def audit_text(dest,path,a):
    p=path/a.name
    g=read(p/'refinement.json')
    h=read(p/'roll_audit.json')
    assert hashlib.sha256((p/'replay.npz').read_bytes()).hexdigest()==h['input']
    assert g['complete'] and g['base_states']==a.s['frames'] and g['total_states']==g['base_states']+g['inserted_states']
    assert g['tests_at_double_grid']==a.s['checks']+g['inserted_states'] and g['lowest_tension_N']>=2.5 and g['highest_tension_N']<=26.
    assert g['max_U_deg']<=100 and g['max_M5_deg']<=98 and g['max_M6_deg']<=24
    assert g['min_tangent']>1.e-7 and g['max_residual_Nm']<=2.e-7
    assert g['blocks']==len(a.legs) and g['visit_count']==len(a.visits)
    assert h['all_corner_rejected_either_order']==0 and h['all_corner_label_disagreements']==0
    assert h['negative_static_and_moving_tests']==672
    return f"""### Independent replay at twice the motion resolution

The [64-subdivision run]({dest}/{a.name}/refinement.json) retained the same rod model and doubled the resolution in command space only. The solver added **{g['inserted_states']:,}** fresh equilibria and swept both half intervals. With the 32-subdivision samples, the refined route contains **{g['total_states']:,} states and {g['tests_at_double_grid']:,} sweeps** by the same counting rule. The [block ledger]({dest}/{a.name}/subdivisions.csv) covers every visit and exterior change.

| Refined quantity | Value |
|---|---:|
| Tension range | {g['lowest_tension_N']:.7f} to {g['highest_tension_N']:.7f} N |
| Maximum U bend | {g['max_U_deg']:.7f}° |
| Maximum M5 and M6 | {g['max_M5_deg']:.7f}° and {g['max_M6_deg']:.7f}° |
| Minimum tangent | {g['min_tangent']:.7f} |
| Maximum residual | {g['max_residual_Nm']:.4g} N m |
| Largest midpoint force difference | {g['midpoint_force_difference_N']:.6g} N |
| Largest midpoint bend difference | {g['midpoint_bend_difference_deg']:.6g}° |
| Largest midpoint probe corner difference | {g['midpoint_corner_error_mm']:.6g} mm |

Midpoint differences compare a fresh midpoint to linear interpolation between the two adjacent 32-grid solutions. These values do not bound the unobserved extrema. The new check does not address cell-count convergence of the rod model, loads in a real guide, or the effect of actuator transients.

The [probe symmetry test]({dest}/{a.name}/roll_audit.json) also reverses both transverse axes, preserving the rectangular volume. Of {h['visit_chords']} in-visit command chords, {h['single_corner_label_disagreements']} changed result under the earlier single-corner implementation. The updated check adds separating directions generated by all corners. The support along each direction encloses all 16 endpoint corners and retains the rotational sag bound and full padding. There were zero disagreements. All 672 synthetic overlaps were rejected, covering stationary and moving probes in both labellings at every target. These controls test specific failure modes. They do not establish that an arbitrary collision will always be found."""

def partial_text(dest,path):
    folder=path/'gaps19'
    prior=read(folder/'before'/'gap.json')
    newer=read(folder/'expanded'/'gap.json')
    sub=read(folder/'substitutions.json')['strip_054']
    new=sub['proof']['A1-054']['standoff_max_mm']
    assert set(newer['possible_omissions_for_all_but_one'])=={'A1-052','A1-064'}
    return f"""### Why the first two 19-group proposals remain incomplete

The [initial catalogue]({dest}/gaps19/before/gap.json) has {prior['catalogue_rows']} entries. It permits a best 19-group assignment with 167 IDs and A1-064 absent. In one attempted alternative a peripheral range ray at A1-054 missed the top of the lower panel and hit farther down. The [excluded pose]({dest}/gaps19/excluded_054.npz) has a maximum range of 30.651 mm. Fitting against the actual edge moved the ray inboard. This achieved {new:.6f} mm with the full CAD test. The six-target substitution passed {sub['states']:,} loaded states and {sub['sweeps']:,} swept checks.

The [expanded catalogue]({dest}/gaps19/expanded/gap.json) has {newer['catalogue_rows']} entries. The new group covers A1-054 through A1-064 but leaves A1-052 open. The two [partial assignments]({dest}/gaps19/assignments.json) reuse 17 visits of mode D covering 155 targets. The affected strip has 13 targets. Each variant adds two six-target groups, so it covers only 167 of 168. Each additional group has a [standalone verification]({dest}/gaps19/substitutions.json). No complete exterior tour or execution time is credited for these assignments.

The set-cover proof checks each possible omission inside a set of 20 mutually incompatible IDs in each frozen bank. Removing an ID outside that set cannot reduce its size. The result is limited to these dated candidate sets. New postures or an alternate assignment can change the bound."""
