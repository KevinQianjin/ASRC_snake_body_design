# Physical Test Suzhou — archived print queues

**Superseded.** Use the [current six-module print kit](../../README.md) for new jobs. This snapshot preserves the earlier separate choices and two-station trials.

**14 December 2026 · Latest bench trials**

[Download M5 C6 and PA12](Downloads/ASRC_C6_PA12.zip?raw=true) · [Five-page guide](C6_PA12_Guide.pdf) · [Hardware order](05_Records/Face_hardware/README.md) · [Bambu presets only](Downloads/PA12_Presets.zip?raw=true) · [Screenshots and projects](08_PA12/README.md)

For the [new two-piece M5 guides](07_M5_C6/README.md), keep P06 and four plain B10 blades. Skip the old B11, P07 and P11. Use **C01 → one of C02 or C03** after a hand-fit check. If all four B10s are missing, add C10. C01-07 through C01-14 are [temporary spacers](07_M5_C6/Views/S_paddle.png). Remove all eight before closing. For C6 do not use the old 0.60 mm pin test as an acceptance criterion. The standard pins are Ø1 × 6 mm. [Assembly and checks](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/183506aa32fb3117a19a5eb0e6602a9d739db0f6/docs/installation_guide.md#m5-c6-inner-guides)

For U1, P04 and T01/T08 remain separate choices. The stack screws have an independent [M-disk seating warning](05_Records/Face_hardware/README.md#defer-the-seven-stack-joints). Do not extrapolate bench results to a loaded robot.

## Revision B baseline

**13 December 2026 · Original U1–U4 and M5–M6 queues.** The downloads, offline selector, counts and P07 instructions below preserve the earlier M5. Apply the C6 substitution above when building the newer guides.

Extract the complete folder. Open [00_START_HERE.html](00_START_HERE.html) in a browser and choose **A** or **B** for U1. Select a plate for its exact file, part numbers and installation notes. The offline viewer rotates and separates the six bodies. It uses simplified display meshes. Use the numbered 3MF or matching STL for printing.

[Quick start](00_READ_FIRST_TC.txt) · [19-page plate guide](ASRC_B_Print_Guide_TC.pdf) · [U1 decision chart and sections](00_U1_Guide_TC.pdf) · [Excel parts list](ASRC_B_Print_List_TC.xlsx) · [Bag labels](ASRC_B_Bag_Labels_TC.pdf) · [First-fit measurements](05_Records/First_fit_EN.csv)

## Downloads

**[Download the six-module baseline, both options and the original offline viewer](Downloads/ASRC_B_All_Print.zip?raw=true)** · [Start with P01 and P02](Downloads/ASRC_B_Start_P01_P02.zip?raw=true) · [CAD and source snapshot](Downloads/ASRC_B_CAD_Models.zip?raw=true)

For a smaller transfer choose [A plates only](Downloads/ASRC_Queue_A.zip?raw=true) or [B plates only](Downloads/ASRC_Queue_B.zip?raw=true). Each of these includes the three workshop PDFs, workbook and applicable queue. Open the full archive for replacement STLs, interactive views and engineering records.

[Installation guide](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/183506aa32fb3117a19a5eb0e6602a9d739db0f6/docs/installation_guide.md#revision-b-split-body-build) · [Source and verification](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/183506aa32fb3117a19a5eb0e6602a9d739db0f6/cad/lanes_u4m2/split_B/README.md) · [Earlier studies kept separate](Archive/Previous_trials/README.md)

## Choose one U1 build

| U1 choice | Six bodies | Add P10 | Extra fit samples | Total including samples and P10 |
|---|---:|---:|---:|---:|
| [A · Standard spring pockets](05_Records/Queue_A_EN.csv) | 68 | 2 | 8 on P01 | 78 pieces on 10 plates |
| [B · Printed retainers and stock M2 hardware](05_Records/Queue_B_EN.csv) | 76 | 2 | 8 on P01 and 4 on T01 | 90 pieces on 11 plates |

Start with **P01 → P02**. Retain the first successful U2. For **A**, dry-fit P04 and qualify the adhesive separately. For **B**, fit one spring on T01 and then build all four on T08. **T08 replaces P04.** Keep the two B19 disks together. T01 uses the four-piece file with M2 in its name. The old two-piece T01, T02 and single-leaf T03 are outside both queues. U2, U3, U4, M5 and M6 keep their existing geometry.

Both routes continue with **P03 → P05 → P06 + P07 → P08 + P09 → P10**. The base-to-head order is U1, U2, U3, U4, M5, M6. The fittings on P10 can wait until all six bodies fit.

## Plate sequence

Each 3MF already contains all copies for that plate. Its object IDs match the [124-position index](05_Records/Plate_index_EN.csv), [replacement STL list](05_Records/catalog.csv), bag labels and plate maps. For example, P07-01 is the [B11 pin-seat blade](02_STL/B11_M5_pin_rib.stl) at −22.5° on M5. Use a single STL only for a replacement or a fresh layout.

| Plate · one copy | Printed pieces | Identification and check | Map |
|---|---:|---|---|
| [P01 · samples](01_Plates/P01_Fit_U_M_8.3mf?raw=true) | 8 | 01–03 U, 04–06 M, 07 rod, 08 rope. Inspect both pin waists on 05. | [03](Figures/P01_Map_TC.png) |
| [P02 · U2](01_Plates/P02_U2_10.3mf?raw=true) | 10 | Trial B01 and B02 with four B04 blades and four B05 rings. Check the 96 mm span. | [04](Figures/P02_Map_TC.png) |
| [P04 · U1 A](01_Plates/P04_U1_10.3mf?raw=true) | 10 | Through pockets at the base, blind at the head. Use only for A. | [06](Figures/P04_Map_TC.png) |
| [T01 · U1 B sample](03_Trials/Plates/T01_U1_M2_Fit_4.3mf?raw=true) | 4 | B21, B22 and two B20 tabs. Trial Leaf 02 before committing to T08. | [14](Figures/T01_Map_TC.png) |
| [T08 · U1 B](03_Trials/Plates/T08_U1_M2_Four_18.3mf?raw=true) | 18 | Two B19, four B04, four B05 and eight B20. Fit four leaves before closing. | [15](Figures/T08_Map_TC.png) |
| [P03 · U3](01_Plates/P03_U3_10.3mf?raw=true) | 10 | Separate copy of U2. Mark the left blade tips as proximal before lifting them. | [05](Figures/P03_Map_TC.png) |
| [P05 · U4](01_Plates/P05_U4_10.3mf?raw=true) | 10 | B03 at the head end carries the A anchors. Check all returns. | [07](Figures/P05_Map_TC.png) |
| [P06 · M5](01_Plates/P06_M5_End_Ring_6.3mf?raw=true) | 6 | B06, B07 with B anchors and four B12 rings. | [08](Figures/P06_Map_TC.png) |
| [P07 · M5](01_Plates/P07_M5_Ribs_8.3mf?raw=true) | 8 | Alternate B11 positions 01–04 with plain B10 positions 05–08. | [09](Figures/P07_Map_TC.png) |
| [P08 · M6](01_Plates/P08_M6_End_Ring_6.3mf?raw=true) | 6 | B08, B09 with C anchors and four B12 rings. | [10](Figures/P08_Map_TC.png) |
| [P09 · M6](01_Plates/P09_M6_Ribs_8.3mf?raw=true) | 8 | Eight plain B10 blades. Place them 45° apart. | [11](Figures/P09_Map_TC.png) |
| [P10 · interfaces](01_Plates/P10_Base_Head_2.3mf?raw=true) | 2 | Base and head interfaces. Check mating faces after dry assembly. | [12](Figures/P10_Map_TC.png) |

**Hold 54 pieces.** [P11](Figures/P11_Map_TC.png) has 24 M5 parts with adhesion and loose-extrusion warnings. [H01–H06](04_HOLD/) contain six guide frames and 24 caps with unresolved installation paths. Each cap file includes four caps. Neither queue includes these pieces. The nominal front including those holds but excluding samples totals 124 for A and 132 for B. The 124 indexed plate positions count both U1 alternatives, samples and P11 together, excluding the unplated H groups.

## Before printing

1. In Bambu Studio select the actual A1 mini, installed nozzle, plate and compatible filament. Select millimetres, 100% scale and independent objects. Retain positions and names on the nominal 180 × 180 mm bed. No printer profile or G-code is supplied.
2. Keep blades flat, ring slots and disk sockets up, and B20 hex pockets up. Inspect first-layer contact, openings, anchor grooves, countersinks and bridges layer by layer. Re-slice after any change. Use PLA or PETG for fit rehearsal and qualify the intended PA12 process separately.
3. On P01, check both shoulders and ring slots by hand. Gauge the Ø1.85 mm rod passage against Ø1.80 stock and both Ø0.64 mm waists against Ø0.60 pins. Inspect all three Ø2.5 mm throats with Ø2 mm line. Stop on binding, bowing, sharp edges, whitening or cracks.
4. With both disks off, fixture the four rings in order. Slots face base, head, base, head. Fit opposing blades radially, fit the proximal disk and remove the spacing fixture before final closure. Follow pages 16–17 for angles and exact ring locations. Measure the outside span at four azimuths against 96 mm and check every shoulder for lift.

## U1 stock hardware and installation

[Decision chart](Figures/U1_Flow_TC.png) · [A and B compared](Figures/U1_Options_TC.png) · [Tab sections](Figures/U1_Sections_TC.png) · [Assembly sequence](Figures/U1_Assembly_TC.png)

- Each U body uses four [94 mm shaped NiTi springs](06_CAD/NiTi/README.md), giving 16 installed leaves. Reserve one more Leaf 02 if keeping T01 assembled. The two M bodies each use a separate Ø1.80 × 96 mm NiTi rod. Keep the original 21, 24 and 28 mm lanes with four Ø2 mm ropes per set. No backbone end ferrule is added.
- **A** uses the existing spring pockets. Keep them dry until material preparation, bond and pull-out tests qualify the intended process.
- **B** uses two sets for T01 and eight for T08. Each set consists of one M2 × 8 mm 90° countersunk screw, length including the head, and one M2 hex nut. Both use 0.4 mm pitch. Check the 3.8 mm model head diameter, 4 mm nut flats and 1.6 mm nut height on actual stock. No custom spring keys, shoes or drilled leaves are required. The other joints and M guide hardware remain separate.
- Check T01 in a 96 mm jig. On T08 put the four leaves into the first B19 before bringing the second B19 onto them. Blind seats face inward. The two floors are nominally 94 mm apart with zero length reserve. Stop on spring bow, lifted ribs or any need to pull the faces together with screws.
- Put a nut in each hex recess. With the tongue pointing outward, present each tab through the gap between paired leaves, move sideways above its pad and seat it between the rails. Insert the screw from the outside of the disk. Positions 11–14 serve proximal leaves 01–04 and 15–18 the corresponding distal ends. Check positive head recess, thread engagement, release, no nut spin and no damage. The modeled head recess is 0.30 mm and shoulder play 0.20 mm. Both are nominal. Do not tighten away the play. No torque has been qualified.
- **Install all eight tabs before threading any line.** Trial the 12 lines after assembly, then remove them before removing tabs. Keep both end faces clear of the base and adjacent body during installation.

## Evidence and limits

- [Base fit](05_Records/fit.json) retains the original U, U4, M5, M6 and historical J screens. [T01](05_Records/M2/T01_screen.json) and [T08](05_Records/M2/screen.json) use a 0.0001 mm³ overlap threshold. On T08, 703 static pairs, 456 line pairs, 42 leaf-feed checks, 340 disk-approach checks and 2,272 pre-thread hardware checks stayed below it. **80 of 768** comparisons conflicted when trying to fit retainers after threading. The added mass estimate is 4.49 g per U1 versus P04, using idealized fastener envelopes. Threads, tolerances, fingers, fixture access and tightening remain untested.
- [Generic preflight](05_Records/slice.json) and [M2 settings and results](05_Records/M2/slicing.json) cover PrusaSlicer 2.9.2, 0.4 mm nozzle, 0.20 mm first layer, 0.10 mm subsequent layers, three perimeters and 100% fill. All 124 positions showed first-layer extrusion. P11 alone flagged instability in the no-support check. Estimated deposition for the six bodies is 166.04 cm³ for A and 167.70 cm³ for B. The actual printer can give different results.
- [Assembly coordinates](05_Records/assembly.json) · [Plate coordinates](05_Records/beds.json) · [STL manifest](05_Records/parts.json) · [STEP comparison](05_Records/step_check.json) · [M2 and NiTi comparisons](05_Records/M2/step_check.json) · [Reference solids](06_CAD/STEP_reference/) · [Assembled and exploded models](06_CAD/Models/). U1 A, U2 and U3 share the standard U STEP geometry. Each has its own GLB with the correct plate IDs. T08 includes metal references in the GLB. STEP and viewer data are for reference. Print from the STL or matching 3MF.
- The base split geometry comes from [6e7d149](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/6e7d14946eca6aa9f3e50d229d098fb4f2687d2e). The U1 update starts from [e295892](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/e2958920cf932c1bb19d943811151b6300e4ca56). [File checksums](SHA256SUMS.txt) exclude the manifest itself.

**Unloaded bench trials only.** The P01 print issue motivated the C6 trial. Guide installation, permanent bonding, strength, fatigue, 500 g payload and powered motion remain unqualified.
