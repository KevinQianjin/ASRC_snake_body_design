# N8 socket decision and evidence

[Workshop plan](../README.md) · [Inspection card](../NiTi_Fit_Card.pdf) · [Dimension record](Checks/N8_decision.json) · [Verification and rebuild instructions](Source/README.md)

## Design scope

The baseline is the [C8 split-body kit at ad53aca](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/ad53acad630f06831423db6f0d999526e1e1108d/Physical%20Test%20Suzhou). The chosen C9 coupon is C9-T01-06, N8. Its STL and the current [two-replica coupon geometry](STL/C9_N8_Fit_2.30mm.stl) have identical SHA-256 values. The only installed parts changed are the four M end disks. Keep the [U leaf springs](NiTi/README.md), guide stations, 1 mm guide pins and both bare rods as specified.

| End | Nominal part and geometry | Section | Full disk |
|---|---|---|---|
| M5 base | [B06 STEP](STEP/C9_N8_B06_M5_Base.step) · [STL](STL/C9_N8_B06_M5_Base.stl) | JT02N8-01 | PL08N8-01 |
| M5 head | [B07 STEP](STEP/C9_N8_B07_M5_Head_B.step) · [STL](STL/C9_N8_B07_M5_Head_B.stl) | JT02N8-02 | PL08N8-02 |
| M6 base | [B08 STEP](STEP/C9_N8_B08_M6_Base.step) · [STL](STL/C9_N8_B08_M6_Base.stl) | JT02N8-03 | PL11N8-01 |
| M6 head | [B09 STEP](STEP/C9_N8_B09_M6_Head_C.step) · [STL](STL/C9_N8_B09_M6_Head_C.stl) | JT02N8-04 | PL11N8-02 |

The bore is Ø2.30 mm throughout the 14.25 mm straight portion. The 0.45 and 0.30 mm leads are both 45°. The outer sleeve is Ø6 mm. The straight radial wall is 1.85 mm, reduced locally by the leads. Each disk is 3 mm thick with a 12 mm extension. Set the outside faces 96 mm apart and turn both sleeves inward. The unconfined span is 66 mm.

## Digital checks

* [Geometry](Checks/cad.json) covers four full disks, four sections cut from them and one coupon. All nine STEP files reimported as valid single solids. Each STL is one closed solid. At 14 cross-sections per mesh the measured minimum and maximum diameters are within 0.003 mm of the intended local profile. This is a discretization check. It gives no printed tolerance. The full-disk difference from C8 N3 removes 13.699 mm³ per disk at the centre.
* Bambu Studio 2.8.2.61 reimported and sliced four new [projects](Checks/plates.json). There were 26 first-layer objects across these four projects and no support paths. The [guide crosswalk](Lists/Guide_crosswalk.csv) identifies 22 other projects verified against C8 by SHA-256. Their earlier settings and slice checks are retained. Do not transfer process conclusions from one group to the other.
* [Toolpath summaries](Checks/bore_estimates.csv) cover ten holes × 149 layers. The [1,490 individual values](Checks/bore_layers.csv) use twice the distance from nominal axis to the nearest deposited line or arc centreline minus that extrusion's declared width. The smallest estimated centred opening is 2.242772 mm on the coupons, 2.244768 mm on the sections and 2.245063 mm on all four whole disks. A nominal Ø1.80 mm rod leaves about 0.445 mm estimated diametral clearance in the full-disk paths. Slicing does not simulate spreading, distortion, surface finish, moisture, first-layer gaps or actual rod size.
* [Straight assembly](Checks/M_straight_fit.json) tested M5 and M6 with N8 and each of K1, K2 and K3. Each M5 case contains 111 objects and each M6 case 107, including nominal hardware, lines and rod. Among 35,328 pair comparisons across six cases there were no overlaps above 0.0001 mm³. Repeat pairs are included. This screen covers only the straight pose. The [centred passage check](Checks/slide.json) uses a 192-sided circumscribed Ø1.80 mm gauge along Z through all 22 printed parts per M module. The lowest computed radial gap is about 0.24985 mm. This checks a straight, centred path only.
* [Register logic](Lists/logic_synthetic.csv) contains 18 simulated workbook cases across two languages. No measurements or sign-offs were copied into the supplied blank register. The input check on rod diameter is a mix-up guard. Use the actual supplier specification for stock acceptance.

## Physical limits

The nominal 0.50 mm diametral clearance does not provide a clamping force. Measure both rods and confirm both directions, paired coaxiality, end offsets and play. A sample with visible gaps on the first layer is unsuitable for sizing. Repeat after changing process or material. Record actual failures in the [trial](Lists/Trial_checks.csv) and [connection](Lists/Connection_checks.csv) registers. Keep J0985 on HOLD until the retention method, axial loads, displacement limit and physical test results are defined. No end ferrule is included. The geometry and calculations establish no bending performance, strength, service life, powered use, tank entry or 500 g payload rating for this configuration.

[Inherited U geometry](Checks/U_checks.json) · [U face checks](Lists/U_Joint_Checks.csv) · [Spring provenance](Checks/step_check.json) · [Stock list](Lists/Hardware_order.csv) · [Plate estimates](Lists/Run_options.csv)
