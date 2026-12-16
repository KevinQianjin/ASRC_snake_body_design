# C10 exploded views

[Watch all four loops](../../README.md#exploded-views) · [Plate IDs](../../Print_Queue.csv) · [Assembly procedure](../README.md)

Open a GIF for the larger view. Each animation holds at the assembled and exploded positions. The colour keys identify part families. Blue disks and teal ribs are printed PA12 components in the C10 design.

| View | Visible components | Parts |
|---|---|---:|
| [U1 · PL04](U1_Exploded.gif) | 2 disks, 4 ribs, 4 rings, 8 tabs, 4 shaped NiTi springs, 8 countersunk screws and 8 nuts | 38 |
| [M5 · PL08N8, PL09K5, PL15 and PL10](M5_Exploded.gif) | 2 disks, 8 blades, 4 rings, 8 guide halves, 1 rod, 16 pins, 32 screws and 32 nuts | 103 |
| [G1 outer · PL15-03 and 04](G1_Outer_Exploded.gif) | D and E, 4 pins, 8 screws and 8 nuts at −24 mm | 22 |
| [G2 inner · PL15-01 and 02](G2_Inner_Exploded.gif) | A and B, 4 pins, 8 screws and 8 nuts at −12 mm | 22 |

G1 and G2 are details of M5. Their components already appear in the M5 count. See [station allocation](../../README.md#station-allocation) for the matching M6 plate IDs.

## Geometry and interpretation

- Printed parts use the [C10 meshes](../../05_CAD/STL/) with the [installed transforms](../Placement.json). The exploded frames add translations to the rigid parts.
- U1 shows the four [shaped NiTi reference solids](../../05_CAD/NiTi/README.md) in the assembly frame, with the nominal M2 hardware from the U fit study. The photographed Suzhou U prototype uses experimental PA12 springs.
- M5 uses the [nominal hardware and part placements](../../06_Validation/M_check_inputs.json). Eight straight line gauges are omitted. In the module view the pins travel with the K5 blades. In the close-ups the blades are hidden and the pins stay in place to show their relation to the two seats.
- The displayed gaps are exaggerated. Use the [numbered assembly guide](../../Print_and_Assembly_Guide.pdf) for the fitting order. These animations do not test insertion paths, collisions during motion, deflection or load capacity.
