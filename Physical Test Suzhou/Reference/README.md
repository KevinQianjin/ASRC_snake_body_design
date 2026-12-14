# C7 engineering evidence and limits

[Workshop queue](../README.md) · [Printed part index](Lists/Part_index.csv) · [Installed locations](Lists/Installed_116.csv) · [Reproduction](Source/README.md)

## Scope

This is the C7 integration of U option B and the four C7 stations on each M body, using the Suzhou tree at [611b5bb](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/611b5bbf99ad6e473d40215ebf3887fc5991fbd6) and the original C6 helpers at [183506a](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/183506aa32fb3117a19a5eb0e6602a9d739db0f6). Units are mm and mm³ unless indicated. All check results here are digital. Physical acceptance is outstanding.

- [STL](STL/) has 49 distinct printing meshes referenced by the 223 IDs. [STEP](STEP/) has 38 available reference geometries. The section meshes and end-fit pieces have their own [section record](Checks/sections.json). Use the projects for actual orientation. The older S and W names identify unchanged tools.
- [NiTi](NiTi/README.md) contains four additional metal STEP references. The eight pinned M blades in a selected build are polymer. The sixteen formed U leaves are metal. Check the actual stock. No end ferrule is used.
- [Checks/plates.json](Checks/plates.json) records project SHA-256, object names, transforms, positions, vertex deviation, first-layer count, support flag, estimated material and time. Every supplied project re-sliced with Bambu Studio 2.8.2.61, no slicer warnings or support paths, and all 223 objects present on the first layer across 25 alternatives and common layouts. Each transformed mesh was compared in both directions to source vertices within 0.0001 mm. The [presets](Presets/) are experimental.
- [placement.json](Checks/placement.json) maps the STL frames to local module frames. There are 100 unchanging module IDs and three sets of 16 size-dependent IDs, including the plain B10s on each alternate plate. Each selection resolves to 116 unique installed prints.

## Final build checks

| Question | Result | Limit |
|---|---|---|
| Are all selected parts represented in their actual positions? | [Final fit](Checks/Final_fit.json) checked U1–U4 once and M5/M6 for K1, K2 and K3. All 40,228 straight component-pair volume checks stayed below the 0.0001 mm³ flag. | Independent unloaded modules with hardware and straight gauges. No deflected or locked stack. |
| Will facing U retainers touch? | [CAD](Checks/U_pair_cad.json) and [24 sliced B19 countersinks](Checks/U_pair_slice.json) cover U1/U2, U2/U3 and U3/U4. Nominal 90° heads at Ø3.8 recess 0.30 per side. The [12 pair estimates](Lists/U_Joint_Checks.csv) give minimum individual recesses around +0.219, +0.119 and −0.031 for heads Ø3.8, Ø4.0 and Ø4.2. | The toolpath model uses layer steps and ideal cones. Reject projected Ø4.2 heads. Gauge real heads and flatness. Check U4 B23 separately using its [access results](Checks/U_checks.json). |
| Is the M stack relief present? | At x = 0, y = ±12.50, a Ø5.20 relief above local z = 3.00 removes only the raised shoulder. On [eight seats](Checks/seats.json), head and swept-nut gaps changed from −0.016 and −0.426 to +0.699 and +0.290. See [solid reimport](Checks/solid_readback.json) and [joint access](Checks/stack.json). | Excludes dowel interference, handle rotation, strength, thread engagement and production tolerances. The stack remains on hold. |
| Is the larger pin boss printable? | Minimum estimated centred bores across PL09 and PL12 are 1.171, 1.208 and 1.241 for K1, K2 and K3. Full guide paths have a minimum centred radial estimate of 0.086 and an end estimate of 0.120 for the specified pin. | Estimated from line widths and arcs. See [Toolpaths](Checks/Toolpaths/). Real clearance needs a measured smooth pin. |
| Do outer neck paths remain connected? | At 22° print rotation, PL10, PL13, PL14 and PL15 show 0 split samples out of 960, merging gaps up to 0.02 mm. The [comparison](Checks/roots_gcode.json) gave 55/240 with the old layout and [4/240](Checks/roots_zero_degrees.json) at 0° on C7. | This local projection of extrusion bands does not establish adhesion, strength or fatigue resistance. |

## Local geometry and prior design screens

[Dimensions](Checks/dimensions.json) sample D/E across eight arms and three heights. At z = 0.7 the straight run beyond a blind seat grows from 1.695 to 2.121 for inner guides and 1.623 to 1.815 for outer guides. The channel narrows from 3.58 to 3.44. The nominal 3.00 blade leaves 0.22 per side. The access window is Ø4.29. Closing the two 0.62 half-grooves gives a 1.32 wide × 1.24 high pivot seat with a 0.98 floor. Round seats are comparison sections only.

The independent C7 [insertion sequence](Checks/sequence.json), [witnesses](Checks/witnesses.json), [local pivot sweep](Checks/local_swing.json) and [lane proximity](Checks/gap.json) use the same candidate geometry. K2 insertion sampled 22 radial translations per blade, seven intermediate closures and tool access before the disks. The local pivot sweep covered 25 positions from −12° to +12° on one representative pivot per station and each Q type. These discrete samples cannot qualify continuous or loaded motion.

[Section study](Checks/fem.json) uses 2D plane stress with assumed E = 1,500 MPa, Poisson ratio 0.37 and a 1 N comparison load. It omits actual contact, printing anisotropy, moisture, creep and fatigue. This model supplies no breaking load or working life. Reassess assembled mass, stiffness, routing and retention before any loaded replay.

## Physical logs

Use [trial checks](Lists/Trial_checks.csv), [selected bore and open dimensions](Lists/Size_decisions.csv), [32 installed pins](Lists/Pin_fit.csv), [hardware positions](Lists/Hardware_positions.csv), [straight gauges](Lists/Line_gauges.csv) and [the connection log](Lists/Connection_checks.csv). A line in a log records a test to perform. An empty field cannot be read as a pass. Keep external attachments, locking, bonding, powered motion and 500 g payload on hold.
