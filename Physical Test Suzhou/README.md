# Physical Test Suzhou

**C10 · One complete print kit for supported, unloaded assembly trials**

[**Download the full C10 print kit**](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/main/Physical%20Test%20Suzhou/ASRC_C10_Final_Print.zip?raw=true) · [37-page guide](Print_and_Assembly_Guide.pdf) · [Build register](Build_Register.xlsx?raw=true) · [Part labels](Part_Labels.pdf) · [First prototype photos](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/main/Physical%20Test%20Suzhou/First_Prototypes)

[Exploded views](#exploded-views) · [Tests](#trial-parts) · [Build](#full-queue) · [Assembly](03_Assembly/README.md) · [Stock](#stock-hardware) · [CAD](05_CAD/README.md) · [Validation](06_Validation/README.md) · [Archive](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/main/Physical%20Test%20Suzhou/Archive)

**Start with C9-N8.** Check the two rods, then the T02 pin holes and both T03 guide pairs. Record each fit before continuing through the [numbered queue](#plate-sequence). The 22 projects cover eight test plates and fourteen build plates.

> [!IMPORTANT]
> The photographed U prototype uses **experimental PA12 springs** for unloaded fit trials. C10 specifies **four shaped NiTi springs per U module**. The PA12 experiment stays separate from the full print kit.

## R3 single-module test bench

[**Separate R3 kit and 3D views**](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/main/Physical%20Test%20Suzhou/Bench_R3) · [Trial plates and workbooks](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/main/Physical%20Test%20Suzhou/Bench_R3/ASRC_Bench_R3_Start.zip?raw=true) · [Illustrated assembly guide](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/main/Physical%20Test%20Suzhou/Bench_R3/05_Assembly_Guide/R3_Print_and_Assembly.pdf)

For an unloaded fit check of one U or M module, start with **BT01** from the PLA+ bench package. R3 uses its own numbering and checksums. **R3 H01** is a push-pull force gauge. **C10 H01** is an M2 × 8 countersunk screw. The bench uses the gauge's push direction for both bending axes and axial compression. P25 is an unloaded eye fitting only.

## Exploded views

Select a view to open the larger GIF. Each loop shows the assembled geometry, separates the parts and returns them to their CAD positions. Follow the [assembly procedure](03_Assembly/README.md) for the actual fitting order.

| U1 · Option B | M5 · Four guide stations |
|:---:|:---:|
| [![U1 disks and tabs separate to expose four NiTi leaves, four folded ribs and four rings](03_Assembly/Exploded_Views/U1_Exploded.gif)](03_Assembly/Exploded_Views/U1_Exploded.gif) | [![M5 end disks and folded blades move apart to reveal the rod, rings and guides](03_Assembly/Exploded_Views/M5_Exploded.gif)](03_Assembly/Exploded_Views/M5_Exploded.gif) |
| **PL04** · Blue end disks, teal ribs and purple rings. The four amber springs show the specified NiTi design. | **PL08N8 · PL09K5 · PL15 · PL10** · The N8 disks separate from the central rod. The pins travel with the K5 blades. |

| G1 · Outer station at −24 mm | G2 · Inner station at −12 mm |
|:---:|:---:|
| [![Outer D and E guide halves open around four pins with screws on the left and nuts on the right](03_Assembly/Exploded_Views/G1_Outer_Exploded.gif)](03_Assembly/Exploded_Views/G1_Outer_Exploded.gif) | [![Inner A and B guide halves separate to show the four pin seats and eight fastener pairs](03_Assembly/Exploded_Views/G2_Inner_Exploded.gif)](03_Assembly/Exploded_Views/G2_Inner_Exploded.gif) |
| **PL15-03 / 04** · D faces the base and E faces the head. The outer arms leave windows for tool access. | **PL15-01 / 02** · A faces the base and B faces the head. Each closed seat captures a pin end. |

The guide views isolate the two halves, **four H04 pins** and **eight H02/H03 screw and nut pairs**. The blades are hidden in these close-ups. G3 and G4 use the same inner and outer types. See [all eight station assignments](#station-allocation) for M5 and M6.

The display offsets are exaggerated for visibility. Actual tool access, pin retention and clearance through motion require separate checks. [View sources and part counts](03_Assembly/Exploded_Views/README.md)

## Plate sequence

[Exact file paths and hashes](Print_Queue.csv) · [All 178 object IDs](Part_Index.csv) · [Dimensions and holds](Dimensions.csv)

### Trial parts

**Eight projects, 42 test pieces, 85.41 g, 22 h 32 min 01 s.** Record [63 bench checks](01_Connection_Tests/Bench.csv). Stage codes T01–T08 describe a procedure. Project IDs stay on the bags. T05 uses two projects. T08 uses PL17 from the build queue once.

| Page | Stage | Project | Qty | Contents | g | h:mm:ss |
|---:|---|---|---:|---|---:|---:|
| 5 | T01 | [C9-N8](01_Connection_Tests/01_NiTi_Rod/C9-N8_Socket_Pair_2.30mm.3mf?raw=true) | 2 | Rod pair | 1.20 | 00:31:56 |
| 6 | T02 | [T02](01_Connection_Tests/02_M_Pin_K5/T02_K5_Pin_Fit.3mf?raw=true) | 2 | Pin witness and four-hole blade | 1.73 | 00:40:00 |
| 7 | T03 | [T03](01_Connection_Tests/03_Guide_Stations/T03_Guide_Pairs.3mf?raw=true) | 9 | Actual guide pairs, seats and root | 6.13 | 02:02:55 |
| 8 | T04 | [PL03](01_Connection_Tests/04_U_Leaf_Joint/PL03_U_Leaf_Fit.3mf?raw=true) | 4 | U leaf 02, two sockets and tabs | 2.72 | 00:55:23 |
| 9 | T05 | [JT01](01_Connection_Tests/05_Module_Assembly/JT01_U_Joints.3mf?raw=true) | 8 | U sections, rib and four ring slots | 15.24 | 04:03:12 |
| 10 | T05 | [JT02N8](01_Connection_Tests/05_Module_Assembly/JT02N8_Fixed_M_Joints.3mf?raw=true) | 9 | M sections, rib and rings | 20.90 | 05:30:22 |
| 11 | T06 | [JT03](01_Connection_Tests/06_Module_Interfaces/JT03_End_Faces.3mf?raw=true) | 2 | Base and head faces | 34.45 | 07:48:16 |
| 12 | T07 | [C7-T03](01_Connection_Tests/07_Stack_Seats/C7-T03_Stack.3mf?raw=true) | 6 | Three stack joints | 3.04 | 00:59:57 |

### Full queue

**Fourteen projects, 136 pieces, 289.06 g, 74 h 39 min 14 s.** The 12 body plates supply [116 installed prints](03_Assembly/Installed_116.csv), 18 per U and 22 per M. PL16 supplies 18 reusable tools. PL17 supplies two end-interface samples. All 22 projects together take an estimated **374.47 g and 97 h 11 min 15 s** before reprints, drying and handling.

| Page | Stage | Project | Qty | Contents | g | h:mm:ss |
|---:|---|---|---:|---|---:|---:|
| 15 | U1 | [PL04](02_Final_Print/U1/PL04_U1_Body.3mf?raw=true) | 18 | U1 complete printed set | 27.14 | 07:03:21 |
| 16 | U2 | [PL05](02_Final_Print/U2/PL05_U2_Body.3mf?raw=true) | 18 | U2 complete printed set | 27.14 | 07:03:13 |
| 17 | U3 | [PL06](02_Final_Print/U3/PL06_U3_Body.3mf?raw=true) | 18 | U3 complete printed set | 27.14 | 07:03:13 |
| 18 | U4 | [PL07](02_Final_Print/U4/PL07_U4_Anchor_A.3mf?raw=true) | 18 | U4 with B23 anchor | 28.40 | 07:29:50 |
| 19 | Tools | [PL16](02_Final_Print/Assembly_Tools/PL16_SVW_Assembly_Tools.3mf?raw=true) | 18 | Reusable S, W and V tools | 6.26 | 01:46:32 |
| 20 | M5 | [PL08N8](02_Final_Print/M5/PL08N8_M5_Disks_Rings_2.30mm.3mf?raw=true) | 6 | M5 disks and four rings | 23.09 | 05:54:13 |
| 21 | M5 | [PL09K5](02_Final_Print/M5/PL09K5_M5_Leaf_1.48mm.3mf?raw=true) | 8 | M5 four K5 and four plain B10 | 11.31 | 03:28:49 |
| 22 | M5 | [PL15](02_Final_Print/M5/PL15_M5_C7_G2_G1.3mf?raw=true) | 4 | M5 negative stations | 5.52 | 01:52:12 |
| 23 | M5 | [PL10](02_Final_Print/M5/PL10_M5_C7_G3_G4.3mf?raw=true) | 4 | M5 positive stations | 5.52 | 01:52:14 |
| 24 | M6 | [PL11N8](02_Final_Print/M6/PL11N8_M6_Disks_Rings_2.30mm.3mf?raw=true) | 6 | M6 disks and four rings | 23.31 | 05:52:54 |
| 25 | M6 | [PL12K5](02_Final_Print/M6/PL12K5_M6_Leaf_1.48mm.3mf?raw=true) | 8 | M6 four K5 and four plain B10 | 11.31 | 03:28:49 |
| 26 | M6 | [PL13](02_Final_Print/M6/PL13_M6_C7_G2_G1.3mf?raw=true) | 4 | M6 negative stations | 5.52 | 01:52:12 |
| 27 | M6 | [PL14](02_Final_Print/M6/PL14_M6_C7_G3_G4.3mf?raw=true) | 4 | M6 positive stations | 5.52 | 01:52:13 |
| 28 | Ends | [PL17](02_Final_Print/End_Plates/PL17_Ends_Fit_Only.3mf?raw=true) | 2 | End interfaces for T08 | 81.88 | 17:59:29 |

## Pin fit

1. Fit T02-01 from both sides, then all four holes on T02-02. Centre the 6 mm pin through a 3 mm eye. Check approximately 1.5 mm exposure per side. Do not force the pin.
2. Try T03-05/06 and 07/08 on the bare pin. Check both actual pairs, T03-01/02 and 03/04, at each of four pivots. Examine T03-09 for gaps and split roots.
3. Check 20 removals and 100 gentle unloaded swings at one inner and one outer pivot each. Log wear and play. Check tool access with PL16. Repeat the [32 pin checks](03_Assembly/Pins_32.csv) on the installed parts. Stop for wear, play, binding, splitting or pin escape.

## Rod fit

NT05 is a bare Ø1.80 × 96 mm NiTi rod. Use one per M module. Both N8 seats per module are Ø2.30 mm at the throat, 15 mm deep, with 66 mm between sleeves. Measure length and two perpendicular diameters at both ends and midspan. Check both rods from both sides on both C9-N8 coupons. Remove and refit 20 times per coupon. Try JT02N8-01/02 with M5-R and 03/04 with M6-R separately and as pairs with outer faces 96 mm apart. Repeat on PL08N8 and PL11N8. [Record measurements](03_Assembly/Rod_fit.csv). Reject binding, scoring, projection, forced bend or visible play. Keep axial retention J0985 on hold. No end fittings.

## Station allocation

Positive Z points toward the head. Seat A/D on the base side, rotate B/E about X to close. All eight stations keep the original guide geometry. Each assembled station takes four H04 and eight H02/H03 pairs.

| Station | Z, mm | Type | M5 | M6 | S paddles on PL16 |
|---|---:|---|---|---|---|
| G1 | −24 | D/E | PL15-03/04 | PL13-03/04 | 01–04 |
| G2 | −12 | A/B | PL15-01/02 | PL13-01/02 | 05–08 |
| G3 | +12 | A/B | PL10-01/02 | PL14-01/02 | 09–12 |
| G4 | +24 | D/E | PL10-03/04 | PL14-03/04 | 13–16 |

## Stock hardware

[Procurement quantities](04_Hardware/Stock.csv) · [300 locations including 58 holds](04_Hardware/Positions_300.csv) · [Test bags](04_Hardware/Test_bags.csv)

For the individual bodies use 32 H01 M2 × 8 countersunk screws, 64 H02 M2 × 6 socket heads, 96 H03 plain nuts and 32 H04 stainless pins. Each U uses four shaped NiTi leaves. Keep one spare NT02 for PL03. Two NT05 rods serve M5 and M6. Only two H05 M2 × 10 screws are for gauging. D01, D02 and D03 are held. Do not press a 2 mm dowel into a 1.90 mm pilot.

## Bambu Studio

Open each 3MF as a project. Preserve the 180 × 180 mm layout and the D/E bed rotation. Studio 2.8.2.61, A1 mini 0.4 mm, plain eSUN PA12, textured PEI, 280 °C nozzle, 80 °C bed, 0.20 mm first layer, 0.10 mm subsequent layers, three Arachne walls, 100% fill, no supports or extra XY hole correction. PA is outside the recommended A1 mini material range. Respect equipment warnings. Dry the filament per supplier guidance and repeat fit checks after any process change.

Only the four N8 projects carry C105, with 0.44 mm first-layer width, 1.05 first-layer flow and 10/12 mm/s outline/infill. The other 18 carry C6 with 0.40 mm, 1.00 and 15/15 mm/s. [Presets](02_Final_Print/Presets/) are trial references. Stop for missing tracks, curling, peeling or an obstructed opening. No machine code is supplied.

## Release boundary

[988 connection checks](03_Assembly/Connections_988.csv) include **142 holds**. Record observations in a copy of the register. The print sizes are fixed for this round. Physical fit, strength, retention, final torque, cable terminations, powered motion, 500 g use and tank work are unqualified. Keep parts supported and unbonded.

[PA12 spring experiment for the U bench prototype](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/main/Physical%20Test%20Suzhou/Experimental/PA12_Leaf_Bench_Only) · [Installation guide](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/main/docs/installation_guide.md#revision-b-split-body-build) · [Archived releases](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/main/Physical%20Test%20Suzhou/Archive)
