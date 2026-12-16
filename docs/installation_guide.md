# U4+M2 prototype installation guide

**Physical Test Suzhou.** Build U1–U4 with stock M2 retainers and fit all eight M5/M6 guide stations using [the current queue](../Physical%20Test%20Suzhou/README.md), [fit procedure](#revision-b-split-body-build) and [stock hardware list](../Physical%20Test%20Suzhou/README.md#stock-hardware). Begin with [C9-N8](#fit-both-straight-niti-rods). The disk bore is fixed at Ø2.30 mm. Verify both rods and trial the Q5 and K5 eyes at Ø1.48 mm with the unchanged guide seats.

[First physical prototypes](../Physical%20Test%20Suzhou/First_Prototypes/README.md) · [U1, M5 and guide animations](../Physical%20Test%20Suzhou/README.md#exploded-views)

The photographed U prototype uses experimental PA12 springs for bench fitting only. Use the specified NiTi springs for the C10 assembly and NiTi tests below.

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

For the earlier one-piece M6 trial only, use the 0.25 mm sockets at −12 and +12 mm. The nominal yaw/pitch archive used the earlier 0.15 mm V3 sockets at those two stations. The four ±24 mm fixed stations use V3 in both configurations. [Wider-socket CAD](../cad/lanes_u4m2/m6_bond_gap_20261119/README.md) · [Round 2 guide checks](../simulations/u4m2/extreme_tests/round2_20261119/results/m6_guides/m6_full.json)

## Revision B split-body build

**Physical Test Suzhou · C10 K5 + N8 · Six independent unloaded bodies.** Use [the current print kit](../Physical%20Test%20Suzhou/ASRC_C10_Final_Print.zip?raw=true), [illustrated plate maps](../Physical%20Test%20Suzhou/Print_and_Assembly_Guide.pdf), [hardware list](../Physical%20Test%20Suzhou/README.md#stock-hardware) and [part index](../Physical%20Test%20Suzhou/Part_Index.csv). The stock M2 option applies to **every U module**. The removable split guides apply to **all four stations on each M body**. The one-piece assembly below has its own hardware, geometry and evidence.

### Choose the plates

Use [the numbered register](../Physical%20Test%20Suzhou/Build_Register.xlsx?raw=true), [cut-out bag labels](../Physical%20Test%20Suzhou/Part_Labels.pdf) and the [project links](../Physical%20Test%20Suzhou/README.md#plate-sequence). Each label uses the full object ID in the project tree. Identify the parts before lifting them. Record the material, date, machine and measured fit. The eight trial projects supply 42 parts. Stage T05 uses JT01 and JT02N8. The M section test borrows T02-02. Stage T08 reuses both PL17 end pieces. The separate PA12 U spring experiment is excluded.

| Stage | Plates | Purpose |
|---|---|---|
| Trial | C9-N8, T02, T03, PL03, JT01, JT02N8, JT03, C7-T03 | Check both straight rods, both GB station types, U retention, ribs, rings, mating sections, pins and hardware. Keep trial parts separate. |
| U1 through U4 | PL04, PL05, PL06, PL07 | One dedicated 18-piece plate per body. Check U1 before printing the rest. |
| Tools | PL16 | Prepare 16 S paddles, W and V. Use the same set on the two M bodies in turn. |
| M5 | **PL08N8**, **PL09K5**, PL15, PL10 | Disks and rings, blades and ribs, negative pair of stations, positive pair. |
| M6 | **PL11N8**, **PL12K5**, PL13, PL14 | Use the same Ø1.48 mm bore as M5 for the four pinned blades. |
| End fit only | PL17 | Trial N01 base and N06 adapter. Leave the seven joints unlocked. |

Use the [trial settings](../Physical%20Test%20Suzhou/README.md#bambu-studio) only on compatible equipment. Keep the supplied layout including the 22° print rotation of D/E. Each selected blade plate already contains four B10 ribs.

### Fit both straight NiTi rods

Use the [rod inspection sheet](../Physical%20Test%20Suzhou/03_Assembly/Rod_fit.csv) and [plate map](../Physical%20Test%20Suzhou/README.md#rod-fit). The [formal N8 selection](../Physical%20Test%20Suzhou/Dimensions.csv) fixes **all four end-disk bores at Ø2.30 mm** (radius 1.15 mm). The Ø6 sleeve has a 1.85 mm radial wall along the straight bore. The two lead-ins open to Ø3.20 and Ø2.90 mm. Measure the straight bore clear of these chamfers. A centred nominal rod leaves 0.25 mm per side. Record physical fit separately in a working copy.

1. **Measure M5-R and M6-R.** Each body takes one bare NT05 NiTi rod, nominal Ø1.80 × 96 mm. Measure length and two perpendicular diameters at each end and the middle, clear of chamfers. Enter the 14 readings and stock observations on the Rods sheet. Stop on uncertain stock, bow or burrs.
2. **Check C9-N8-01 and 02.** Use both rods from each side. Remove and refit 20 times per sample. Log B001 and B002 on the Bench sheet. Stop on binding, visible play, scoring, cracking or whitening. Reject first-layer gaps or lifting. Keep the N8 bore fixed even if a part fails. Investigate the build before proceeding.
3. **Use JT02N8 after the coupons pass.** Check 01/02 with M5-R and 03/04 with M6-R. Test each seat alone, then fixture each pair with sleeves facing inward and outside faces 96 mm apart. Two 15 mm sockets leave a 66 mm free span. Check for flush ends, free sliding and no forced bend. Check alignment and warping if only a pair binds. Record B003 and B004 independently.
4. **Wait for both pairs to pass.** Print the complete PL08N8 and PL11N8 layouts. Each supplies a base disk (01), a head disk (02) and four B12 rings (03–06). Check both socket entrances and all ring slots before fitting.
5. **Repeat on all four full disks.** Check J0421, J0422, J0680 and J0681, then repeat the paired fit. Log actual offsets, play and failures. Stop if any check fails. Do not drill, hammer, bond or add end fittings. Axial retention (J0985) stays on HOLD. Keep all tests unloaded.

<a id="print-and-measure-p01"></a>
<a id="m5-c6-inner-guides"></a>

### Test the guide and leaf fits

1. **Check the Ø1.48 mm eye.** Measure the smooth Ø1 × 6 mm H04 pin and its chamfers. Support T02-01 (Q5) and check both sides. Try all four holes on T02-02 (K5) with the pin centred. Check the GB seats with a bare pin in T03-05/06 and 07/08. Their closed width and height remain 1.32 and 1.24 mm, with 0.62 mm depth on each half.
2. **Verify both guide pairs.** Follow [the fixed K5 pin procedure](../Physical%20Test%20Suzhou/README.md#pin-fit). Try P1 through P4 on T03-01/02 and 03/04. Support both ends and fit two adjacent H02/H03 sets by hand. Check the root on 09. Perform 20 removals and 100 gentle unloaded swings at one inner and one outer pivot each. Stop for play, binding, pin escape, wear or damage. Repeat the [32 pin checks](../Physical%20Test%20Suzhou/03_Assembly/Pins_32.csv) on the real parts. Only positions 01–04 of PL09K5 and PL12K5 changed. Retain sound 05–08 ribs.

3. **Trial PL03.** Hold B21 and B22 in a removable jig with the two outer faces 96 mm apart and blind openings inward. Fit [Leaf 02](../Physical%20Test%20Suzhou/05_CAD/NiTi/U_leaf_spring_02.step) and two B20 tabs. Check both 2.4 mm through bores, the 4.4 mm across-flats recesses and 1.3 mm pocket depth. Trial two M2 × 8 mm 90° countersunk screws with plain M2 nuts. Check capture, thread engagement, head recess, gentle reversal and clean release. Reuse hardware only if sound.

### Locate the rings and blades

Use a removable jig. Dimensions below refer to ring **centres**, measured from each module midpoint along Z. The opening is the axial face with the slots. Look from the head toward the base and measure counterclockwise from +X. Mark the base ends of horizontal blades at the left and vertical B10 blades at the bottom before lifting them from the supplied layouts. The [installed transforms](../Physical%20Test%20Suzhou/03_Assembly/Placement.json) map the printed STL frames into the module frame.

| Ring, base to head | U centre Z (mm) | M centre Z (mm) | Slot face toward | U positions | M end-plate positions |
|---|---:|---:|---|---|---|
| R1 | −18.87031 | −18.47031 | Base | 07 | 03 |
| R2 | −4.77631 | −4.97631 | Head | 08 | 04 |
| R3 | +4.77631 | +4.97631 | Base | 09 | 05 |
| R4 | +18.47031 | +18.47031 | Head | 10 | 06 |

### U1 with stock M2 hardware

Apply the same retention method to U1–U4. Start with one complete U1. Each module takes four B04s, four B05 rings, four unperforated [NiTi springs](../Physical%20Test%20Suzhou/05_CAD/NiTi/README.md), eight printed B20 tabs and eight countersunk M2 × 8 screw and nut pairs. The 8 mm includes the head. Check a 3.8 mm head diameter, 90° cone, 0.4 mm pitch, 4 mm nut flats and 1.6 mm nut height.

1. Fixture rings 07–10. Insert folded blades 03–06 radially at 45°, 135°, 225° and 315°. Check dry seating. Fit the proximal B19 axially, support the frame and withdraw the jig.
2. Feed the four 94 mm leaves axially before the second disk. Retain the shaped ends and inward curve. In order 01–04, the X/Y signs are (+,−), (+,+), (−,−), (−,+). Use B19 for PL04-02, PL05-02 and PL06-02 on U1–U3. For **U4**, fit **PL07-02 B23** with A returns and four pads. Face the countersinks outward. At the 96 mm module span, the blind floors are nominally 94 mm apart with zero reserve. Never pull the disks together with screws. Stop on bowing or binding.
3. Keep both ends accessible. Tabs 11–14 correspond to proximal leaves 01–04 and 15–18 to the matching distal ends. Load a nut into each tab, hex opening inward and tongue pointing to the rim. From the rim enter the gap between the paired leaves at X = 0, offset **1.90 mm** toward module centre from a B19 pad. For the four **U4 B23 head pads**, increase this offset to **4.10 mm**. The tab bearing face is then at Z = +40.70 mm.
4. At Y = ±19.60 mm slide 6.80 mm sideways to the selected pad and return axially between the rails. Insert the screw from outside only after the nut and tab are seated. Check that the head is below the face and the nut cannot spin. Nominal head recess is 0.30 mm and axial shoulder play 0.20 mm. No assembly torque is qualified.
5. Before joining U1/U2, U2/U3 and U3/U4, check the four opposed heads at each interface. The [12-pair log](../Physical%20Test%20Suzhou/03_Assembly/U_head_pairs.csv) records a nominal 0.60 mm combined gap. Check every head with a straightedge and depth gauge, then check the faces for rocking or transfer. Measure actual gaps. Use the specified Ø3.80 mm heads only.
6. Thread the 12 straight gauges last and remove them first. Check A returns on B23. [U4 access checks](../Physical%20Test%20Suzhou/06_Validation/U_checks.json) retain the eight failures with the smaller approach and 24 conflicts when lines are present during head-tab insertion.

### Four stations on each M body

For each M body prepare four K5 blades, four B10s, four B12 rings, four split pairs, 16 pins, 32 cap screws and 32 nuts. Use one separate Ø1.80 × 96 mm NiTi rod without end fittings. Work on one body at a time. Keep parts supported and unbonded.

1. Fixture rings 03–06 at the centres above. Set A/B seams at −12 and +12 mm and D/E at −24 and +24 mm. A and D face the base side. Invert B and E about X so the grooves meet. Insert the narrow ends of four temporary S paddles per station from the rim, one at each arm. The handle hole stays outside. The 16 paddles from PL16-01 through PL16-16 keep each seam open by 1.6 mm total.
2. Centre four pins on each K5 blade. Slide blades 01 and 03 inward at −22.5° and 157.5°, then 02 and 04 at 67.5° and 247.5°. Support every pin end. Insert B10 blades 05 and 07 at 22.5° and 202.5°, then 06 and 08 at 112.5° and 292.5°.
3. Withdraw and count **all 16 paddles**. Confirm both ends of all 16 pins lie in their seats. Close the seams evenly by hand. Use eight M2 × 6 socket head screws and plain nuts at each station. Face the screw heads toward the nearer open end. Use V to hold the nuts and the outer windows to reach the inner heads. W is for inner trials only. Take up opposite pairs lightly. Do not use a screw to close a blocked seat.
4. Fit the two N8 disks last, B06/B07 on M5 or B08/B09 on M6. Recheck the bare rod through both seated disks. Check flush ends and free removal before adding straight Ø2 mm lines. Gauge both B and C rows on M5 and only C on M6. Leave M6's shared 24 mm guide row empty. Check the anchors and returns at the distal face.
5. To dismantle, unload and remove lines, rod and disks. Loosen the halves, restore the 16 paddles, support the pins, remove B10 first and then withdraw the pinned blades radially. Reuse the tools only after inspection.

### Close the module and decide whether to continue

Measure the 96 mm face span at four points and record actual values, part ID, gauge resolution, pressure-free seating, play and damage. Check the intended straight passages, tool removal and repeatable disassembly. Stop for an unseated shoulder, blocked line, trapped tool, free pin, split web, whitening or binding. A passing fit permits only the next unloaded specimen.

**Trial all seven interfaces without locking them.** Use the table on page 35 of the [print guide](../Physical%20Test%20Suzhou/Print_and_Assembly_Guide.pdf). Repeat the fit on every real face. C7-T03 checks off-axis fastener sections at U4/M5 (01/02), M5/M6 (03/04) and M6/head (05/06). Rotate each odd piece 180° about X so the original bed faces meet. Put the screw head on 01, 03 and 06 respectively. Try two H05 sets at a time and record the measured engagement and tool access. Do this before threading.

The [new M seat relief](../Physical%20Test%20Suzhou/06_Validation/Seat_access.json) clears the nominal screw-head and nut envelopes. Alignment, engagement, real contact, stack torque and strength still require testing. Never force Ø2 dowels into Ø1.90 pilots. Record every check in the [connection register](../Physical%20Test%20Suzhou/03_Assembly/Connections_988.csv). No bonding, powered motion, 500 g loading or tank use follows from this fit screen. See the [engineering evidence](../Physical%20Test%20Suzhou/06_Validation/README.md).

---

## First test parts

These quantities are for the one-piece reference bench checks. The fixture stays on the bench. A conforming M6 body and guide from this batch can count towards the full-front quantities.

| Test | Print | Machine, buy or reuse | What to measure |
|---|---|---|---|
| M5 web and pin, P3 fixture | One [PA12 web coupon](../cad/lanes_u4m2/m5_seat_bench_20261119/parts/web_coupon.stl) per specimen. Match the intended M5 process, build direction and conditioning. | One [Ø1.46 mm pin carriage](../cad/lanes_u4m2/p3_pin_fixture_20261119/pin_carriage_bore_1p46.stl), one [coupon carrier](../cad/lanes_u4m2/m5_seat_bench_20261119/parts/coupon_carrier.stl), two [tab covers](../cad/lanes_u4m2/m5_seat_bench_20261119/parts/tab_cover.stl), one [steel shoulder pin](../cad/lanes_u4m2/retained_seat_20261118/parts/shoulder_pin.stl) and one [threaded cap](../cad/lanes_u4m2/retained_seat_20261118/parts/threaded_cap.stl). Provide rigid fixture stock with finish-machined datums, four M2 × 12 screws and nuts, and two Ø2 × 6 mm dowels. | Pilot diameters and coaxiality, pin/cap seating, signed web travel on reversal, residual motion and visible damage. |
| M6 guide-to-body fit at −12 mm | One [M6 bellmouth body](../cad/lanes_u4m2/end_bellmouth_v1/M6_lane_anchorC.stl), one [−12 mm frame](../cad/lanes_u4m2/m6_bond_gap_20261119/M6_z-12_guide.stl) and one [four-cap file](../cad/lanes_u4m2/m6_bond_gap_20261119/M6_z-12_caps.stl). | Four Ø0.35 mm stainless wire closures and four short Ø2 mm rope samples for the C rays. For a loaded module comparison, also fit the module rod and the other three guide stations. | Straight assembly access, the nearest guide/web gap during bending, and pull-through force on each ray in both directions. Measure both the cured tilt and the bore position under load. The nominal 0.25 mm candidate reached 0.0667 mm guide/body clearance at this station. |

For P3, seat the coupon between the carrier and the two mirrored covers. Locate it with the dowels, clamp its end tabs, and register both stages to the web pivot. Fit the shoulder pin and cap from opposite sides using the fixture drawing. Measure the actual Ø1.44 mm pilots and the two nominal Ø1.46 mm bores. Run the P3 rows of the signed load program with calibrated force and two-view displacement measurement. Record both the coupon and the pin-face motion under the same specimen ID. The older bench illustration shows the Ø1.50 mm carriage. [Fixture layout and setup](../cad/lanes_u4m2/m5_seat_bench_20261119/README.md) · [Current carriage and fit limits](../cad/lanes_u4m2/p3_pin_fixture_20261119/README.md) · [Load program](../simulations/u4m2/lanes_20261113/m5_seat_bench_20261119/results/load_program.csv) · [Measurement forms and scoring](../simulations/u4m2/lanes_20261113/p3_pin_fixture_20261119/README.md)

## Full-front print list

**One-piece reference only.** The [Revision B list](#choose-the-plates) replaces the six monolithic bodies. The split build replaces all eight guide stations and defers adapters and stacking.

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

Quantities below are for the original one-piece front. For split builds, use the [Suzhou stock hardware list](../Physical%20Test%20Suzhou/README.md#stock-hardware) and observe its separate stack hardware hold. Add stock separately for trimming, test coupons or spares. The P3 fixture hardware is listed above.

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

The bonded assembly below describes the one-piece baseline. For all four split U modules follow [the stock M2 procedure](#u1-with-stock-m2-hardware).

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
