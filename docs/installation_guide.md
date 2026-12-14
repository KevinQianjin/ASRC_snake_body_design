# U4+M2 prototype installation guide

**Choose the build before ordering parts.** For the 14 December trial see [M5 C6](#m5-c6-inner-guides) and the [stock hardware list and stack warning](../Physical%20Test%20Suzhou/05_Records/Face_hardware/README.md). For separate disks, rings and folded blades, start with [Revision B for Physical Test Suzhou](#revision-b-split-body-build). Use [P01](../Physical%20Test%20Suzhou/01_Plates/P01_Fit_U_M_8.3mf?raw=true) for fit samples and [P02](../Physical%20Test%20Suzhou/01_Plates/P02_U2_10.3mf?raw=true) for the first complete U2.

The [one-piece reference](#full-front-print-list) covers the 500 g inspection front simulated on 19 November 2026. Its M5 coupon and M6 guide trial follow the [original bench plan](#first-test-parts). The P3 measurement log in that study contains zero specimen rows. Print tolerances, joint strength, friction and fatigue remain open. [Full-cycle engineering report](../reports/projects/motion_control/Yaw_Pitch_Closeout_2026_11_19.md) · [Hardware validation plan](500g_validation_plan.md)

[Split-body assembly](#revision-b-split-body-build) · [First test parts](#first-test-parts) · [One-piece print list](#full-front-print-list) · [Materials and hardware](#materials-and-hardware) · [Assembly](#assembly) · [Commissioning](#commissioning)

## Build configuration

From base to tip, the stack is **20 mm base interface → U1 → U2 → U3 → U4 → M5 → M6 → 6 mm head adapter**. Each module is 96 mm long. The six bodies span 576 mm, with seven rigid face-to-face joints including the base and adapter. The **500 g head load includes the adapter**. The sensor housing, harness, rear beam and drive system need their own measured interfaces.

Use the file links below when sending parts to a supplier. Several older directories contain identically named meshes. The current front uses **21 / 24 / 28 mm** lanes, **two separate Ø1.80 × 96 mm NiTi rods**, and eight M guide stations. In module CAD, +Z points towards the head. Each module has local end faces at −48 and +48 mm. Station positions are measured from that module's centre. [Lane and joint dimensions](../cad/lanes_u4m2/guides_v2/lane_design.json) · [Backbone specification](../simulations/u4m2/backbone_20261108/model_data/MODEL_DATA.md#3-niti-backbone-rod)

| Rope set | Radius from centre | Path from the base | Fixed end |
|---|---:|---|---|
| A, four ropes | 21 mm | U1 through U4 | U4 distal disk |
| B, four ropes | 24 mm | All four U modules and all four M5 guide stations | M5 distal disk |
| C, four ropes | 28 mm | All four U modules, all four M5 stations, the M5/M6 interface and all four M6 stations | M6 distal disk |

Label each set **up (+Y), right (−X), down (−Y), left (+X)** in the straight CAD frame. These names stay with the same holes as the body bends. For example, C-up is at (0, +28) mm and C-down at (0, −28) mm on M6. [CAD ray directions](../cad/lanes_u4m2/end_bellmouth_v1/design.json)

For the current M6 fit trial, use the 0.25 mm sockets at −12 and +12 mm. The nominal yaw/pitch archive used the earlier 0.15 mm V3 sockets at those two stations. The four ±24 mm fixed stations use V3 in both configurations. [Wider-socket CAD](../cad/lanes_u4m2/m6_bond_gap_20261119/README.md) · [Round 2 guide checks](../simulations/u4m2/extreme_tests/round2_20261119/results/m6_guides/m6_full.json)

## Revision B split-body build

**Physical Test Suzhou · 13 December 2026 · Unloaded dry fit.** Pick this route for separate disks, folded PA12 blades and slotted rings. Begin with the [P01 and P02 starter kit](../Physical%20Test%20Suzhou/Downloads/ASRC_B_Start_P01_P02.zip?raw=true). The new feet change the flexible span, mass and load path. No loaded motion, bond strength or fatigue result has been established for this revision.

[All six modules and offline viewer](../Physical%20Test%20Suzhou/Downloads/ASRC_B_All_Print.zip?raw=true) · [U1 comparison and sections](../Physical%20Test%20Suzhou/00_U1_Guide_TC.pdf) · [Workbook](../Physical%20Test%20Suzhou/ASRC_B_Print_List_TC.xlsx?raw=true) · [Plate and serial lookup](../Physical%20Test%20Suzhou/05_Records/Plate_index_EN.csv) · [19-page illustrated guide, Traditional Chinese](../Physical%20Test%20Suzhou/ASRC_B_Print_Guide_TC.pdf) · [Bag labels](../Physical%20Test%20Suzhou/ASRC_B_Bag_Labels_TC.pdf) · [Blank fit log](../Physical%20Test%20Suzhou/05_Records/First_fit_EN.csv)

### M5 C6 inner guides

**14 December 2026 · Unloaded only.** Use this substitution for the two M5 inner stations at ±12 mm. The following original Revision B plate list, P01-05 waist, P07 instructions and printed totals predate C6. Do not combine the two guide designs.

[Guide and diagrams](../Physical%20Test%20Suzhou/C6_PA12_Guide.pdf) · [Plate files and decision sequence](../Physical%20Test%20Suzhou/07_M5_C6/README.md) · [Stock hardware](../Physical%20Test%20Suzhou/05_Records/Face_hardware/README.md) · [PA12 trial](../Physical%20Test%20Suzhou/08_PA12/README.md) · [Measurement log](../Physical%20Test%20Suzhou/07_M5_C6/Test_log.csv)

1. **Keep P06, four plain B10s and the original ring order.** Skip P07 and P11. C10 supplies four B10s if missing. Keep disks and rings removable throughout the trial. The outer M5 stations and M6 guide work remain on hold.
2. **Test C01 once.** Use a single Ø1 × 6 mm smooth pin through the two-notch Q2. Place its ends in A, turn B over and fit two M2 × 6 mm socket screws and two M2 hex nuts. Try ten small unpowered reversals. Use C02 for a free, retained Q2. Select C03 only if Q2 binds and Q3 passes. Stop on looseness, pin escape, cracking or binding. Do not force the pin. Check all eight final bores separately.
3. **Keep the guides open.** Fixture the rings. Position four [S paddles per station](../Physical%20Test%20Suzhou/07_M5_C6/Views/S_paddle.png), narrow end inward, between A and B. The large hole is for removal. Insert four pinned F2 or F3 blades at the original B11 angles, then the four B10s between them. Support the assembly and remove all eight paddles.
4. **Close by hand.** Check every pin end before lightly seating the screws in opposing pairs. Fit the disks last. For removal, unload, remove the lines and disks, open the halves, replace the paddles and withdraw the plain blades first. No tightening torque, retention under load or powered use is qualified.
5. **Keep the stack separate.** The new [section check](../Physical%20Test%20Suzhou/05_Records/Face_hardware/face_clearance.json) flags the M disk pads near the two module-joint seats. Defer the 14 reference M2 × 10 sets and corresponding dowels until the seating footprint is resolved. This issue is separate from the C6 clamps and U1 retainers.

### Choose the plates

Use the numbered 3MF once per plate, or select individual STL copies from the index. Do not order the six monolithic bodies in the [original print list](#full-front-print-list) as well. The separate NiTi blades and rod hardware are unchanged.

| Plate and module | Contents | Action |
|---|---|---|
| [P01](../Physical%20Test%20Suzhou/01_Plates/P01_Fit_U_M_8.3mf?raw=true) | Eight trial pieces | Measure first. Keep these separate from installed parts. |
| [P02](../Physical%20Test%20Suzhou/01_Plates/P02_U2_10.3mf?raw=true) U2 | B01 proximal disk, B02 distal disk, four B04 blades, four B05 rings | Assemble one complete body by hand. |
| [P03](../Physical%20Test%20Suzhou/01_Plates/P03_U3_10.3mf?raw=true) U3 and [P04](../Physical%20Test%20Suzhou/01_Plates/P04_U1_10.3mf?raw=true) U1 | Same ten parts per plate as U2 | Print P03 for both routes. P04 is only for option A. |
| [T01](../Physical%20Test%20Suzhou/03_Trials/Plates/T01_U1_M2_Fit_4.3mf?raw=true) then [T08](../Physical%20Test%20Suzhou/03_Trials/Plates/T08_U1_M2_Four_18.3mf?raw=true) U1 B | T01 uses B21, B22 and two B20. T08 uses two B19, four B04, four B05 and eight B20. | Select B instead of P04. Fit the one-leaf coupon before attempting the four-leaf U1. |
| [P05](../Physical%20Test%20Suzhou/01_Plates/P05_U4_10.3mf?raw=true) U4 | B01 and **B03** with A anchors, four B04 and four B05 | Keep the return slots open on the distal mating face. |
| [P06](../Physical%20Test%20Suzhou/01_Plates/P06_M5_End_Ring_6.3mf?raw=true) and [P07](../Physical%20Test%20Suzhou/01_Plates/P07_M5_Ribs_8.3mf?raw=true) M5 | B06/B07 disks, four B12 rings, four B11 pin-seat blades and four B10 plain blades | Alternate the two blade types. B07 carries the B anchors. |
| [P08](../Physical%20Test%20Suzhou/01_Plates/P08_M6_End_Ring_6.3mf?raw=true) and [P09](../Physical%20Test%20Suzhou/01_Plates/P09_M6_Ribs_8.3mf?raw=true) M6 | B08/B09 disks, four B12 rings and eight B10 plain blades | B09 carries the C anchors. Keep M5 disks separate. |

The [A queue](../Physical%20Test%20Suzhou/05_Records/Queue_A_EN.csv) uses P02–P09 for 12 disks, 32 folded blades and 24 rings. The [B queue](../Physical%20Test%20Suzhou/05_Records/Queue_B_EN.csv) substitutes T08 for P04 and adds eight retainers. Complete U2 once, then U1, U3, U4, M5 and M6 in that order. The bodies total **68 or 76 pieces**. With P10 and the applicable P01 and T01 test pieces, plan for **78 on ten plates or 90 on eleven**. Hold 24 P11 pieces for printability and 30 H01–H06 guide parts for installation access. Neither total includes those 54 pieces. Skip the old T02 and T03 trials.

### Print and measure P01

1. In Bambu Studio select the actual A1 mini, nozzle and compatible filament. Use millimetres, 100% scale and independent objects. Keep the plate layout and object names. Each plate uses a nominal 180 × 180 mm bed. A geometry-only 3MF requires slicing with your own profile.
2. Keep the broad faces of the folded blades on the bed. Place the rings with the closed land down, slots up. The disks have their sockets and any rod sleeves facing up. Lay each B20 tab flat with the hex recess up. Preview every layer across the underside of anchor grooves, sharp turns, small bores and thin bridges.
3. Bag each part by its object name before moving on. For example, `P07-01_B11_M5_pin_rib` means plate P07, position 01 and [B11_M5_pin_rib.stl](../Physical%20Test%20Suzhou/02_STL/B11_M5_pin_rib.stl). The serial is in the file and on the paper label. If the slicer moves objects, use the object names.
4. Record material, lot, orientation, instrument resolution and actual dimensions in the [first-fit log](../Physical%20Test%20Suzhou/05_Records/First_fit_EN.csv). The values below are design targets. Do not use a nominal CAD clearance as an acceptance tolerance.

| P01 positions | Nominal feature | What to observe |
|---|---|---|
| 01 B15 + 02 B04 + 03 B05 | U socket, foot and four-slot ring | Insert by hand. Both shoulders should seat together with no whitening, cracks or forced twist. |
| 04 B16 + 05 B11 + 06 B12 | M socket, pin-seat blade and eight-slot ring | Repeat the fit. Gauge both Ø0.64 mm waists and the relief faces before trying the Ø0.60 mm pins. |
| 07 B17 | Ø1.85 mm passage over 15 mm | Measure the straight Ø1.80 mm rod first. Stop if the rod binds, scores or must bow. |
| 08 B18 | Three Ø2.5 mm lanes | Pass a clean Ø2 mm rope through each. Inspect both lips and the intervening bridges for damage or abrasion. |

The 12 × 3 mm foot has a 7.2 × 3.0 × 1.3 mm tenon. Its 7.6 × 3.4 × 1.4 mm socket sits on a 0.4 mm raised land, leaving 2 mm of plate beneath. The nominal side and tip gaps are 0.20 and 0.10 mm. The opposing shoulders each bear on 2.2 × 3.0 mm. Their **13.2 mm² combined area** excludes the adhesive gap. The 17 mm OD rings have an 8.4 mm bore, 3 mm thickness, 3.6 mm slots and a 1 mm bottom land.

**Stop on tight fits.** A 0.4 mm nozzle preview estimated widths near Ø1.78 mm for the rod passage and Ø0.56 mm for the pin waist. Both may be too tight. Inspect the first layer and profile, adjust the process on coupons, and remeasure. Preserve the curved pin seats and bellmouths. PLA or PETG fit trials on an open printer do not qualify a PA12 process.

### Locate the rings and blades

| U2 · four blades | M5 · eight blades | M6 · eight plain blades |
|:---:|:---:|:---:|
| <img src="../Physical%20Test%20Suzhou/Figures/U2_exploded.png" width="150" alt="Exploded U2 with four folded blades and four slotted rings"> | <img src="../Physical%20Test%20Suzhou/Figures/M5_exploded.png" width="150" alt="M5 with four purple pivot blades alternating with four plain blades"> | <img src="../Physical%20Test%20Suzhou/Figures/M6_exploded.png" width="150" alt="M6 with eight plain blades and the central sleeves"> |

Set the origin at the module midpoint. The proximal outer face is at −48 mm toward the base, the distal outer face at +48 mm toward the head. Position the **centres** of the four independent rings on a removable fixture. The opening refers to the axial face with the slots. The folded blades enter radially. Use the [exact assembly transforms](../Physical%20Test%20Suzhou/05_Records/assembly.json) for jig design.

| Ring, base to head | U centre Z (mm) | M centre Z (mm) | Slot face toward | U positions | M end-plate positions |
|---|---:|---:|---|---|---|
| R1 | −18.87031 | −18.47031 | Base | 07 | 03 |
| R2 | −4.77631 | −4.97631 | Head | 08 | 04 |
| R3 | +4.77631 | +4.97631 | Base | 09 | 05 |
| R4 | +18.47031 | +18.47031 | Head | 10 | 06 |

Looking from the head toward the base, measure counterclockwise from CAD +X. Mark the axes before closing the disks.

- **U1–U4.** In the original plate layout the left blade tip is proximal. Mark that end before removal. The first ring bearing plane is about 27.53 mm from the proximal tip and 27.93 mm from the distal tip. Place 03–06 at 45°, 135°, 225° and 315°. Check the polymer skeleton dry first. On T08 reopen the distal disk and install the four springs before closing it again.
- **M5.** P07-01 to P07-04 are the horizontal pin-seat blades, shown in purple. Seat them at −22.5°, 67.5°, 157.5° and 247.5°. P07-05 to P07-08 are plain blades at 22.5°, 112.5°, 202.5° and 292.5°. The eight pin seats should line up at Z = ±12 mm. [P07 plate map](../Physical%20Test%20Suzhou/Figures/P07_Map_TC.png)
- **M6.** P09-01 to P09-08 are plain blades. Start at −22.5° and advance 45° per blade. Fit the C-anchor disk at the distal end.

### Close the module and decide whether to continue

1. With both end disks off, move a complete blade inward so its four returns seat in the ring slots together. Fit the opposing blade, then fill the remaining positions. If a return lifts, check the ring face, station, blade type and tip orientation. Do not preload the folded sections to hide misalignment.
2. Fit the proximal disk axially. Support the rings while removing the fixture, then close the distal disk axially. Point the raised sockets inward. Align the lane rays and joint holes. Use the through-pocket disk on the proximal U end and the blind-pocket disk on the distal end for standard U bodies. On U1 option B follow the [two blind disks procedure](#u1-with-stock-m2-hardware) before fitting the distal disk.
3. Inspect both shoulders at every joint for lift. Each U has eight joints and each M has sixteen. Record the outer-face distance at four azimuths against the 96 mm target, check twist and springback, and hand-check the applicable rope routes. Trial-fit the two separate 96 mm M rods independently. Do not immobilise the rod or add a ferrule.
4. Stop for a lifted shoulder, cracking, whitening, damaged bridges, trapped fixture, binding or persistent deformation. Correct and repeat on samples. The [straight fit check](../Physical%20Test%20Suzhou/05_Records/fit.json) sampled insertion at 17 offsets and checked installed guide positions. Access to install the guides, cap closure, tool clearance and bending still need verification.
5. Keep the assembly removable. Before bonding, demonstrate guide access and test the intended PA12, preparation, gap and cure on representative joints under pull-out, peel and cyclic bending. Keep adhesive away from moving sections, pin seats, rope holes, leaf pockets and rod passages. Do not proceed from dry fit directly to powered motion or a 500 g load.

### U1 with stock M2 hardware

Use the [decision chart](../Physical%20Test%20Suzhou/Figures/U1_Flow_TC.png), [orientation drawing](../Physical%20Test%20Suzhou/Figures/U1_Options_TC.png), [sections](../Physical%20Test%20Suzhou/Figures/U1_Sections_TC.png) and [installation views](../Physical%20Test%20Suzhou/Figures/U1_Assembly_TC.png). This change affects only the four U1 spring ends at each disk. U2–U4 keep their original spring pockets and M5/M6 keep their respective rod interfaces.

1. **Gauge the stock hardware.** Each set uses an M2 × 8 mm 90° countersunk screw and an M2 hex nut, both 0.4 mm pitch. The 8 mm includes the head. Check the modeled head diameter of 3.8 mm, nut flats of 4 mm and nut height of 1.6 mm against actual stock. Reserve two sets for T01 and eight for T08. No spring keys, metal shoes or holes in the leaves are needed.
2. **Test T01 first.** Hold B21 and B22 on a jig with the two outer faces 96 mm apart and blind openings inward. Fit [Leaf 02](../Physical%20Test%20Suzhou/06_CAD/NiTi/U_leaf_spring_02.step) and two B20 tabs as described below. Check both 2.4 mm clearance bores, the 4.4 mm across-flats recesses and 1.3 mm pocket depth. Check nut capture, thread engagement and removal. Keep a separate spring if retaining this coupon.
3. **Fit T08.** Fixture the rings and four B04 blades as for U2. Fit the proximal B19, remove the spacing fixture and insert all four [springs](../Physical%20Test%20Suzhou/06_CAD/NiTi/README.md) before closing the second B19. Countersinks face outward. The blind floors are nominally 94 mm apart at a 96 mm span, matching the leaf length with zero reserve. Stop on binding or bowing. Never draw the disks together with screws.
4. **Seat the tabs with both end faces accessible.** Load one nut into each tab. Keep the hex opening facing the module interior and the tongue pointing toward the rim. Introduce the tab between paired leaves, slide sideways above the selected pad and lower between the rails. Install the screw from the outside. Use T08-11–14 for proximal leaves 01–04 and T08-15–18 for the matching distal ends. Verify positive head recess, no spin, no cracks and repeatable release. Nominal head recess is 0.30 mm and axial shoulder play is 0.20 mm. No torque limit has been qualified. Do not clamp out the play.
5. **Thread last and unthread first.** With all eight tabs seated, test the 12 straight line passages. [Rigid access checks](../Physical%20Test%20Suzhou/05_Records/M2/screen.json) found no conflicts above 0.0001 mm³ in 2,272 comparisons before threading. With the ropes already installed, 80 of 768 additional comparisons failed. Verify actual tool access and removal on the bench before joining U1 to U2 or the base.

The older [single-leaf study](../Physical%20Test%20Suzhou/Archive/Previous_trials/README.md) has a different pair of seats and different hardware. Its earlier two-piece T01 is outside this build.


## First test parts

These quantities are for the one-piece reference bench checks. The fixture stays on the bench. A conforming M6 body and guide from this batch can count towards the full-front quantities.

| Test | Print | Machine, buy or reuse | What to measure |
|---|---|---|---|
| M5 web and pin, P3 fixture | One [PA12 web coupon](../cad/lanes_u4m2/m5_seat_bench_20261119/parts/web_coupon.stl) per specimen. Match the intended M5 process, build direction and conditioning. | One [Ø1.46 mm pin carriage](../cad/lanes_u4m2/p3_pin_fixture_20261119/pin_carriage_bore_1p46.stl), one [coupon carrier](../cad/lanes_u4m2/m5_seat_bench_20261119/parts/coupon_carrier.stl), two [tab covers](../cad/lanes_u4m2/m5_seat_bench_20261119/parts/tab_cover.stl), one [steel shoulder pin](../cad/lanes_u4m2/retained_seat_20261118/parts/shoulder_pin.stl) and one [threaded cap](../cad/lanes_u4m2/retained_seat_20261118/parts/threaded_cap.stl). Provide rigid fixture stock with finish-machined datums, four M2 × 12 screws and nuts, and two Ø2 × 6 mm dowels. | Pilot diameters and coaxiality, pin/cap seating, signed web travel on reversal, residual motion and visible damage. |
| M6 guide-to-body fit at −12 mm | One [M6 bellmouth body](../cad/lanes_u4m2/end_bellmouth_v1/M6_lane_anchorC.stl), one [−12 mm frame](../cad/lanes_u4m2/m6_bond_gap_20261119/M6_z-12_guide.stl) and one [four-cap file](../cad/lanes_u4m2/m6_bond_gap_20261119/M6_z-12_caps.stl). | Four Ø0.35 mm stainless wire closures and four short Ø2 mm rope samples for the C rays. For a loaded module comparison, also fit the module rod and the other three guide stations. | Straight assembly access, the nearest guide/web gap during bending, and pull-through force on each ray in both directions. Measure both the cured tilt and the bore position under load. The nominal 0.25 mm candidate reached 0.0667 mm guide/body clearance at this station. |

For P3, seat the coupon between the carrier and the two mirrored covers. Locate it with the dowels, clamp its end tabs, and register both stages to the web pivot. Fit the shoulder pin and cap from opposite sides using the fixture drawing. Measure the actual Ø1.44 mm pilots and the two nominal Ø1.46 mm bores. Run the P3 rows of the signed load program with calibrated force and two-view displacement measurement. Record both the coupon and the pin-face motion under the same specimen ID. The older bench illustration shows the Ø1.50 mm carriage. [Fixture layout and setup](../cad/lanes_u4m2/m5_seat_bench_20261119/README.md) · [Current carriage and fit limits](../cad/lanes_u4m2/p3_pin_fixture_20261119/README.md) · [Load program](../simulations/u4m2/lanes_20261113/m5_seat_bench_20261119/results/load_program.csv) · [Measurement forms and scoring](../simulations/u4m2/lanes_20261113/p3_pin_fixture_20261119/README.md)

## Full-front print list

**One-piece reference only.** The [Revision B list](#choose-the-plates) replaces the six monolithic bodies. Keep the original adapters and station assignments. The fixed-guide parts below remain on hold for the split build.

Use millimetres at 1:1 scale in the slicer. The candidate material for these parts is **PA12**. Record the powder process, part orientation and finishing route so the coupons reproduce the full build. The earlier print guide proposes SLS or MJF and a vertical module axis. Confirm the supplier can reproduce the 0.50 mm A–B disk wall, the 0.544 mm M5 distal bellmouth bridge and the small web features on a sample. [Disk dimensions](../cad/lanes_u4m2/guides_v2/lane_design.json) · [Bellmouth sections](../cad/lanes_u4m2/end_bellmouth_v1/README.md)

| Printed part | Installed quantity | Use this geometry |
|---|---:|---|
| Base interface | 1 | [28 mm C-lane base](../cad/lanes_u4m2/guides_v2/base_interface.stl) |
| U1, U2, U3 | 3 identical PA12 bodies | [U pass-through body](../cad/lanes_u4m2/guides_v2/U_lane_pass.stl). Fit two separate spring pairs in each one. |
| U4 | 1 PA12 body | [U4 body with A anchors](../cad/lanes_u4m2/guides_v2/U4_lane_anchorA.stl). The same two spring pairs fit U4. |
| M5 | 1 | [Machined-body geometry](../cad/lanes_u4m2/retained_seat_20261118/parts/M5_machined_body.stl). Quote the PA12 body to this final geometry, including the bellmouth exits and eight relieved pin seats. Inspect the seats after printing or finish-machining. |
| M6 | 1 | [Bellmouth body with C anchors](../cad/lanes_u4m2/end_bellmouth_v1/M6_lane_anchorC.stl) |
| Head adapter | 1 | [6 mm plate](../cad/lanes_u4m2/guides_v2/head_adapter.stl) |
| M5 retained-seat forks and gates | 8 forks + 8 gates | At −12 mm print four [negative-station forks](../cad/lanes_u4m2/retained_seat_20261118/parts/fork_-12.stl) and four [matching gates](../cad/lanes_u4m2/retained_seat_20261118/parts/gate_-12.stl). At +12 mm print four [positive-station forks](../cad/lanes_u4m2/retained_seat_20261118/parts/fork_+12.stl) and four [matching gates](../cad/lanes_u4m2/retained_seat_20261118/parts/gate_+12.stl). |
| M5 retained-seat rope arms | 8 | Four [B/C rope arms](../cad/lanes_u4m2/retained_seat_20261118/parts/rope_arm.stl) per retained station |
| Fixed guide frames and inward caps | 6 frames + 24 caps | Print one frame and one cap file from each row below. Each cap file already contains four separate caps. |

| Module | Station z (mm) | Frame STL | Four-cap STL |
|---|---:|---|---|
| M5 | −24 | [M5 −24 frame](../cad/lanes_u4m2/guides_v3/M5_z-24_guide.stl) | [M5 −24 caps](../cad/lanes_u4m2/guides_v3/M5_z-24_caps.stl) |
| M5 | +24 | [M5 +24 frame](../cad/lanes_u4m2/guides_v3/M5_z+24_guide.stl) | [M5 +24 caps](../cad/lanes_u4m2/guides_v3/M5_z+24_caps.stl) |
| M6 | −24 | [M6 −24 frame](../cad/lanes_u4m2/guides_v3/M6_z-24_guide.stl) | [M6 −24 caps](../cad/lanes_u4m2/guides_v3/M6_z-24_caps.stl) |
| M6 | −12 | [M6 −12 frame](../cad/lanes_u4m2/m6_bond_gap_20261119/M6_z-12_guide.stl) | [M6 −12 caps](../cad/lanes_u4m2/m6_bond_gap_20261119/M6_z-12_caps.stl) |
| M6 | +12 | [M6 +12 frame](../cad/lanes_u4m2/m6_bond_gap_20261119/M6_z+12_guide.stl) | [M6 +12 caps](../cad/lanes_u4m2/m6_bond_gap_20261119/M6_z+12_caps.stl) |
| M6 | +24 | [M6 +24 frame](../cad/lanes_u4m2/guides_v3/M6_z+24_guide.stl) | [M6 +24 caps](../cad/lanes_u4m2/guides_v3/M6_z+24_caps.stl) |

The six bodies, two end plates, six fixed frames, 24 separate caps, eight forks, eight gates and eight rope arms total **62 PA12 pieces**. The wire-envelope STLs show the space occupied by real lockwire. The U leaf-spring STL shows the shape of the NiTi inserts. Keep both off the polymer print order. [V3 part definitions](../cad/lanes_u4m2/guides_v3/README.md) · [Spring sections](../cad/lanes_u4m2/guides_v2/spring_strip.json)

## Materials and hardware

Quantities below are for the original one-piece front. For split builds, use the [Suzhou stock hardware list](../Physical%20Test%20Suzhou/05_Records/Face_hardware/README.md) and observe its separate stack hardware hold. Add stock separately for trimming, test coupons or spares. The P3 fixture hardware is listed above.

| Buy or source | Quantity | Specification and use |
|---|---:|---|
| Superelastic NiTi leaf-spring strips | 16 individual strips (8 pairs) | Each U uses two opposed pairs of two strips, 94.0 mm long. The central strip is about 6 mm wide and 1.03–1.18 mm thick across the sampled sections. Quote the inward bend and shaped ends from the [spring geometry](../cad/lanes_u4m2/guides_v2/U_leaf_springs.stl) and [source STEP, solids 2–5](../cad/modules/UniDirectional_96.step). A substitute made from flat stock needs a profile, fit and stiffness check. |
| Straight superelastic NiTi round stock | 2 finished lengths | Ø1.80 × 96.0 mm each. One separately end-bonded rod per M module. Order enough stock for cutting and deburring. |
| Ø2.0 mm PA6 monofilament test line | 12 runs, four per set | The solver uses a solid PA6 surrogate with axial stiffness EA about 10.4 kN. For a 1 m external run, initial handling blanks are approximately A 1.51 m, B 1.60 m, C 1.70 m each, or **19.24 m** total. Measure the actual winch span and add drum wraps, termination allowance and test stock before purchase. The controller's unstretched-length entries serve a different purpose from these cutting lengths. |
| Rope-tail crimp sleeves | 12 | One aluminium or copper sleeve matched to Ø2 mm line per anchor, outer diameter up to 3.5 mm, about 6 mm long in the original anchor proposal. Pull-test the chosen sleeve, line and crimp tool on a spare anchor. These sleeves are fitted to rope tails only. |
| Module-joint dowels, screws and nuts | 14 of each | Ø2 × 8 mm steel dowels, M2 × 10 A2 socket-head screws, and plain M2 hex nuts (4 mm across flats, 1.6 mm thick). Two of each per joint. |
| Base and adapter inserts and screws | 8 of each | M3 × 4 mm heat-set inserts for the nominal Ø4.0 mm pockets, four per end. Select the length of the eight mating M3 screws after measuring the rear plate, head plate and available thread depth. Both external bolt patterns are provisional. |
| Stainless lockwire | 24 closures | Ø0.35 mm wire, one closure per fixed saddle/cap. Allow stock for the actual closing tails. |
| Adhesives | Per test lot | Source a two-part structural adhesive candidate compatible with PA12 and NiTi for springs/rod ends, and qualify a PA12 guide-land adhesive and preparation. Record the product, preparation, bond line and cure. Glue belongs only on the specified fixed interfaces. |

**Custom retained-seat hardware.** Quote these shapes against their drawings or meshes. The small thread forms, material grades, torque and retention still require supplier and specimen checks. Per M5 there are two retained stations with 44 components each, excluding the common body. [Part materials](../cad/lanes_u4m2/retained_seat_20261118/parts/parts.json) · [Assembly layout](../cad/lanes_u4m2/retained_seat_20261118/assembly.scad)

| Custom item | Per station | Total | Geometry for the order |
|---|---:|---:|---|
| Aluminium hub sectors | 4 upper + 4 lower | 8 upper + 8 lower | Use the 19 November sectors with a 0.15 mm inner-edge chamfer. [Upper sector](../cad/lanes_u4m2/m5_hub_relief_20261119/parts/hub_upper_sector.stl) · [Lower sector](../cad/lanes_u4m2/m5_hub_relief_20261119/parts/hub_lower_sector.stl) |
| Steel shoulder pins and threaded thrust caps | 4 pairs | 8 pairs | Ø0.60 mm shaft, 0.15 mm tail-thread pitch. [Pin](../cad/lanes_u4m2/retained_seat_20261118/parts/shoulder_pin.stl) · [Cap](../cad/lanes_u4m2/retained_seat_20261118/parts/threaded_cap.stl) |
| Steel sector-lap screws | 8 | 16 | 0.20 mm pitch. [Lap screw](../cad/lanes_u4m2/retained_seat_20261118/parts/lap_screw.stl) |
| Steel tongue-lock screws | 8 | 16 | 0.25 mm pitch. Four secure forks and four secure rope arms per station. [Tongue screw](../cad/lanes_u4m2/retained_seat_20261118/parts/hub_screw.stl) |

**Bench equipment.** Arrange a straight alignment jig, pin gauges and reamers, suitable NiTi cutting and deburring tools, controlled insert tooling, the matched crimp tool, a low-profile side drive and opposed pin/cap drivers. For instrumented tests, arrange calibrated force measurement at both ends of a test line, dimensional/optical measurement fine enough to resolve the target gap, and a scale. The full rig needs 12 independently commanded rope channels with displacement and tension readout, head-axis tracking, a supported rear clamp, and a measured head/harness or registered test surrogate. The repository supplies load and travel data for sizing that equipment. Motor, sensor and adhesive products have not been qualified. [Winch and load data](../simulations/u4m2/lanes_20261113/cycle_closeout_20261119/README.md) · [In-cage driver envelope](../simulations/u4m2/lanes_20261113/m5_retained_seat_20261118/results/side_drive.json)

## Assembly

The sequence below describes the original reference hardware. For Revision B, complete the [unloaded split-body checks](#close-the-module-and-decide-whether-to-continue) first. Guide installation in the split structure remains unverified.

### 1. Inspect and mark the loose parts

1. Mark the proximal face (base end), distal face (head end) and +Y ray on each body. The exported bodies already include the U −45° and M −22.5° internal clocking. Align like-marked rays when stacking. Depowder all passages, inspect the webs and check each anchor groove with a sample of the actual Ø2 mm rope.
2. Gauge the Ø2.5 mm disk bores and the M guides' Ø2.6 mm throats and Ø3.0 mm rounded mouths. Inspect the curved entry and exit surfaces and the bridges between adjacent holes under magnification. Keep the bellmouth profiles intact when removing powder. The M centre bores are nominally Ø1.85 mm. Check a straight Ø1.80 mm rod through each end sleeve by hand. [End sections and bridge measurements](../cad/lanes_u4m2/end_bellmouth_v1/README.md)
3. Prepare the seven module joints on the 12.5 mm radius. Left/right holes are Ø1.9 mm dowel pilots. The proposed finish is Ø2.00 H7 in the distal face of the part behind and nominal Ø2.02 mm slip fit in the proximal face of the next part. Check the Ø2 m6 dowel fit on a spare print first. The up/down screw holes are Ø2.2 mm. The base rear and adapter front receive the screw heads in Ø4.2 mm counterbores. [Joint details](../cad/lanes_u4m2/guides_v2/lane_design.json)
4. Check the real mounting plates against the diagonal M3 patterns at 17 mm radius on the base rear and 20 mm on the adapter front. On matched plates, trial the insert process on a spare, then set the four inserts per end square and flush. Weigh the parts and record as-built dimensions before bonding.

### 2. Install the U-module leaf springs

For the archived, one-piece U1 Leaf 02 experiment only, use the recessed proximal coupon and its matching distal coupon. The animation shows how to seat the leaf and install the keys, backstop, nuts and screws. [Watch the assembly animation](../cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md#assembly-animation) · [Coupon files and hardware](../cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md#print-and-buy-for-one-fit-assembly) · [U4 anchor clearances](../cad/lanes_u4m2/u_leaf_mechanical_joint/README.md#geometry-and-u4-clearance)

The bonded assembly below describes the one-piece baseline. For the split U1 four-leaf trial follow [the stock M2 procedure](#u1-with-stock-m2-hardware).

The dark-purple, nearly straight members in the CRAFT U-module illustration are the **leaf springs**. Each illustrated spring is a pair of blades that draw closer together near the middle. In the 96 mm ASRC module one pair runs along +Y and the other along −Y. The four zigzag Octo-Flex ribs are integral to the PA12 body. The dark-purple blades are separate inserts. [Original labelled CRAFT figure](https://github.com/ContinuumRoboticsLab/CRAFT/blob/d90b56b1eef5c3dbd116e9e19423d34a606f3b29/media/craft_overview.png)

![Actual U body, four separate dark-purple spring strips and the assembled module in the same orientation](../cad/lanes_u4m2/guides_v2/U_spring_assembly.png)

To inspect either U body before assembly, open the [U spring assembly view](../cad/lanes_u4m2/guides_v2/U_spring_assembly.scad) in OpenSCAD beside the two body STLs and [spring STL](../cad/lanes_u4m2/guides_v2/U_leaf_springs.stl). Press **F5**, choose **U1-U3** or **U4**, and switch between **assembly**, **body** and **springs**. The meshes share an origin and clocking. The strip centres in each pair are 18.12 mm apart at z = ±40 mm and 11.20 mm apart at the midplane. The two pairs lie on opposite sides at y = ±26.41 mm. Send the body STL to the PA12 printer and the strip geometry to the spring supplier.

Fit the four 94 mm NiTi strips in each of U1–U4. Support the straight module and feed each strip through its proximal through-pocket into its 2 mm deep distal blind pocket. Match its broad face to the long side of the pocket. Check the nominal 7.05 × 6.33 mm shaped end against the pocket. Seat the distal end on the bottom and check the proximal end sits about 1 mm below its disk face. Bond the end seats using the preparation and cure verified on a PA12/NiTi sample. Keep the free spring length, ropes and disk mating surfaces clear. After cure, check seating, bend and release the module, and measure the bending response of a representative U. [Spring geometry](../cad/lanes_u4m2/guides_v2/spring_strip.json) · [Module test plan](../simulations/u4m2/backbone_20261108/M_BACKBONE_TEST_PLAN.md)

### 3. Assemble the two rotating guides inside M5

Use the relieved M5 body in the print list. Hold it straight and work with the cage open, before fitting the outer guides, rod or ropes. Each of the two stations at z = −12 and +12 mm mounts to four diagonal webs at radius 19.229 mm. The pivots are at −22.5°, 67.5°, 157.5° and 247.5° about the axis.

1. Inspect all eight relieved web seats, including the nominal Ø0.64 mm waist and crowned thrust faces. Check the Ø0.60 mm steel shaft and cap on a coupon first. These profiles allow the web to rotate and tilt.
2. Insert the **19 November chamfered hub sectors** radially through the cage. Offer each sector 1.4 mm towards the nearer outer end of the module and then slide it axially into the station plane. At −12 mm install the four upper-lap sectors first. At +12 mm install the four lower-lap sectors first. Alternate the eight sectors every 45°. Support them until the eight lap screws engage.
3. At each diagonal web insert the fork for that station radially, seat its off-axis tongue in the hub and install its tongue-lock screw. Introduce the shoulder pin from the negative local tangential side. Slide the matching gate in from the positive side, then fit the threaded thrust cap using opposing drivers. Check that the gate is retained and the web can still move. Keep adhesive away from this bearing.
4. Fit the four rope arms through the cardinal openings. Lock each arm tongue and check that the B and C holes are at 24 and 28 mm. Verify tool access and record engagement before closing the cage. The simulated side drive for the lap screws was 2.50 mm across, 1.15 mm high with a Ø0.80 mm lateral shaft. Actual tool engagement and tightening torque need a specimen trial. [Assembly and section views](../cad/lanes_u4m2/retained_seat_20261118/README.md) · [Current hub edges](../cad/lanes_u4m2/m5_hub_relief_20261119/README.md)

![Exploded M5 retained station showing the segmented hub, fork, gate, pin, cap and rope arms](../cad/lanes_u4m2/retained_seat_20261118/figures/assembly_exploded.png)

The 18 November view shows how the components fit together. Use the 19 November sector files in the hardware table for the current hub.

### 4. Fit the six fixed guides and the two backbones

1. Dry-fit the labelled frame from the specified revision at each station in the print list. M5 and M6 at ±24 mm locate on four **inner** webs near radius 6.896 mm. Only M6 uses this fixed guide at ±12 mm, on four **outer** webs near radius 19.229 mm. Demonstrate insertion of the closed frame through the real cage, cap access and rope alignment on the first sample. Set aside any station that requires forcing or permanent deformation.
2. Seat each web in its socket and close from the inside with its matching cap. At M6 ±12 mm the proposed adhesive land is only 0.5 mm long axially, with a nominal 0.25 mm gap per side in the fit-test candidate. Keep the 1.5:1 flared relief clear. At ±24 mm use the original inner-web socket geometry. Once the adhesive and surface preparation have passed the sample test, bond at the intended fixed interfaces and secure each cap with a separate Ø0.35 mm wire in its 0.45 mm groove. The design relies on the bond to resist axial slip. The wire closes the cap radially. Trim and position closure tails clear of the ropes and moving webs, then verify clearance through a bend. [M6 fit-test socket and land](../cad/lanes_u4m2/m6_bond_gap_20261119/README.md) · [Original V3 socket and land](../cad/lanes_u4m2/guides_v3/README.md) · [Inner-web socket and closure](../cad/lanes_u4m2/guides_v2/README.md)
3. Deburr the **two Ø1.80 × 96.0 mm rods**. Fit one flush from face to face in M5 and one independently in M6. Each end has a 3 mm disk and a 12 mm integral sleeve. Trial-fit the rod, then bond only the 15 mm at each end using the qualified sample process. This leaves 66 mm free to bend. Keep the central guide hubs clear, the M5/M6 joint free of adhesive and the mating faces clean. Cure each module straight. Check for slip, binding and return after bending. U4 supplies the proximal stop and the head adapter has 1 mm tip relief. The build has no backbone end ferrule. [Backbone model](../simulations/u4m2/backbone_20261108/model_data/MODEL_DATA.md#3-niti-backbone-rod) · [Sleeve dimensions](../cad/lanes_u4m2/guides_v2/lane_design.json)

### 5. Stack the bodies and terminate each rope while its distal face is exposed

At each joint place two Ø2 × 8 mm dowels in the left/right press-fit holes of the rearward part, nominally 5 mm proud. Slide the next part over them. Fit two M2 × 10 screws and plain nuts in the up/down holes. At the ends the heads sit in the base or adapter counterbores and the nuts sit inside U1 or M6. Use a clamping torque established on the matched PA12 joint. Check face seating around the circumference with a 0.05 mm feeler gauge and verify that a tagged line passes the aligned holes before proceeding.

| Stage | Threading and closure sequence |
|---|---|
| Base → U1 → U2 → U3 → U4 | Join the bodies in order on the straight jig. Feed or draw the twelve labelled ropes through the base and all four U modules. Keep each rope on its own ray and radius. Leave enough free end or a tagged threading leader on B and C. On the still-exposed **U4 distal face**, finish the four **A** anchors. |
| U4 → M5 | Feed the four B and four C ropes through their corresponding M5 guide arms and disks, check each path, then close the U4/M5 joint. Finish the four **B** anchors on the still-exposed **M5 distal face**. Leave the four C ropes free. |
| M5 → M6 | Feed the four C ropes through M6 before closing the joint. Each C rope crosses the M5/M6 shared bore and can move laterally there. Keep it clear of adhesive, ties and liners at the interface. Finish the four **C** anchors on the still-exposed **M6 distal face**. |
| M6 → head adapter | Inspect all four C terminations and the rod tip. Offer the adapter to the dowels. Check the 1 mm central relief and seat the plate flush before tightening. |

**Making one anchor.** Lay the Ø2 mm rope in the 2.2 × 2.2 mm groove on its distal disk. The U4/A groove runs 3.5 mm **radially inward**. The M5/B and M6/C grooves run 5 mm **tangentially**. Return the tail through its separate Ø2.5 mm hole into the anchor block. Crimp the matched sleeve onto the tail against the block's inner face. Check that the loop is below the mating face, the sleeve holds under the established specimen test load and the free tail clears the adjacent ropes and screws. Repeat on all four rays and inspect each termination **before** the next part covers it. [Anchor geometry](../cad/lanes_u4m2/guides_v2/lane_design.json) · [C-rope shared interface](../simulations/u4m2/lanes_20261113/shared_bore_20261119/README.md)

### 6. Mount the head, clamp and winches

Fasten the base to the supported rear plate and mount the head on the adapter with the matched M3 screws. Weigh the complete installed head assembly **including the adapter** against the 500 g model input. Measure the housing, centre of mass and cable exit relative to the adapter. The U centres are solid. Trial the external harness through the full bend and withdrawal envelope. Support the front while connecting each labelled rope to its corresponding winch, then record its free span, drum reference, zero load and direction of pull. For comparison with the simulated tank run, set the fixture inclination to 20° and register the steering clamp position 15 mm past the opening. [Mission boundary conditions](../simulations/u4m2/lanes_20261113/cycle_closeout_20261119/results/provenance.json) · [Adapter sweep and housing limits](../reports/projects/motion_control/Yaw_Pitch_Closeout_2026_11_19.md)

## Commissioning

For the split build, qualify the new joints, mass and stiffness, verify guide access and repeat the loaded clearance assessment before using this reference sequence.

| Order | Bench action | Record before advancing |
|---:|---|---|
| 1 | On separate specimens test the crimp and anchor, the rod/spring bonds, the fixed saddle retention and the M5 pin coupon. Check unloaded and reversed loads, then inspect for cracks, set, slip or wire contact after cycling. | Actual print condition, dimensions, applied forces, residual displacement and damage. The P3 form distinguishes motion of the web from motion of the pin/fixture. [P3 measurement forms](../simulations/u4m2/lanes_20261113/p3_pin_fixture_20261119/README.md) |
| 2 | Check each line by hand with the module straight and gently bent. Measure applied and distal force for both pull directions through the real guide and bellmouth, including reversal. Inspect M6 at −12 mm while bending. | Force loss, hysteresis, guide movement, smallest observed gap and measurement uncertainty. The earlier 0.15 mm V3 socket reached 0.02047 mm in the selected cycle checks. The minimum with the 0.25 mm candidate at −12 mm was 0.0667 mm over the full mission. [Candidate guide gaps](../simulations/u4m2/extreme_tests/round2_20261119/results/m6_guides/m6_full.json) · [Earlier CAD witness](../simulations/u4m2/lanes_20261113/cycle_closeout_20261119/results/yaw_pitch/solid_motion_0p5.json) |
| 3 | On the supported straight rig, calibrate all twelve channels and bring each line to the nominal 3 N pretension. Run small commands first. Recheck every joint, rope tail, guide, harness and rod end under load. | All twelve winch tensions and lengths, available distal force, head direction and clamp position. Pause and support the front if a rope falls below the 2.5 N operating floor, a joint shifts or a line catches. |
| 4 | Once the preceding checks pass, progress towards the 500 g mission on the instrumented bench. Straighten under load, insert, turn to +175° then return, turn to −175° then return, pitch to +90° then return, pitch to −90° then return, and withdraw. Neutral is at 0° yaw and +20° elevation. Both pitch limits are absolute elevations from horizontal. | Compare each event against the recorded forces and the measured head axis, especially at vertical. Use actual housing and harness clearance. Inspect wear and residual set after withdrawal. [Twelve-rope event table](../simulations/u4m2/lanes_20261113/cycle_closeout_20261119/results/yaw_pitch/ROPE_TENSIONS.md) · [Full cycle data and commands](../simulations/u4m2/lanes_20261113/cycle_closeout_20261119/README.md) |

The ideal cycle reached 21.554 N on C-up near +69° pitch. A separate sliding-friction calculation at assumed μ = 0.15 reached only 1.152 N distally across the four turning commands. Use these figures to select the measurement range and compare the prototype. Working-load ratings and test loads for the chosen line, crimps and joints still require physical evidence. Release decisions also require measured stiffness, actuator response, full housing clearance and durability. [Full-cycle engineering results and open tests](../reports/projects/motion_control/Yaw_Pitch_Closeout_2026_11_19.md) · [Validation plan](500g_validation_plan.md)
