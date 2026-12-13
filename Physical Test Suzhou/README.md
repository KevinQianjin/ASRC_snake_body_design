# Physical Test Suzhou

**Revision B · 13 December 2026 · U4+M2 unloaded bench build**

Start with [P01, eight fit samples](01_Plates/P01_Fit_U_M_8.3mf?raw=true). If the joints seat without force and the rod and rope passages are open, dry-fit [P02, one complete U2](01_Plates/P02_U2_10.3mf?raw=true). Measure before committing material to the remaining modules.

[Assembly instructions](../docs/installation_guide.md#revision-b-split-body-build) · [Find a part by plate and position](05_Records/Plate_index_EN.csv) · [Record first measurements](05_Records/First_fit_EN.csv) · [CAD source and checks](../cad/lanes_u4m2/split_B/README.md)

## Downloads

| File | Use |
|---|---|
| [Start with P01 and P02 · 6.2 MB](Downloads/ASRC_B_Start_P01_P02.zip?raw=true) | First two plates, matching STLs, illustrated guide, workbook and labels. The guide and workbook index all plates. |
| [All print files · 39.0 MB](Downloads/ASRC_B_All_Print.zip?raw=true) | 43 STL files, 18 geometry-only 3MF builds, records and original bench references. Includes the starter geometry. |
| [CAD models · 22.9 MB](Downloads/ASRC_B_CAD_Models.zip?raw=true) | 12 nominal part STEP solids, four STEP assemblies, 10 GLB views, B01–B18 print meshes, source and checks. |
| [Illustrated guide](ASRC_B_Print_Guide_TC.pdf) · [Excel list](ASRC_B_Print_List_TC.xlsx?raw=true) · [Cut-out bag labels](ASRC_B_Bag_Labels_TC.pdf) | Original Traditional Chinese shop documents. Guide page 2 links to every numbered plate. Ring orientation is on pages 21–22. |
| [P01 fit map](Figures/P01_Map_TC.png) · [P07 blade map](Figures/P07_Map_TC.png) | The printed position numbers correspond to the last two digits of each object name. |

Use one 3MF per plate or the equivalent individual STLs. A plate file already includes the specified copies. In Bambu Studio, select the actual A1 mini, nozzle and material, keep 100% scale in mm, and inspect the sliced layers. Use a compatible filament for fit rehearsal. Qualify the PA12 process separately.

## Plate sequence

| Plate | Printed pieces | How to identify them |
|---|---:|---|
| [P01](01_Plates/P01_Fit_U_M_8.3mf?raw=true) | 8 | 01–03 U joint, 04–06 M joint, 07 rod gauge, 08 rope gauge. All are test pieces. |
| [P02 U2](01_Plates/P02_U2_10.3mf?raw=true) · [P03 U3](01_Plates/P03_U3_10.3mf?raw=true) · [P04 U1](01_Plates/P04_U1_10.3mf?raw=true) | 10 each | 01 proximal, 02 distal, 03–06 folded blades, 07–10 four-slot rings. Mark the left tip of each flat blade as proximal before removal. |
| [P05 U4](01_Plates/P05_U4_10.3mf?raw=true) | 10 | Position 02 uses the B03 distal disk with the A returns. |
| [P06 M5 ends](01_Plates/P06_M5_End_Ring_6.3mf?raw=true) · [P07 M5 blades](01_Plates/P07_M5_Ribs_8.3mf?raw=true) | 6 + 8 | P07-01–04 have pin seats. Alternate them with P07-05–08, the plain blades. |
| [P08 M6 ends](01_Plates/P08_M6_End_Ring_6.3mf?raw=true) · [P09 M6 blades](01_Plates/P09_M6_Ribs_8.3mf?raw=true) | 6 + 8 | Use the C-anchor distal disk and eight plain blades. |
| [P10](01_Plates/P10_Base_Head_2.3mf?raw=true) | 2 | Base interface and head adapter. |
| [P11](01_Plates/P11_M5_Micro_24.3mf?raw=true) | 24 | Hold the full batch. The slicing screen flagged loose extrusions and low adhesion. |
| [T01–T07](03_Trials/Plates/) | 24 trial pieces | T03 replaces P04 only for the Leaf 02 trial. T05 and T07 are one-piece controls. T01–T05 and T07 have stability warnings. |
| [H01–H06](04_HOLD/) | 30 on hold | Six fixed guide frames and 24 caps. There is no print plate for these groups. Each caps file already contains four caps. |

**Count once.** The 68 body pieces on P02–P09 replace six one-piece prints. Adding two adapters, 24 small M5 parts and 30 held guide pieces gives 124 nominal printed pieces. The eight P01 samples and 24 T-series pieces are extra. The 126 positions in the plate index are the 94 assigned assembly pieces plus 32 test pieces. Hardware, NiTi, line and adhesive are separate.

For example, `P07-01` identifies the first position on [P07](01_Plates/P07_M5_Ribs_8.3mf?raw=true). The corresponding [B11 part](02_STL/B11_M5_pin_rib.stl) has two relieved pin seats and goes at −22.5° in M5. Bag it by its position. The ID is in the file and on the paper label, so the contact faces remain unmarked.

## What changed

| U2 | U4 | M5 | M6 |
|:---:|:---:|:---:|:---:|
| <img width="148" src="Figures/U2_exploded.png" alt="U2 split disks, four blades and rings"> | <img width="148" src="Figures/U4_exploded.png" alt="U4 with A anchor end"> | <img width="148" src="Figures/M5_exploded.png" alt="M5 pin-seat blades in purple"> | <img width="148" src="Figures/M6_exploded.png" alt="M6 with plain blades"> |
| [Standard U STEP](06_CAD/STEP_reference/U_B_Assembly.step?raw=true) | [U4 STEP](06_CAD/STEP_reference/U4_B_Assembly.step?raw=true) | [M5 STEP](06_CAD/STEP_reference/M5_B_Assembly.step?raw=true) | [M6 STEP](06_CAD/STEP_reference/M6_B_Assembly.step?raw=true) |

The 12 mm feet give two 2.2 × 3 mm shoulders at each end. Combined nominal bearing area increased from 3.3 to 13.2 mm² per joint. A 0.4 mm raised land keeps 2 mm beneath each socket. Strength, print tolerances and fatigue require physical testing.

- **Straight geometry.** Each exported split part was closed and connected. Sampled insertions at 17 offsets cleared the 0.0001 mm³ overlap criterion. Existing guide parts were checked at installed locations. Access to get them there remains open. [Fit results](05_Records/fit.json) · [Assembly positions](05_Records/assembly.json)
- **Generic slicing.** All 126 locations had first-layer extrusion. P02–P09 total about 166.04 cm³ of deposition in the PrusaSlicer 2.9.2 screen. The rod bore and pin waist may print too tight. Gauge P01-07 and P01-05 before forcing any hardware. [Slice results](05_Records/slice.json) · [Plate coordinates](05_Records/beds.json)
- **Bench status.** No Suzhou measurements are claimed. Verify dry fit, guide access and coupon strength before permanent bonding. Revise mass and stiffness, then repeat the motion and clearance checks before applying load. The earlier 500 g simulation does not qualify this split assembly.

## Files and traceability

[Main plates](01_Plates/) · [Individual parts](02_STL/) · [Trials](03_Trials/) · [Held guides](04_HOLD/) · [Records](05_Records/) · [STEP references](06_CAD/STEP_reference/) · [Assembled and exploded GLBs](06_CAD/Models/)

The print masters are the STL and 3MF files. The reference STEP solids use nominal curves and differ from the faceted masters by at most 0.060 mm in overall dimensions. See the [STEP comparison](05_Records/step_check.json). The standard U assembly represents U1–U3, with a separate GLB for the optional U1 Leaf 02 trial.

The source geometry is pinned to [6e7d149](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/6e7d14946eca6aa9f3e50d229d098fb4f2687d2e). [SHA-256 checksums](SHA256SUMS.txt) cover the files in this folder except the checksum list itself. Each downloadable archive also carries its own manifest.
