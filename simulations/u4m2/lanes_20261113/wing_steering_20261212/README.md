# Wing inspection routes — 12 December 2026

**The 500 g U4+M2 model completed 127 of 168 round trips on the source CAD panels (75.60%).** The [11 December study](../wing_access_20261211/README.md) verified 114. The 13 new routes raise the fastener count by 7.74 percentage points. The largest gain was on the lower strip of Area 1, where the number of complete paths doubled from 10 to 20.

[Two-page illustrated brief](results/ASRC-Wing-Inspection-Brief-2026-12-12.pdf) · [Download the offline 3D replay](results/ASRC-Wing-Inspection-2026-12-12.html?raw=true) · [168 fasteners](results/fasteners.csv) · [41 open targets](results/open_targets.csv) · [Route measurements](results/new_routes.csv) · [12-rope timeline](results/new_timeline.csv)

**Evidence limit.** All 13 additions pass the nominal motion model. None passed every single-axis fixture offset. The model has **0/168 verified installed-wing paths**. It provides no measured thermal images or defect classifications. The surface coverage of the enclosing wing remains unknown.

This study started on 12 December 2026 at 01:34 EST (06:34 UTC) from [74bce9f](https://github.com/KevinQianjin/ASRC_snake_body_design/commit/74bce9fad9ee13ec619ec242b9f0bba0c4276986). The date follows US Eastern time.

## Which fasteners now have a route?

| Source region | Targets | Earlier | Current | Gain | Open |
| --- | ---: | ---: | ---: | ---: | ---: |
| Area 1, upper | 38 | 36 | 38 | +2 | 0 |
| Area 1, centre | 4 | 2 | 2 | 0 | 2 |
| Area 1, lower | 38 | 10 | 20 | +10 | 18 |
| **Area 1 total** | **80** | **48** | **60** | **+12** | **20** |
| Area 2 | 63 | 41 | 42 | +1 | 21 |
| Area 3 | 25 | 25 | 25 | 0 | 0 |
| **All panels** | **168** | **114** | **127** | **+13** | **41** |

![All 168 fasteners on their native CAD panels with the 13 additions highlighted](results/coverage_map.svg)

The supplied panels stay in place throughout. All accepted routes use the original oval opening. The two circular openings still have no complete route. The local probe can acquire all 168 targets in isolation. Route credit additionally requires entry from outside, motion under gravity, an acquisition of the correct fastener and a verified return. The [target and opening register](results/target_port_status.csv) distinguishes all 504 combinations. The [coverage record](results/coverage.json) lists exact IDs and flags the unresolved A3-023 alternative from the parent study. Only its previously verified route counts.

## Where steering helped

1. **Area 1 upper strip.** Reuse the approach to A1-075 and A1-078, then solve for the last winch commands and feed to reach A1-073 and A1-077. On A1-073 the viewing axis turned 109.97° and head motion relative to the carriage reached 275.73 mm. The support remained fixed during the pass. See the [steering search](steer.py) and [path extension](extend.py).
2. **Area 1 lower strip.** At A1-003 the first endpoint fit failed during the transition. Changing the support location and bypassing two late commands on the approach from A1-006 produced an accepted path. A1-050 used a new camera fit from A1-054. A partial withdrawal from A1-060 provided a useful set of intermediate arm shapes even though that path initially failed. The [path trimming search](trim_path.py) tested different starting points, fixture placements and lateral reflections. The [final approach](terminal.py) resolved the probe clearance problem described below.
3. **Transfers within the lower strip.** After a [staged feed adjustment](spread.py), individually checked paths reached A1-064, A1-068, A1-072 and A1-076. Swapping the lateral tendon channels on the mirrored shape led to A1-004, A1-008 and A1-012. A1-060 also needed a [change to the available stroke](stroke.py). Taking up the initial movement during straight insertion avoided retracting past the capture reference during steering. The support was 428 mm from the root at capture.
4. **Area 2.** A new [camera and tendon fit](fit_window.py) based on A2-007, a [fixture shift](shift.py) and a [backward motion search](exit_fit.py) yielded A2-001. This path needs little steering, with a 1.24° change in viewing direction. Its sensitivity to fixture alignment remains high.

A separate [transfer screen](screen_open.py) tried the three new approaches from A1-064, A1-073 and A2-001 on the other 51 previously open targets. Each target used one region-appropriate template with 1,281 placements. Of **65,331 placements**, 5,695 passed the camera ownership test, 424 also cleared the probe box and 34 also passed the capture rim screen. None passed all the transfer checks. Ten of those 51 targets were reached by the individual searches above. A failed direct transfer is weak evidence about what a new shape may reach.

[Placement results](results/transfer_screen.csv) · [Selected candidates](results/provenance.json) · [Search and rejection records](results/search_records.json.gz)

## A1-064 and the last 6.5 mm of feed

The direct transition connected two acceptable poses but violated the 5 mm design clearance at **15 of 33** equally spaced command fractions. Its minimum sampled probe clearance was **4.545678 mm**. This is a clearance failure. It does not show a physical collision.

The revised approach adds **6.5 mm** of feed at **62.5%** of the last winch command change and removes that offset by the original capture pose. The minimum at the same sample fractions is **5.305994 mm**. The more conservative swept lower bound across the two revised segments is **5.010359 mm**. That leaves about **10.4 micrometres** over the planning limit for this part of the motion. A real fixture or flexible structure could consume the entire reserve.

![Direct and staged final approaches to A1-064 at equal command fractions](results/terminal_comparison.svg)

The plot covers only the final command. For the full route use the per-edge bounds in [checks.json](results/checks.json). The [sample table](results/terminal_comparison.csv), [comparison code](compare.py) and [summary](results/terminal_summary.json) preserve the rejected and accepted approaches. In the replay, expand **Why the final turn changed** and choose **Replay A1-064 approach at 0.25×**.

## New round trips

Turn measures the change in viewing direction. Head travel is the net displacement relative to the carriage. Feed is the axial contribution during steering. Times include the simulated exposure and complete return. The last column counts successful fixture translations out of twelve. Values are rounded for display.

| ID | Turn (°) | Head travel (mm) | Feed (mm) | Rope range (N) | Peak M6 (°) | Round trip (s) | Offsets passed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A1-003 | 51.01 | 91.8 | 30.8 | 2.557–29.890 | 26.899 | 46.98 | 5/12 |
| A1-004 | 54.89 | 128.5 | 39.0 | 2.560–29.870 | 26.902 | 43.72 | 5/12 |
| A1-008 | 54.89 | 128.5 | 39.0 | 2.560–29.870 | 26.902 | 44.55 | 7/12 |
| A1-012 | 54.89 | 128.5 | 39.0 | 2.560–29.870 | 26.902 | 43.67 | 6/12 |
| A1-050 | 53.41 | 131.4 | 76.3 | 2.560–29.870 | 26.658 | 36.15 | 5/12 |
| A1-060 | 54.89 | 128.5 | 21.1 | 2.560–29.870 | 26.902 | 44.26 | 4/12 |
| A1-064 | 54.89 | 128.5 | 39.0 | 2.560–29.870 | 26.902 | 43.72 | 6/12 |
| A1-068 | 54.89 | 128.5 | 39.0 | 2.560–29.870 | 26.902 | 43.68 | 4/12 |
| A1-072 | 54.89 | 128.5 | 39.0 | 2.560–29.870 | 26.902 | 43.75 | 4/12 |
| A1-073 | 109.97 | 275.7 | 189.2 | 2.556–29.891 | 26.902 | 44.51 | 5/12 |
| A1-076 | 54.89 | 128.5 | 39.0 | 2.560–29.870 | 26.902 | 43.61 | 5/12 |
| A1-077 | 107.86 | 272.8 | 177.1 | 2.552–29.890 | 26.900 | 43.70 | 7/12 |
| A2-001 | 1.24 | 2.3 | 5.7 | 10.902–28.094 | 24.570 | 54.70 | 1/12 |

### Acceptance checks

- Keep the existing 576 mm front, Ø63 mm body envelope, 20 mm straight root adapter, Ø40 mm rear shaft with up to 1,084 mm exposed support and 24 × 32 × 66 mm probe. The 500 g payload has its centre of mass 28 mm along the axis. Gravity is 9.81 m/s². Fixture orientation can change between entries. Each accepted entry uses one fixed support and the full load.
- Start 30 mm outside, insert, steer and feed, settle for 1.5 s, simulate 10 s of heating and imaging, then reverse the motion and withdraw. All five camera rays and five heating rays must hit the intended fastener. Check focus, field of view, incidence up to 32° and nine heating-plane standoffs between 3 and 28 mm. The added routes span **10.394–27.958 mm** of standoff.
- Maintain at least 5 mm of clearance with the existing 0.5 mm CAD allowance. Check the body, probe, rear shaft, self-clearance and all three finite rim sections. Minimum recorded swept bounds across the 13 additions are **5.000049 mm** for the body, **5.000 mm** for the probe and **5.1565 mm** for the rear shaft. The minimum spatial rim check is **5.2491 mm**. The fixed-feed checker can return its 5 mm threshold as a lower bound. No manufacturing tolerance follows from that value.
- The [unchanged verifier](../wing_three_port_20261202/verify_route.py) checked the forward and reverse commands and the adaptive subdivisions for each addition. The 13 new records contain **2,426 knots** and **2,181 independently reconstructed states**. Gap comparisons use an absolute tolerance of 0.000010 mm. All 114 prior route hashes were preserved. An additional clean reconstruction of A1-064 reproduced the accepted result.

| Quantity | Required | Observed on the 13 new traces |
| --- | ---: | ---: |
| Tension in each of 12 ropes | 2.5–30 N | 2.5523–29.8906 N |
| M6 rotation | ≤27° | 26.9023° peak |
| Equilibrium residual | ≤2 × 10⁻⁷ N·m | 1.99791 × 10⁻⁷ N·m or less |
| Scaled tangent | >10⁻⁷ | 0.6394 minimum |

The tangent tests local quasi-static stiffness. Dynamic stability, real tendon friction, actuator tracking, M5 internal contact, printed strength, fatigue and thermal detection remain unverified.

[Solver settings and package versions](results/runtime.json) · [Full new traces](results/receipts.json.gz) · [Timing, tensions and commands](results/new_timeline.csv) · [Edge-by-edge verification](results/checks.json)

### Sensitivity to setup and load

The [fixture test](results/fixture_sensitivity.csv) translates the support and robot together by ±0.5 and ±1 mm on each of X, Y and Z. It checks the final viewing geometry and the clearance at command boundaries. **64/156 passed**. The first failing test was viewing geometry in 73 cases, probe clearance in 17 and body clearance in 2. The offsets are deterministic challenges. This fraction does not estimate the probability of success. It excludes continuous motion between offset boundaries and combinations of offsets.

The [tension screen](results/tension_reserve.json) finds at least one recorded route per target inside each narrower band. A 2.75–29.75 N band retains **16/127**, up from 15/114. A 3–29 N band retains **A2-001 and A2-004 only**. The new A2-001 route passed just the −0.5 mm Y translation. The [previous A2-004 results](../wing_access_20261211/results/fixture_sensitivity.csv) make A2-004 a better candidate for a first inert bench test. The [full margin table](results/operating_margins.csv) includes alternative traces.

## Schedule and replay

The [schedule](results/inspection_schedule.json) minimises entries, then nominal elapsed time over 127 individual routes and 48 available shared options. It selects **59 single-target and 28 shared entries**, up from 83 total entries in the previous study. Those 87 entries cover 127 distinct exposures with **zero repeats** in **4,018.39 s (66 min 58 s)**. Separate visits would take 5,405.89 s. Sharing visits saves 1,387.50 s, including ten new pairings. A1-075 and A1-073 take 56.01 s together. A1-062 and A1-064 take 55.22 s together.

Each entry starts and ends outside. Cuts between entries indicate a fresh fixture setup. Setup time, relocation logistics, thermal recovery, signal processing and rescans are excluded. The minimum is conditional on the supplied [shared passes](results/shared_additions.json) and [intermediate views](results/enroute.json.gz).

Download the [standalone HTML](results/ASRC-Wing-Inspection-2026-12-12.html?raw=true) and open it in a WebGL browser. Keep the 24 × 32 mm probe selected. Use **Play verified schedule** to follow the entries and completed exposure markers. Select **13 new routes** to inspect an individual round trip. The [offline browser test](results/viewer_test.json) checked the 168 markers, all new targets, 12 rope channels, the A1-064 slow-motion control, a shared entry and a 390 px layout. It played all 87 entries at 100× and ended with 127 reviewed exposures and no page errors. This test covers the downloaded file.

## Why 41 targets remain open

**Four have loaded poses.** The [selected holds](results/selected_static.json) include the new A1-022 endpoint. All three attempts to extract the arm from that pose failed. Their projected exit margins included −0.675, −19.095 and −8.598 mm. The M6 constraint repeatedly limited the backward search. The other three holds use the second circular opening. [Additional state data](results/open_states.json.gz)

The [straight adapter check](adapter.py) tests the entire swept collinear axis segment against the supplied CAD triangles, subtracting the radius and 0.5 mm allowance. The closest points agree with a separate VTK distance query within 0.000010 mm. A grid with spacing at most 0.1 mm brackets each analytic result. The original coarse lower bound could reject this straight component prematurely.

| Rib-2 hold | 4-subdivision bound (mm) | 32-subdivision bound (mm) | Continuous adapter gap (mm) | Rear gap (mm) |
| --- | ---: | ---: | ---: | ---: |
| A2-006 | 4.384 | 6.571 | 6.884 | 18.384 |
| A2-009 | 4.538 | 6.725 | 7.038 | 18.538 |
| A2-012 | 4.343 | 6.530 | 6.843 | 18.343 |

These [six component checks](results/axis_clearance.csv) leave the articulated body, camera envelope, return motion and exact exposure unresolved. No circular route was added.

**Eighteen targets have geometric candidates and nineteen have only local probe evidence.** The remaining 20 targets in Area 1 are the 18 lower-strip gaps and the centre pair A1-079 and A1-080. The 21 gaps in Area 2 are the entire upper row. Each row of the [open register](results/open_targets.csv) lists its current evidence and next test.

### Next experiments

1. Refit A1-022 with multiple feasible intermediate poses from both ends. Reserve M6 angle and shaft clearance while moving between them. Use the original full forward and reverse checks before extending a successful path to adjacent lower targets.
2. At A2-006, A2-009 and A2-012, retain the analytic straight-section check as an independent comparison. Solve for the bent arm, support crossing, probe and field of view together. Keep a separate record of the first rejected interval for each opening.
3. Use a surveyed inert fixture to measure A2-004 positioning, actual probe outline, rope tracking and thermal response on known specimens. Recheck the full path under measured variations. Obtain the enclosing wing geometry, access datums and surface mask before reporting installed access or progress toward the 95% wall-area goal.

## Reproduction and integrity

Use Python 3.12 and the [recorded packages](results/runtime.json). A full checkout provides the [prior route records](../wing_access_20261211/README.md), [three-opening study](../wing_three_port_20261202/README.md) and [native panel archive](../wing_large_turn_20261202/results/delivery/). The [setup script](setup_study.py) extracts the necessary records into a fresh temporary directory. Browser and PDF generation also require Chromium and DejaVu fonts.

From this study directory, run the first two commands for an offline audit with Python and GNU coreutils. The third command additionally compares the packed 3D motion with the simulation data and checks the parent results in the full repository.

```bash
python audit_tables.py
(cd results && sha256sum -c SHA256SUMS)
bash reproduce.sh --check
```

The [table audit](audit_tables.py) checks the targets, all 504 opening records, route hashes, 4,401 timeline rows, phases, bounds, return states, all 12 rope channels, offset matrix, adapter checks, comparison plot data, schedule and viewer counts. Run `bash reproduce.sh --resolve` for an additional full mechanical reconstruction of the 13 additions. Use `bash reproduce.sh --resolve A1-064` for the single additional check reported above. The individual acceptance tests already required independent reconstruction.

To regenerate the entire search, use `bash reproduce.sh` in a disposable checkout. The [script](reproduce.sh) writes this dated study's outputs and leaves the input studies intact. Numerical libraries may influence near-limit trajectories. Compare the selected hashes and failures before reusing regenerated results. The [checksums](results/SHA256SUMS) cover the frozen result files.

The publication check covers the changed files only. It verifies ASCII paths, scans full text for Han characters, decodes escaped strings, the four compressed JSON files and the replay payload, and checks PDF text and metadata. Visual checks cover both PDF pages, their figures and the offline replay. Relative links are checked against the Git tree.
