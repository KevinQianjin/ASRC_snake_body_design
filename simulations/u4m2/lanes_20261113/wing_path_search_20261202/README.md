# Wing Fastener Route Search — 2026-12-02

Evidence cutoff **2026-12-02 02:23:32 EST (2026-12-02 07:23:32 UTC)**.

**54 of 168 fasteners have independently reconstructed whole-robot round trips on the three supplied wing panels.** This is an increase of 20 from the 30 November result. Each receipt records the exterior setup, insertion, winch-driven motion, the five-point acquisition hold and withdrawal for one target. The probe concept is 24 × 32 × 66 mm with a 500 g equivalent payload and a 28 mm head center-of-mass offset. The installed-wing column remains open pending the enclosing geometry and approved installed carriage datum. [Prior study](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/wing-fastener-report-2026-11-30.html) · [Per-target search ledger](results/search_by_target.csv) · [Route receipts](results/ASRC-Wing-168-Path-Receipts.json.gz) · [Numerical checks](results/verified_routes.json)

| Area | Marked targets | Local probe acquisitions | Previous full paths | Verified full paths | Registered installed paths |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 80 | 80 | 0 | 0 | 0 |
| 2 | 63 | 63 | 14 | 32 | 0 |
| 3 | 25 | 25 | 20 | 22 | 0 |
| **Total** | **168** | **168** | **34** | **54** | **0** |

The new Area 2 IDs are `A2-010`, `A2-013`, `A2-016`, `A2-017`, `A2-019`, `A2-020`, `A2-022`, `A2-023`, `A2-025`, `A2-026`, `A2-028`, `A2-029`, `A2-031`, `A2-032`, `A2-034`, `A2-053`, `A2-056` and `A2-061`. Area 3 adds `A3-024` and `A3-025`. The ledger distinguishes local probe motion, full source-panel routes and installed-route evidence. Vehicle placements can differ between receipts. The offline viewer synchronizes the pose, capture hold and 12 rope tensions. [Machine-readable summary](results/summary.json)

## Native aperture correction

The old STEP importer sampled the first two oval-rim edges in reverse topological order. Repairing the resulting self-intersection retained one side of the opening. The effective search polygon had a 260.80 mm span and area of 55,765.18 mm². Reading each edge from its native wire vertex and checking closure restores the **514.97 × 261.08 mm** outer contour and its **111,467.21 mm²** area. The original three-panel collision mesh and 840 native cap sample points are identified by their unchanged checksums. [Wire and rim extraction](../wing_fastener_mission_20261130/wing_scene.py) · [Aperture audit](results/aperture_audit.json)

The opening is stepped. The two **467.48 × 213.60 mm** inner rims are located 5.00 and 10.00 mm behind the outer plane. Of 2,178 normal rays in the restored part of the footprint, **1,656** were clear and **522** hit the mesh over the 38 mm test span. Rays used a 5 mm grid and a 2 mm border inset. The hit distribution locates the inner flange near world X = 168.03 mm. Rigid-body checks still use the three-dimensional mesh and can reject placements inside the outer contour. Both other rib cutouts were included in the direct search at their native 87 mm and 80 mm widths. [Rim figure](results/aperture_audit.png) · [Layered portal checks](../wing_fastener_mission_20261130/aperture_motion.py)

## Search methods and results

Each row gives completed target records for its own run. Target sets and candidate receipts overlap. All successful full paths in this delivery use the oval opening.

| Method | Targets | Result in that run |
| --- | ---: | --- |
| Archived inboard knot reuse and continuous fixture transfer on the legacy aperture | 134 | 3 receipts from 24,906 fixture placements and 29 full sweep attempts. Exact saved-knot reuse added zero. |
| Direct loaded-state search through the corrected outer contour and both native rib cutouts | 131 | 14 receipts from 493,604 pose offers and 30 full route attempts. |
| Continuous fixture transfer through the corrected outer contour | 131 | 12 receipts from 90,699 placements and 52 full sweep attempts. |
| Transfer with a straddling entry pose and all three native oval rims | 7 | Routes recovered for `A3-024` and `A3-025`. |
| Transfer from newly verified neighboring Area 2 routes, with all three rims | 19 | 4,844 fixture placements, zero additional receipts. All terminal and transit rejections are retained. |
| Revisit the three remaining Area 3 targets with the expanded anchor set | 3 | No additional receipts in the recorded search. |
| Local winch continuation on the legacy aperture | 0 completed | The four-target job was interrupted after discovery of the incorrect aperture. |

Fixture transfer preserves the loaded equilibrium sequence by rotating the placement about the gravity axis between passes. Candidate standoff and lateral offsets are sampled inside the optical window. The early screens rank candidates by the native cap hits, nine coil distances, probe guard and approach clearance. Full certification uses adaptive pose subdivision, fixed-shape translation sweeps and the reverse winch sequence. The straddling variant can place the end of an initial axial segment near the aperture before active motion proceeds. [Reuse and sampling](reuse_paths.py) · [Forward and reverse transfer solver](../wing_fastener_mission_20261130/transfer_routes.py)

## Verification and interpretation

- The per-target ledger keys results to the exact receipt SHA-256. The 54 selected receipts contain **4,653 independently reconstructed knots**, including **544** in the 20 new paths. Reconstruction checks the recorded loaded geometry, twelve rope forces, equilibrium residual, M6 bend, phase-boundary tangent and clearance. Fixed-shape advances use a full swept head hull and body tube. The accepted acquisition is an all-five-point, native-owner camera and coil geometry check. The hold includes 1.5 s of settling and 10 s of modeled heating and imaging. [Receipt verifier](../wing_fastener_mission_20261130/verify_receipts.py)
- Across the receipt set, rope loads are **2.500–29.980 N**, the lower swept gaps are **5.000 mm** at the head, **5.000 mm** at the body and **47.030 mm** at the rear to three decimals, and the maximum M6 bend is **25.419°**. The clearance checks apply the 0.5 mm CAD deflection allowance before the 5 mm pass gate. The source digitization tolerance is approximately 5 mm. [Per-route metrics](results/verified_routes.json)
- The selected `A3-024` and `A3-025` paths each turn the head **85.731°** from parking to capture, with **190.190 mm** of tip displacement from steering and **13.657 mm** of feed assistance within the active steering sequence. Each uses **185 independently reconstructed knots**, **2.501–29.980 N** rope tension and **20.934–23.694 mm** guarded coil standoff. Body clearances are **6.630 mm** and **5.373 mm**, respectively. The paths are individually acquired at distinct fixture placements. The corrected outer-contour direct search also validates an alternate 101.07° route for `A3-024`. [Per-route metrics](results/verified_routes.json)
- The conservative projection uses the full capsule radius throughout an axial neighborhood of each rim plane. It passes 38 selected routes with the legacy half aperture, 54 with the restored outer plane and 39 with all three planes. The spatial check measures the distance from the centerline or fixed-shape swept hull to the material side of each convex rim section. All 54 selected routes pass the **5 mm spatial rim check** at their recorded poses and during their fixed-shape translation sweeps, with a minimum lower bound of **5.174 mm** at the rims. Continuous articulated motion retains its adaptive CAD checks. The distance calculation passed five analytic cases and a 300-segment comparison with densely sampled trajectories. [Projected and spatial rim comparison](results/spatial_rim_comparison.json) · [Spatial distance implementation](rim_distances.py)
- The offline playback passed Chromium checks for the full 168-row register, 12 rope channels, the `A3-025` capture timeline, a 400 px mobile viewport and zero external requests. [Browser verification](results/browser_verification.json)
- The latest reviewed `main` was `7957a154910001e37c2319e8af22ace4e86ad030`. Its M5 contact-load stress screen reports a 1 mm ring gauge of up to 1.219% against a 1.2% screen. The trajectory work uses the archived loaded model from `4b2ca6b1d8e9361b962a607dcb09d7b048b381e2` and its recorded clearance callbacks. Physical strength, dynamic stability and thermal defect detection require separate evidence. [1 December Evening Report](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/7957a154910001e37c2319e8af22ace4e86ad030/reports/daily/Evening_Report_2026_12_01.md)

## Remaining targets

- **Area 1** has 80 open full routes. Of its 80 cap normals, 78 point inward relative to the oval normal, so the camera must aim back toward the entrance after insertion to inspect those caps. The corrected direct catalogue produced 238 owner-matched pose offers in Area 1. Its terminal rim screen rejected 226. In the explicit stepped-rim transfer for `A1-001` and `A1-002`, 117 of the 123 owner-matched offers missed the rim gate and the other six missed probe clearance. A return-facing path should be explored with the loaded shape and the fixture placement solved together around the inner rim.
- **Area 2** has 31 open full routes. The broad search still finds capture poses that collide at the probe or body in transit. The 19-target retest examined nearby verified anchors with a tighter rim stack. The ledger preserves the relevant per-target gate outcomes.
- **Area 3** remains open at `A3-001`, `A3-022` and `A3-023`. The latter two have owner-matched optical candidates that encounter the body envelope constraint at the native opening. The far-edge pursuit requires stronger coupling of fixture placement with active yaw and pitch.
- **Installed validation** requires a common coordinate system for the enclosed wing CAD or point cloud, the legal access opening, the physical carriage and the actual obstructions. The three Drive panels establish the marked fastener scope. The transparent test fixture is a separate setup. The 95% surface-area objective requires its own area mask and thermal acquisition evidence. [Drive inspection scope, page 9](https://drive.google.com/file/d/1avAsoQNA1D6xCdpB4t6QA8dA_Vamoz4F/view#page=9) · [CAD folder](https://drive.google.com/drive/folders/1UiRops2bledHQR7966ndIO9Gf2Vs8Leu) · [Thermal method](https://drive.google.com/file/d/1kGn8QcrErvVa5eI2BuZpwtwaVR-CIfzC/view)

## Reproduction

Use the mounted source STEP files and the preserved CAD cache from the November study. Give each command a fresh output directory. The evidence bundle contains the exact source hashes, bank, compact optic windows, search counters, selected routes, alternate receipts and replay checks. The corrected outer-only cache uses the same native contours with the oval's `inner_rims` attribute omitted. The layered cache includes all three rim planes.

```bash
"$ASRC_PYTHON" audit_apertures.py "$LEGACY_CAD" "$ASSEMBLY_STEP" "$AREA1_STEP" "$AREA3_STEP" "$STEPPED_CAD"
"$ASRC_PYTHON" reuse_paths.py "$LEGACY_CAD" "$LEGACY_CAD/side_apertures.json" \
  "$BASELINE_RECEIPTS" "$OUT/legacy-transfer" --transfer --power 8 --candidates 8
"$ASRC_PYTHON" ../wing_fastener_mission_20261130/body_first.py "$OUTER_CAD" "$LOADED_BANK" \
  "$OUTER_CAD/side_apertures.json" "$OUT/corrected-direct" --candidates 2 --compact-search \
  --exclude-archive "$BASELINE_RAW_PATHS" --exclude-archive "$OUT/legacy-transfer/passes.json.gz"
"$ASRC_PYTHON" reuse_paths.py "$OUTER_CAD" "$OUTER_CAD/side_apertures.json" \
  "$EXPANDED_RECEIPTS" "$OUT/corrected-transfer" --transfer --power 9 --yaw-span 28 --reach 165 --per-anchor 3 --candidates 8
"$ASRC_PYTHON" reuse_paths.py "$STEPPED_CAD" "$STEPPED_CAD/side_apertures.json" \
  "$EXPANDED_RECEIPTS" "$OUT/straddled-throat-transfer" --transfer --crossing-aware --power 10 \
  --yaw-span 40 --reach 185 --per-anchor 6 --candidates 10 \
  --only A1-001 A1-002 A3-001 A3-022 A3-023 A3-024 A3-025
"$ASRC_PYTHON" compare_rims.py "$LEGACY_CAD" "$STEPPED_CAD" "$SELECTED_RECEIPTS" "$OUT/spatial_rim_comparison.json"
```
