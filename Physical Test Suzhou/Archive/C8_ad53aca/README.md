> **C8 archive.** These rod sizes are superseded. See the [current workshop plan](../../README.md#rod-fit) for Ø2.30 mm sockets.

# Physical Test Suzhou

**C8 · 14 December 2026 · U1–U4 option B · Four removable C7 stations per M body · Unloaded fit trials**

[**Download the complete C8 kit**](ASRC_B_C8_Print.zip?raw=true) · [**Open the first 3MF**](Projects/01_Test/00_NiTi_First/C8-T01_NiTi_Sleeve_Fit.3mf?raw=true) · [Rod fit card](NiTi_Fit_Card.pdf) · [41-page guide](Print_Guide.pdf) · [Excel register](Build_register.xlsx?raw=true) · [Cut-out labels](Part_labels.pdf)

**Start with the two actual NT05 rods and [C8-T01](Projects/01_Test/00_NiTi_First/C8-T01_NiTi_Sleeve_Fit.3mf?raw=true).** Leave both choices on HOLD. The new plate uses an estimated 6.31 g and 1 h 53 min 31 s. No M rod measurement or physical fit has been confirmed. [Check PA12 and printer compatibility](#bambu-studio) before printing.

**Already printed C7?** The only changed installed parts are the two end disks of each M module. After the fit checks, keep objects 01 and 02 on the two selected disk projects. If the original B12 rings pass inspection, disable 03–06, keep disk positions unchanged and reslice. Reuse sound U modules, ribs, guides and tools. The hardware order stays the same.

| Stage | Guide pages | What to use |
|---|---|---|
| [Trials](#trial-parts) | 2–14 | Seven common plates and one selected JT02 plate. Keep all 63 trial pieces separate. |
| [Build queue](#full-queue) | 15–37 | Eight common plates, two matching disk plates, two matching blade plates, PL16 tools and PL17 end checks. |
| [Assembly](#assembly-and-release-limits) | 38–41 | 116 installed parts, 18 tools and 2 end checks. Verify all seven interfaces without locking them. |

A full selection takes **22 of the 32 projects** and 199 prints. Across the [nine possible combinations](Reference/Lists/Run_options.csv), estimates range from 385.58 to 385.64 g and 100:15:34 to 100:17:29. These estimates are for whole plates, excluding drying, cooling, retries, hardware and assembly.

## Rod fit

The old Ø1.85 centre hole gave a minimum estimated free diameter of 1.7857 mm across four disks, below the nominal Ø1.80 rod. C8 keeps the sleeve OD at 6 mm. The 3 mm disk and 12 mm extension give a 15 mm bore with a 0.25 × 45° entrance and 0.15 × 45° exit. The table shows [toolpath estimates](Reference/Checks/bore_estimates.csv). Test the printed parts before choosing.

| ID | C8-T01 objects | Edge notches | CAD Ø mm | Smallest whole-disk estimate, mm | Section plate | Bench ID | M5 | M6 |
|---|---|---:|---:|---:|---|---|---|---|
| N0 | 01, 02 | 0 | 1.85 | 1.7857 | Control only | NIT001–002 | — | — |
| N1 | 03, 04 | 1 | 1.95 | 1.8848 | [JT02N1](Projects/01_Test/02_Select_N/JT02N1_M_Joints_C8.3mf?raw=true) | NIT009 | [PL08N1](Projects/02_Build/03_Select_N/N1_1.95mm/PL08N1_M5_Disks_Rings_C8.3mf?raw=true) | [PL11N1](Projects/02_Build/03_Select_N/N1_1.95mm/PL11N1_M6_Disks_Rings_C8.3mf?raw=true) |
| **N2 first** | **05, 06** | 2 | 2.00 | 1.9346 | [JT02N2](Projects/01_Test/02_Select_N/JT02N2_M_Joints_C8.3mf?raw=true) | NIT010 | [PL08N2](Projects/02_Build/03_Select_N/N2_2.00mm/PL08N2_M5_Disks_Rings_C8.3mf?raw=true) | [PL11N2](Projects/02_Build/03_Select_N/N2_2.00mm/PL11N2_M6_Disks_Rings_C8.3mf?raw=true) |
| N3 | 07, 08 | 3 | 2.05 | 1.9837 | [JT02N3](Projects/01_Test/02_Select_N/JT02N3_M_Joints_C8.3mf?raw=true) | NIT011 | [PL08N3](Projects/02_Build/03_Select_N/N3_2.05mm/PL08N3_M5_Disks_Rings_C8.3mf?raw=true) | [PL11N3](Projects/02_Build/03_Select_N/N3_2.05mm/PL11N3_M6_Disks_Rings_C8.3mf?raw=true) |

1. Measure each rod at two ends and midspan in two perpendicular directions, clear of the chamfers. Record the six readings and length per rod in **Rods B4:H5**. Check both rods against the supply specification and record each result in column M. Stop on unknown stock, burrs or bow.
2. Try the two N2 coupons first. Try N1 if smooth and N3 if tight. Use both rods in both directions. Select the smallest common fit that slides without force, scraping or obvious play. Remove and refit each selected sample 20 times. Reject cracks or whitening.
3. In **Bench H**, enter the actual results for NIT003/004, NIT005/006 or NIT007/008. Set **Select B5** to the passing N. Open only the JT02 project shown in D6. In references, **N\*** stands for that suffix.
4. Fit 01/02 to M5-R and 03/04 to M6-R with sleeves facing inward. Fixture the outside faces 96 mm apart. The free span is 66 mm. Check each seat alone, then both pairs for flush ends and no forced bend. Record the corresponding NIT009, NIT010 or NIT011 result. If only paired fits bind, check coaxiality, warp and the fixture first.
5. Wait for **Print disks** in E6 before printing the C5 and D5 plates. Recheck J0421, J0422, J0680 and J0681 on full parts. Reset B5 on failure. Keep the raw stock unmodified. No end fittings. **J0985 rod retention remains open.**

## Plate sequence

The first part of each object ID is the exact plate tag. For example, PL08N2-01 is the M5 base disk for N2. Check the label before lifting each part. [All 279 IDs](Reference/Lists/Part_index.csv) · [Project files and hashes](Reference/Lists/Plate_runs.csv) · [Guide and label pages](Reference/Lists/Guide_crosswalk.csv) · [116 installed positions](Reference/Lists/Installed_116.csv) · [Size decisions](Reference/Lists/Size_decisions.csv)

### Trial parts

Print one JT02 suffix only. C7-T03 checks off-axis fastener seats. It does not cover the rod bore.

| Plate | Guide | Objects | g | h:mm:ss | Project |
|---|---:|---:|---:|---:|---|
| **C8-T01** | 5 | 8 | 6.31 | 01:53:31 | [C8-T01_NiTi_Sleeve_Fit.3mf](Projects/01_Test/00_NiTi_First/C8-T01_NiTi_Sleeve_Fit.3mf?raw=true) |
| **C7-T01** | 6 | 9 | 7.73 | 02:33:29 | [C7-T01_Pin_Guide.3mf](Projects/01_Test/01_Common/C7-T01_Pin_Guide.3mf?raw=true) |
| **C7-T02** | 7 | 14 | 1.78 | 00:38:57 | [C7-T02_Sections.3mf](Projects/01_Test/01_Common/C7-T02_Sections.3mf?raw=true) |
| **PL03** | 8 | 4 | 2.72 | 00:55:23 | [PL03_U_Leaf_Fit.3mf](Projects/01_Test/01_Common/PL03_U_Leaf_Fit.3mf?raw=true) |
| **JT01** | 9 | 8 | 15.24 | 04:03:10 | [JT01_U_Joints.3mf](Projects/01_Test/01_Common/JT01_U_Joints.3mf?raw=true) |
| **JT02N1** | 10 | 12 | 25.35 | 06:51:46 | [JT02N1_M_Joints_C8.3mf](Projects/01_Test/02_Select_N/JT02N1_M_Joints_C8.3mf?raw=true) |
| **JT02N2** | 11 | 12 | 25.34 | 06:52:06 | [JT02N2_M_Joints_C8.3mf](Projects/01_Test/02_Select_N/JT02N2_M_Joints_C8.3mf?raw=true) |
| **JT02N3** | 12 | 12 | 25.33 | 06:51:28 | [JT02N3_M_Joints_C8.3mf](Projects/01_Test/02_Select_N/JT02N3_M_Joints_C8.3mf?raw=true) |
| **JT03** | 13 | 2 | 34.45 | 07:48:15 | [JT03_End_Faces.3mf](Projects/01_Test/01_Common/JT03_End_Faces.3mf?raw=true) |
| **C7-T03** | 14 | 6 | 3.04 | 00:59:56 | [C7-T03_Stack.3mf](Projects/01_Test/01_Common/C7-T03_Stack.3mf?raw=true) |

1. Measure the pin diameter, length and end chamfers. Start with **Q2, C7-T01-02**. Seat the centred pin in **04/05** (inner A/B) and **06/07** (outer D/E). Close by hand and use two neighbouring H02/H03 sets. Inspect all four positions in each pair. Keep the large outer tool windows clear.
2. Check the bare pin on C7-T02. The SEL-GA round Ø1.32 controls are 01/02 and 05/06. The SEL-GB retained-floor seats are 03/04 and 07/08. **Only SEL-GB** is in the full guides. The closed seat is 1.32 wide × 1.24 high, 0.62 deep per half, with 0.98 floor. If only round controls work, stop for a guide change. Compare the root controls 09–11 with reinforced 12–14 and C7-T01-08. Reject disconnected tracks and split necks.
3. Use PL03 for the retained NiTi leaf 02. Test all mating sections, rib ends, ring slots and external faces on JT01, the selected JT02 plate and JT03. Inspect the stack seats on C7-T03. Turn 01, 03 and 05 about X to bring original bed faces together. Pair 01/02, 03/04 and 05/06. Screw heads sit on 01, 03 and 06.
4. Use the register's Bench sheet for [111 trial checks](Reference/Lists/Trial_checks.csv). Verify all four holes of the matching full witness. Run 20 removals and 100 gentle unloaded swings at one inner and one outer pivot each. Record the actual IDs, pin, measured fit and any damage. Stop on play, drag, pin escape, peeling tracks, cracks or whitening. Repeat the relevant tests after changing material or process. Recheck missing coupon features on actual mating parts.

### Full queue

Print PL04 first. Check U1 before PL05 through PL07. Prepare PL16 before assembling the M bodies. Proceed in this order even where plate numbers differ from assembly order.

| Body | In order | Contents |
|---|---|---|
| U1 → U4 | PL04 → PL05 → PL06 → PL07 | One 18-piece plate per U. PL07-02 is the dedicated B23 anchor disk. |
| Tools | PL16 | 16 S paddles and two nut holders. Skip if a complete C7 tool set is already available. |
| M5 | PL08N* → **PL09K1 / K2 / K3** → PL15 → PL10 | Select one PL09 plate below. Finish M5 before M6. |
| M6 | PL11N* → **PL12K1 / K2 / K3** → PL13 → PL14 | Select one PL12 with the same K suffix as M5. |
| Ends | PL17 | Fit N01 and N06 without final locking. These two pieces are outside the 116. |

#### Select one size for the full build

The K choice for a Ø1 × 6 mm pin is independent of the N choice above. Try K2 first on both actual guide types and the matching full witness. If loose try K1. If tight try K3. Select one common passing K in **Select B4**. Each selected rib plate already includes four plain B10 ribs in 05–08.

| Pin bore | Single witness | Full witness on the chosen N plate | M5 | M6 |
|---|---|---|---|---|
| K1 Ø1.24 | C7-T01-01 | JT02N*-12 | [PL09K1](Projects/02_Build/04_Select_K/K1_1.24mm/PL09K1_M5_Bores_1.24mm.3mf?raw=true) | [PL12K1](Projects/02_Build/04_Select_K/K1_1.24mm/PL12K1_M6_Bores_1.24mm.3mf?raw=true) |
| K2 Ø1.28 | C7-T01-02 | JT02N*-05 or C7-T01-09 | [PL09K2](Projects/02_Build/04_Select_K/K2_1.28mm/PL09K2_M5_Bores_1.28mm.3mf?raw=true) | [PL12K2](Projects/02_Build/04_Select_K/K2_1.28mm/PL12K2_M6_Bores_1.28mm.3mf?raw=true) |
| K3 Ø1.32 | C7-T01-03 | JT02N*-06 | [PL09K3](Projects/02_Build/04_Select_K/K3_1.32mm/PL09K3_M5_Bores_1.32mm.3mf?raw=true) | [PL12K3](Projects/02_Build/04_Select_K/K3_1.32mm/PL12K3_M6_Bores_1.32mm.3mf?raw=true) |

#### Build projects

Use the eight COMMON projects, four USE projects and review the two REVIEW projects on Queue. When an option changes, keep a record of the actual IDs fitted. Start a fresh register with a new batch.

| Plate | Guide | Objects | g | h:mm:ss | Project |
|---|---:|---:|---:|---:|---|
| **PL04** | 16 | 18 | 27.14 | 07:03:13 | [PL04_U1_Body.3mf](Projects/02_Build/01_U/PL04_U1_Body.3mf?raw=true) |
| **PL05** | 17 | 18 | 27.14 | 07:03:12 | [PL05_U2_Body.3mf](Projects/02_Build/01_U/PL05_U2_Body.3mf?raw=true) |
| **PL06** | 18 | 18 | 27.14 | 07:03:14 | [PL06_U3_Body.3mf](Projects/02_Build/01_U/PL06_U3_Body.3mf?raw=true) |
| **PL07** | 19 | 18 | 28.40 | 07:29:51 | [PL07_U4_Anchor_A.3mf](Projects/02_Build/01_U/PL07_U4_Anchor_A.3mf?raw=true) |
| **PL16** | 20 | 18 | 6.26 | 01:46:32 | [PL16_SVW_Assembly_Tools.3mf](Projects/02_Build/05_Tools/PL16_SVW_Assembly_Tools.3mf?raw=true) |
| **PL08N1** | 21 | 6 | 23.06 | 05:51:36 | [PL08N1_M5_Disks_Rings_C8.3mf](Projects/02_Build/03_Select_N/N1_1.95mm/PL08N1_M5_Disks_Rings_C8.3mf?raw=true) |
| **PL08N2** | 22 | 6 | 23.05 | 05:51:39 | [PL08N2_M5_Disks_Rings_C8.3mf](Projects/02_Build/03_Select_N/N2_2.00mm/PL08N2_M5_Disks_Rings_C8.3mf?raw=true) |
| **PL08N3** | 23 | 6 | 23.05 | 05:51:39 | [PL08N3_M5_Disks_Rings_C8.3mf](Projects/02_Build/03_Select_N/N3_2.05mm/PL08N3_M5_Disks_Rings_C8.3mf?raw=true) |
| **PL09K1** | 24 | 8 | 11.32 | 03:27:22 | [PL09K1_M5_Bores_1.24mm.3mf](Projects/02_Build/04_Select_K/K1_1.24mm/PL09K1_M5_Bores_1.24mm.3mf?raw=true) |
| **PL09K2** | 25 | 8 | 11.31 | 03:27:57 | [PL09K2_M5_Bores_1.28mm.3mf](Projects/02_Build/04_Select_K/K2_1.28mm/PL09K2_M5_Bores_1.28mm.3mf?raw=true) |
| **PL09K3** | 26 | 8 | 11.31 | 03:27:52 | [PL09K3_M5_Bores_1.32mm.3mf](Projects/02_Build/04_Select_K/K3_1.32mm/PL09K3_M5_Bores_1.32mm.3mf?raw=true) |
| **PL15** | 27 | 4 | 5.52 | 01:52:15 | [PL15_M5_C7_G2_G1.3mf](Projects/02_Build/02_Guides/PL15_M5_C7_G2_G1.3mf?raw=true) |
| **PL10** | 28 | 4 | 5.52 | 01:52:14 | [PL10_M5_C7_G3_G4.3mf](Projects/02_Build/02_Guides/PL10_M5_C7_G3_G4.3mf?raw=true) |
| **PL11N1** | 29 | 6 | 23.28 | 05:50:24 | [PL11N1_M6_Disks_Rings_C8.3mf](Projects/02_Build/03_Select_N/N1_1.95mm/PL11N1_M6_Disks_Rings_C8.3mf?raw=true) |
| **PL11N2** | 30 | 6 | 23.27 | 05:50:41 | [PL11N2_M6_Disks_Rings_C8.3mf](Projects/02_Build/03_Select_N/N2_2.00mm/PL11N2_M6_Disks_Rings_C8.3mf?raw=true) |
| **PL11N3** | 31 | 6 | 23.27 | 05:50:34 | [PL11N3_M6_Disks_Rings_C8.3mf](Projects/02_Build/03_Select_N/N3_2.05mm/PL11N3_M6_Disks_Rings_C8.3mf?raw=true) |
| **PL12K1** | 32 | 8 | 11.32 | 03:27:22 | [PL12K1_M6_Bores_1.24mm.3mf](Projects/02_Build/04_Select_K/K1_1.24mm/PL12K1_M6_Bores_1.24mm.3mf?raw=true) |
| **PL12K2** | 33 | 8 | 11.31 | 03:27:57 | [PL12K2_M6_Bores_1.28mm.3mf](Projects/02_Build/04_Select_K/K2_1.28mm/PL12K2_M6_Bores_1.28mm.3mf?raw=true) |
| **PL12K3** | 34 | 8 | 11.31 | 03:27:52 | [PL12K3_M6_Bores_1.32mm.3mf](Projects/02_Build/04_Select_K/K3_1.32mm/PL12K3_M6_Bores_1.32mm.3mf?raw=true) |
| **PL13** | 35 | 4 | 5.52 | 01:52:15 | [PL13_M6_C7_G2_G1.3mf](Projects/02_Build/02_Guides/PL13_M6_C7_G2_G1.3mf?raw=true) |
| **PL14** | 36 | 4 | 5.52 | 01:52:14 | [PL14_M6_C7_G3_G4.3mf](Projects/02_Build/02_Guides/PL14_M6_C7_G3_G4.3mf?raw=true) |
| **PL17** | 37 | 2 | 81.88 | 17:59:28 | [PL17_Ends_Fit_Only.3mf](Projects/02_Build/06_Ends_fit_only/PL17_Ends_Fit_Only.3mf?raw=true) |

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
| NT05 | Straight NiTi rod Ø1.80 × 96 | 2 | 2 | Trial both rods, then reuse one per M if undamaged. No end fittings. |
| H05 · SEL-J10 | M2 × 10 socket cap with H02 head geometry | Held | 2 trial | Within a possible 14, pending engagement and seating. |
| D01 · SEL-D2 | Alignment dowel Ø2 × 8 | Held | Gauge | 14 positions. Never press into a Ø1.90 pilot. |
| D02 · SEL-I3 | M3 × 4 insert | Held | Measure | Eight positions. Test the boss and process separately. |
| D03 · SEL-F3 | M3 external screw, length open | Held | Measure | Eight positions. Measure board, stack and thread engagement first. |

## Bambu Studio

Open each 3MF **as a project**, keep the 180 × 180 layout and top view with Y = 0 at the front. Do not auto-arrange. Check the first layer and each bore in preview. Do not send the file to a machine until actual device and filament compatibility are confirmed.

The experimental [profiles](Reference/Presets/) use Studio 2.8.2.61, A1 mini 0.4 nozzle, plain eSUN PA12, textured PEI, 280 °C nozzle and 80 °C bed. PA is outside the A1 mini recommended range of materials. Use compatible equipment and respect the printer warnings. Follow the material drying instructions and check flow from dry storage. A machine change requires a fresh fit trial.

The process uses 0.20 mm on the first layer then 0.10 mm, Arachne, three 0.40 mm nominal walls, 100% infill, 15% overlap, 3 mm³/s maximum, 0–15% normal fan, no brim and no support. The inherited process name contains C6. The S/W/V tools, option B bodies and plain ribs also retain their original geometry. Use the supplied C8 layouts. Do not apply extra XY hole compensation.

## Assembly and release limits

1. Follow the [assembly guide](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/ad53acad630f06831423db6f0d999526e1e1108d/docs/installation_guide.md#revision-b-split-body-build) and pages 38–41 of the PDF. Use a removable jig. Check the four ring centres and alternating slot faces. The outside span is 96 mm. Do not draw the disks together with screws.
2. Fit each U using B20 retainers before threading. Use 1.90 mm approach at B19 and 4.10 mm at B23. Check actual head recess on every tab. Use [the 12 opposing head pairs](Reference/Lists/U_Joint_Checks.csv) for U1/U2, U2/U3 and U3/U4. Stop if heads touch, protrude or prevent flat contact.
3. Fit M5 and M6 in turn. Centre all four pins on each K blade before insertion. Retrieve all 16 paddles before closing. Use PL16-17 W for inner nuts only and PL16-18 V at both station types. Keep the large outer access windows free. Add end disks last. Check [the line gauges](Reference/Lists/Line_gauges.csv) at A 21, B 24 and C 28 mm. A ends at U4, B at M5, C at M6.
4. Complete the [988 connection checks](Reference/Lists/Connection_checks.csv) as applicable. Verify attachment, contact and removal on actual parts. Mark unresolved connections HOLD. Stop at separate unloaded trials and reversible face checks. No final stack torque, glue, powered bending, 500 g payload, fatigue rating or tank entry is qualified.

[Reference CAD, source and physical limits](Reference/README.md) · [Previous releases](../README.md) · [File checksums](SHA256SUMS.txt)
