> **Archived C6 queue.** Use the [active C7 print kit](../../../README.md) for new work. This record preserves the earlier dimensions and evidence.

# Suzhou B and C6 engineering record

[Print queue](../README.md) · [Complete procedure](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/611b5bbf99ad6e473d40215ebf3887fc5991fbd6/docs/installation_guide.md#revision-b-split-body-build) · [Source and environment](Source/README.md)

## Files

| Folder | Purpose |
|---|---|
| [Lists](Lists/) | Jobs, labels and blank measurements. Plate_runs and Pin_fit assume K02. For the conditional size mark runs 09 and 12 K03 and keep the same object suffixes. Alternate STL names are in Part_index. |
| [STL](STL/) and [STEP](STEP/) | Corresponding print meshes and design references for all 25 part types. Use the projects for printing. Shared B19–B22 geometry retains its original U1 file names. |
| [NiTi](NiTi/) | Source-coordinate reference geometry for the four metal leaves. |
| [Checks](Checks/) | Nominal geometry, toolpath estimates and screen results. [placement.json](Checks/placement.json) maps the 116 installed print meshes from STL coordinates to six independent module frames in mm. Apply the same transforms to the alternative K3 blades. |
| [Presets](Presets/) | Material and process backups for the PA12 experiment. |

## What changed

The first P01 blade had a blocked hole and damage around its narrow waist. The C6 trial addressed two M5 inner stations. Extending the concept to ±24 mm requires space for three folded-web crossings per blade at that plane. D/E have eight radial slots, a new bolt circle at 11.85 mm and eight Ø4.44 mm tool windows. The four smooth pin centres lie at radius 13.6425 mm on the outer stations and about 19.229 mm on the inner ones. The common 3 mm thick K blade uses four blended bosses of nominal width 3.2 mm. Closed guide halves are 1.60 mm each. Pin channels have 0.62 mm radius and a 6.30 mm cavity. Troughs print open. K03 changes only the four holes on each pinned blade.

U1 through U3 share the T08 print geometry. U4 has its own distal disk with four nut-tab seats, a 0.26 mm local side relief and retained A returns. The [B23 comparison](Checks/B23.json) found zero mesh volume change in the protected A region and a 0.159% absolute STEP to STL volume difference overall. [Reimport checks](Checks/parts.json) cover the new M halves and blades. All printed meshes were tested as one closed positive solid each. [Earlier unchanged T01](Checks/T01_screen.json) and [leaf source checks](Checks/step_check.json) retain their original internal IDs.

## Scope of the checks

The U route test uses swept tab, nut, driver and screw envelopes before threading. For the U4 distal end it moves a nut and tab together and retains the screw and bit access checks. The [revised count](Checks/U_checks.json) omits a zero-distance segment from the initial count of 1,992. It removes 140 redundant comparisons, leaving 1,852. The control with lines present tests the four distal tab routes against 12 straight line cylinders only.

The [M checks](Checks/sequence.json) include pins, screws, nuts, straight line gauges and a rod at nominal dimensions. The common K2 sequence samples 176 radial blade positions, 22 spacer withdrawals, seven intermediate closure gaps, axial approach and 1,024 nut-holder positions. Each disk pair is sampled at 22 offsets. K3 has a static and coupon check only. Positive volume greater than 0.0001 mm³ is counted as overlap. The sample spacing can miss intermediate contact. Tool envelopes omit hands, taper, threads, compliance, friction and manufacturing variation. No tolerances or clamping torques are released.

[Plate geometry](Checks/plates.json) records pre-conversion source 3MF hashes, transforms and bounds. [Bambu Studio](Checks/studio.json) records the actual distributed project hashes, first-layer object counts and estimates. [Bambu hole estimates](Checks/studio_bores.json) use G1 segments and G2/G3 arcs with reported line widths. The minimum is a centred diameter estimate. It omits swelling, sag, shrinkage, motion error and material condition. A second [PrusaSlicer run](Checks/first_layer.json) screens the geometry layouts with [independent settings](Checks/slicer_options.json). Its [apertures](Checks/gcode_apertures.json) and [flat-layer slot estimates](Checks/slot_tracks.json) are separate numerical approximations. Neither slicer establishes real pin freedom or adhesion.

The [historical displacement study](../../2026-12-14_prior/07_M5_C6/README.md#evidence-and-open-work) found contact with earlier two-hole blades. Those results cannot be assigned to these four-station bodies. Check real part and hardware dimensions, repeatable disassembly, individual pin retention and stack seating before any bending study. Reassess mass, stiffness, clearance, retention and fatigue with the changed hardware before using the 500 g motion results.
