# M5 C6 | Split inner guides with stock pins

**14 December 2026 · Unloaded bench fit only.** The earlier P01-05 blade showed a blocked waist, local breakage and separation along a thin arm. C6 widens the region around a standard Ø1 × 6 mm solid pin and replaces the small fork hardware with two flat guide halves and stock M2 fasteners. The new parts still need physical trials. This change covers the two inner stations at ±12 mm.

[Illustrated guide](../C6_PA12_Guide.pdf) · [Order list](../05_Records/Face_hardware/README.md) · [Plate and STL index](Plate_index.csv) · [Blank test log](Test_log.csv) · [Assembly viewer](Views/C6_3D.html?raw=true)

| Open seat | Closed seat | Both stations |
|---|---|---|
| ![Pin ends on A with B above](Views/detail.png) | ![Closed pin seat with M2 clamp](Views/seat.png) | ![M5 inner assembly with end disks](Views/full.png) |

Download the HTML file and open it locally in a WebGL 2 browser. Choose **Coupon**, **Pin seat** or **M5 assembly**. Drag the slider to reverse the assembly. The viewer uses simplified meshes. [STEP files](STEP/) give the reference geometry and [STL files](STL/) are for individual replacements.

## What to print

1. Keep the [P06 disks and four rings](../01_Plates/P06_M5_End_Ring_6.3mf?raw=true). Set aside the old B11 and P11 parts. Use [four plain B10 blades](../02_STL/B10_M_rib.stl) from P07 positions 05–08 or print [C10](Plates/C10_Only_if_missing_B10_4.3mf?raw=true) only if all four are missing. Replace individual shortages from the STL. Do not take the eight blades allocated to M6.
2. Open [C01 geometry](Plates/C01_Trial_plus_first_AB.3mf?raw=true) or the [configured C01 project](../08_PA12/Projects/02-C6-C01.3mf?raw=true) once. They represent the same 14 items. Keep A and B as the first station pair. C01 also has three coupons, one W nut tool and eight temporary S paddles. Keep flat outer faces down, open grooves up and scale at 100%.
3. Try the two-notch Q2 first. If it passes, choose [C02 with F2](Plates/C02_F2_D118_plus_second_AB.3mf?raw=true). If it binds and the three-notch Q3 passes, choose [C03 with F3](Plates/C03_F3_D124_plus_second_AB.3mf?raw=true). Each supplies four blades and the second A/B pair. **Choose only one.** Q1 is a tight control. The corresponding F1 full blade was withheld. Stop if Q2 is loose or neither size works.
4. M5 uses 18 installed printed parts including four guide halves, plus eight pins, 16 screws and 16 nuts. The six bodies with C6 have 72 installed printed parts with U1 A or 80 with U1 B. These totals exclude coupons, tools, spacers, P10 and held outer guides.

## How to check the fit

Support the open guide. Centre one pin through Q2, with its notched end facing out. Seat both pin ends in A. Turn B over so its channels face A and fit the two neighbouring screw and nut pairs. Bring them lightly into contact by hand. Record the measured dimensions, pin retention and play through ten gentle reversals. Stop for whitening, cracking, peeling, binding, escape or excessive play. Repeat the checks at all eight final bores. Keep the guide seam smooth at the rope openings.

Fixture four unbonded B12 rings. Place four S paddles per station. Fit the four pinned blades at −22.5°, 67.5°, 157.5° and 247.5°, followed by four plain blades between them. Support the parts while withdrawing all eight paddles. Confirm every pin end is seated. Close the halves by hand and take up opposite pairs in turn. Check the nuts and fit the end disks last. Never pull a blocked seat shut with a screw. For removal, unload, remove the lines and end disks, open the halves, replace the paddles and withdraw plain blades first. A permanently bonded cage blocks this sequence.

## Evidence and open work

The original PrusaSlicer screen covered 30 items over four candidate plates. The separate [Bambu Studio check](../08_PA12/README.md) covered only the comb and C01. The generic estimates do not certify pin fit on a printer. Straight nominal checks found no overlap above 0.0001 mm³ across 2,232 F2 pairs and 274 changed F3 pairs. Applying earlier rotations and translations to centred pins still gives **10 of 48** overlapping cases for F2 and **6 of 48** for F3. The estimated 0.076 mm slot reserve is smaller than the largest illustrative shifts. No loaded, powered, fatigue or tank use is qualified. Keep the outer ±24 mm guide work on hold.

[Engineering detail](Engineering.md) · [Checks and source revision](Checks/provenance.json) · [Regeneration instructions](Source/README.md) · [Separate stack-joint warning](../05_Records/Face_hardware/README.md#defer-the-seven-stack-joints)
