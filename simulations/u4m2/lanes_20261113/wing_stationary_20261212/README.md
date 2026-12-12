# Fixed-mount inspection through the lower oval

**12 December 2026 · U4+M2 · 500 g · Quasi-static simulation**

The selected schedule has **19 insertions and 168 distinct capture holds**. It takes **45:19.95** on the modeled clock. Each visit covers 3 to 29 fasteners. The arm enters from below, steers and telescopes inside the bay, then leaves through the same oval. The rear fixture keeps one position and orientation, including roll, from the start of insertion through withdrawal. It changes station 18 times while fully outside.

The result is simulated optical and mechanical coverage of a list of fasteners. No thermograms were acquired. Detection accuracy, surface-area coverage and hardware readiness remain unestablished.

[Comparison data](results/comparison.csv) · [Ordered visits](results/axial/visits.csv) · [All 168 exposures](results/axial/captures.csv) · [Transfer details](results/axial/transfers.csv) · [Limits and extremes](results/axial/summary.json)

[Illustrated plan](delivery/ASRC-168-Fixed-Mount-Plan.pdf) · [Tension workbook](delivery/ASRC-168-Fixed-Mount-Schedule.xlsx?raw=true) · [Self-contained evidence ZIP](delivery/ASRC-168-Fixed-Mount-Evidence.zip?raw=true) · [File checksums](delivery/SHA256SUMS)

## 1. Which route to use

Select a whole schedule. Its entry poses, shot order, force histories, transfers and timing are coupled. Each row below uses the same payload, sole entry, target list and acceptance limits.

| Mode | Visits | Singletons | Visits with scan feed | Maximum scan span | Rear travel outside | Time including holds |
|---|---:|---:|---:|---:|---:|---:|
| [A · Fixed mount + axial feed](results/axial/visits.csv) | 19 | 0 | 16 | 204.39 mm | 4.318 m | 45:19.95 |
| [B · Locked scan depth](results/locked/visits.csv) | 29 | 3 | 0 | 0.00 mm | 7.331 m | 51:39.68 |
| [C · Shorter feed option](results/short/visits.csv) | 23 | 0 | 10 | 38.40 mm | 7.035 m | 48:43.50 |
| [D · Previous 20 visits](results/fast/visits.csv) | 20 | 0 | 16 | 203.00 mm | 4.540 m | 45:55.23 |
| [E · Moderate scan stroke](results/balance/visits.csv) | 22 | 0 | 12 | 84.07 mm | 4.548 m | 46:57.28 |

Compared with locking feed throughout the scan (B), A saves **10 insertions and 06:19.73**. Use C if the available stroke between exposures is limited to 40 mm. All schedules still need much more travel for entry and withdrawal.

The previous 12-visit route moved the rear support during the scan on all 12 visits. Its maximum pairwise support displacements were 163.77–435.54 mm per visit. The sum of the chords between consecutive exposure positions was 6922.84 mm. The [previous motion ledger](results/previous_motion.csv) explains why that route cannot serve as a fixed-mount baseline.

### Reducing the schedule from 20 visits to 19

A and the previous 20-visit schedule D share 12 groups containing 100 fasteners. Eight groups in D become seven in A. These seven account for all 68 remaining IDs, each with a separate stationary capture. A takes 35.28 seconds less than D with the same settling and imaging allowances. Insertion and withdrawal together take 559.31 seconds in A versus 590.08 seconds in D. Outside motion takes 150.27 seconds versus 159.37 seconds.

- A2-037, A2-040 and A2-043 join A2-001 in a 26-target upper-skin pass. This shortens the neighboring upper group enough for it to include A1-036 and A1-040 on the lower skin.
- The revised 18-target pass keeps the head inside the tank across the panel change. An initial probe sweep between A2-035 and A1-036 failed. Five intermediate poses repaired that segment in the first motion check. The revised commands then passed the loaded checks described below.
- Five smaller groups collect the remaining 24 lower-skin targets. Earlier 19-visit assignments missed A1-064 or A1-052. Both IDs now have valid holds. Redistribution does not combine exposures.

The [reassignment ledger](results/connected_groups.csv) gives capture order. A prior visit can appear on several rows when its members split.

| Visit in A | Holds | Scan span | Visit numbers in D | First and last ID in A |
|---:|---:|---:|---|---|
| 12 | 5 | 32.43 mm | 13 14 | A1-026 to A1-034 |
| 14 | 26 | 108.39 mm | 15 16 | A2-001 to A2-002 |
| 15 | 18 | 204.39 mm | 14 16 | A2-046 to A1-040 |
| 16 | 3 | 37.11 mm | 14 18 | A1-038 to A1-044 |
| 17 | 6 | 36.02 mm | 19 20 | A1-066 to A1-076 |
| 18 | 6 | 31.12 mm | 17 20 | A1-054 to A1-064 |
| 19 | 4 | 19.61 mm | 17 18 | A1-046 to A1-052 |

### Setting the fixture before insertion

The rear position is chosen along the rail before insertion. A trial 120 mm minimum exposed shaft length applies at visit commands. Length can be shorter between commands during an exterior rotation. For selected fixtures a half-turn of the frame about the shaft exchanges the up/down and right/left tendon commands in each group. This is a preset outside the tank. The camera and heating footprint are checked in the resulting orientation. Real cable routing, image orientation and available stroke need separate checks.

A linear program overlaps axial travel and steering during insertion and withdrawal. The loaded sweep checks are repeated on the resulting trajectory. Reducing external motion can change the order of otherwise unchanged groups.

## 2. Motion and time

- Start with the large oval facing down. The outside skin is at Y = 0, gravity is along negative Y and the initial insertion has positive Y. Tilt ranges from 19.30° to 65.69° from upward vertical. Both round openings remain unavailable.
- During a visit the moving arm root obeys `root = rear + shaft_length * rail_axis`. The axis is the first column of the base frame. The maximum rear displacement was 1.76e-12 mm and the maximum transverse arm-root displacement was 6.15e-13 mm. The largest frame change was 0°. These are numerical roundoff.
- During each hold the shaft and the twelve commands are stationary. The phase called *Locked steering* refers to the fixture lock. Mode A can still slide axially between holds. The minimum modeled in-bay head bound during scanning is 16.598 mm above the opening plane. There is no hidden withdrawal between targets.
- Visit 15 needs the largest scan span of **204.386 mm**, measured from the shallowest to the deepest point. The largest movement from a first hold is 178.329 mm. Total absolute axial travel during scanning is 1399.55 mm.
- Including entry and withdrawal, one visit needs up to **576.94 mm** of stroke. Exposed lengths at mission commands span 108.89 to 696.94 mm. Between commands the [exterior chord calculation](results/outside_shaft.csv) gives an overall minimum of 108.887 mm and a full travel range of 588.056 mm. The rear reaches 643.2 mm below the skin at a station. Allow additional space for the actual stage, motor, cables and guards.
- The model requires full exit before moving the fixture. The highest conservative arm or probe bound on an exterior change is -13.269 mm relative to the opening plane. The longest exterior support move is 516.6 mm.

| Clock component | Seconds |
|---|---:|
| Insertion | 270.348 |
| Steering and scan feed | 78.369 |
| Withdrawal | 288.960 |
| Outside reconfiguration | 150.269 |
| Settling, 1.5 s per ID | 252.000 |
| Imaging and heating allowance, 10 s per ID | 1680.000 |
| Total | **2719.946** |

The clock allows concurrent motion. The time for a commanded leg is the maximum of arm-root and support travel divided by 30 mm/s, the angular rate bound divided by 10°/s, the largest free-length change divided by 12 mm/s, and 1 ms. The 168 holds consume 1,932 s. These rates and holds are planning assumptions. Initial setup, final parking, acceleration, latch operations, thermal recovery, human handling and processing are excluded.

### Timing and margin sensitivity

With a 30 mm/s cap on shaft travel, 0.25 s ramps, full stops at motion knots and 30 seconds of setup after each of the 18 withdrawals followed by another visit, the same commands would take 57:14.59. These [timing cases](results/clock_scenarios.csv) illustrate assumed delays. They do not predict the measured operating time.

All 168 holds pass the nominal checks. If each hold must also retain 0.01 N of tension margin, 0.01° of bend margin, 0.01 mm of clearance beyond the modeled envelope and 0.01 mm of front-range margin, **46 of 168** satisfy all four conditions. The shortfalls affect 54 holds for tension, 53 for bend, 104 for clearance and 55 for working distance. The counts overlap. These illustrative increments use different units. No manufacturing tolerance or success probability is implied. See the [per-ID reserves](results/pose_reserves.csv) and [guard sweep](results/additional_guards.csv).

## 3. What a capture means

The [source record](../wing_oval_20261212/results/bay/source_evidence.json) describes three registered CAD solids and a 67,878-triangle simulation bay. The source does not provide a fully closed tank. Simulation-only closures are 5 mm thick. The oval is approximately 260.496 by 515.088 mm. The registered cavity, target order and gravity remain unchanged. [Target IDs and coordinates](../wing_oval_20261212/results/bay/targets.json) are indexed as A1 (80 lower), A2 (63 upper), and A3 (25 end). Each is assigned exactly once.

For each settled hold the engine checks all five target samples independently with camera and heating-footprint rays. Both sets must hit the correct part first and agree with the requested sample distances to within 0.85 mm. The model uses the original incidence, aperture, field and focus checks, including the 32° incidence limit, 60–82 mm depth window and a nine-point 3–28 mm front standoff test. It uses different optical and heating reference planes. It does not calculate temperature histories or energy delivery.

The 168 holds therefore represent 840 camera rays, 840 heating rays and 1,512 front-grid checks. Front standoff ranges from **6.154531 to 27.999351 mm**. The upper extreme occurs at A1-076. Maximum first-intercept error is 7.11e-14 mm. The minimum ray clearance bound to the shaft and nonadjacent arm is 74.206 mm.

## 4. Force, bending and clearance limits

The model uses a 500 g head, a 28 mm center-of-mass offset, 12 tendons and eight rod cells per module. Motion uses the prescribed free lengths of the twelve winches. The arm envelope is 63 mm in diameter, the support shaft is 40 mm in diameter and the probe box is 24 × 32 × 66 mm. These simplified envelopes must clear the modeled tank by 5 mm plus a 0.5 mm CAD allowance.

| Quantity in A | Observed | Gate |
|---|---:|---:|
| Lowest tension | 2.500731 N | at least 2.5 N |
| Highest tension | 25.999267 N | at most 26 N |
| Maximum of U1–U4 | 12.672213° | at most 100° each |
| Maximum M5 | 97.999317° | at most 98° |
| Maximum M6 | 23.999599° | at most 24° |
| Scaled tangent minimum | 0.2716444 | greater than 1e-7 |
| Maximum residual | 7.997e-08 N m | at most 2e-7 N m |
| Nonlocal self-gap | 44.3990 mm | nonnegative |
| Extra arm clearance at holds | 0.0005095 mm | above the 5.5 mm gate |
| Extra probe clearance at holds | 0.0005196 mm | above the 5.5 mm gate |

The small positive reserves are critical. The two mesh comparison values reported by the prior CAD registration were 0.140874 and 0.033159 mm. Both exceed the smallest extra clearance at a hold. The 0.5 mm allowance is retained, but the remaining sliver cannot absorb a second unmodeled error of that size. Hold margins do not establish an exact minimum clearance throughout an interpolated move. The fixture, hoses, brackets and environmental obstructions outside the tank are absent.

### Where to check first

| Limiting event | Visit | Move | Target or phase | Channel | Elapsed |
|---|---:|---:|---|---|---:|
| Minimum tension | 17 | 714 | A1-076 | B_down | 41:54.86 |
| Maximum tension | 17 | 714 | A1-076 | A_up | 41:54.86 |
| M5 bend | 16 | 666 | A1-038 | — | 39:49.64 |
| M6 bend | 17 | 709 | A1-068 | — | 41:07.33 |
| Tangent minimum | 7 | 230 | A2-024 | — | 17:52.38 |
| Largest residual | 10 | 324 | Insertion | — | 23:21.95 |

## 5. Search and verification

1. Recompute simultaneous gravity-loaded poses for candidate groups on one common fixture. Allow independent axial travel between holds in feed-enabled schedules. Optimize grouping, remove duplicated shots, require an entry and withdrawal, and insert re-solved waypoints at failed links. The projected poses used in inverse initialization never count as captures.
2. Solve discrete coverage first and minimize single-target visits second. A uses 365 candidate schedules of individual visits. The integer program gives 19 as its minimum and 0 singletons. A separate incompatible-ID witness has size 19. The [selection ledger](results/axial/selection.json) and [candidate catalogue](results/axial/catalogue.json) allow both bounds to be checked. This result applies only within the saved catalogue. The continuous workspace has no global lower bound from this search.
3. Optimize the open tour, allowing reversed visits. Feed measured simulation costs for actual exterior moves back into the ordering problem. Endpoint estimates for unused moves, the finite set of frames and local inverse solutions preclude a global minimum-time claim. The 32-subdivision checks apply to the selected schedules. Unselected candidates may only have screening results.
4. Replay 787 commanded motion legs in A. Use 32 subdivisions on changing winch or base-orientation commands, endpoint sweeps on rigid axial moves, and both the direct sweep and loaded substeps where applicable. Count 24,043 logged states and 24,755 swept checks. Shared boundaries can occur twice in the ledger. A sampled equilibrium followed by enveloped chords is a numerical screen. It does not bound every nonlinear equilibrium between samples.
5. Compare against the prior tangent implementation at every capture plus the two tension extremes, two bend extremes, minimum tangent and maximum residual. Some roles coincide. A has 174 rows at 169 distinct replay locations. Its maximum relative tangent difference is 6.32426e-05 against a 0.005 threshold. Both implementations use the same rod discretization. The [derivative spot checks](results/solver_checks.csv) and [reference comparisons](results/axial/reference.csv) address implementation consistency. Positive quasi-static tangent stiffness does not establish dynamic stability.

### Probe sweep consistency

The [corner-order check](results/axial/roll_audit.json) repeats all 743 in-visit command chords after reversing the numbering of the probe corners without changing its volume. The previous single-corner test changed its decision on 91 chords. Checking separating planes from every corner gives zero disagreements and zero failed in-visit chords for either order. The same check rejects all 672 deliberately intersecting static and moving controls across the 168 targets. These controls exercise the algorithm. Physical camera and thermal response remain untested.

### Unsuccessful trials and limits

A direct in-bay segment close to a wall can fail even when both endpoints satisfy the limits. For example, the early roof transfer around A2-027 through A2-045 fell to about 2.4990 N, below the lower bound. A first end-wall chord failed a body sweep. These versions were rejected. Additional intermediate commands were solved and checked. The three-hold transfer between A1-043, A1-047 and A2-030 initially left the inner row without a complete assignment. Two alternatives for the right rear row could cover A1-059 or A1-061 individually. Neither covered both with A1-063 through A1-078. A common installation was initialized from the two solutions, then all eleven holds, the bends connecting them and the retraction were solved again. Only the final connected group is credited in the reduced-count schedule.

An exterior proposal in an earlier benchmark produced a reference residual of about 2.59e-7 N m. That proposal was excluded. The retained comparison used an adjusted outside position and winch command and kept the original residual gate. Storage of an earlier trial or an inverse solution never authorizes hardware execution.

## 6. Read the files

| Evidence for A | Use |
|---|---|
| [Visits](results/axial/visits.csv) | Fixture points, axes, order, timing, feed travel, entry and exit clearance |
| [Captures](results/axial/captures.csv) | Unique IDs, panel and head coordinates, optical checks, 12 forces, 12 free lengths and bends |
| [Outside transfers](results/axial/transfers.csv) | Time, travel, loads and below-plane bounds after withdrawal |
| [Commands](results/axial/commands.csv) | Zero-based command index, pose and dwell times |
| [Segments](results/axial/segments.csv) | Move-level extrema and intermediate sample counts |
| [Samples](results/axial/samples.csv.gz) | Full recorded state ledger, including the transitions |
| [Replay](results/axial/replay.npz) and [mission](results/axial/mission.json) | Numerical inputs and ordered block boundaries. The stop index is exclusive. |
| [References](results/axial/reference.csv) | Original solver comparisons including repeated roles |

Units are mm, N, degrees and seconds unless a column states otherwise. Each capture has three groups (A, B, C), each ordered up, right, down, left. Free lengths are model coordinates. Encoder offsets, spool radii, friction losses and cable compliance still require calibration.

## 7. Reproduce the saved results

The source base is `17bffd992778b813bc5512098c68aeeea28f11ea` with local oval-entry, tension, limits, reserve and fixed-fixture studies. The scene and load inputs are frozen with this analysis. Python 3.12.14 and GNU C++ 14.2.0 on Linux were used. See [the replay checker](recheck.py), [sweep implementation](locked_geometry/swept.cpp), [rod tangent](response.cpp) and [shared-rail search](joint_slack.py).

The replay starts from the archived actuator and geometry arrays. It does not require the development caches. The catalogue supports reproducing the assignment minimum. The complete history of unsuccessful inverse starts is outside this distribution.

Run the checks from this study folder in the analysis environment.

```bash
python recheck.py results/axial --rank --also results/locked --also results/short --also results/fast --also results/balance
python recheck.py results/axial --full --legacy
python roll_audit.py results/axial new-roll.json
python scorecards.py exports results/axial results/locked results/short results/fast results/balance
python check_exports.py exports results/axial results/locked results/short results/fast results/balance
```

## 8. Next checks

1. Check the actual mounting coordinates, available stroke and space for the support, drive, hoses and camera. Re-register missing tank surfaces and internals against measured geometry.
2. Use a dry nonhazardous mock-up, starting with clearance and control checks. Calibrate the winch coordinates, pretension, guide friction, hysteresis and static deflection. Re-run the route with measured uncertainty before powered inspection trials.
3. Check the heating footprint and dwell on representative targets with known defects. Establish thermal recovery time and false-positive and false-negative rates before using the planning time as an operating estimate. No fuel-service authorization is implied.


## 9. Digital release

Run `python export_mission.py /tmp/asrc-release --revision "$(git rev-parse HEAD)"` with Python 3.12 to generate the site and Q&A data. The exporter validates the ID ledger, dwell intervals, visit boundaries and full trace. The [publication manifest](release/manifest.json) lists input hashes and the exact little-endian columns for the 24,043-row trace. The published site pins the Git revision separately to avoid a circular commit hash. Browser interpolation is for visualization only. The solver output and the sealed verification kit take precedence.
