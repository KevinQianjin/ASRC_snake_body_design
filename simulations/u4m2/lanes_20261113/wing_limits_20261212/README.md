# ASRC | Single-oval inspection with load and steering limits

**12 December 2026 · U4 + M2 · 500 g head · Quasi-static simulation**

[Watch the offline 3D replay](results/ASRC-168-Constrained-Replay.html) · [Read the two-page brief](results/ASRC-168-Constrained-Brief.pdf) · [Review the 14 passes](results/passes.csv) · [Find a fastener](results/captures.csv) · [Inspect the 12 ropes](results/commands.csv) · [Reproduce the checks](REPRODUCE.md)

**All 168 fasteners have a simulated camera and heating record in 14 round trips.** Every visit starts below the bay, enters through the large downward-facing oval and returns to the same exterior pose. Every insertion covers at least two fasteners. The shortest complete plan found in this search takes **42 min 43 s within passes**, or an estimated **47 min 11 s** with an idealized exterior repositioning model. It needs a translating, rotating external support. A continuous transfer between exterior setups still needs engineering.

## What changed

The [earlier balanced route](../wing_oval_20261212/README.md) covered all targets with relaxed upper limits. Only 70 targets on nine whole passes survive the restored thresholds without rerouting. We refitted loaded arm states, changed approach angles, found new ways to withdraw, joined imaging stations and changed their order. Commands come from the loaded solutions. No commanded force was clipped to create a pass.

One early A1-080 approach stopped short of the exterior staging requirement. We extended the withdrawal for the first constrained audit. The final plan uses a separate shared route for A1-079 and A1-080.

The trial window is **2.5 to 30 N per rope**, **M6 up to 27°** and **M5 up to 105°**. The tension and M6 screens restore earlier reference values. The 105° M5 ceiling is a provisional planning choice. These module rotations describe local bending in the rod model. Head yaw, head pitch and support tilt are separate measurements. None of these numbers is a certified operating limit. The same envelope, 500 g payload, target list, optical tests and dwell apply throughout.

| Schedule | Trips | Multi-target | Nominal min:sec | Peak rope | M5 peak | M6 peak | Rear travel in passes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier balanced | 17 | 13 | 43:48 | 38.358 N | 105.22° | 37.84° | 10.04 m |
| Earlier active | 17 | 13 | 43:36 | 38.358 N | 105.22° | 63.99° | 7.68 m |
| [First constrained](results/first/passes.csv) | 19 | 14 | 51:34 | 29.880 N | 104.87° | 26.98° | 25.55 m |
| [Grouped](results/grouped/passes.csv) | 16 | 15 | 43:29 | 29.880 N | 104.87° | 26.98° | 13.11 m |
| [Selected](results/metrics.json) | **14** | **14** | **42:43** | **29.883 N** | **104.87°** | **26.98°** | **11.86 m** |

Compared with the first complete constrained plan, the selected solution saves **531.60 s (17.18%)**, five insertions and 53.6% of within-pass rear support travel. It also saves 65.82 s over the earlier balanced plan, at a cost of about 1.82 m more support travel. The nominal clock includes every insertion and withdrawal. The [comparison table](results/comparison.csv) keeps unrounded values.

### Sensitivity to progressively tighter limits

These are whole-pass filters on previously saved trajectories. A single peak over a limit rejects that pass and all its views. The values show the cost of using a route unchanged. The solver did not run a separate global search for each slider setting.

| Max per rope | M5 | M6 | Earlier balanced | Selected |
| ---: | ---: | ---: | ---: | ---: |
| 40 N | 110° | 65° | 168 | 168 |
| 38 N | 108° | 40° | 161 | 168 |
| 36 N | 107° | 38° | 161 | 168 |
| 35 N | 106° | 35° | 81 | 168 |
| 32 N | 105° | 30° | 71 | 168 |
| **30 N** | **105°** | **27°** | **70** | **168** |
| 29.9 N | 105° | 27° | 70 | 168 |
| 29.8 N | 105° | 27° | 70 | 71 |
| 30 N | 105° | 26.9° | 70 | 157 |
| 30 N | 100° | 27° | 70 | 92 |

[All tested combinations and rejected pass IDs](results/limits.csv) · [Margins by pass](results/headroom.csv)

## Route and timing

| Region | Records | Pass numbers | How the route works |
| --- | ---: | --- | --- |
| A1 lower skin | 80 / 80 | 03, 04, 08, 09, 10, 11 | Four 19-view returns to the lower skin and two end pairs. A1-079 and A1-080 share one insertion. |
| A2 upper skin | 63 / 63 | 01, 02, 05, 06, 12, 13, 14 | Four long sweeps cover 42 targets. The other row uses 10, 9 and 2 stops. A2-060 and A2-063 share a 35-state steered path. |
| A3 two-hole panel | 25 / 25 | 07 | One inclined entry reaches all 25 from inside. Both circular openings remain backed. |

Ten passes use winch changes to steer during insertion and withdrawal. They account for 120 exposures. Three fixture-driven insertions account for 23. One axial insertion accounts for 25. **All 14 passes** use a moving support to translate and yaw the loaded arm between stations while holding its shape. The support can move laterally during steering to keep the rear shaft collinear with the arm base. The insertion tilts range from 22.96° to 58.80° off upward vertical. This study gives no new fixed-base coverage credit.

* Heating and imaging take 10 s per target, and settling takes 1.5 s. The fixed cost is 1,932 s, or 32:12, over 75% of the nominal schedule. No exposures overlap. Entry and exit take 368.49 s. Transfers within passes take 262.08 s.
* Timing assumes 30 mm/s for translation, 10°/s for support yaw and 12 mm/s for winch payout. The travel budget includes the rear support. Winches and support may move together. There is no experimentally validated dynamic steering rate, acceleration or settling model.
* The final comparison tested [14 partitions](results/candidates.csv) of the difficult A2 row with the other routes fixed. A mixed-integer tour search ordered the stops on the screened networks. For the exterior order an open path through the setups minimizes the modelled transition cost. The next-best 14-pass candidate was 0.252 s slower on the nominal clock. Such a small simulated difference has no demonstrated practical significance. Global optimality over all shapes, fixtures and schedules remains open.
* The [13 exterior changes](results/changeovers.csv) use the maximum of rear travel time, root travel time, shortest base-frame rotation time at 10°/s and largest winch change time. The sum is 268.08 s, giving 2,830.65 s overall. See [all setup estimates](results/setup_comparison.csv). The replay jumps between exterior setups. Their swept geometry, strain and loads have not been checked. Setup, acceleration, cooling, processing, final parking and operator time are excluded.
* [Within-pass support spans](results/fixture.csv) reach 302.1, 297.0 and 452.4 mm in X, Y and Z respectively. Across all setups, the [rear support coordinates](results/rear_support.csv) span 2.234 × 0.728 × 2.240 m, with Y vertical. These are the modeled point positions in the tank frame. The physical rig, swept tool volume and any extra transfer clearance need their own analysis.

## What was checked

1. **Geometry.** The [registered CAD](../wing_oval_20261212/results/ASRC-single-oval-bay.step) contains three real inspection panels, including the aligned two-hole panel, plus seven explicit 5 mm simulation closure and trim solids. The underside oval is the only entrance. [Registration](../wing_oval_20261212/results/registration.json) and [CAD checks](../wing_oval_20261212/results/cad_check.json) describe the surrogate enclosure. Gravity points along negative Y. The arm radius is 31.5 mm, rear shaft radius 20 mm and probe envelope 24 × 32 × 66 mm. The head mass centre is 28 mm from its attachment.
2. **Loads.** The plan uses 342 distinct loaded profile checkpoints, 1,319 timeline records and 969 swept moves. Tension ranges from 2.560 to 29.883 N. Peak module rotations U1 through U4 are 10.446°, 9.525°, 8.495° and 7.449°. The minimum scaled tangent is 0.4904, maximum equilibrium residual is 1.779 × 10^-7 N·m and minimum modeled self-gap is 41.45 mm at the saved states. Positive quasi-static tangent stiffness alone cannot establish dynamic stability.
3. **Between checkpoints.** For each of the 328 distinct active transitions, the solver fixed the winches at the mean of the two command lengths and recomputed the loaded equilibrium. It tested both resulting half-sweeps. The reverse traversal uses the same quasi-static path. [All 328 additional samples](results/midpoints.csv) passed. Peak midpoint tension was 29.881 N, peak M6 was 26.911°, minimum tangent was 0.4998 and maximum residual was 1.988 × 10^-7 N·m. The largest node deviation from the straight chord midpoint was 0.1551 mm in Run 14. This sampling cannot bound all intermediate force peaks or direction-dependent friction.
4. **Collision.** The modeled sweep preserves a 5 mm clearance lower bound with a further 0.5 mm CAD allowance. The sweep encloses the interpolated arm, probe and rear shaft along the tested moves. Interpolation uses arm-node chords and a rotation allowance for the probe, or rigid carrier translation and yaw. The lower bound does not measure available spare clearance or account for missing installed hardware.
5. **Acquisition.** Five camera and five heating rays must first hit the correct CAD fastener within 0.85 mm of each reference distance. Nine face samples must be in the 3–28 mm standoff window. Field of view, focus, footprint, incidence and ray obstruction tests are retained. The observed range is 6.136–27.977 mm. The lower bound to nonadjacent arm and shaft along the checked rays is 74.03 mm. These are geometric opportunities for infrared imaging. Temperature, flaw detectability and total tank surface coverage remain unmeasured.

## Where to improve next

1. **Create practical headroom.** Run 14 reaches 26.98291° at M6, leaving 0.01709°. Run 13 peaks on A-right at 29.88308 N, leaving 0.11692 N. Refit these two entries together with support tilt and a larger reserve. Prioritize the pair A2-060 and A2-063 and the nine stations of Run 13. The trial to extend the latter shape farther failed the [view and M6 tests](results/search/logs/wideS3.txt).
2. **Rework the lower-skin approach.** Runs 03, 04, 10 and 11 reach 104.871° at M5. A fixed-inclination refit near 99.78° lost probe clearance at six of nine trial stations. Its mirrored trial failed the optical test at all eight stations. See the [first](results/search/logs/mild.txt) and [mirrored](results/search/logs/mirrorMild.txt) traces. These failures apply to two specific fits. Vary inclination and split a row if necessary. Run 03 also has just 0.0235 mm of standoff reserve on the high side. Measure the sensor and pose uncertainty before accepting that margin.
3. **Close the exterior and hardware gaps.** Use the actual travel, joint limits, fixture and external obstructions to solve all 13 changeovers, then check loaded trajectories with friction, guide contact, cable slack, backlash and actuator limits. Validate repeatability, heat contrast and cooling time on a representative bench. The simulated lengths and forces are research records. Do not drive hardware from them.

[Machine-readable metrics](results/metrics.json) · [State inputs](results/states/) · [Pass definitions](results/sweeps.json) · [Full timeline](results/mission.json.gz) · [Verification notes](REPRODUCE.md)
