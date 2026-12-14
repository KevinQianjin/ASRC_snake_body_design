# C7 archive · 14 December 2026

**Superseded by the [C8 rod fit kit](../../README.md).** Use this folder to trace the original Ø1.85 mm disks. See the [original revision](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/25a964005fc4f5b284430e20f89a98e67001582f/Physical%20Test%20Suzhou).

**14 December 2026 · U1–U4 option B · Eight removable C7 stations on M5 and M6 · Unloaded physical trials**

[**Download the complete C7 kit**](ASRC_B_C7_Print.zip?raw=true) · [**Illustrated print guide**](Print_Guide.pdf) · [**Select sizes and record checks in Excel**](Build_register.xlsx?raw=true) · [Cut-out labels](Part_labels.pdf) · [Hardware](#stock-hardware) · [Evidence](Reference/README.md)

Start with **C7-T01** and a measured Ø1 × 6 mm smooth pin. **Keep Select!B4 on HOLD** until the pin, real guides and full four-hole witness all pass. Enter one choice to select the M5 and M6 blade projects together. The sheet controls the list only. Open the selected files yourself in Studio.

| Stage | Read | Plates and objects |
|---|---|---|
| 01 · [Trial parts](#trial-parts) | Guide pp. 2–10 | 7 plates, 55 separate test pieces |
| 02 · [Full queue](#full-queue) | Guide pp. 11–29 | 10 common plates + 2 selected + 1 tool + 1 end fit = 14 plates, 136 pieces |
| 03 · [Assembly](#assembly-and-release-limits) | Guide pp. 30–33 | 116 module prints, 18 reusable tools and 2 end checks. Verify each of the seven interfaces. |

**Do not print all 25 projects.** Four are alternative blade plates. A complete first run with trials uses 21 projects and 191 pieces. The 14-plate estimates below include all tools and both end checks. Add 90.33 g and 23:50:38 for all trials. K2 would total 379.35 g and 98:22:47 with trials, before drying, retries, hardware and work time.

## Plate sequence

Read a tag as **plate ID – object on that plate**. For example PL09K2-03 is the third object of the K2 plate for M5. Its full name in Studio begins with that ID. Numbers are printed on the bag labels and the bed maps. The loaded geometry has no extra embossed marks. Identify the fronts and bases before lifting any items. Keep test pieces in separate bags.

[All 223 IDs and matching filenames](Reference/Lists/Part_index.csv) · [25 projects with hashes](Reference/Lists/Plate_runs.csv) · [All 116 installed locations by option](Reference/Lists/Installed_116.csv) · [Size and hardware decisions](Reference/Lists/Size_decisions.csv)

### Trial parts

| ID | Use | Objects | g | h:mm:ss | Open project |
|---|---|---:|---:|---:|---|
| C7-T01 | Test · Trial only | 9 | 7.73 | 02:33:29 | [C7-T01_Pin_Guide.3mf](Projects/01_Test/C7-T01_Pin_Guide.3mf?raw=true) |
| C7-T02 | Test · Trial only | 14 | 1.78 | 00:38:57 | [C7-T02_Sections.3mf](Projects/01_Test/C7-T02_Sections.3mf?raw=true) |
| PL03 | Test · Trial only | 4 | 2.72 | 00:55:23 | [PL03_U_Leaf_Fit.3mf](Projects/01_Test/PL03_U_Leaf_Fit.3mf?raw=true) |
| JT01 | Test · Trial only | 8 | 15.24 | 04:03:10 | [JT01_U_Joints.3mf](Projects/01_Test/JT01_U_Joints.3mf?raw=true) |
| JT02 | Test · Trial only | 12 | 25.37 | 06:51:28 | [JT02_M_Joints_C7.3mf](Projects/01_Test/JT02_M_Joints_C7.3mf?raw=true) |
| JT03 | Test · Trial only | 2 | 34.45 | 07:48:15 | [JT03_End_Faces.3mf](Projects/01_Test/JT03_End_Faces.3mf?raw=true) |
| C7-T03 | Test · Trial only | 6 | 3.04 | 00:59:56 | [C7-T03_Stack.3mf](Projects/01_Test/C7-T03_Stack.3mf?raw=true) |

1. Measure the pin diameter, length and end chamfers. Start with **Q2, C7-T01-02**. Seat the centred pin in **04/05** (inner A/B) and **06/07** (outer D/E). Close by hand and use two neighbouring H02/H03 sets. Inspect all four positions in each pair. Keep the large outer tool windows clear.
2. Check the bare pin on C7-T02. The SEL-GA round Ø1.32 controls are 01/02 and 05/06. The SEL-GB retained-floor seats are 03/04 and 07/08. **Only SEL-GB** is in the full guides. The closed seat is 1.32 wide × 1.24 high, 0.62 deep per half, with 0.98 floor. If only round controls work, stop for a guide change. Compare the root controls 09–11 with reinforced 12–14 and C7-T01-08. Reject disconnected tracks and split necks.
3. Use PL03 for the retained NiTi leaf 02. Test all mating sections, rib ends, ring slots and external faces on JT01–JT03. Inspect the stack seats on C7-T03. Turn 01, 03 and 05 about X to bring original bed faces together. Pair 01/02, 03/04 and 05/06. Screw heads sit on 01, 03 and 06.
4. Use the register's Bench sheet for [100 trial checks](Reference/Lists/Trial_checks.csv). Verify all four holes of the matching full witness. Run 20 removals and 100 gentle unloaded swings at one inner and one outer pivot each. Record the actual IDs, pin, measured fit and any damage. Stop on play, drag, pin escape, peeling tracks, cracks or whitening. Repeat the relevant tests after changing material or process. Recheck missing coupon features on actual mating parts.

### Full queue

Print PL04 first. Check U1 before PL05 through PL07. Prepare PL16 before assembling the M bodies. Proceed in this order even where plate numbers differ from assembly order.

| Body | In order | Contents |
|---|---|---|
| U1 → U4 | PL04 → PL05 → PL06 → PL07 | One 18-piece plate per U. PL07-02 is the dedicated B23 anchor disk. |
| Tools | PL16 | 16 S paddles and two nut holders. Skip if a complete C7 tool set is already available. |
| M5 | PL08 → **PL09K1 / K2 / K3** → PL15 → PL10 | Select one PL09 plate below. Finish M5 before M6. |
| M6 | PL11 → **PL12K1 / K2 / K3** → PL13 → PL14 | Select one PL12 with the same K suffix as M5. |
| Ends | PL17 | Fit N01 and N06 without final locking. These two pieces are outside the 116. |

#### Select one size for the full build

Start with K2. If Q2 is loose test K1. If Q2 binds test K3. If a shared fit cannot be verified, leave both plates on HOLD. All sizes are **nominal CAD diameters in mm** for the same Ø1 pin. On each chosen plate, **01–04 are the four pinned blades and 05–08 are the four plain B10 ribs**. Use each plate once, including those B10 ribs. The three K options have separate IDs for all eight objects. Do not use a trial blade for the build.

| Option | Gauge | Full witness | M5 project | M6 project | Full 14-plate estimate |
|---|---|---|---|---|---|
| **SEL-K1** · Ø1.24 | C7-T01-01 | JT02-12 | [PL09K1_M5_Bores_1.24mm.3mf](Projects/02_Build/03_Select_one_pair/K1_1.24mm/PL09K1_M5_Bores_1.24mm.3mf?raw=true) | [PL12K1_M6_Bores_1.24mm.3mf](Projects/02_Build/03_Select_one_pair/K1_1.24mm/PL12K1_M6_Bores_1.24mm.3mf?raw=true) | 289.04 g / 74:30:59 |
| **SEL-K2** · Ø1.28 | C7-T01-02 | JT02-05 or C7-T01-09 | [PL09K2_M5_Bores_1.28mm.3mf](Projects/02_Build/03_Select_one_pair/K2_1.28mm/PL09K2_M5_Bores_1.28mm.3mf?raw=true) | [PL12K2_M6_Bores_1.28mm.3mf](Projects/02_Build/03_Select_one_pair/K2_1.28mm/PL12K2_M6_Bores_1.28mm.3mf?raw=true) | 289.02 g / 74:32:09 |
| **SEL-K3** · Ø1.32 | C7-T01-03 | JT02-06 | [PL09K3_M5_Bores_1.32mm.3mf](Projects/02_Build/03_Select_one_pair/K3_1.32mm/PL09K3_M5_Bores_1.32mm.3mf?raw=true) | [PL12K3_M6_Bores_1.32mm.3mf](Projects/02_Build/03_Select_one_pair/K3_1.32mm/PL12K3_M6_Bores_1.32mm.3mf?raw=true) | 289.02 g / 74:31:59 |

For example, selecting K2 in Select!B4 marks PL09K2 and PL12K2 as USE on Queue and resolves 16 entries on Installed. Filter Queue for COMMON and USE, then review PL16 and PL17 separately. The register keeps both file names and IDs. Preserve the untouched copy and record the actual test data in a working copy.

#### Common plates, tools and fit-only ends

| ID | Use | Objects | g | h:mm:ss | Open project |
|---|---|---:|---:|---:|---|
| PL04 | U1 · Common | 18 | 27.14 | 07:03:13 | [PL04_U1_Body.3mf](Projects/02_Build/01_U/PL04_U1_Body.3mf?raw=true) |
| PL05 | U2 · Common | 18 | 27.14 | 07:03:12 | [PL05_U2_Body.3mf](Projects/02_Build/01_U/PL05_U2_Body.3mf?raw=true) |
| PL06 | U3 · Common | 18 | 27.14 | 07:03:14 | [PL06_U3_Body.3mf](Projects/02_Build/01_U/PL06_U3_Body.3mf?raw=true) |
| PL07 | U4 · Common | 18 | 28.4 | 07:29:51 | [PL07_U4_Anchor_A.3mf](Projects/02_Build/01_U/PL07_U4_Anchor_A.3mf?raw=true) |
| PL16 | Tools · Reusable | 18 | 6.26 | 01:46:32 | [PL16_SVW_Assembly_Tools.3mf](Projects/02_Build/04_Tools/PL16_SVW_Assembly_Tools.3mf?raw=true) |
| PL08 | M5 · Common | 6 | 23.07 | 05:51:24 | [PL08_M5_C7_Disks_Rings.3mf](Projects/02_Build/02_M_common/PL08_M5_C7_Disks_Rings.3mf?raw=true) |
| PL15 | M5 · Common | 4 | 5.52 | 01:52:15 | [PL15_M5_C7_G2_G1.3mf](Projects/02_Build/02_M_common/PL15_M5_C7_G2_G1.3mf?raw=true) |
| PL10 | M5 · Common | 4 | 5.52 | 01:52:14 | [PL10_M5_C7_G3_G4.3mf](Projects/02_Build/02_M_common/PL10_M5_C7_G3_G4.3mf?raw=true) |
| PL11 | M6 · Common | 6 | 23.29 | 05:50:23 | [PL11_M6_C7_Disks_Rings.3mf](Projects/02_Build/02_M_common/PL11_M6_C7_Disks_Rings.3mf?raw=true) |
| PL13 | M6 · Common | 4 | 5.52 | 01:52:15 | [PL13_M6_C7_G2_G1.3mf](Projects/02_Build/02_M_common/PL13_M6_C7_G2_G1.3mf?raw=true) |
| PL14 | M6 · Common | 4 | 5.52 | 01:52:14 | [PL14_M6_C7_G3_G4.3mf](Projects/02_Build/02_M_common/PL14_M6_C7_G3_G4.3mf?raw=true) |
| PL17 | Ends · Fit only | 2 | 81.88 | 17:59:28 | [PL17_Ends_Fit_Only.3mf](Projects/02_Build/05_Ends_fit_only/PL17_Ends_Fit_Only.3mf?raw=true) |

## Station allocation

Positive Z points toward the head. A/D are on the base side and B/E on the head side. Rotate B/E about X for assembly. The 22° bed rotation of D/E improves the sampled neck paths. It does not change their working angle.

| Station | Local Z | Halves | M5 IDs | M6 IDs | Temporary S paddles |
|---|---:|---|---|---|---|
| G1 | −24 | D/E | PL15-03/04 | PL13-03/04 | PL16-01 to -04 |
| G2 | −12 | A/B | PL15-01/02 | PL13-01/02 | PL16-05 to -08 |
| G3 | +12 | A/B | PL10-01/02 | PL14-01/02 | PL16-09 to -12 |
| G4 | +24 | D/E | PL10-03/04 | PL14-03/04 | PL16-13 to -16 |

## Stock hardware

Stock targets include spares. Enter the quantity already owned in **Stock, column H**. The small trial quantity and the full target are separate totals. The parts list includes [300 numbered hardware positions](Reference/Lists/Hardware_positions.csv), with 242 in independent modules and 58 held at interfaces. [Trial bags](Reference/Lists/Trial_bags.csv) identify loans from stock. [Order sheet](Reference/Lists/Hardware_order.csv) · [All 32 pin positions](Reference/Lists/Pin_fit.csv)

| ID | Specification | Net | Target | Decision |
|---|---|---:|---:|---|
| H01 | M2 × 8 flat countersunk, 90°, Ø3.80 nominal, length includes head | 32 | 40 | SEL-H38. Gauge real heads. SEL-H40 Ø4.00 on hold, SEL-H42 Ø4.20 rejected for this seat. |
| H02 | M2 × 6 socket cap, Ø3.8 × 2, 1.5 hex, length under head | 64 | 80 | Eight per station. |
| H03 | Plain M2 hex nut, 4 across flats × 1.6 | 96 | 120 | M2 pitch 0.4 throughout. Includes allowance for 14 potential stack nuts. |
| H04 | Solid 304 stainless, Ø1 × 6 smooth headless pin | 32 | 40 | Four per pinned blade. Never substitute Ø2 alignment pins. |
| NT01–04 | [Formed NiTi springs 01–04](Reference/NiTi/README.md), length 94 | 16 | 17 | Four sets plus one extra 02 for PL03. Preserve the inward curve and both ends. |
| NT05 | Straight NiTi rod Ø1.80 × 96 | 2 | 2 | One per M. No end fittings. |
| H05 · SEL-J10 | M2 × 10 socket cap with H02 head geometry | Held | 2 trial | Within a possible 14, pending engagement and seating. |
| D01 · SEL-D2 | Alignment dowel Ø2 × 8 | Held | Gauge | 14 positions. Never press into a Ø1.90 pilot. |
| D02 · SEL-I3 | M3 × 4 insert | Held | Measure | Eight positions. Test the boss and process separately. |
| D03 · SEL-F3 | M3 external screw, length open | Held | Measure | Eight positions. Measure board, stack and thread engagement first. |

## Bambu Studio

Open each 3MF **as a project**, keep the 180 × 180 layout and top view with Y = 0 at the front. Do not auto-arrange. Check the first layer and each bore in preview. Do not send the file to a machine until actual device and filament compatibility are confirmed.

The experimental [profiles](Reference/Presets/) use Studio 2.8.2.61, A1 mini 0.4 nozzle, plain eSUN PA12, textured PEI, 280 °C nozzle and 80 °C bed. PA is outside the A1 mini recommended range of materials. Use compatible equipment and respect the printer warnings. Follow the material drying instructions and check flow from dry storage. A machine change requires a fresh fit trial.

The process uses 0.20 mm on the first layer then 0.10 mm, Arachne, three 0.40 mm nominal walls, 100% infill, 15% overlap, 3 mm³/s maximum, 0–15% normal fan, no brim and no support. The inherited process name contains C6. The S/W/V tools, option B bodies and plain ribs also retain their original geometry. Use the actual C7 layouts.

## Assembly and release limits

1. Follow the [assembly guide](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/25a964005fc4f5b284430e20f89a98e67001582f/docs/installation_guide.md#revision-b-split-body-build) and pages 30–33 of the PDF. Use a removable jig. Check the four ring centres and alternating slot faces. The outside span is 96 mm. Do not draw the disks together with screws.
2. Fit each U using B20 retainers before threading. Use 1.90 mm approach at B19 and 4.10 mm at B23. Check actual head recess on every tab. Use [the 12 opposing head pairs](Reference/Lists/U_Joint_Checks.csv) for U1/U2, U2/U3 and U3/U4. Stop if heads touch, protrude or prevent flat contact.
3. Fit M5 and M6 in turn. Centre all four pins on each K blade before insertion. Retrieve all 16 paddles before closing. Use PL16-17 W for inner nuts only and PL16-18 V at both station types. Keep the large outer access windows free. Add end disks last. Check [the line gauges](Reference/Lists/Line_gauges.csv) at A 21, B 24 and C 28 mm. A ends at U4, B at M5, C at M6.
4. Complete the [988 connection checks](Reference/Lists/Connection_checks.csv) as applicable. Verify attachment, contact and removal on actual parts. Mark unresolved connections HOLD. Stop at separate unloaded trials and reversible face checks. No final stack torque, glue, powered bending, 500 g payload, fatigue rating or tank entry is qualified.

[Reference CAD, source and physical limits](Reference/README.md) · [Previous releases](../README.md) · [File checksums](SHA256SUMS.txt)
