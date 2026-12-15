# Archived C9 N8 print selection

**Superseded.** [Use the C10 queue](../../README.md). All instructions and links below refer to the earlier print package.

# Physical Test Suzhou

**C9 · N8 fixed at Ø2.30 mm · U1–U4 option B · M5 and M6 with four removable guide stations each**

[**Download the complete C9 N8 kit**](ASRC_B_C9_N8_Print.zip?raw=true) · [**Socket update only**](ASRC_N8_Sockets.zip?raw=true) · [Section drawing](N8_Section.png) · [**First plate**](Projects/01_Test/00_NiTi_First/C9-N8_Socket_Pair_2.30mm.3mf?raw=true) · [Rod fit card](NiTi_Fit_Card.pdf) · [35-page guide](Print_Guide.pdf) · [Excel register](Build_register.xlsx?raw=true) · [Cut-out labels](Part_labels.pdf)

**The four NiTi sockets use one final CAD size.** N8 is the Ø2.30 mm centre bore of the PA12 disk. The two NT05 rods remain Ø1.80 × 96 mm nominal. There is no new rod, retainer or change to the U springs. The guide pin choice K remains separate. This revision supersedes the previous socket candidates for the Suzhou split modules. [Dimension record](Reference/Checks/N8_decision.json)

**Updating printed modules?** Only four of the 116 installed printed parts change. Keep sound rings, ribs, guides, tools and U parts. After the fit checks, print objects 01 and 02 on each of [PL08N8](Projects/02_Build/03_Fixed_N/N8_2.30mm/PL08N8_M5_Disks_Rings_2.30mm.3mf?raw=true) and [PL11N8](Projects/02_Build/03_Fixed_N/N8_2.30mm/PL11N8_M6_Disks_Rings_2.30mm.3mf?raw=true). Disable 03–06 only if reusing the rings, then reslice. Keep the original coordinates.

| Stage | Guide pages | What to use |
|---|---|---|
| [Trial parts](#trial-parts) | 2–12 | Eight plates, 57 separate trial parts. The two N8 samples alone take an estimated 1.20 g and 31 min 56 s. |
| [Full queue](#full-queue) | 13–31 | 14 plates after one K choice. Separate the 116 installed parts, 18 tools and 2 end pieces. |
| [Assembly](#assembly-and-release-limits) | 32–35 | Check all seven interfaces without final locking. Hold axial retention and powered work. |

A full queue uses **22 of 26 projects** and 193 prints. Across [the three K choices](Reference/Lists/Run_options.csv), whole-plate estimates range from 380.57 to 380.59 g and 99:00:36 to 99:01:46. Drying, cooling, retries, hardware and assembly are excluded.

## Rod fit

The N8 trial duplicates the geometry of **C9-T01-06**. The sleeve OD is 6 mm. The 3 mm disk and 12 mm extension provide a 15 mm socket with a **1.15 mm bore radius**, a 0.45 × 45° bed entrance and a 0.30 × 45° sleeve entrance. Measure away from the two chamfers. The straight length is 14.25 mm. Nominal wall thickness there is 1.85 mm.

| Check | Plate and object IDs | Recorded result | Smallest estimated bore |
|---|---|---|---:|
| Two coupons | [C9-N8](Projects/01_Test/00_NiTi_First/C9-N8_Socket_Pair_2.30mm.3mf?raw=true) 01 and 02 | NIT012, NIT013 | 2.243 mm |
| Paired sections | [JT02N8](Projects/01_Test/02_N8/JT02N8_M_Joints_2.30mm.3mf?raw=true) 01/02 for M5, 03/04 for M6 | NIT014, NIT015 | 2.245 mm |
| M5 base and head | [PL08N8](Projects/02_Build/03_Fixed_N/N8_2.30mm/PL08N8_M5_Disks_Rings_2.30mm.3mf?raw=true) 01 B06 and 02 B07 | J0421, J0422 | 2.245 mm |
| M6 base and head | [PL11N8](Projects/02_Build/03_Fixed_N/N8_2.30mm/PL11N8_M6_Disks_Rings_2.30mm.3mf?raw=true) 01 B08 and 02 B09 | J0680, J0681 | 2.245 mm |

The nominal diametral clearance is 0.50 mm, or 0.25 mm on each side of a centred rod. The [slicer estimates](Reference/Checks/bore_estimates.csv) exclude shrinkage, print defects and rod tolerances. The slide fit does not secure a rod axially. **J0985 stays on HOLD** pending a defined retention load and a physical test. [Check machine compatibility](#bambu-studio) before printing.

1. **Measure M5-R and M6-R.** Each body takes one bare NT05 NiTi rod, nominal Ø1.80 × 96 mm. Measure length and two perpendicular diameters at each end and the middle, clear of chamfers. Enter the 14 readings in Rods B4:H5 and the two stock decisions in M4:M5. Stop on uncertain stock, bow or burrs.
2. **Check C9-N8-01 and 02.** Use both rods from each side. Remove and refit 20 times per sample. Log NIT012 and NIT013 separately in Bench column H. Stop on binding, visible play, scoring, cracking or whitening. Reject first-layer gaps or lifting. Keep Select B5 at N8 even if a part fails. Investigate the build before proceeding.
3. **Use JT02N8 when Select D6 permits.** Check 01/02 with M5-R and 03/04 with M6-R. Test each seat alone, then fixture each pair with sleeves facing inward and outside faces 96 mm apart. Two 15 mm sockets leave a 66 mm free span. Check for flush ends, free sliding and no forced bend. Check alignment and warping if only a pair binds. Record NIT014 and NIT015 independently.
4. **Wait for Print disks in Select E6.** Use PL08N8 and PL11N8 as listed in C5 and D5. If the B12 rings are already sound, keep 01 and 02 in their original positions, disable 03–06 on each plate and reslice. Recheck paths after any change. No extra hardware is specified.
5. **Repeat on all four full disks.** Check J0421, J0422, J0680 and J0681, then repeat the paired fit. Log actual offsets, play and failures. Stop if any check fails. Do not drill, hammer, bond or add end fittings. Axial retention (J0985) stays on HOLD. Keep all tests unloaded.

## Plate sequence

Use the complete plate tag and object number. PL08N8-01 is the M5 base disk. Match each bag label before lifting the part. [All 225 IDs](Reference/Lists/Part_index.csv) · [Project files and hashes](Reference/Lists/Plate_runs.csv) · [Guide and label pages](Reference/Lists/Guide_crosswalk.csv) · [116 installed positions](Reference/Lists/Installed_116.csv) · [Size decisions](Reference/Lists/Size_decisions.csv)

### Trial parts

The rod seat coupon and JT02N8 cover the rod path. C7-T03 checks the off-axis fastener seats.

| Plate | Guide | Objects | g | h:mm:ss | Project |
|---|---:|---:|---:|---:|---|
| **C9-N8** | 5 | 2 | 1.20 | 00:31:56 | [C9-N8_Socket_Pair_2.30mm.3mf](Projects/01_Test/00_NiTi_First/C9-N8_Socket_Pair_2.30mm.3mf?raw=true) |
| **C7-T01** | 6 | 9 | 7.73 | 02:33:29 | [C7-T01_Pin_Guide.3mf](Projects/01_Test/01_Common/C7-T01_Pin_Guide.3mf?raw=true) |
| **C7-T02** | 7 | 14 | 1.78 | 00:38:57 | [C7-T02_Sections.3mf](Projects/01_Test/01_Common/C7-T02_Sections.3mf?raw=true) |
| **PL03** | 8 | 4 | 2.72 | 00:55:23 | [PL03_U_Leaf_Fit.3mf](Projects/01_Test/01_Common/PL03_U_Leaf_Fit.3mf?raw=true) |
| **JT01** | 9 | 8 | 15.24 | 04:03:10 | [JT01_U_Joints.3mf](Projects/01_Test/01_Common/JT01_U_Joints.3mf?raw=true) |
| **JT02N8** | 10 | 12 | 25.35 | 06:53:26 | [JT02N8_M_Joints_2.30mm.3mf](Projects/01_Test/02_N8/JT02N8_M_Joints_2.30mm.3mf?raw=true) |
| **JT03** | 11 | 2 | 34.45 | 07:48:15 | [JT03_End_Faces.3mf](Projects/01_Test/01_Common/JT03_End_Faces.3mf?raw=true) |
| **C7-T03** | 12 | 6 | 3.04 | 00:59:56 | [C7-T03_Stack.3mf](Projects/01_Test/01_Common/C7-T03_Stack.3mf?raw=true) |

1. Measure the pin diameter, length and end chamfers. Start with **Q2, C7-T01-02**. Seat the centred pin in **04/05** (inner A/B) and **06/07** (outer D/E). Close by hand and use two neighbouring H02/H03 sets. Inspect all four positions in each pair. Keep the large outer tool windows clear.
2. Check the bare pin on C7-T02. The SEL-GA round Ø1.32 controls are 01/02 and 05/06. The SEL-GB retained-floor seats are 03/04 and 07/08. **Only SEL-GB** is in the full guides. The closed seat is 1.32 wide × 1.24 high, 0.62 deep per half, with 0.98 floor. If only round controls work, stop for a guide change. Compare the root controls 09–11 with reinforced 12–14 and C7-T01-08. Reject disconnected tracks and split necks.
3. Use PL03 for the retained NiTi leaf 02. Test all mating sections, rib ends, ring slots and external faces on JT01, JT02N8 and JT03. Inspect the stack seats on C7-T03. Turn 01, 03 and 05 about X to bring original bed faces together. Pair 01/02, 03/04 and 05/06. Screw heads sit on 01, 03 and 06.
4. Use the register's Bench sheet for [104 trial checks](Reference/Lists/Trial_checks.csv). Verify all four holes of the matching full witness. Run 20 removals and 100 gentle unloaded swings at one inner and one outer pivot each. Record the actual IDs, pin, measured fit and any damage. Stop on play, drag, pin escape, peeling tracks, cracks or whitening. Repeat the relevant tests after changing material or process. Recheck missing coupon features on actual mating parts.

### Full queue

Print PL04 first. Check U1 before PL05 through PL07. Prepare PL16 before assembling the M bodies. Proceed in this order even where plate numbers differ from assembly order.

| Body | In order | Contents |
|---|---|---|
| U1 → U4 | PL04 → PL05 → PL06 → PL07 | One 18-piece plate per U. PL07-02 is the dedicated B23 anchor disk. |
| Tools | PL16 | 16 S paddles and two nut holders. Skip if a complete C7 tool set is already available. |
| M5 | PL08N8 → **PL09K1 / K2 / K3** → PL15 → PL10 | Select one PL09 plate below. Finish M5 before M6. |
| M6 | PL11N8 → **PL12K1 / K2 / K3** → PL13 → PL14 | Select one PL12 with the same K suffix as M5. |
| Ends | PL17 | Fit N01 and N06 without final locking. These two pieces are outside the 116. |

#### Select one size for the full build

The K choice for a Ø1 × 6 mm pin is independent of the fixed N8 rod bore. Try K2 first on both actual guide types and the matching full witness. If loose try K1. If tight try K3. Select one common passing K in **Select B4**. Each selected rib plate already includes four plain B10 ribs in 05–08.

| Pin bore | Single witness | Full witness on JT02N8 | M5 | M6 |
|---|---|---|---|---|
| K1 Ø1.24 | C7-T01-01 | JT02N8-12 | [PL09K1](Projects/02_Build/04_Select_K/K1_1.24mm/PL09K1_M5_Bores_1.24mm.3mf?raw=true) | [PL12K1](Projects/02_Build/04_Select_K/K1_1.24mm/PL12K1_M6_Bores_1.24mm.3mf?raw=true) |
| K2 Ø1.28 | C7-T01-02 | JT02N8-05 or C7-T01-09 | [PL09K2](Projects/02_Build/04_Select_K/K2_1.28mm/PL09K2_M5_Bores_1.28mm.3mf?raw=true) | [PL12K2](Projects/02_Build/04_Select_K/K2_1.28mm/PL12K2_M6_Bores_1.28mm.3mf?raw=true) |
| K3 Ø1.32 | C7-T01-03 | JT02N8-06 | [PL09K3](Projects/02_Build/04_Select_K/K3_1.32mm/PL09K3_M5_Bores_1.32mm.3mf?raw=true) | [PL12K3](Projects/02_Build/04_Select_K/K3_1.32mm/PL12K3_M6_Bores_1.32mm.3mf?raw=true) |

#### Build projects

| Plate | Guide | Objects | g | h:mm:ss | Project |
|---|---:|---:|---:|---:|---|
| **PL04** | 14 | 18 | 27.14 | 07:03:13 | [PL04_U1_Body.3mf](Projects/02_Build/01_U/PL04_U1_Body.3mf?raw=true) |
| **PL05** | 15 | 18 | 27.14 | 07:03:12 | [PL05_U2_Body.3mf](Projects/02_Build/01_U/PL05_U2_Body.3mf?raw=true) |
| **PL06** | 16 | 18 | 27.14 | 07:03:14 | [PL06_U3_Body.3mf](Projects/02_Build/01_U/PL06_U3_Body.3mf?raw=true) |
| **PL07** | 17 | 18 | 28.40 | 07:29:51 | [PL07_U4_Anchor_A.3mf](Projects/02_Build/01_U/PL07_U4_Anchor_A.3mf?raw=true) |
| **PL16** | 18 | 18 | 6.26 | 01:46:32 | [PL16_SVW_Assembly_Tools.3mf](Projects/02_Build/05_Tools/PL16_SVW_Assembly_Tools.3mf?raw=true) |
| **PL08N8** | 19 | 6 | 23.09 | 05:54:02 | [PL08N8_M5_Disks_Rings_2.30mm.3mf](Projects/02_Build/03_Fixed_N/N8_2.30mm/PL08N8_M5_Disks_Rings_2.30mm.3mf?raw=true) |
| **PL09K1** | 20 | 8 | 11.32 | 03:27:22 | [PL09K1_M5_Bores_1.24mm.3mf](Projects/02_Build/04_Select_K/K1_1.24mm/PL09K1_M5_Bores_1.24mm.3mf?raw=true) |
| **PL09K2** | 21 | 8 | 11.31 | 03:27:57 | [PL09K2_M5_Bores_1.28mm.3mf](Projects/02_Build/04_Select_K/K2_1.28mm/PL09K2_M5_Bores_1.28mm.3mf?raw=true) |
| **PL09K3** | 22 | 8 | 11.31 | 03:27:52 | [PL09K3_M5_Bores_1.32mm.3mf](Projects/02_Build/04_Select_K/K3_1.32mm/PL09K3_M5_Bores_1.32mm.3mf?raw=true) |
| **PL15** | 23 | 4 | 5.52 | 01:52:15 | [PL15_M5_C7_G2_G1.3mf](Projects/02_Build/02_Guides/PL15_M5_C7_G2_G1.3mf?raw=true) |
| **PL10** | 24 | 4 | 5.52 | 01:52:14 | [PL10_M5_C7_G3_G4.3mf](Projects/02_Build/02_Guides/PL10_M5_C7_G3_G4.3mf?raw=true) |
| **PL11N8** | 25 | 6 | 23.31 | 05:52:50 | [PL11N8_M6_Disks_Rings_2.30mm.3mf](Projects/02_Build/03_Fixed_N/N8_2.30mm/PL11N8_M6_Disks_Rings_2.30mm.3mf?raw=true) |
| **PL12K1** | 26 | 8 | 11.32 | 03:27:22 | [PL12K1_M6_Bores_1.24mm.3mf](Projects/02_Build/04_Select_K/K1_1.24mm/PL12K1_M6_Bores_1.24mm.3mf?raw=true) |
| **PL12K2** | 27 | 8 | 11.31 | 03:27:57 | [PL12K2_M6_Bores_1.28mm.3mf](Projects/02_Build/04_Select_K/K2_1.28mm/PL12K2_M6_Bores_1.28mm.3mf?raw=true) |
| **PL12K3** | 28 | 8 | 11.31 | 03:27:52 | [PL12K3_M6_Bores_1.32mm.3mf](Projects/02_Build/04_Select_K/K3_1.32mm/PL12K3_M6_Bores_1.32mm.3mf?raw=true) |
| **PL13** | 29 | 4 | 5.52 | 01:52:15 | [PL13_M6_C7_G2_G1.3mf](Projects/02_Build/02_Guides/PL13_M6_C7_G2_G1.3mf?raw=true) |
| **PL14** | 30 | 4 | 5.52 | 01:52:14 | [PL14_M6_C7_G3_G4.3mf](Projects/02_Build/02_Guides/PL14_M6_C7_G3_G4.3mf?raw=true) |
| **PL17** | 31 | 2 | 81.88 | 17:59:28 | [PL17_Ends_Fit_Only.3mf](Projects/02_Build/06_Ends_fit_only/PL17_Ends_Fit_Only.3mf?raw=true) |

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

Open the four N8 projects with the embedded C105 process. The first layer uses 0.20 mm height, 0.44 mm width, 1.05 flow ratio and 10 / 12 mm/s outline and infill. The other 22 projects retain their existing C6 process with 0.40 mm width, a 1.00 first-layer ratio and 15 / 15 mm/s. Both use 0.10 mm subsequent layers, Arachne walls, 100% fill, no supports and no extra XY hole compensation. C105 is a trial setting. Check for closed tracks at the bore and corners. Stop on gaps, peeling or distortion and repeat the coupons after process changes.

## Assembly and release limits

1. Follow the [assembly guide](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/23c9522aa4cf76530337e5abab0f298419082964/docs/installation_guide.md#revision-b-split-body-build) and pages 32–35 of the PDF. Use a removable jig. Check the four ring centres and alternating slot faces. The outside span is 96 mm. Do not draw the disks together with screws.
2. Fit each U using B20 retainers before threading. Use 1.90 mm approach at B19 and 4.10 mm at B23. Check actual head recess on every tab. Use [the 12 opposing head pairs](Reference/Lists/U_Joint_Checks.csv) for U1/U2, U2/U3 and U3/U4. Stop if heads touch, protrude or prevent flat contact.
3. Fit M5 and M6 in turn. Centre all four pins on each K blade before insertion. Retrieve all 16 paddles before closing. Use PL16-17 W for inner nuts only and PL16-18 V at both station types. Keep the large outer access windows free. Add end disks last. Check [the line gauges](Reference/Lists/Line_gauges.csv) at A 21, B 24 and C 28 mm. A ends at U4, B at M5, C at M6.
4. Complete the [988 connection checks](Reference/Lists/Connection_checks.csv) as applicable. Verify attachment, contact and removal on actual parts. Mark unresolved connections HOLD. Stop at separate unloaded trials and reversible face checks. No final stack torque, glue, powered bending, 500 g payload, fatigue rating or tank entry is qualified.

[Reference CAD, source and physical limits](Reference/README.md) · [Previous releases](../README.md) · [File checksums](SHA256SUMS.txt)
