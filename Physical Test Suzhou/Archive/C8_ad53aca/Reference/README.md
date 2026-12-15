# C8 workshop evidence

The build starts with [the workshop checklist](../00_READ_FIRST.txt), [the bench card](../NiTi_Fit_Card.pdf) and [the C8 coupon plate](../Projects/01_Test/00_NiTi_First/C8-T01_NiTi_Sleeve_Fit.3mf). All geometry is in millimetres. This kit supports reversible, unloaded fitting. No rod measurements or hardware passes are supplied.

## Revision and scope

The C7 inputs are from [25a964005fc4f5b284430e20f89a98e67001582f](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/25a964005fc4f5b284430e20f89a98e67001582f/Physical%20Test%20Suzhou). In this C8 kit, the changes cover B06, B07, B08 and B09, the matching four trial sections and the new coupons. Other printed components are unchanged. The overview and assembly illustrations show the existing assembly layout. The C8 central section is shown on page 2 of the guide. All plate maps use the supplied mesh coordinates.

* A 3 mm disk and its integral 12 mm sleeve give 15 mm total depth. The sleeve OD remains 6. With the faces 96 apart, the unsupported distance between sleeve tips is 66. Nominal M5-R and M6-R are separate, plain 1.80 x 96 NiTi rods. Each meets the two outside faces flush in the ideal model.
* N0 retains the original 1.85 cylindrical bore and original faceting as a control. N1, N2 and N3 have 1.95, 2.00 and 2.05 bores. Each has a 0.25 x 45 degree lead at the bed face and 0.15 x 45 degrees at the sleeve tip. The parallel land is 14.60. No end fitting, extra adhesive allowance or new hardware is added.
* The 8 trial coupons are paired B06 central cutouts. An added external tab carries zero to three identification notches. The sections reproduce the local bore profile. Bulk cooling and distortion can differ on full disks. JT02N1, JT02N2 and JT02N3 carry the corresponding full-height disk sections clipped to the original joint-test windows. The four B12 rings on each full disk plate are unchanged. C7-T03 tests an off-axis joint window.
* Manufacturing and load qualification remain open. In particular, J0985 requires a retention design, its loading definition and a physical test. The nominal clearance fit provides no validated pull-out resistance. Do not infer bending life, contact stiffness, retention or a safe 500 g operating load from these screens.

## Slicing and screening

Bambu Studio 2.8.2.61 reimported and sliced the ten new 3MF files with the same A1 mini, 0.4 mm, textured PEI, unfilled PA12 trial settings as C7. The other 22 project files were matched by SHA-256 to C7 and retain their previous slice records. The legacy C6 profile label identifies the unchanged process settings. The original A1 mini does not list PA among recommended materials. Respect machine warnings. Changing hardware or settings requires a new fit series. No G-code files are distributed.

The ten new jobs had all 80 expected objects on layer one, no support paths and no warnings in the returned slice records. The [crosswalk](Lists/Guide_crosswalk.csv) distinguishes new and inherited checks, including the project path and the largest transformation error in the geometry readback. [All plate records](Checks/plates.json) include object transforms, identifiers, mass, time and project hashes. C8 B-reps were reimported and checked for a single valid solid. The 28 new unique printable meshes are connected, watertight solids. The revised full-disk cutting volumes match the analytic bore and two conical leads to within 0.001 mm³. [CAD checks](Checks/cad.json) include section samples and separate mesh and STEP volumes. Use the supplied 3MF to reproduce the tested layout.

| Version | Trial plate estimate | Joint sections, minimum | Four whole disks, range | Worst disk diameter less 1.800 |
| --- | ---: | ---: | ---: | ---: |
| N0 / previous disks | 1.786902 | — | 1.785683–1.786771 | −0.014317 |
| N1 | 1.882602 | 1.882895 | 1.884752–1.884752 | +0.084752 |
| N2 | 1.934294 | 1.923269 | 1.934571–1.935015 | +0.134571 |
| N3 | 1.983417 | 1.978977 | 1.983677–1.983853 | +0.183677 |

The values above are nominal toolpath estimates in mm. For each of 149 layers, the minimum axis-to-path distance over positive extrusion lines and arcs was reduced by half the stated line width and doubled. This gives an estimated centered free diameter. The last column reports diametral clearance. Digits reflect computation only. Shrinkage, actual deposited width, moisture, sag, first-layer variation, axis errors and stock tolerances are unmeasured. The selected fit must pass with actual rods, first on both coupons, then on the two section pairs and again in the four full disks. See [all 36 profiles](Checks/bore_estimates.csv) and [5,364 layer results](Checks/bore_layers.csv).

## Straight geometry

[The M assembly check](Checks/M_straight_fit.json) combines three N choices and three K choices in each of M5 and M6, using the registered mesh transforms and the existing nominal hardware, rod and straight rope gauges. It covers 105,984 pair evaluations across 18 cases, caching repeated geometry and transforms. No overlap above 0.0001 mm³ was detected. Individual bodies and the setup are idealized. These checks exclude deflected motion and tool access under load.

[The axial slide screen](Checks/slide.json) tests a circumscribed 192-sided cylinder of diameter 1.80 across the entire printed axial extent. This covers the portion of a centered straight translation that could intersect each of the 22 printed components in the isolated module. The smallest mesh radial gaps are 0.07487, 0.09987 and 0.12486 for N1, N2 and N3 at the disk bores. No coaxial obstruction was detected. This calculation omits misalignment, friction, entry manipulation, the surrounding stack and external fixtures. Check one end first, then the pair in a fixture.

## File conventions and reproducibility

* [Installed positions](Lists/Installed_116.csv) use columns 1–3 for N on PL08 and PL11, K on PL09 and PL12, and the same IDs in all three positions for unchanged parts. In inspection forms, N* stands for the selected N code. [The parts list](Lists/Part_index.csv) and [nine print queues](Lists/Run_options.csv) contain complete identifiers. Do not print each candidate. [The register](../Build_register.xlsx) starts with both choices pending. Measured values of 1.30 or below and 2.00 or above trigger a wrong-stock warning. This broad screen does not define a supply tolerance. Manual verification is required.
* [Assembly transforms](Checks/placement.json) are in each module's local frame. [The shape generator](Source/c8_cad.py) expects C7 to point to the original Physical Test Suzhou folder and P to point to a new empty output directory. Do not regenerate into a working print kit. [The slide check](Source/gauge.py) runs in place and prints JSON without writing files. Tested with CadQuery 2.7.0, Manifold3D 3.5.5, trimesh 5.2.1 and NumPy 2.5.4.
* To recompute the [bore paths](Source/bore_audit.py), use a fresh scratch directory, split the plate JSON by plate key into records/KEY.json and slice each needed project into studio/KEY/plate_1.gcode with automatic orientation and arrangement off. Point O at a similarly prepared C7 workspace with PL08 and PL11, and P at a scratch directory containing Reference/Checks. The script writes two CSVs there.
* The [NiTi leaf references](NiTi/README.md) are for metal parts. Keep their shaped ends. These are separate from the printed PA12 flexures and two straight M rods.


The [16 register logic checks](Checks/register_logic.csv) used synthetic inputs and recalculated selection-related cells in LibreOffice. They include nine valid combinations, a reordered coupon record, pending, incomplete, rejected and changed selections, missing dimensions and two wrong-stock cases. The wrong-stock cases retained their independent K3 selection while withholding the N projects. These checks do not record any physical trial result.

[Check the package and reproduce C8 geometry](Source/README.md)
