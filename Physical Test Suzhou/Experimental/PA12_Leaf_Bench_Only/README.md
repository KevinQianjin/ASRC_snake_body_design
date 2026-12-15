# PA12 U leaf B, 3.00 mm | BENCH ONLY

**Test substitute only. Never use for operation or a payload.** This isolated experiment changes the U spring alone. It has no place in the C10 installed bill or the M pin test. Keep all stock disks, B20 tabs, screws, nuts, frame and rings unchanged.

![PA12 experiment, flat print orientation](B.png)

## Procedure

1. Print [PA-T01](01_Tests/PA-T01_EXP_PA12_Single_B.3mf) once. Use the original orientation. Inspect both necks, interfaces and first layer. Reject separated tracks, curling, a cracked root or an obstructed shoulder. The nominal length is 93.70 mm. The middle section is 3.00 mm and the print thickness is 5.80 mm.
2. Use the PL03 test fixture from the main kit with the stock B20 tabs and two H01/H03 pairs. Support both outer faces 96 mm apart and put the curved centre inward. Confirm entry, capture and free removal without preload. Measure the two end gaps. Do not trim a disk or tab to obtain a pass.
3. For a separate displacement comparison use a supported specimen with a load cell and displacement indicator. Zero both. Approach 0.25 mm and only then 0.50 mm in the same local X direction. Unload between points and log force, recovery, time, temperature and humidity. Stop on damage, sticking or residual set. Record the fixture compliance. These are proposed test points, not allowable travel.
4. Only for a successful unloaded fit, [PA-P01 to PA-P04](02_U1-U4/) provide four identical B leaves for U1 through U4 respectively. Do not mix materials within a module. Label each assembly BENCH ONLY. Remove all polymer substitutes before rebuilding with the shaped metal parts.

## Prior numerical evidence

The [relative stiffness study](05_Checks/Relative.csv) and [mesh data](05_Checks/FE_mesh.csv) compare a constrained isolated linear elastic specimen to the shaped NiTi 02 reference. The model assumes E = 1443.67 MPa and Poisson ratio 0.39 for PA12, versus 40000 MPa and 0.33 for NiTi. The finest local X estimates are 0.33157 and 0.33292 N/mm. Relative X stiffness is 99.59%, while transverse Y is only 11.06% and constrained rotational stiffness is 136.59%. Do not infer equivalence under a different fixture, free tip motion, repeated load, creep or environmental conditioning.

The [centred fit](05_Checks/Gaps.csv) leaves about 0.25 mm to the tab and 0.15 mm at the disk. The [offset check](05_Checks/Seat_play.csv) includes gaps down to about 0.026 mm. Print error can consume this. The [object register](05_Checks/Objects.csv) and [original slices](05_Checks/Slices/) describe these five separately verified projects. This package preserves the B and NiTi rows of the prior comparison. The simulation was not repeated for this release. No physical measurements are included.
