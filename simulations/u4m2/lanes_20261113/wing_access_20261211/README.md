# Wing inspection routes — 11 December 2026

**114/168 marked fasteners (67.86%) have a complete simulated round trip.** The [previous study](../wing_three_port_20261202/README.md) verified 90. This run adds 24 targets, a gain of 14.29 percentage points. All 25 fasteners in Area 3 now have verified routes. The lower strip in Area 1 gained its first ten routes.

[Two-page illustrated brief](results/ASRC-Wing-Inspection-Brief-2026-12-11.pdf) · [Download the self-contained 3D replay](results/ASRC-Wing-Inspection-2026-12-11.html?raw=true) · [All 168 targets](results/fasteners.csv) · [Open targets and next checks](results/open_targets.csv) · [Route measurements](results/new_routes.csv) · [12-rope timeline](results/new_timeline.csv)

The run began on 11 December 2026 at 23:58 EST (12 December 2026 at 04:58 UTC). The folder uses the Eastern start date. Evidence cutoff was 12 December 2026 at 01:08 EST (12 December 2026 at 06:08 UTC). The source revision was [74ccd53](https://github.com/KevinQianjin/ASRC_snake_body_design/commit/74ccd538ac4410073796e46f19fd75250a73a725).

## What passed

| Source CAD panel | Marked | Previous | Now | Added | Open |
| --- | ---: | ---: | ---: | ---: | ---: |
| Area 1 | 80 | 31 | **48** | +17 | 32 |
| Area 2 | 63 | 36 | **41** | +5 | 22 |
| Area 3 | 25 | 23 | **25** | +2 | 0 |
| **All panels** | **168** | **90** | **114** | **+24** | **54** |

![Fastener locations and evidence classification](results/coverage_map.svg)

The areas use the three panels as supplied, with no panel removal. Area 1 has **36/38** upper-strip routes, **2/4** centre routes and **10/38** lower-strip routes (native Y below −310 mm). The newly reachable lower fasteners are A1-006, A1-010, A1-014, A1-018, A1-054, A1-058, A1-062, A1-066, A1-070, A1-074. The oval opening carries every verified route. Neither circular opening produced a full pass.

The prior local probe study found a viewing pose for all 168 fasteners. A complete route additionally requires the entire loaded robot to enter from outside, steer to the same fastener, settle for 1.5 s, heat and image for 10 s, then return to its exterior start. The represented heating and imaging interval records a simulated acquisition. No thermal images were measured. Installed-wing evidence remains **0/168**. The registered enclosure, external fixture datums and wall mask are missing, so the fastener fraction cannot establish 95% wall coverage.

## What changed in the search

1. **Start at the fastener.** Revisit the previous six loaded poses. Recover A1-045, A2-007 and A3-001 by planning backwards and then verifying the resulting entry and return. At A2-007, selecting a stationary support 600 mm behind the capture root instead of 1,020 mm resolved the original rear sweep rejection. The support stays fixed during that entry.
2. **Screen all three existing openings.** Combine 584 distinct gravity-equivalent shape templates with lateral reflections, yaw and camera offsets. After the first two recoveries, test the remaining 76 targets at all three openings with 3,167,466 placements per opening. Retest 15 targets more densely with 4,972,275 placements per opening. These counts include overlapping candidates. The optimistic aperture filter supplies starting points only.
3. **Recompute the camera and body together.** Vary the camera pose, viewing point and all 12 rope forces. Recalculate local gravity and equilibrium at full load before accepting any pose. Run this search across all 38 lower-strip targets. Solve intermediate steering and axial feed in reverse, then convert the result to locked winch lengths. Reuse a gravity-equivalent state only for identical controls and local gravity. Recheck native ownership, the support, body and opening at every placement.
4. **Try an alternative camera attitude.** Refit 39 neighbouring-route starting points for 21 unresolved targets. The original A3-022 trial reached a provisional 360.95 mm retreat, yet its final straight sweep was blocked. Starting from A3-001 with a different optical window instead yielded a complete A3-022 route with 103.22 mm of head motion from steering, 43.28 mm of feed assistance and a 34.13 s round trip. Its 72 saved knots passed independent reconstruction.
5. **Recheck time between poses.** The original A1-053 attempt failed the interval clearance test. A second camera pose and support passed with 181 knots. The first A1-078 proposal failed the intermediate probe guard despite passing the endpoint screen. These rejections remain in the [search log](results/search_records.json.gz). Alternative paths receive credit only after the full original checks.

The run used 174 full or partial trajectory-transfer screens with 265,774 sampled placements, and 54 backward searches. Of these, 13 produced an exterior-entry proposal. A proposal can seed several different verified routes. The [target and opening table](results/target_port_status.csv) includes all 504 combinations, the previous status and new search counts. The [provenance file](results/provenance.json) identifies the selected candidate for each addition.

## Acceptance and margins

- The unchanged U4+M2 front carries **500 g** at a 28 mm axial centre of mass. Gravity is 9.81 m/s². The model uses a 63 mm body envelope, a 20 mm straight root adapter, a 40 mm diameter rear shaft, up to 1,084 mm exposed support length and a 24 × 32 × 66 mm probe envelope. Fixture orientation is selected before insertion. No hardware or openings were changed.
- Each route starts 30 mm outside the panel and returns to the same pose. Check the three native rim planes, self-clearance, the body, probe, shaft and intervening swept motion with a 5 mm minimum clearance requirement and the original 0.5 mm CAD allowance. A 5.000 mm result can be the fixed-feed checker's certified lower bound. It gives no measured manufacturing tolerance.
- All five camera rays and five heating rays must intersect the intended native part. The model also checks a 32° incidence limit, focus and field of view, and nine heating-plane samples at 3–28 mm. Across the added routes the sampled standoff ranges span **8.568–27.921 mm**. The assumed optics and heating geometry require physical calibration.
- The unchanged [reference verifier](../wing_three_port_20261202/verify_route.py) reconstructs forward and reverse commands and compares the adaptive subdivisions, states and swept gaps. Tolerances include 0.000010 mm for the gap comparison and 2 × 10⁻⁷ for the saved state coordinates. The 24 new routes contain **2,544 recorded knots** and **2,242 reconstructed states** summed across routes. The prior 90 accepted traces retain their identities and previous validation. A pending A3-023 alternative missed the gap comparison by producing a 0.0000137241 mm difference. Its earlier accepted route stays in the count once.
- Model thresholds are 2.5–30 N per rope, M6 rotation at most 27°, equilibrium residual at most 2 × 10⁻⁷ N·m and positive scaled tangent above 10⁻⁷. The new routes reached **2.505–29.950 N**, **26.899°**, **1.9979e-07 N·m** and minimum scaled tangent **0.6199**. These are quasi-static tests. Dynamic stability, friction, M5 contact, printed strength, thermal performance and actuator tracking remain open.

[Solver inputs and versions](results/runtime.json) · [Checked edges and rim distances](results/checks.json) · [Full new trajectories](results/receipts.json.gz) · [All tension margins](results/operating_margins.csv)

## New individual round trips

Turn is the 3D change in viewing axis. Steering is net tip displacement relative to the carriage. Feed covers the steering phase only and excludes initial insertion. Steering displacement exceeds the feed contribution on **21/24** additions. Rim is the smallest of the three spatial rim checks. The full swept bounds are listed separately in the [route table](results/new_routes.csv).

| Target | Turn ° | Steering mm | Feed mm | Rope range N | Peak M6 ° | Rim mm | Return time s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A1-006 | 61.15 | 101.82 | 20.55 | 2.560–29.870 | 26.899 | 5.861 | 46.94 |
| A1-010 | 61.15 | 101.82 | 20.55 | 2.560–29.870 | 26.899 | 8.049 | 46.67 |
| A1-014 | 61.15 | 101.82 | 20.55 | 2.560–29.870 | 26.899 | 8.015 | 46.77 |
| A1-018 | 61.15 | 101.82 | 20.55 | 2.560–29.870 | 26.899 | 7.984 | 45.68 |
| A1-037 | 62.84 | 156.06 | 17.77 | 2.590–29.720 | 24.942 | 7.953 | 43.98 |
| A1-041 | 40.92 | 116.93 | 20.49 | 2.782–28.817 | 22.602 | 8.004 | 42.91 |
| A1-045 | 62.84 | 156.06 | 17.77 | 2.590–29.720 | 24.942 | 5.915 | 44.05 |
| A1-049 | 62.84 | 156.06 | 17.77 | 2.590–29.720 | 24.942 | 8.006 | 43.97 |
| A1-053 | 50.99 | 140.39 | 30.21 | 2.515–29.950 | 20.266 | 6.473 | 45.90 |
| A1-054 | 60.82 | 142.42 | 83.92 | 2.560–29.870 | 26.738 | 5.062 | 39.10 |
| A1-058 | 60.82 | 142.42 | 83.92 | 2.560–29.870 | 26.738 | 7.361 | 38.61 |
| A1-062 | 61.15 | 101.82 | 20.55 | 2.560–29.870 | 26.899 | 8.008 | 45.74 |
| A1-066 | 61.15 | 101.82 | 20.55 | 2.560–29.870 | 26.899 | 8.029 | 47.04 |
| A1-070 | 61.15 | 101.82 | 20.55 | 2.560–29.870 | 26.899 | 8.007 | 46.80 |
| A1-074 | 61.15 | 101.82 | 20.55 | 2.560–29.870 | 26.899 | 6.352 | 47.09 |
| A1-075 | 103.07 | 264.38 | 169.01 | 2.560–29.737 | 26.852 | 8.003 | 42.86 |
| A1-078 | 103.07 | 264.38 | 163.96 | 2.560–29.739 | 26.852 | 8.003 | 42.55 |
| A2-002 | 56.81 | 128.20 | 34.14 | 2.590–29.850 | 23.111 | 7.661 | 51.74 |
| A2-004 | 2.48 | 4.36 | 14.36 | 5.750–21.300 | 16.739 | 8.028 | 42.09 |
| A2-005 | 2.31 | 17.01 | 5.52 | 2.505–23.048 | 18.836 | 8.053 | 32.66 |
| A2-007 | 17.33 | 27.27 | 73.98 | 2.515–29.950 | 26.897 | 8.039 | 50.63 |
| A2-008 | 1.02 | 1.74 | 1.85 | 2.515–23.345 | 18.330 | 8.443 | 32.60 |
| A3-001 | 23.20 | 92.80 | 70.15 | 5.815–29.950 | 26.821 | 8.002 | 32.73 |
| A3-022 | 35.85 | 103.22 | 43.28 | 2.581–29.857 | 26.411 | 5.648 | 34.13 |

At **A1-006** the viewing axis turned 61.15°, with a yaw change of −61.10° and pitch change of −13.28°. Steering accounted for 101.82 mm relative to the carriage, with 20.55 mm of feed. Peak M6 bend left only 0.101° of nominal margin. The smallest body sweep bound across all additions was 5.00000003 mm. A threshold pass at that precision is sensitive to modelling and assembly error.

**A1-078 needed a change between poses.** The original withdrawal and three shifted alternatives each failed the probe guard. On the second shifted alternative, replacing the three intermediate transitions from proposal index 16 to 13 with one locked-winch interpolation raised the local probe bound to 5.185 mm. The endpoint geometry and the 5 mm criterion stayed fixed. The complete revised route was subsequently re-solved in both directions. The [transition search](shortcut.py) records this local proposal separately from final route verification.

**A1-075 used a different placement of the same steering family.** Its own withdrawal search stalled near the M6 limit. A yaw and translation of the A1-078 trial reached the adjacent fastener with a different exterior support. The new world-space motion, all ray intersections and the reverse path were checked for A1-075 separately.

## Schedule and replay

The schedule search compared 2,496 steering samples against all 168 IDs for additional exposures during an existing route. Each added capture retains the native owner and heating footprint and requires an additional 11.5 s. Each new shared option follows one verified motion and returns to its own exterior fixture.

| Fasteners in exposure order | Time s | Time saved vs separate entries s | Selected |
| --- | ---: | ---: | --- |
| A1-058 → A1-054 | 50.60 | 27.11 | Yes |
| A2-008 → A2-005 | 44.16 | 21.10 | Yes |
| A3-005 → A3-001 | 44.23 | 21.48 | Yes |
| A3-021 → A3-023 → A3-022 | 57.13 | 84.65 | Yes |

A two-stage integer optimisation over **114 individual and 38 shared options** first minimises entry count, then time for that count. Both reported optimisation gaps are zero within this finite set. The selected **83 entries** include 64 individual and 19 shared entries. They contain 114 exposures, one per verified fastener. The original 90-target schedule included five repeats. The new A3-022 trajectory also captures A3-021 and A3-023 on the way in, with separate stops for all three IDs. The 114 unique fasteners take **3750.35 s (62.51 minutes)** versus 80.48 minutes if visited separately, a saving of 17.98 minutes. The prior 63-entry schedule took 48.12 minutes for the smaller set of 90.

Download the [HTML](results/ASRC-Wing-Inspection-2026-12-11.html?raw=true) and open it in a recent WebGL browser. Keep the 24 × 32 mm probe selected. Choose **Play verified schedule** to follow the entries in order or **24 new routes** to inspect an addition. The model highlights completed simulated exposures, the head trail and the 12 rope loads. A colour warning appears within 0.25 N of either planning limit. Cuts between entries indicate separate exterior setups. No continuous exterior relocation or thermal recovery time was simulated. The timeline reports model time independently of the playback rate.

[Schedule and optimisation bounds](results/inspection_schedule.json) · [Exposure candidates](results/enroute.json.gz) · [New shared trajectories](results/shared_additions.json) · [Offline browser test](results/viewer_test.json)

## How much margin remains

Each new fixture was shifted along positive and negative native X, Y and Z at two magnitudes. The controls stayed fixed. Checks cover static clearance at the end of the entry and each steering edge, and the optical conditions at capture. Each failure is counted by its first detected reason.

| Translation magnitude | Passed / cases | Optical or inboard condition | Probe clearance | Body clearance |
| --- | ---: | ---: | ---: | ---: |
| 0.5 mm | 131 / 144 | 13 | 0 | 0 |
| 1.0 mm | 116 / 144 | 21 | 5 | 2 |

**247/288 cases** passed this boundary screen. Only 7 additions passed all twelve offsets (A1-010, A1-037, A1-049, A1-058, A2-002, A2-004, A2-007). A1-006 failed the probe check with +1 mm along X. A1-053 lost the view at −0.5 mm along X. These are individual translations at discrete poses. A continuous tolerance study still needs rotated, combined and full-sweep deviations.

| Rope window | Distinct targets retaining a trace |
| --- | ---: |
| 2.5–30 N | 114 / 114 |
| 2.5–29.5 N | 46 / 114 |
| 2.75–29.75 N | 15 / 114 |
| 3–29 N | 1 / 114 |

The tension comparison checks 118 archived traces including alternatives and counts each ID once. At 2.75–29.75 N, the earlier 13 targets are joined by A1-041, A2-004. The intersection with all twelve new fixture checks is **A2-004**. Start with A2-004 on an inert panel mock-up. Its nominal 42.09 s motion uses 5.750–21.300 N and reaches 16.74° at M6. Instrument all ropes, the exterior frame and the probe pose. Verify clearance during the motion before testing the much tighter A1-006 path. These screens do not certify the physical apparatus.

[Every fixture test](results/fixture_sensitivity.csv) · [Tension distributions and IDs](results/tension_reserve.json)

## What remains open

The **54 unverified targets** separate into 5 with a loaded viewing pose, 30 with a geometric candidate and 19 with only the prior local probe result. A failed search establishes a limit of the tested configurations. Other motion families remain possible.

| Loaded hold without full return | Opening | Lowest static bound mm | Rope range N | M6 ° |
| --- | --- | ---: | ---: | ---: |
| A1-073 | oval | 7.891 | 2.515–29.950 | 20.703 |
| A1-077 | oval | 7.023 | 4.089–28.224 | 25.165 |
| A2-006 | rib-2 | 7.023 | 2.510–29.960 | 16.099 |
| A2-009 | rib-2 | 7.023 | 2.560–25.397 | 25.648 |
| A2-012 | rib-2 | 6.192 | 2.560–25.584 | 25.667 |

**Circular access.** At the 80 mm inner opening, a centred 63 mm body has only 3 mm radial freedom after the 5 mm clearance and 0.5 mm mesh allowance. For the A2-006 centred candidate the adapter axis is inclined 8.677° and offset 0.842 mm. Sampling the carriage at 0.25 mm steps gives a 4.384 mm minimum lower bound with four adapter subdivisions and 6.571 mm with 32. The latter checks a finer subdivision and does not certify motion between samples.

| Rib-2 target | Original bound trial, retreat mm | Finer diagnostic trial, retreat mm | Full exit |
| --- | ---: | ---: | --- |
| A2-006 | 44.10 | 192.13 | Open |
| A2-009 | 30.79 | 155.98 | Open |
| A2-012 | 4.87 | 122.23 | Open |

Each pair starts at the same centred hold. The finer diagnostic also subdivides the rear shaft. These are final sampled root offsets during backward search. None passed a swept return. Probe and clearance reserve failures persisted. All credited trajectories use the original verifier and clearance settings.

[Adapter comparison](results/adapter_screen.csv) · [Selected viewing poses](results/selected_static.json) · [Additional loaded states](results/open_states.json.gz) · [Individual failure records](results/open_targets.csv)

### Recommended next work

1. Start with A1-073 and A1-077. Both have a loaded hold. A1-073 repeatedly ran into the M6 and body-clearance limits. A1-077 stalled when the first steering changes reduced body clearance. Test the A1-075 and A1-078 intermediate postures with a fresh camera roll and an adjusted external fixture. Then extend this to the 28 unresolved lower-strip targets, beginning with A1-008 and A1-050. Both showed support interference after a neighbouring camera fit. Optimise the support crossing through all three finite rim sections concurrently with the first few winch commands. Recheck the complete reverse motion and preserve the 30 N and 27° limits.
2. For the three rib-2 holds, compare the adapter bound against an independent continuous segment-to-triangle distance over each interval. Test the complete probe and rear shaft with the same settings. Retain the original acceptance calculation until the two checks agree. For the open Area 2 upper row, vary optical roll and support direction together.
3. Register the enclosing wing and exterior fixture before computing installed access. Reproduce A2-004, A1-006 and A3-022 on a panel mock-up with surveyed fixture offsets and known-condition thermal coupons. Measure temperature contrast and repeatability before using the exposure count as evidence of defect detection.

## Reproduction and checks

The two parent studies supply native CAD meshes, exact loaded states and the previous trajectories. Use a full checkout including [large-turn inputs](../wing_large_turn_20261202/results/delivery/) and [three-port inputs](../wing_three_port_20261202/results/delivery/). The [runtime manifest](results/runtime.json) records versions. Use Python 3.12 with the listed numerical and CAD packages and Chromium for the viewer test. The [brief generator](brief.py) uses the same browser, DejaVu Sans, ReportLab and PyMuPDF. Commands below run from this directory. Python assertions must be enabled.

```bash
python audit_tables.py
(cd results && sha256sum -c SHA256SUMS)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export J="$(mktemp -d)"
python prepare.py
python verify_release.py
python verify_release.py --resolve A2-008
```

The standard-library [table audit](audit_tables.py) also runs inside the downloaded study folder. It reconciles the native ID map, all 504 opening records, receipt hashes, 4,556 timeline rows, exposure durations, return states, all rope channels, fixture counts, schedule and viewer totals. The [repository verifier](verify_release.py) additionally checks the embedded compressed replay, timeline and prior hashes. Its optional `--full` mode recomputes every added trajectory again. Independent reconstruction was required at acceptance for every new route. A2-008 was re-solved again at delivery.

The [browser test](check_viewer.py) loaded the self-contained HTML offline, exercised all new targets and the 390 px layout, played the complete schedule at 100× and confirmed 114 unique reviewed exposures. The test uses the saved HTML in memory. It does not test a hosted website. Rerunning the browser test writes a fresh environment-specific result.

To repeat the entire search in a disposable checkout, run `bash reproduce.sh`. The [script](reproduce.sh) creates new scratch storage and regenerates this study's results. It leaves the dated input studies untouched. Candidate selection near limits can vary with numerical libraries. Inspect all rejection logs and compare route identities. The [checksum list](results/SHA256SUMS) covers the frozen results only. Publication checks cover only the outgoing files. They include full-text and path checks for Han script, decoding escaped text, all four compressed JSON files and the embedded replay payload, PDF text and metadata, and visual review of the PDF, coverage map and replay. Relative links were checked against the Git tree.
