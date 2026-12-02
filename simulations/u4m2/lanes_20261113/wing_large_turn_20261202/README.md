# Large-turn wing fastener inspection

Evidence cutoff **2026-12-02 04:04:14 EST (2026-12-02 09:04:14 UTC)**.

The 500 g U4+M2 snake can return its thermal probe toward the access opening and acquire an inward-facing rivet on the supplied panels. For **A1-065**, the head turns **164.16°** from its parked direction, reaches the required five points and withdraws. The independently verified three-panel total rises from **54 to 60 of 168**. Area 1 rises from zero to **6/80**. Area 2 retains **32/63** and Area 3 retains **22/25**. The mounted wing still has zero registered full paths. [Target register](results/ASRC-Wing-Large-Turn-Register.csv) · [Previous route study](../wing_path_search_20261202/README.md)

## How the snake turns back

A straight advance at the final carriage depth clips the thermal head against the source solids in the tested rear-facing placements. The planner instead selects a loaded winch configuration and a carriage depth at each intermediate step. The exterior fixture holds the same attitude throughout each target's individual pass. All three original STEP panels stay assembled throughout each pass.

At A1-065 the selected route first advances **254.5 mm** at fixed shape. The eight changing winch phases then use **344.0 mm** of total axial travel while shape change moves the tip **331.0 mm relative to the carriage**. The 3-D direction changes **164.16°** from parking to capture. The signed yaw and pitch changes are **+162.88°** and **-48.26°**. The probe midpoint crosses the outer opening during straight insertion. Its estimated direction change from this crossing to the capture is **164.16°**. At the hold the base-to-head angle is **165.15°**. The joint and parking angles use different reference frames.

At capture the centerline reaches **224.1 mm** inward from the outer rim. The probe face center looks back from **36.1 mm** inward at a rivet centered **23.5 mm** inward. The sampled M5 centerline bend radii range from **41.1 to 47.0 mm**, measured from consecutive triples of rod nodes inside that module. These radii describe the simulated centerline at this hold.

The earlier independently verified route used 680 mm of active-phase feed. Extending the straight approach lowered that distance to 344 mm (49.4% less). Both versions remain in the evidence archive. At the capture, the first four U modules have individual relative rotations of **7.3°, 7.4°, 7.6°, 7.8°**. M5 supplies **127.1°** and M6 supplies **25.4°**. Each value comes from its adjacent pair of 3-D module frames. [Shape and rope-tension figure](results/large_turn.png)

## Verified round trips

| Rivet | Target face | Parking-to-capture turn (°) | Active feed (mm) | Twelve-rope range (N) | Swept body / head lower gap (mm) | Checked knots |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A1-001 | Side wall | 101.04 | 0.0 | 2.514–28.4936 | 5.091 / 5.000 | 131 |
| A1-002 | Side wall | 101.07 | 0.0 | 2.506–28.4936 | 5.244 / 5.000 | 131 |
| A1-057 | Return-facing | 164.16 | 344.0 | 2.503–29.9998 | 5.058 / 5.000 | 210 |
| A1-061 | Return-facing | 164.16 | 680.0 | 2.503–29.9998 | 5.098 / 5.000 | 300 |
| A1-065 | Return-facing | 164.16 | 344.0 | 2.503–29.9998 | 5.424 / 5.000 | 198 |
| A1-069 | Return-facing | 164.16 | 344.0 | 2.503–29.9998 | 5.018 / 5.000 | 198 |

For A1-065 the minimum modeled swept gaps are **5.424 mm** at the body, **5.000 mm** at the head and **16.885 mm** at the rear shaft. The CAD guard already includes a 0.5 mm allowance. The 5 mm head value is a certified lower bound. At the acquisition all five camera rays and all five heating rays hit the marked native fastener. The nine coil standoff rays span **7.58–25.98 mm**. The simulated sequence includes **1.5 s** of settling and **10 s** of acquisition. At the model's nominal **30 mm/s** axial and **12 mm/s** winch speeds, the logged capture completes at **31.45 s** and the round trip at **51.40 s**. [Independent path checks](results/new_verified_routes.json) · [Synchronized A1-065 tensions](results/A1-065-tension-timeline.csv)

## Search and verification

- The initial 256-state catalogue reaches a maximum base-to-head direction angle of **114.40°**. Steering towards separate U4, M5 and M6 tangent targets using the existing rope actuators produced **6** additional accepted shapes with angles up to **165.16°** in free space. This finite search supplies initial poses. Establishing a mechanical limit would require a dedicated boundary study.
- The older sharp poses and the new high-curvature shapes were screened across all 80 Area 1 rivets. Matching those shapes rigidly to known optical windows yielded a geometric placement at **36/80** targets before solving again under the new support inclination. Gravity continuation recovered a loaded whole-robot acquisition pose at **5** return-facing targets. The loaded-pose table records whether the selected complete route uses the same terminal geometry. A transferred route can reach the same rivet in a different configuration. The replay labels targets that have only a static hold. [Loaded return-facing poses](results/return_facing_holds.json)
- The search tested finite body and head clearance to the outer rim and both smaller native rim planes. The complete CAD mesh also constrains the head, body and rear shaft at rest and in motion. Comparison against the earlier independent vector calculation covered **750 segment groups**, including coplanar and zero-length segments. The largest numerical difference was **4.09e-14 mm**. A legacy slab projection rejected A1-002. It projects a full capsule radius across a neighborhood of the thin step. The spatial distance and complete CAD sweep were evaluated independently for the accepted route. [Rim comparison](results/rim_test.json) · [Spatial clearance](native_clearance.py)
- Each new receipt was reconstructed from saved locked lengths and equilibrium states. The separate rim-distance computation was used for both directions of every adaptive motion edge, including nonadjacent self-clearance, rear travel and boundary tangent checks. The source-panel count credits only new IDs with a verified trace hash. Local probe windows remain available on all 168 fasteners. [Independent verifier](validate_turn.py)
- The A1-065 fixture and shape history were translated to the other **77** return-facing targets at seven local offsets each. **3** other targets had a placement that cleared the saved phase boundaries and initial feed in this transfer screen. The tested candidates were **A1-061, A1-069, A1-057**. Full motion is credited only in the verified table above. The failure ledger includes the fixed-depth attempts, changing-depth checks, gravity refits and fully checked alternatives. [Search ledger](results/search_status.json)

## Physical scope and remaining work

The model uses the unmodified 500 g payload, 28 mm axial center of mass, 24 × 32 × 66 mm probe concept, 63 mm body envelope, gravity, 12 elastic winches and a 27° M6 gate. At A1-065 the A-left rope peaks at **29.99982 N**, only **0.00018 N** below the 30 N planning ceiling. A-right falls to **2.50275 N** against a 2.5 N lower limit. The high M5 rotation and small rope-force reserve warrant a load-margin and material-strain study before a hardware trial. Positive fixed-winch tangent stiffness supports a quasi-static equilibrium. Dynamic response, material life, actual thermal contrast and crack detection still require validation. The separate M5 bore-contact study reported a 1 mm PA12 ring gauge at 1.219% against its 1.2% screen on its own load case. The 127° M5 pose requires a fresh structural load case. [M5 contact screen](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/7957a154910001e37c2319e8af22ace4e86ad030/reports/daily/Evening_Report_2026_12_01.md)

Other loaded terminal poses with an open round trip in the release are **A1-055, A1-063**. For A1-063, 76 trial edges failed the body-to-rim clearance gate and 4 failed adaptive motion interval certification. For A1-055, 42 failed adaptive motion interval certification. Explore alternate entry attitudes and intermediate bend shapes at those targets. For the remaining inward-facing strips, solve the bend and exterior placement together. Translations alone failed the phase-boundary screen at most positions. An installed-wing result and the 95% tank-surface objective require a registered enclosing model, a permitted access datum and an area-based coverage check. [Native inspection scope, page 9](https://drive.google.com/file/d/1avAsoQNA1D6xCdpB4t6QA8dA_Vamoz4F/view#page=9)

## Reproduction

The rod and existing engineering data are from revision `4b2ca6b1d8e9361b962a607dcb09d7b048b381e2` and the archived three-panel study. Use its documented environment with one BLAS thread and the native rim CAD cache. The inspection-assembly STEP SHA-256 is `3b0527310f8b2b59a82e15ebe614c2b98c4709e98875aba43884eab9177f6d46`. The evidence package includes a selected receipt for every new ID, checked alternatives, search outputs, input identities and the scripts. The offline HTML contains its own CAD mesh, controls and timelines. The companion 17.2 s MP4 shows the selected A1-065 round trip at three times simulated speed with all twelve synchronized rope channels. Play A1-065 for the return-facing demonstration. Targets marked **Static pose only** display the loaded configuration and tensions with playback disabled.

```bash
python control_turn.py "$LOADED_BANK" "$OUT/controlled"
python thread_turn.py "$NATIVE_CAD" "$REFITTED_BANK" "$REFITTED_HOLDS" "$OUT/threaded" --only A1-065 --layers 8 --starts 2
python compact_entry.py "$NATIVE_CAD" "$FIRST_A1_065_RECEIPT" "$OUT/compact"
python validate_turn.py "$NATIVE_CAD" "$OUT/verification.json" "$SELECTED_RECEIPTS"
python check_rims.py "$NATIVE_CAD" "$OUT/rim_test.json"
```
