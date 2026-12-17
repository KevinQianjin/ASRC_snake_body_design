# R3 · Lightweight three-axis test bench

For fitting **one C10 module at a time**. Reuse one carriage, one bidirectional force gauge and one displacement indicator. Change the mounting orientation for X, Y or Z. The bench has its own PLA+ print projects and hardware IDs. The C10 module kit remains separate.

[**Start with the three trial plates**](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/main/Physical%20Test%20Suzhou/Bench_R3/ASRC_Bench_R3_Start.zip?raw=true) · [Full R3 download](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/main/Physical%20Test%20Suzhou/Bench_R3/ASRC_Bench_R3.zip?raw=true) · [22-page illustrated guide](05_Assembly_Guide/R3_Print_and_Assembly.pdf) · [Interactive 3D viewer](05_Assembly_Guide/R3_Interactive.html?raw=true)

| X and Y · Lateral bending | Z · Axial compression |
|:---:|:---:|
| [![Upright specimen with the gauge on the right and indicator on the left](05_Assembly_Guide/Bench_XY.jpg)](03_CAD/Assembly/Lateral.step) | [![Horizontal specimen with the ball tip centred on the axial cap](05_Assembly_Guide/Bench_Z.jpg)](03_CAD/Assembly/Axial.step) |
| Mount P02 flat. Align the ball tip with P04. Lift and turn P03 by 90° between directions. | Turn P02 upright using the BP12 braces. Align the tip with the centre of P05 and read travel at the side ear. |

> [!IMPORTANT]
> **Current release covers printing and unloaded fitting only.** H01 measures both push and pull. All three intended configurations use its push direction directly. P25 is an optional eye for checking fit with the gauge retracted. No tensile retention, working load, safety factor or physical stiffness has been established. The U prototype with PA12 leaves is an experimental specimen. Record it separately from the specified NiTi version.

## Start small

1. **Print [BT01](01_Connection_Tests/BT01_A1mini_PLAplus.3mf?raw=true) first** on an A1 mini with a 0.4 mm nozzle and unfilled eSUN PLA+. Estimated 28.88 g and 1 h 20 min. Try both disk faces in the three test rings, check the fasteners and fit the P31 nut carrier. Choose the smallest ring that seats flat and releases by hand without binding or obvious play.
2. **Measure before ordering the frame.** Use the [shopping list and print calculator](04_Hardware/R3_Shopping_and_Print.xlsx?raw=true), especially the *Instrument fit* sheet. H01 here means the bidirectional gauge. The nominal 50 N range and 0.01 N display step describe an example instrument. Confirm the real dimensions, ball reach, case clearance and calibration in both directions. H02 uses a fixed Ø8 mm stem. See guide page 2.
3. **Finish [BT02 and BT03](01_Connection_Tests/)** with the actual hardware. Log C01–C07 in a copy of the [measurement workbook](07_Physical_Test/R3_Measurements.xlsx?raw=true). Retain P01, both P14 straps, P20, P21, P24 and P31. Stop if a joint binds, a fastener bottoms out or the spindle sticks.
4. **Select the remaining plates** in the workbook. Match one BR rim pair and the BS shims to the hardware. Check the selected quantities in *Print calculator*. Use the [plate queue](Print_Queue.csv) and [part index](Part_Index.csv) to locate each numbered item. Open each 3MF as a project, retain its orientation, reslice and inspect the bridges and first layer.
5. **Practise with the [BP10 dummy](03_CAD/Assembly/Witness.step)** before fitting a module. See pages 8–16 for the assembly order and [page 20 for the P02 bolt patterns](05_Assembly_Guide/P02_Changeover.png). Retract the contacts before changing axes. Download the viewer and open the HTML file locally to inspect the configurations and fittings.

## Printing estimates

| Queue | Plates | Pieces | PLA+ | Slicer time |
|---|---:|---:|---:|---:|
| Interface checks · BT01–03 | 3 | 14 | 120.76 g | 5 h 03 min |
| X and Y · trials, BP01–10, BR02, BS01 and BS03 | 16 | 42 | 1,000.48 g | 36 h 09 min |
| **X, Y and Z** · add BP11 and BP12 | **18** | **45** | **1,160.36 g** | **41 h 39 min** |
| R2 reference queue | 21 | 58 | 1,617.85 g | 60 h 43 min |

Rows are cumulative alternatives. The nominal three-axis queue saves **457.49 g (28.3%) and 19 h 03 min 32 s (31.4%)** compared with the R2 queue. R2 included duplicates and the full spacer and eye set. Design, settings, packing and selection all contribute. R3 with all shims, the dry-fit eye and one rim size totals 1,202.16 g. The 24 available projects include alternatives. Estimates exclude retries and handling. [Exact queue comparison](06_Validation/Comparison.csv)

## What has been checked

- **Files** · 39 individual solids, three assembly STEP files and 24 saved Bambu Studio 2.8.2.61 projects. Recorded slices used no supports. [Source and geometry](03_CAD/) · [Slice checks](06_Validation/Toolpaths.csv)
- **Fit** · 57 rigid cases and 6,978 tested pairs produced no flagged overlaps above 0.0001 mm³. Straight tool access remained obstructed in 24 of 64 cases. The P31 side approach had about 0.147 mm minimum carrier clearance in CAD. Check the actual printed fit and remove the carrier. [Limits and checks](06_Validation/README.md)
- **Measurement** · The indicator mast model predicts 0.02182 mm movement at a hypothetical 0.5 N. The P13 fork result changed 24.1% with mesh refinement. Establish real compliance against an independent rigid reference before interpreting displacement. The printed dummy is for alignment only. [Component study](06_Validation/FE/Ratios.csv)

For an untouched full folder, run `python 06_Validation/verify.py` from its root. [Kit checksums](SHA256SUMS.txt) · [Download checksums](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/main/Physical%20Test%20Suzhou/Bench_R3/Downloads.sha256) · [C10 module kit](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/main/Physical%20Test%20Suzhou) · [Copyright](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/main/LICENSE)
