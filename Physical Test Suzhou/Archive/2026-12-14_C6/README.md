> **Archived C6 queue.** Use the [active C7 print kit](../../README.md) for new work. This record preserves the earlier dimensions and evidence.

# Physical Test Suzhou

**14 December 2026 · U1–U4 option B and all eight M5/M6 C6 stations**

[**Download the complete print kit**](ASRC_B_C6_Print.zip?raw=true) · [**Open the nine-page print guide**](Print_Guide.pdf) · [Assembly sequence](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/611b5bbf99ad6e473d40215ebf3887fc5991fbd6/docs/installation_guide.md#revision-b-split-body-build) · [Hardware](#stock-hardware)

Print **C01, C04 and T01** first. Stop for a physical fit check. These three projects use an estimated 14.94 g and 4 h 42 min. Keep the sound C01 and C04 halves for M5. Each project contains one complete layout. Use the run numbers below to distinguish repeated copies.

This queue builds **six independent, unloaded test modules**. It uses 14 runs of nine layouts, 116 installed polymer parts and 25 trial or tool pieces. Bambu Studio estimates 209.35 g and 57 h 12 min 50 s for K02, before retries, drying or handling. No stack adapters, glue, power or 500 g loading in this trial.

## Plate sequence

| Run | Project | Pieces per run | Destination |
|---|---|---:|---|
| 01 | [C01_Inner_trial.3mf](Projects/01_Test/C01_Inner_trial.3mf?raw=true) | 14 | A/B, three gauges, W and eight S. Save A/B for M5 −12. |
| 02 | [C04_Outer_trial.3mf](Projects/01_Test/C04_Outer_trial.3mf?raw=true) | 11 | D/E, V and eight S. Save D/E for M5 −24. |
| 03 | [T01_U_leaf_trial.3mf](Projects/01_Test/T01_U_leaf_trial.3mf?raw=true) | 4 | Trial one formed Leaf 02 with two stock M2 retainers. |
| 04, 05, 06 | [T08_U1_U2_U3.3mf](Projects/02_Build/T08_U1_U2_U3.3mf?raw=true) | 18 | U1 first. After a successful fit, repeat once for U2 and once for U3. |
| 07 | [T09_U4_anchor_A.3mf](Projects/02_Build/T09_U4_anchor_A.3mf?raw=true) | 18 | U4 keeps B19 at the base and uses B23 at the head for the A returns. |
| 08 | [P06_M5_disks_rings.3mf](Projects/02_Build/P06_M5_disks_rings.3mf?raw=true) | 6 | M5 disks B06 / B07 and four B12 rings. |
| 09 | [K02_M_blades_118.3mf](Projects/02_Build/K02_M_blades_118.3mf?raw=true) | 8 | Four K2 blades plus four plain B10s for M5. |
| 10 | [C05_Inner_outer_pair.3mf](Projects/02_Build/C05_Inner_outer_pair.3mf?raw=true) | 4 | Two remaining M5 stations. Complete M5 before M6. |
| 11 | [P08_M6_disks_rings.3mf](Projects/02_Build/P08_M6_disks_rings.3mf?raw=true) | 6 | M6 disks B08 / B09 and four B12 rings. |
| 12 | [K02_M_blades_118.3mf](Projects/02_Build/K02_M_blades_118.3mf?raw=true) | 8 | Four K2 blades plus four plain B10s for M6. |
| 13, 14 | [C05_Inner_outer_pair.3mf](Projects/02_Build/C05_Inner_outer_pair.3mf?raw=true) | 4 | Two copies for the four M6 stations. |

**One bore size per build.** First fit a measured smooth Ø1 × 6 mm pin through Q2 (C01-04, nominal Ø1.18 mm). Verify both A/B and D/E with ten gentle reversals each. If Q2 binds and Q3 (C01-05, Ø1.24 mm) passes both, substitute [K03_M_blades_124.3mf](Projects/03_Only_if_Q3/K03_M_blades_124.3mf?raw=true) for runs 09 and 12. Each K03 includes its four B10s. If Q2 is loose, enlargement will make the problem worse. Q1 is a tight control. Stop on splitting, whitening, delamination, binding, play or pin escape. Recheck all 32 installed bores.

[14-run checklist](Reference/Lists/Plate_runs.csv) · [141 object IDs, filenames and locations](Reference/Lists/Part_index.csv) · [32-pin inspection sheet](Reference/Lists/Pin_fit.csv) · [Individual spare STLs](Reference/STL/)

## Station allocation

Z is local to each M module in mm, positive toward the head. One A/B pair occupies an inner station. One D/E pair occupies an outer station. A and D go on the base side of the seam. The eight large D/E windows give access to the inner screws. Place the outer screws in the smaller fastener bores.

| Module | −24 mm · D/E | −12 mm · A/B | +12 mm · A/B | +24 mm · D/E | Rope rows |
|---|---|---|---|---|---|
| M5 | 02/C04-01–02 | 01/C01-01–02 | 10/C05-01–02 | 10/C05-03–04 | B at 24, C at 28 |
| M6 | 13/C05-03–04 | 13/C05-01–02 | 14/C05-01–02 | 14/C05-03–04 | C at 28 only |

Keep each cage removable. Use all 16 temporary S paddles for one M body, remove and count them, then reuse them on the second. Fit the four pins per blade before inserting the blade. The V tool reaches both stations. Install the disks after accessing the fasteners. See [ring coordinates](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/611b5bbf99ad6e473d40215ebf3887fc5991fbd6/docs/installation_guide.md#locate-the-rings-and-blades) and [assembly and removal](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/611b5bbf99ad6e473d40215ebf3887fc5991fbd6/docs/installation_guide.md#four-stations-on-each-m-body).

## Stock hardware

Counts cover six independent modules. Reuse undamaged trial hardware. Buy quantities include spares. All M2 threads have 0.4 mm pitch. Gauge real stock before assembly.

| Component | Per U | Per M | Total | Buy | Verify |
|---|---:|---:|---:|---:|---|
| M2 × 8 flat countersunk screw | 8 | 0 | 32 | 40 | 90°, head Ø3.8 mm. Length includes head. |
| M2 × 6 socket head cap screw | 0 | 32 | 64 | 80 | Head Ø3.8 × 2 mm, 1.5 mm hex. Length below head. |
| Plain M2 hex nut | 8 | 32 | 96 | 120 | 4 mm across flats, 1.6 mm thick. |
| Ø1 × 6 mm headless solid smooth pin | 0 | 16 | 32 | 40 | 304 stainless, check end chamfers and both diameters. |

T01 uses two countersunk sets. Trial each guide with two cap screw sets and one pin. No custom turned pins, shoes or small screws are required. The [formed 94 mm NiTi leaves](Reference/NiTi/README.md) remain separate metal parts, one set 01–04 per U, 16 total. Add one spare 02 if keeping T01 assembled. Use a separate straight Ø1.80 × 96 mm NiTi rod per M without an end ferrule. Gauge 12 straight Ø2 mm passages in U, eight in M5 and four in M6. No assembly torque or locking method has been qualified.

## Bambu Studio

Open the 3MF **as a project** in Bambu Studio 2.8.2.61. Keep its orientation, positions and 100% scale. Slice locally, inspect the first layer, perimeters, pin holes, overhead bridges and troughs. Label every bag with run and ID before lifting parts. The [two preset backups](Reference/Presets/) are already embedded in the projects. No machine code is included.

**Bambu Lab does not recommend PA on the A1 mini.** The trial settings assume white unfilled eSUN PA12, 1.75 mm, stock 0.4 mm stainless nozzle, 280 °C nozzle and 80 °C textured PEI. The first layer is 0.20 mm, then 0.10 mm. Three Arachne walls, 0.40 mm nominal width, 100% rectilinear infill, 15% overlap, 3 mm³/s volume limit, 15 / 25 / 35 mm/s first / outer / inner speeds, 0–15% cooling and no support or brim. Flow ratio 1.00 is uncalibrated. Follow drying and ventilation guidance and respect compatibility warnings. Use compatible equipment if a chamber or hotter bed is required.

## Evidence and limits

- **U4 needs a different motion.** Keep the A channels on B23. Approach 4.10 mm inward from the pad. The ordinary approach had eight conflicts. With the larger offset, none exceeded 0.0001 mm³ in 1,852 comparisons. Installing these tabs after the lines produced 24 conflicts. [U checks](Reference/Checks/U_checks.json)
- **M5 and M6 straight dry fit.** Each size had 6,105 M5 and 5,671 M6 static pair checks without a detected overlap above 0.0001 mm³. The common K2 insertion and tooling sequence is sampled. [Assembly data](Reference/Checks/sequence.json)
- **Printability.** All 10 layouts, including the conditional size, sliced without supports and had first-layer paths for every object. Bambu road-width estimates reached Ø1.049 mm for K02 and Ø1.103 mm for K03. The 1 mm pin still needs a real fit test. [Slice record](Reference/Checks/studio.json) · [Estimated holes](Reference/Checks/studio_bores.json)
- **Stop at individual modules.** The proposed stack head and nut still overlap M-disk pads by 0.01646 and 0.11646 mm in the [centred section](Reference/Checks/face_clearance.json). Separate stack hardware and adapters remain on hold. No bending, strength, fatigue, loaded inspection or 500 g qualification is claimed for this revision.

[Current engineering files and limitations](Reference/README.md) · [Rebuild instructions](Reference/Source/README.md) · [Active checksums](SHA256SUMS.txt) · [Archive of superseded designs](../README.md)
