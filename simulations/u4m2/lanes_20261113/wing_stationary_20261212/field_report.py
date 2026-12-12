"""Generate the field notes and a compact comparison from frozen route tables."""
import csv
from pathlib import Path
import json
import sys
import numpy as np
from scorecards import modes,clock,rows,revised_groups
from sensitivity import tabulate,guard_counts,slowing

HERE=Path(__file__).resolve().parent
REL="simulations/u4m2/lanes_20261113/wing_stationary_20261212"
BASE="17bffd992778b813bc5512098c68aeeea28f11ea"
NAMES=['axial','locked','short','fast','balance']
def table(file,records):
    with file.open('w',newline='',encoding='ascii') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)

def lean(m):
    s=m.s
    edges={(item['stage'],item['visit'],item['sample']) for item in m.reference}
    assert len(m.reference)==174
    return dict(mode=m.code,folder=m.name,visits=s['visits'],unique_ids=s['unique_targets'],
        one_shot_visits=s['singles'],minimum_shots=m.shallow,maximum_shots=s['peak_per_visit'],
        feeds=s['visits_with_axial_changes'],span_within_scan_mm=s['largest_feed_range_mm'],
        travel_within_scan_mm=s['total_interior_feed_mm'],largest_span_whole_visit_mm=m.full_span,
        smallest_support_length_at_commands_mm=float(m.state['shaft_mm'].min()),
        largest_support_length_at_commands_mm=float(m.state['shaft_mm'].max()),
        span_at_all_commands_mm=float(np.ptp(m.state['shaft_mm'])),minimum_including_chords_mm=m.minimum,span_including_chords_mm=m.all_span,largest_rear_drift_mm=s['max_rear_mm'],
        largest_lateral_error_mm=s['max_lateral_root_mm'],largest_mount_rotation_deg=s['max_rotation_deg'],
        setup_count=s['transfers'],outside_rear_path_mm=s['cumulative_exterior_support_travel_mm'],
        seconds_in=s['sum_entry_s'],seconds_between_holds=s['scan_s'],seconds_out=s['sum_exit_s'],
        seconds_outside=s['transfer_s'],seconds_settling=s['settle_s'],seconds_imaging=s['imaging_s'],
        seconds_total=s['total_s'],elapsed=clock(s['total_s'],2),
        states=s['frames'],sweeps=s['checks'],min_N=s['peaks'][0],peak_N=s['peaks'][1],
        peak_M5_deg=s['peaks'][2],peak_M6_deg=s['peaks'][3],peak_U_deg=s['max_upper_turn_deg'],
        min_tangent=s['min_K'],max_residual_Nm=s['max_residual'],roles=len(m.reference),
        reference_locations=len(edges),max_stiffness_relative_error=max(float(u['relative_error'])for u in m.reference),
        number_of_candidates=m.proof['catalogue_count'],packing_witness=m.proof['witness_size'],
        proved_visits_in_catalogue=m.proof['trip_count'])

def notes(root,kit=False):
    targetdir='routes' if kit else 'results'
    path=root/targetdir
    plans=modes([path/item for item in NAMES])
    a,b,c,d,e=plans
    s=a.s
    comp=[lean(m)for m in plans]
    table(path/'comparison.csv',comp)
    table(path/'outside_shaft.csv',[dict(mode=m.code,**row)for m in plans for row in m.transfers])
    n=s['visits']
    data=comp[0]
    span=max(a.visits,key=lambda v:float(v['feed_range_mm']))
    r=s['panel_counts']
    assert r=={'A1':80,'A2':63,'A3':25}
    assert all(m.s['unique_targets']==168 for m in plans)
    rel=REL+'/' if kit else ''
    locator=rel+'../wing_oval_20261212/results/bay/'
    evidence=rel+'results/'
    precursor=rows(HERE/'results/previous_motion.csv')
    m0=[float(x['rear_max_chord_mm'])for x in precursor]
    assert len(m0)==12
    old=sum(float(x['rear_chord_travel_mm'])for x in precursor)
    label=lambda x:clock(x,2)
    message=[]
    def say(z=''):
        message.append(z.strip()+'\n')
    say(f"""# Fixed-mount inspection through the lower oval

**12 December 2026 · U4+M2 · 500 g · Quasi-static simulation**

The selected schedule has **{n} insertions and 168 distinct capture holds**. It takes **{label(s['total_s'])}** on the modeled clock. Each visit covers {a.shallow} to {s['peak_per_visit']} fasteners. The arm enters from below, steers and telescopes inside the bay, then leaves through the same oval. The rear fixture keeps one position and orientation, including roll, from the start of insertion through withdrawal. It changes station {n-1} times while fully outside.

The result is simulated optical and mechanical coverage of a list of fasteners. No thermograms were acquired. Detection accuracy, surface-area coverage and hardware readiness remain unestablished.""")
    if kit:
        say("[Static inspection plan](ASRC-168-Fixed-Mount-Plan.pdf) · [Visit and tension workbook](ASRC-168-Fixed-Mount-Schedule.xlsx) · [Evidence checksums](SHA256SUMS.txt)")
    say(f"[Comparison data]({targetdir}/comparison.csv) · [Ordered visits]({targetdir}/axial/visits.csv) · [All 168 exposures]({targetdir}/axial/captures.csv) · [Transfer details]({targetdir}/axial/transfers.csv) · [Limits and extremes]({targetdir}/axial/summary.json)")
    say("""## 1. Which route to use

Select a whole schedule. Its entry poses, shot order, force histories, transfers and timing are coupled. Each row below uses the same payload, sole entry, target list and acceptance limits.

| Mode | Visits | Singletons | Visits with scan feed | Maximum scan span | Rear travel outside | Time including holds |
|---|---:|---:|---:|---:|---:|---:|""")
    for m in plans:
        p=m.s
        message.append(f"| [{m.code} · {m.title}]({targetdir}/{m.name}/visits.csv) | {p['visits']} | {p['singles']} | {len(m.active)} | {p['largest_feed_range_mm']:.2f} mm | {p['cumulative_exterior_support_travel_mm']/1000:.3f} m | {label(p['total_s'])} |\n")
    say(f"""
Compared with locking feed throughout the scan (B), A saves **{b.s['visits']-n} insertions and {label(b.s['total_s']-s['total_s'])}**. Use C if the available stroke between exposures is limited to 40 mm. All schedules still need much more travel for entry and withdrawal.

The previous 12-visit route moved the rear support during the scan on all 12 visits. Its maximum pairwise support displacements were {min(m0):.2f}–{max(m0):.2f} mm per visit. The sum of the chords between consecutive exposure positions was {old:.2f} mm. The [previous motion ledger]({evidence}previous_motion.csv) explains why that route cannot serve as a fixed-mount baseline.""")
    changes=revised_groups(a,d)
    table(path/'connected_groups.csv',changes)
    diff=d.s['total_s']-s['total_s']
    say(f"""### Reducing the schedule from 20 visits to 19

A and the previous 20-visit schedule D share 12 groups containing 100 fasteners. Eight groups in D become seven in A. These seven account for all 68 remaining IDs, each with a separate stationary capture. A takes {abs(diff):.2f} seconds {'less' if diff>=0 else 'more'} than D with the same settling and imaging allowances. Insertion and withdrawal together take {s['sum_entry_s']+s['sum_exit_s']:.2f} seconds in A versus {d.s['sum_entry_s']+d.s['sum_exit_s']:.2f} seconds in D. Outside motion takes {s['transfer_s']:.2f} seconds versus {d.s['transfer_s']:.2f} seconds.

- A2-037, A2-040 and A2-043 join A2-001 in a 26-target upper-skin pass. This shortens the neighboring upper group enough for it to include A1-036 and A1-040 on the lower skin.
- The revised 18-target pass keeps the head inside the tank across the panel change. An initial probe sweep between A2-035 and A1-036 failed. Five intermediate poses repaired that segment in the first motion check. The revised commands then passed the loaded checks described below.
- Five smaller groups collect the remaining 24 lower-skin targets. Earlier 19-visit assignments missed A1-064 or A1-052. Both IDs now have valid holds. Redistribution does not combine exposures.

The [reassignment ledger]({targetdir}/connected_groups.csv) gives capture order. A prior visit can appear on several rows when its members split.

| Visit in A | Holds | Scan span | Visit numbers in D | First and last ID in A |
|---:|---:|---:|---|---|""")
    for rec in changes:
        seq=rec['targets'].split()
        message.append(f"| {rec['visit']} | {rec['holds']} | {rec['span_mm']:.2f} mm | {rec['previous_visits']} | {seq[0]} to {seq[-1]} |\n")
    say("""### Setting the fixture before insertion

The rear position is chosen along the rail before insertion. A trial 120 mm minimum exposed shaft length applies at visit commands. Length can be shorter between commands during an exterior rotation. For selected fixtures a half-turn of the frame about the shaft exchanges the up/down and right/left tendon commands in each group. This is a preset outside the tank. The camera and heating footprint are checked in the resulting orientation. Real cable routing, image orientation and available stroke need separate checks.

A linear program overlaps axial travel and steering during insertion and withdrawal. The loaded sweep checks are repeated on the resulting trajectory. Reducing external motion can change the order of otherwise unchanged groups.""")
    say(f"""## 2. Motion and time

- Start with the large oval facing down. The outside skin is at Y = 0, gravity is along negative Y and the initial insertion has positive Y. Tilt ranges from {s['min_entry_tilt_deg']:.2f}° to {s['max_entry_tilt_deg']:.2f}° from upward vertical. Both round openings remain unavailable.
- During a visit the moving arm root obeys `root = rear + shaft_length * rail_axis`. The axis is the first column of the base frame. The maximum rear displacement was {s['max_rear_mm']:.3g} mm and the maximum transverse arm-root displacement was {s['max_lateral_root_mm']:.3g} mm. The largest frame change was {s['max_rotation_deg']:.3g}°. These are numerical roundoff.
- During each hold the shaft and the twelve commands are stationary. The phase called *Locked steering* refers to the fixture lock. Mode A can still slide axially between holds. The minimum modeled in-bay head bound during scanning is {s['min_in_bay_head_y_mm']:.3f} mm above the opening plane. There is no hidden withdrawal between targets.
- Visit {span['visit']} needs the largest scan span of **{s['largest_feed_range_mm']:.3f} mm**, measured from the shallowest to the deepest point. The largest movement from a first hold is {s['max_scan_root_mm']:.3f} mm. Total absolute axial travel during scanning is {s['total_interior_feed_mm']:.2f} mm.
- Including entry and withdrawal, one visit needs up to **{a.full_span:.2f} mm** of stroke. Exposed lengths at mission commands span {data['smallest_support_length_at_commands_mm']:.2f} to {data['largest_support_length_at_commands_mm']:.2f} mm. Between commands the [exterior chord calculation]({targetdir}/outside_shaft.csv) gives an overall minimum of {a.minimum:.3f} mm and a full travel range of {a.all_span:.3f} mm. The rear reaches {abs(a.ymin):.1f} mm below the skin at a station. Allow additional space for the actual stage, motor, cables and guards.
- The model requires full exit before moving the fixture. The highest conservative arm or probe bound on an exterior change is {s['highest_transfer_y_mm']:.3f} mm relative to the opening plane. The longest exterior support move is {s['largest_exterior_switch_mm']:.1f} mm.

| Clock component | Seconds |
|---|---:|
| Insertion | {s['sum_entry_s']:.3f} |
| Steering and scan feed | {s['scan_s']:.3f} |
| Withdrawal | {s['sum_exit_s']:.3f} |
| Outside reconfiguration | {s['transfer_s']:.3f} |
| Settling, 1.5 s per ID | {s['settle_s']:.3f} |
| Imaging and heating allowance, 10 s per ID | {s['imaging_s']:.3f} |
| Total | **{s['total_s']:.3f}** |

The clock allows concurrent motion. The time for a commanded leg is the maximum of arm-root and support travel divided by 30 mm/s, the angular rate bound divided by 10°/s, the largest free-length change divided by 12 mm/s, and 1 ms. The 168 holds consume 1,932 s. These rates and holds are planning assumptions. Initial setup, final parking, acceleration, latch operations, thermal recovery, human handling and processing are excluded.""")

    tabulate(path,plans)
    g=guard_counts(a)[2]
    times=slowing(a)
    alt=next(t for t in times if t['ramp_s']==.25 and t['outside_overhead_per_change_s']==30.)
    say(f"""### Timing and margin sensitivity

With a 30 mm/s cap on shaft travel, 0.25 s ramps, full stops at motion knots and 30 seconds of setup after each of the {s['transfers']} withdrawals followed by another visit, the same commands would take {label(alt['total_s'])}. These [timing cases]({targetdir}/clock_scenarios.csv) illustrate assumed delays. They do not predict the measured operating time.

All 168 holds pass the nominal checks. If each hold must also retain 0.01 N of tension margin, 0.01° of bend margin, 0.01 mm of clearance beyond the modeled envelope and 0.01 mm of front-range margin, **{g['all_four_spares']} of 168** satisfy all four conditions. The shortfalls affect {g['below_tension_N']} holds for tension, {g['below_bend_deg']} for bend, {g['below_geometry_mm']} for clearance and {g['below_grid_mm']} for working distance. The counts overlap. These illustrative increments use different units. No manufacturing tolerance or success probability is implied. See the [per-ID reserves]({targetdir}/pose_reserves.csv) and [guard sweep]({targetdir}/additional_guards.csv).""")
    roll=json.loads((path/'axial/roll_audit.json').read_text())
    assert roll['all_corner_rejected_either_order']==roll['all_corner_label_disagreements']==0
    assert roll['negative_static_and_moving_tests']==672
    say(f"""## 3. What a capture means

The [source record]({locator}source_evidence.json) describes three registered CAD solids and a 67,878-triangle simulation bay. The source does not provide a fully closed tank. Simulation-only closures are 5 mm thick. The oval is approximately 260.496 by 515.088 mm. The registered cavity, target order and gravity remain unchanged. [Target IDs and coordinates]({locator}targets.json) are indexed as A1 (80 lower), A2 (63 upper), and A3 (25 end). Each is assigned exactly once.

For each settled hold the engine checks all five target samples independently with camera and heating-footprint rays. Both sets must hit the correct part first and agree with the requested sample distances to within 0.85 mm. The model uses the original incidence, aperture, field and focus checks, including the 32° incidence limit, 60–82 mm depth window and a nine-point 3–28 mm front standoff test. It uses different optical and heating reference planes. It does not calculate temperature histories or energy delivery.

The 168 holds therefore represent 840 camera rays, 840 heating rays and 1,512 front-grid checks. Front standoff ranges from **{s['low_window']:.6f} to {s['high_window']:.6f} mm**. The upper extreme occurs at {s['worst_standoff_id']}. Maximum first-intercept error is {s['max_hit_error_mm']:.3g} mm. The minimum ray clearance bound to the shaft and nonadjacent arm is {s['least_arm_ray_gap_mm']:.3f} mm.

## 4. Force, bending and clearance limits

The model uses a 500 g head, a 28 mm center-of-mass offset, 12 tendons and eight rod cells per module. Motion uses the prescribed free lengths of the twelve winches. The arm envelope is 63 mm in diameter, the support shaft is 40 mm in diameter and the probe box is 24 × 32 × 66 mm. These simplified envelopes must clear the modeled tank by 5 mm plus a 0.5 mm CAD allowance.

| Quantity in A | Observed | Gate |
|---|---:|---:|
| Lowest tension | {s['peaks'][0]:.6f} N | at least 2.5 N |
| Highest tension | {s['peaks'][1]:.6f} N | at most 26 N |
| Maximum of U1–U4 | {s['max_upper_turn_deg']:.6f}° | at most 100° each |
| Maximum M5 | {s['peaks'][2]:.6f}° | at most 98° |
| Maximum M6 | {s['peaks'][3]:.6f}° | at most 24° |
| Scaled tangent minimum | {s['min_K']:.7f} | greater than 1e-7 |
| Maximum residual | {s['max_residual']:.4g} N m | at most 2e-7 N m |
| Nonlocal self-gap | {s['min_self_mm']:.4f} mm | nonnegative |
| Extra arm clearance at holds | {s['min_pose_arm_spare_at_capture_mm']:.7f} mm | above the 5.5 mm gate |
| Extra probe clearance at holds | {s['min_pose_probe_spare_at_capture_mm']:.7f} mm | above the 5.5 mm gate |

The small positive reserves are critical. The two mesh comparison values reported by the prior CAD registration were 0.140874 and 0.033159 mm. Both exceed the smallest extra clearance at a hold. The 0.5 mm allowance is retained, but the remaining sliver cannot absorb a second unmodeled error of that size. Hold margins do not establish an exact minimum clearance throughout an interpolated move. The fixture, hoses, brackets and environmental obstructions outside the tank are absent.

### Where to check first

| Limiting event | Visit | Move | Target or phase | Channel | Elapsed |
|---|---:|---:|---|---|---:|""")
    for k,x in s['extremes'].items():
        v={'min_tension':'Minimum tension','max_tension':'Maximum tension','M5':'M5 bend','M6':'M6 bend','stiffness':'Tangent minimum','residual':'Largest residual'}[k]
        message.append(f"| {v} | {x['visit']} | {x['segment']} | {x['exposure'] or x['phase']} | {x['rope'] or '—'} | {label(x['elapsed_s'])} |\n")
    say(f"""## 5. Search and verification

1. Recompute simultaneous gravity-loaded poses for candidate groups on one common fixture. Allow independent axial travel between holds in feed-enabled schedules. Optimize grouping, remove duplicated shots, require an entry and withdrawal, and insert re-solved waypoints at failed links. The projected poses used in inverse initialization never count as captures.
2. Solve discrete coverage first and minimize single-target visits second. A uses {data['number_of_candidates']} candidate schedules of individual visits. The integer program gives {n} as its minimum and {s['singles']} singletons. A separate incompatible-ID witness has size {data['packing_witness']}. The [selection ledger]({targetdir}/axial/selection.json) and [candidate catalogue]({targetdir}/axial/catalogue.json) allow both bounds to be checked. This result applies only within the saved catalogue. The continuous workspace has no global lower bound from this search.
3. Optimize the open tour, allowing reversed visits. Feed measured simulation costs for actual exterior moves back into the ordering problem. Endpoint estimates for unused moves, the finite set of frames and local inverse solutions preclude a global minimum-time claim. The 32-subdivision checks apply to the selected schedules. Unselected candidates may only have screening results.
4. Replay {s['motion_legs']:,} commanded motion legs in A. Use 32 subdivisions on changing winch or base-orientation commands, endpoint sweeps on rigid axial moves, and both the direct sweep and loaded substeps where applicable. Count {s['frames']:,} logged states and {s['checks']:,} swept checks. Shared boundaries can occur twice in the ledger. A sampled equilibrium followed by enveloped chords is a numerical screen. It does not bound every nonlinear equilibrium between samples.
5. Compare against the prior tangent implementation at every capture plus the two tension extremes, two bend extremes, minimum tangent and maximum residual. Some roles coincide. A has {data['roles']} rows at {data['reference_locations']} distinct replay locations. Its maximum relative tangent difference is {data['max_stiffness_relative_error']:.6g} against a 0.005 threshold. Both implementations use the same rod discretization. The [derivative spot checks]({evidence}solver_checks.csv) and [reference comparisons]({targetdir}/axial/reference.csv) address implementation consistency. Positive quasi-static tangent stiffness does not establish dynamic stability.

### Probe sweep consistency

The [corner-order check]({targetdir}/axial/roll_audit.json) repeats all {roll['visit_chords']} in-visit command chords after reversing the numbering of the probe corners without changing its volume. The previous single-corner test changed its decision on {roll['single_corner_label_disagreements']} chords. Checking separating planes from every corner gives zero disagreements and zero failed in-visit chords for either order. The same check rejects all 672 deliberately intersecting static and moving controls across the 168 targets. These controls exercise the algorithm. Physical camera and thermal response remain untested.

### Unsuccessful trials and limits

A direct in-bay segment close to a wall can fail even when both endpoints satisfy the limits. For example, the early roof transfer around A2-027 through A2-045 fell to about 2.4990 N, below the lower bound. A first end-wall chord failed a body sweep. These versions were rejected. Additional intermediate commands were solved and checked. The three-hold transfer between A1-043, A1-047 and A2-030 initially left the inner row without a complete assignment. Two alternatives for the right rear row could cover A1-059 or A1-061 individually. Neither covered both with A1-063 through A1-078. A common installation was initialized from the two solutions, then all eleven holds, the bends connecting them and the retraction were solved again. Only the final connected group is credited in the reduced-count schedule.

An exterior proposal in an earlier benchmark produced a reference residual of about 2.59e-7 N m. That proposal was excluded. The retained comparison used an adjusted outside position and winch command and kept the original residual gate. Storage of an earlier trial or an inverse solution never authorizes hardware execution.

## 6. Read the files

| Evidence for A | Use |
|---|---|
| [Visits]({targetdir}/axial/visits.csv) | Fixture points, axes, order, timing, feed travel, entry and exit clearance |
| [Captures]({targetdir}/axial/captures.csv) | Unique IDs, panel and head coordinates, optical checks, 12 forces, 12 free lengths and bends |
| [Outside transfers]({targetdir}/axial/transfers.csv) | Time, travel, loads and below-plane bounds after withdrawal |
| [Commands]({targetdir}/axial/commands.csv) | Zero-based command index, pose and dwell times |
| [Segments]({targetdir}/axial/segments.csv) | Move-level extrema and intermediate sample counts |
| [Samples]({targetdir}/axial/samples.csv.gz) | Full recorded state ledger, including the transitions |
| [Replay]({targetdir}/axial/replay.npz) and [mission]({targetdir}/axial/mission.json) | Numerical inputs and ordered block boundaries. The stop index is exclusive. |
| [References]({targetdir}/axial/reference.csv) | Original solver comparisons including repeated roles |

Units are mm, N, degrees and seconds unless a column states otherwise. Each capture has three groups (A, B, C), each ordered up, right, down, left. Free lengths are model coordinates. Encoder offsets, spool radii, friction losses and cable compliance still require calibration.""")
    say(f"""## 7. Reproduce the saved results

The source base is `{BASE}` with local oval-entry, tension, limits, reserve and fixed-fixture studies. The scene and load inputs are frozen with this analysis. Python 3.12.14 and GNU C++ 14.2.0 on Linux were used. See [the replay checker]({rel}recheck.py), [sweep implementation]({rel}locked_geometry/swept.cpp), [rod tangent]({rel}response.cpp) and [shared-rail search]({rel}joint_slack.py).

The replay starts from the archived actuator and geometry arrays. It does not require the development caches. The catalogue supports reproducing the assignment minimum. The complete history of unsuccessful inverse starts is outside this distribution.""")
    if kit:
        say("""Run from the extracted evidence folder. Use the [environment versions](requirements.txt) for a full replay and a C++ compiler with standard Linux development headers. The quick check uses NumPy and the ranking check also uses SciPy. Keep Python assertions enabled.

```bash
python verify.py --integrity
python verify.py axial --rank --also routes/locked --also routes/short --also routes/fast --also routes/balance
python verify.py axial --full --legacy --visit 1
python verify.py axial --rank --full --legacy
python simulations/u4m2/lanes_20261113/wing_stationary_20261212/roll_audit.py routes/axial new-roll.json
```

The visit option checks the selected visit and the following exterior move, when present. Omit it to reconstruct the whole route. Use `locked`, `short`, `fast` or `balance` to replay B, C, D or E respectively. The folder named `fast` is the earlier D schedule. The selected 19-visit schedule is `axial`. The 20-visit comparison uses its own historical catalogue. Only the selected schedule has the new regrouping.""")
    else:
        say("""Run the checks from this study folder in the analysis environment.

```bash
python recheck.py results/axial --rank --also results/locked --also results/short --also results/fast --also results/balance
python recheck.py results/axial --full --legacy
python roll_audit.py results/axial new-roll.json
python scorecards.py exports results/axial results/locked results/short results/fast results/balance
python check_exports.py exports results/axial results/locked results/short results/fast results/balance
```""")
    say("""## 8. Next checks

1. Check the actual mounting coordinates, available stroke and space for the support, drive, hoses and camera. Re-register missing tank surfaces and internals against measured geometry.
2. Use a dry nonhazardous mock-up, starting with clearance and control checks. Calibrate the winch coordinates, pretension, guide friction, hysteresis and static deflection. Re-run the route with measured uncertainty before powered inspection trials.
3. Check the heating footprint and dwell on representative targets with known defects. Establish thermal recovery time and false-positive and false-negative rates before using the planning time as an operating estimate. No fuel-service authorization is implied.""")
    (root/'README.md').write_text('\n'.join(''.join(x) if isinstance(x,list) else x for x in message).replace('|\n\n|','|\n|').rstrip()+'\n',encoding='utf-8')
    return comp
if __name__=='__main__':notes(Path(sys.argv[1]),'--kit' in sys.argv)
