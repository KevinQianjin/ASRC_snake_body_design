# Revision B split U and M bodies

**Current print files for unloaded trials** · [U option B, K5 Ø1.48 mm eyes and N8 Ø2.30 mm rod sockets and all eight C7 guide stations](../../../Physical%20Test%20Suzhou/README.md) · [Verify the kit and rebuild K5](../../../Physical%20Test%20Suzhou/06_Validation/README.md)

## Historical geometry and plate references

The remaining sections document the earlier queues. The scripts here provide their geometry and verification routines. Old counts, filenames and start instructions apply to that archive only.

**14 December 2026 · M5 C6 variant.** [C6 CAD, plates and results](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/07_M5_C6/README.md) · [Rebuild instructions](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/07_M5_C6/Source/README.md) · [Separate stack seating check](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/Face_hardware/README.md). C6 retains the disks, rings and plain B10s. It replaces the four B11 blades and both inner guides. The P07 sequence below is the older baseline.

[Physical Test Suzhou](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/README.md) · [Step-by-step installation](../../../docs/installation_guide.md#revision-b-split-body-build)

This is a dry-fit prototype for the 96 mm U and M modules. Use the [plate and position index](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/Plate_index_EN.csv) to find a serial, source STL, 3MF and installed location. Start with [P01](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P01_Fit_U_M_8.3mf), then [P02](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P02_U2_10.3mf). The one-piece bodies, rod simulations, trial records and historical parts list are unchanged.

## Build order

Each numbered build contains all the indicated copies. Use the individual STLs only for custom nesting or replacement. Each build item has its own label, such as P07-01_B11_M5_pin_rib. The physical parts have no printed text. Mark the proximal end before lifting the blades from the bed. Standard orientation on the flat blade has +Z toward bed +X, or toward +Y for a blade rotated 90 degrees.

| Plate | Purpose | Pieces | Notes |
| --- | --- | ---: | --- |
| [P01](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P01_Fit_U_M_8.3mf) | Sacrificial fit set | 8 | Two cropped sockets, two blades, two rings, one full-length shaft support and one lane block. Check fit before assembly. |
| [P02](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P02_U2_10.3mf), [P03](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P03_U3_10.3mf), [P04](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P04_U1_10.3mf) | U2, U3, U1 option A | 10 each | Build U2 first. Each plate is a separate copy. |
| [P05](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P05_U4_10.3mf) | U4 | 10 | B03 retains the A return paths and inboard anchor blocks. |
| [P06](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P06_M5_End_Ring_6.3mf), [P07](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P07_M5_Ribs_8.3mf) | M5 | 6 + 8 | P07-01 through P07-04 use B11 with two local pin reliefs each. Alternate with four B10 blades. |
| [P08](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P08_M6_End_Ring_6.3mf), [P09](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P09_M6_Ribs_8.3mf) | M6 | 6 + 8 | All eight are B10. Use the C anchor end. |
| [P10](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P10_Base_Head_2.3mf) | Base and head adapters | 2 | Unmodified interfaces. |
| [P11](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/01_Plates/P11_M5_Micro_24.3mf) | M5 forks, gates and rope arms | 24 | Loose extrusions and low adhesion flagged. Hold the full bed. |
| [T01](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/03_Trials/Plates/T01_U1_M2_Fit_4.3mf) | U1 option B fit test | 4 | B21 and B22 seats with two B20 retainers. Trial one NiTi spring first. |
| [T08](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/03_Trials/Plates/T08_U1_M2_Four_18.3mf) | U1 option B body | 18 | Replaces P04 with matched B19 disks, four B04, four B05 and eight B20 retainers. |

The six bodies use 12 disks, 32 blades and 24 rings. The standard set totals 68 pieces. The M2 option adds eight printed retainers to U1 for 76 pieces. With P10 and the applicable test pieces the two queues total 78 and 90 pieces. Hold P11 and H01–H06, totaling 54 pieces outside the queues. The earlier [single-leaf and control studies](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/Archive/Previous_trials/README.md) remain available for comparison. No end ferrule was added.

## Assembly datums

- B01/B02 are the standard proximal/distal U ends. The proximal plate admits four NiTi blades through its pockets. The distal end stops them in blind pockets. U4 uses B01/B03. The stock M2 U1 uses B19/B19 with both blind seats facing inward. Keep the two U1 sets separate.
- B06/B07 and B08/B09 retain their original M5 and M6 sleeves, bore profiles, bellmouth exits and different B/C return blocks. The 0.4 mm raised M lands meet at an inner annulus clear of the sleeve.
- The 12 × 3 mm foot has a rounded root and two bearing shoulders. The 7.2 × 3 × 1.3 mm tenon seats in a 7.6 × 3.4 × 1.4 mm pocket at radius 11 mm. The nominal side gap is 0.2 mm and tip gap is 0.1 mm. Both shoulders together have 13.2 mm² of ideal bearing area. The added 0.4 mm land leaves 2 mm below the pocket. The footprint change affects the free span and the bond load path.
- Use a removable spacing fixture. Set local Z zero midway between the outer faces at −48 and +48 mm. U ring centres are −18.87031, −4.77631, +4.77631, +18.47031 mm. M centres are −18.47031, −4.97631, +4.97631, +18.47031 mm. For both sets the slot faces point proximal, distal, proximal, distal. U rings have four slots, M rings eight. The 3.6 mm slots have a 1 mm bottom land. Insert complete blades radially, remove the fixture before closing the second end and check all shoulders without forcing the assembly.
- Looking from +Z toward the base, U blades start at 45° and repeat every 90°. M blades start at −22.5° and repeat every 45°. The four M5 pin-bearing blades start at −22.5° and repeat every 90°. Keep the two seats on each of those blades aligned with the ±12 mm retained stations. Check axial orientation on U blades. From tip to the first ring bearing plane the proximal end measures about 27.53 mm and the distal end 27.93 mm.
- Check release of supports, straight shaft insertion, line passages, unloaded plate parallelism, ring seating, shoulder lift, twisting and spring pocket alignment. Do not glue closed before resolving guide access. Bond-line thickness, PA12 preparation, creep, joint strength and thermal or cyclic effects require physical qualification. Avoid adhesive on working flexures and in functional holes.

## Verification and limitations

The standard split geometry starts from 6e7d14946eca6aa9f3e50d229d098fb4f2687d2e. The U1 M2 extension starts from e2958920cf932c1bb19d943811151b6300e4ca56. [Fit checks](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/fit.json) include static pair intersections, 17 sampled offsets per radial and axial stroke, straight Ø2 line cylinders, small joint gauges, the rod or leaf envelopes and the original mounted M guide geometry. The maximum body-part intersection is about 0.00000151 mm³, within the 0.0001 mm³ float-mesh screen. The M5 check includes 92 mounted groups and M6 includes eight. These are body-to-guide checks at their final locations. Guide insertion, hardware tightening, full swept clearance and loaded poses are separate questions. The M5 gate or retained-seat assembly sequence has not been requalified.

The [slicing screen](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/slice.json) used PrusaSlicer 2.9.2 with a generic 0.4 mm nozzle, 0.2 mm first layer, 0.1 mm subsequent layers, three perimeters, 100% rectilinear fill and no supports. All 124 indexed positions across 13 active plates had first-layer extrusion in the screen. For the six bodies the sums are 166.04 cm³ for A and 167.70 cm³ for B. P11 produced stability warnings. Absence of a warning cannot certify small bores. The smallest width-based estimates for the M sleeve and the M5 pin waist are about 1.78 and 0.56 mm versus 1.85 and 0.64 mm nominal, respectively. Measure the first articles and re-slice for the actual machine. Use the A1 mini for fit rehearsal with a compatible filament. Qualify the intended PA12 process separately.

These models are for unloaded fit development. No new controller replay, field inspection, pressure, fatigue, adhesive or payload qualification was performed. The predicted solid volume increased by approximately 514 mm³ per U and 1,014 mm³ per M against the respective original. Recalculate masses and stiffness before physical-load decisions.

### Four-leaf U1 option

[Installation sequence](../../../docs/installation_guide.md#u1-with-stock-m2-hardware) · [T01 fit](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/M2/T01_screen.json) · [T08 access](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/M2/screen.json) · [Slicer settings](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/M2/slicing.json) · [STEP comparison](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/M2/step_check.json)

The B19 geometry builds on B02 with four locating pads and 90° countersinks. Each B20 has a 4.4 mm hex recess and a tongue overlapping the NiTi shoulder with nominal 0.20 mm axial clearance. The four springs are seated between the blind floors before closing the second end. Hardware envelopes use stock M2 × 8 mm screws with 3.8 mm heads and 4 × 1.6 mm hex nuts. Predicted mass change versus P04 is +4.49 g, using PA12 at 1.01 g/cm³ and smooth metal envelopes at 7.85 g/cm³.

At a 0.0001 mm³ threshold, all 703 static pairs, 456 straight rope pairs, 42 leaf-feed checks, 340 end-disk approach checks and 2,272 pre-thread hardware comparisons cleared. The largest static overlap was 0.0000013214 mm³. **80 of 768 comparisons failed after threading**. Install tabs before lines. T01 cleared 36 static and 104 access comparisons. The straight screen omits thread fit, actual tools, jig release, manufacturing tolerances, friction, creep and bending. The original four spring STEP exports were recovered directly from solids 2–5 and reimported.

## Files and rebuild

The [mesh manifest](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/parts.json), [plate placements](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/beds.json), [assembly assignments](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/assembly.json) and [checksums](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/SHA256SUMS.txt) describe the exported geometry. The print source is the STL, also embedded in the corresponding 3MF. The [STEP comparison](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/05_Records/step_check.json) describes nominal design solids for B01 through B12. Their analytic rims, holes and rounded reliefs approximate the faceted mesh. Outer dimensions differ by at most 0.060 mm and solid volume by less than 0.22%. Use the print meshes for this revision. The assembled and exploded glTF models in [Models](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/06_CAD/Models/) are for viewing with their part names intact. U1 A, U2 and U3 share standard geometry. Each GLB uses its own plate IDs.

For the original split-body geometry and historical bench controls, run from this directory using Python 3.12 with numpy 2.5.4, trimesh 5.2.1, shapely 2.2.0, manifold3d 3.5.5, mapbox-earcut 2.1.0, lib3mf 2.5.0 and CadQuery 2.7.0. The slicing step needs a local PrusaSlicer 2.9.2 CLI. It uses a temporary directory for generic paths and stores only diagnostic results.

```sh
python geometry.py
python plates.py
python inspect_fit.py
python reference_step.py
python assemblies.py
python preflight.py --slicer prusa-slicer
python verify_release.py
```

With the checked-in workshop folder present, use these commands for the current four-leaf extension and independent verification of the published kit.

```sh
python four_leaf.py --slicer prusa-slicer
python four_leaf_step.py
python verify_kit.py
```

The extension writes to `release/m2/`. It uses the kit B02, B04, B05, U1 transforms and reference solids. The audit reads the published files independently, compares every 3MF mesh and placement to its STL and manifest, and checks both queues and GLB assignments. Pass an extracted complete kit directory to `verify_kit.py` to check a downloaded copy. Keep the earlier T-series outputs of the base scripts separate from this active selection.

The scripts write to an ignored local `release/` directory. The published copy is organised under [Physical Test Suzhou](../../../Physical%20Test%20Suzhou/Archive/2026-12-14_prior/README.md), with the trial plates separate and additional print and measurement records. Regeneration leaves that copy intact. The separate bench plan and [earlier assembly instructions](../../../docs/installation_guide.md) retain their original evaluation scope.
