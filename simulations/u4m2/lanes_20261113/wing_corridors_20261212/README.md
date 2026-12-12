# Wing thermography access through two openings — 12 December 2026

**144 of 168 marked fasteners have verified simulated round trips on the three supplied CAD panels (85.71%).** Starting from the [127-route study](../wing_steering_20261212/README.md), this search revisited all 41 unresolved IDs. Eight new paths pass the original oval-opening checks. Nine other paths use the upper circular opening and a finer conservative clearance calculation. The original calculation still admits only **135**. Both use the same 5 mm minimum and the same 500 g U4+M2 robot.

[Offline 3D replay](results/ASRC-Wing-Corridors-2026-12-12.html?raw=true) · [Illustrated brief](results/ASRC-Wing-Corridors-Brief-2026-12-12.pdf) · [All 41 outcomes](results/continuation.csv) · [Still open](results/open_targets.csv) · [New exposure records](results/exposures.csv) · [168-target schedule](results/mission_register.csv)

**Scope.** The supplied panels remain in place. There are **zero verified installed-wing paths**. Installed obstructions, the exterior fixture transfer and tank-wide surface coverage are unknown. Each exposure records a qualifying simulated camera and heating pose. Detection of actual damage, measured temperatures and hardware operation have not been demonstrated.

## Watch the scan

Download the HTML file, then open it locally in a WebGL-capable browser. Keep the 24 × 32 mm probe selected.

- **Play circular entry** follows entry 48 with one upper circular approach, individual heating and imaging stops, the exact return and the final withdrawal. The target ID, head trajectory, twelve tension bars and reviewed exposure markers update with the replay.
- **Play verified schedule** runs all 94 entries. Each transition between entries requires a fresh external setup. A cut between entries carries no claim of continuous repositioning.
- **41-target review** opens any ID in this search. Each accepted route has a recorded minimum sweep bound. Open cases show their available evidence without contributing an exposure.
- **A2-003 · circular entry study** compares the two body bounds. These 103 discrete samples run from imaging pose toward withdrawal with a sample index. Use the normal motion controls for elapsed time and scheduled imaging.

![Map of the 168 marked fasteners on three source panels](results/coverage_map.svg)

| Source region | Marked | Prior | Added | Current | Open |
| --- | ---: | ---: | ---: | ---: | ---: |
| Area 1, upper | 38 | 38 | 0 | 38 | 0 |
| Area 1, centre | 4 | 2 | 2 | 4 | 0 |
| Area 1, lower | 38 | 20 | 6 | 26 | 12 |
| Area 2 | 63 | 42 | 9 | 51 | 12 |
| Area 3 | 25 | 25 | 0 | 25 | 0 |
| **Total** | **168** | **127** | **17** | **144** | **24** |

The [mission register](results/mission_register.csv) follows the replay order and gives each target's opening, entry number, exposure window and time back outside. The final 24 rows are unresolved and have no fabricated timestamps. The [target list](results/fasteners.csv) gives the original CAD coordinates. Scheduled and standalone hashes can differ for shared entries. Where a legacy pair joins two paths, there is no single motion hash. Its pass ID and per-event hashes identify the original evidence.

The [schedule](results/inspection_schedule.json) contains 144 distinct exposures with zero repeats. It takes **73.78 min** for motion, settling and exposure. Combining validated stops saves 32.43 min against dedicated single-target trips. This minimum applies to the available set of individual and shared options. Setup, transfer, thermal recovery, signal processing and rescans are excluded.

## Why more routes became possible

### Oval opening

A1-022 had only a loaded hold. A new backward search from this hold produced a connected approach. Its equilibria seeded A1-026 and then A1-030. A1-046 required another starting attitude. A1-079 and A1-080 became reachable after small changes in yaw and translation of the whole trajectory.

A1-016 provided the approach for A1-020. During withdrawal from A1-020 the fixture first advances **2.75 mm** with all twelve winch lengths held constant. The subsequent motion retracts the arm. The planner now encodes the identical state at both ends of that slide with one equilibrium key. The swept translation and its reverse are checked explicitly. The [assembly code](straight_feed.py) preserves the original clearance test.

### Upper circular opening

The closest round-port solutions initially failed the numerical clearance test. The following changes tighten conservative distance bounds on the same geometry.

1. **Body.** Across the A2-003 imaging pose and 102 saved withdrawal positions, the original body test passed only 49. The minimum four-subdivision bound was 4.0023 mm. Using 32 subdivisions on potentially limiting centreline segments raised the minimum to 5.4042 mm, with 103 static passes. Each spatial bound subtracts half the sampling pitch, the physical radius and the 0.5 mm CAD allowance. [Paired positions](results/circular_candidate.csv)
2. **Rear support.** Finer body checks alone still failed at steering edge 82, indexed from zero. The rear lower bound fell to 4.994231 mm. Dividing the shaft into 95 segments moved the rejection to edge 83. The [first rejection](results/candidate_check.json), [edge 82](results/interval_82.json), [edge 83](results/interval_83.json) and [95-segment rejection](results/rear95_failure.json) remain available.
3. **Whole fixed-axis sweep.** Every rear position is a subset of the same segment extending at most 980 mm from the fixed support. The [new check](rear_bound.py) rejects roots outside that segment or off its axis. Over 9,801 intervals of at most 0.1 mm, the distance lower bound is **17.944109 mm** after subtracting 20 mm radius, 0.5 mm mesh allowance and half a pitch. An independent closest-triangle calculation gives **17.994103 mm** at face 64480. The three-section rim bound is 18.225308 mm. These are rear-shaft values before motion reserves. They do not describe probe or body clearance. [Witness and bounds](results/rear_sweep.json)
4. **Complete motion.** A2-003 then passed an exterior feed and 102 successive steering and feed segments in both directions. The [independent check](results/refined_check.json) reconstructed 1,257 distinct states for 1,360 recorded knots. Its viewing axis turns 104.994°, with 230.30 mm of net tip displacement relative to the carriage. The standalone trip takes 67.96 s.
5. **Further imaging stops.** A [fixed-shape search](results/axial_windows.csv) over all 21 upper-row fasteners found 8 additional eligible placements, all for A2-006. The selected move retracts 11 mm from A2-003 with unchanged winch commands. Further stops require steering. A [fixed-fixture optimizer](steer_row.py) uses the loaded tangent to adjust twelve winches and feed, then re-solves equilibrium. Each extension passes the bidirectional adaptive motion checks before it enters the schedule.

### One entry through the upper circular opening

| ID | Exposure interval (s) | Standoff range (mm) | M6 peak through this stop (°) |
| --- | ---: | ---: | ---: |
| A2-003 | 29.73–39.73 | 18.20–24.70 | 26.725 |
| A2-006 | 41.60–51.60 | 15.98–22.31 | 26.725 |
| A2-009 | 53.96–63.96 | 14.29–21.33 | 26.725 |
| A2-012 | 66.34–76.34 | 10.03–17.61 | 26.725 |
| A2-015 | 78.74–88.74 | 10.14–18.25 | 26.725 |
| A2-018 | 91.25–101.25 | 10.92–19.75 | 26.725 |
| A2-021 | 103.62–113.62 | 8.97–18.43 | 26.725 |
| A2-024 | 116.00–126.00 | 8.99–19.18 | 26.725 |
| A2-027 | 128.47–138.47 | 8.80–19.87 | 26.725 |

The [shared trip](results/circular_pass.json) has a single external support, 9 distinct owners and a duration of **173.44 s**, saving 494.46 s compared with the corresponding standalone trips. All hold times above refer to this shared clock. [Shared 12-rope timeline](results/circular_timeline.csv) · [Individual timelines](results/new_timeline.csv) · [Raw checks](results/checks.json)

The [independent reconstruction](extension.py) reuses a checked motion segment only after exact comparison of the entry, root frame, support, port and serialized steering prefix. The shared gravity and command solutions use the parent solver's equilibrium cache. Each new segment receives a separate forward and reverse sweep. The [timing exporter](circle_table.py) compares each stop with its independent target record.

## Acceptance and margins

The model retains the 576 mm front, 63 mm diameter body envelope, 20 mm root adapter, 40 mm diameter rear shaft and 24 × 32 × 66 mm probe. The maximum permitted exposed shaft length is 1,084 mm. The head centre of mass is 28 mm along the axis. Gravity is 9.81 m/s². Each route keeps the same external fixture throughout. The entry orientation can differ between routes.

Every new route starts 30 mm outside, enters, steers, settles for 1.5 s, simulates a 10 s acquisition and retraces its steps to the exterior. All five camera rays and five heating rays must hit the intended fastener first. The checks retain the focus, field of view and 32° incidence limit, nine standoffs from 3 to 28 mm, self-clearance and all three finite sections of the chosen opening. The [acquisition audit](capture_audit.py) separately confirmed 170 first-hit rays and all 153 standoffs across the 17 additions.

| Metric | Requirement | Across 17 additions |
| --- | ---: | ---: |
| Each rope | 2.5–30 N | 2.5600–29.8700 N |
| M6 bend | ≤27° | 26.9185° maximum |
| Residual moment | ≤2 × 10⁻⁷ N·m | 1.99906 × 10⁻⁷ N·m maximum |
| Scaled tangent | >10⁻⁷ | 0.460559 minimum |
| Heating standoff | 3–28 mm | 8.387–27.746 mm |
| Body sweep bound | ≥5 mm | 5.000123 mm minimum |
| Probe sweep bound | ≥5 mm | 5.000 mm minimum |
| Rear sweep bound | ≥5 mm | 7.91763 mm minimum |
| Spatial rim distance | ≥5 mm | 5.30846 mm minimum |

The probe feed check returns the certified 5 mm threshold when its swept test succeeds. A value of 5.000 mm therefore gives no quantified extra reserve. Summing standalone records gives 13,480 knots and 12,397 reconstructed states, including repeated portions of common approaches. All 127 previous trajectory hashes are preserved. The complete numerical settings and versions are in [runtime.json](results/runtime.json).

### Sensitivity to fixture placement

The [boundary perturbations](results/fixture_sensitivity.csv) tested ±0.5 and ±1.0 mm along each of X, Y and Z. **108/204** passed. The first recorded rejection was a view failure in 64 cases and a clearance failure in 32. None of the 17 routes passed all twelve perturbations. A1-020 passed 2/12.

The [optical-only registration test](results/view_offsets.csv) used 24 shifts per target, adding ±0.10 and ±0.25 mm to the same axes. **19/24** retained all nine circular views. At ±0.10 mm, 6/6 retained every circular view. These deterministic cases do not estimate a success probability.

The boundary test uses one translated axis at a time, with all commanded lengths fixed. It checks clearance at command boundaries and acquisition at the last pose. The optical-only check isolates imaging alignment at the original poses. Neither repeats the full shifted motion. Nominal clearance can disappear under small positioning errors. Positive tangent stiffness is a local quasi-static result. Dynamic stability, internal contact, friction, actual tracking, printed strength, fatigue and thermal performance remain unresolved.

## What remains open

The remaining 24 fasteners have 11 geometric candidates and 13 local probe poses. The [open register](results/open_targets.csv) links each ID to its latest trial and proposed next check. The 35 additional fixed-fixture fits evaluated 586 optimization iterations. They include both successful and rejected poses.

**Area 1 lower strip** — A1-024, A1-028, A1-032, A1-034, A1-036, A1-038, A1-040, A1-042, A1-044, A1-048, A1-052, A1-056.

Each of these twelve was approached from an accepted neighbour with the support fixed. All twelve final trial points failed the load or M6 planner screen. For example, the A1-024 trial from A1-022 reached 27.59° and a 1.60–31.06 N rope range. The separate [mirror fit](results/mirror_fit.json) and [A1-056 command fit](results/A1-056_reel.json) also failed to reconcile view and clearance reserve. Start the next approach farther back and change fixture roll before trying the same exposure again.

**Area 2 upper row** — A2-030, A2-033, A2-036, A2-039, A2-042, A2-045, A2-048, A2-051, A2-054, A2-057, A2-060, A2-063.

- **A2-030** should be the first continuation. In the final [small-step trial](results/A2-030_narrow.json), the body bound was 5.010 mm while the local probe separating-plane margin was 4.628 mm. The probe failed the 5 mm check. Optimize A2-024 through A2-030 together and compare changing the fixture.
- **A2-033 and A2-036** reached the physical aperture constraint in the first fixed-fixture fit. At the end of the [A2-033 refinement](results/A2-033_trim.json), the body and rim bounds were 4.213 and 4.464 mm. Re-centre the approach at all three aperture sections.
- **A2-039 through A2-063** in steps of three exhausted the available force or bend reserve. The A2-063 final trial reached about 37.3 N and 30.7° at M6. These rejected optimizer values are outside the operating envelope. A different fixture and an independently solved entry are the next priorities.

The [504 opening records](results/target_port_status.csv) preserve the evidence for each combination. A failed finite search cannot establish physical impossibility. No camera-only candidate, incomplete withdrawal or failed interval is included in the total.

## Search record and reproduction

The [input revision](https://github.com/KevinQianjin/ASRC_snake_body_design/commit/e576050a814f2c0535df78f380b8044976aa97e7) is the 127-route checkpoint. The study date follows US Eastern time. All changes are confined to this dated study.

- The [initial screen](results/window_screen.csv) ranks 3,030,720 rigid placements across 41 IDs and three openings. The [search archive](results/search_records.json.gz) records 201 nonlinear fits, 331,846 camera placements, 92,183 path placement trials and 22 backward searches. Only the verified trajectories contribute to the inspection count.
- The [first circular attempts](results/circular_stops.csv) and [14 follow-on trials](results/refined_trials.csv) preserve the failed withdrawals and refinements. The [fixed-fixture trials](results/branch_trials.csv) retain the optimization histories separately from credited motion.
- The [route receipts](results/receipts.json.gz) contain complete new trajectories. [Coverage](results/coverage.json), [per-route measurements](results/new_routes.csv), [operating margins](results/operating_margins.csv) and the [41-target search register](results/continuation.csv) can be opened without the solver.
- Run `python audit_tables.py` inside the unpacked delivery with Python 3.12. This checks data integrity with the standard library. Run `cd results && sha256sum -c SHA256SUMS` to check the exported files.
- In a full checkout, install the versions from [runtime.json](results/runtime.json) plus Chromium and DejaVu fonts. The [reproduction script](reproduce.sh) sets the study paths and uses a fresh temporary checkpoint directory. Use `bash reproduce.sh --check` for prior hashes and embedded trajectories, or `bash reproduce.sh --resolve A2-003` for an independent, cold mechanical replay of a specified new route. The full search writes this study's files. Run `bash reproduce.sh` only in a disposable copy. Two processes handle disjoint motion segments. The original studies stay intact. Floating-point libraries can influence near-limit optimization choices.
- The [offline regression](results/viewer_test.json) played all 94 entries and 144 unique captures at 100× with no page errors. It also checked each new route, the nine circular stop times, the sample slider and a 390 px viewport. A fresh checkpoint directory reproduced the archive and replay checks for all 504 target and port combinations, 24,863 timeline rows and 204 fixture shifts. The entire optimization was not repeated from scratch. The [delivery checksums](results/SHA256SUMS) cover this study's result files.
