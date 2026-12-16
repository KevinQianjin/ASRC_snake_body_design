# First Physical Prototypes

**Suzhou · December 2026** · [Project overview](../../README.md) · [C10 print guide](../README.md) · [Test status](Prototype_Status.md)

![At the Suzhou workbench with the printed modules, loose parts, assembly tools and 3D printer](images/Behind_the_Build.jpg)

*At the bench during assembly. The M module is on the left and the U frame is on the right.*

We printed and assembled one U module and one M module in Suzhou. These are the first two individual builds. The photos below show how the two modules differ before the six sections are joined into a complete arm.

## Two assembled modules

| U · Unidirectional stiffness | M · Multidirectional stiffness |
|:---:|:---:|
| [![U prototype with long white PA12 springs between the end disks](images/U_Module.jpg)](images/U_Module.jpg) | [![M prototype with a central backbone, folded blades and fastened guide pairs](images/M_Module.jpg)](images/M_Module.jpg) |
| The long white strips between the disks are **experimental PA12 leaf springs**. | The split guide pairs sit around the **central backbone** between the two end disks. |

> [!IMPORTANT]
> **Bench prototype only.** We used printed PA12 in place of the shaped NiTi leaf springs on the U prototype for early fit checks. The substitution applies only to the U springs. The final U design retains NiTi. Keep the PA12 trial unloaded and separate from the 500 g system tests.

## What changed at the bench

We printed the end disks, folded ribs and centre rings separately on a Bambu Lab A1 mini with a 0.4 mm nozzle and eSUN PA12. The split design lets us inspect the mounting surfaces and fit each connection before closing the module.

| Observation during trial fitting | Design decision for C10 |
|---|---|
| A 1 mm smooth pin bound in the folded M blade on its own. The guide seat accepted the pin. The Q4 trial still felt tight. | Select the Q5 opening for the K5 blade, **Ø1.48 mm**. Keep the closed guide seat at **1.32 × 1.24 mm**. Check all four holes per blade and the closed pairs for play. |
| The early rod sockets restricted entry. | Use **Ø2.30 mm** at the throat of the four N8 sockets. The nominal bare NiTi rod is **Ø1.80 × 96 mm**. Check fit at both ends and evaluate axial retention separately. |
| Some cold starts left gaps in the PA12 first layer. An immediate repeat sometimes printed cleanly. | Inspect the first layer and record the print conditions. The cause remains open. Reject split tracks, lifting and obstructed holes. |

These are design dimensions and build observations. The [fit register](../Build_Register.xlsx?raw=true) is a blank measurement template. A photograph cannot establish a bore diameter, joint strength or working load.

## Why try PA12 for the U springs?

The [bench-only leaf study](../Experimental/PA12_Leaf_Bench_Only/README.md) compared one PA12 B spring with one shaped NiTi reference under the same constrained, linear elastic model. The model predicts similar stiffness along local X and a large difference along Y.

| Simulated response of one spring | NiTi reference | PA12 B trial | PA12 relative to NiTi |
|---|---:|---:|---:|
| Local X stiffness | 0.33292 N/mm | 0.33157 N/mm | 99.59% |
| Transverse Y stiffness | 11.6201 N/mm | 1.2849 N/mm | 11.06% |
| Constrained rotational stiffness | 896.86 N·mm/rad | 1224.99 N·mm/rad | 136.59% |

[Mesh results](../Experimental/PA12_Leaf_Bench_Only/05_Checks/FE_mesh.csv) · [Relative values](../Experimental/PA12_Leaf_Bench_Only/05_Checks/Relative.csv) · [Final NiTi spring geometry](../05_CAD/NiTi/README.md)

The comparison describes the modeled fixture. Whole-module stiffness, recovery after unloading, creep and fatigue still need physical measurements.

## Next at the bench

1. Record each specimen's material, print settings, dimensions and photos. Keep the PA12 and NiTi records separate.
2. Check U spring seating and retainer clearances. For M, check pin capture, play and the rod seats with the module supported.
3. Compare the two spring materials on a separate instrumented fixture. Record force, displacement and recovery before planning powered or loaded tests.

[Prototype status and measurements](Prototype_Status.md) · [Four exploded CAD views](../README.md#exploded-views) · [Physical test plan](../../nextstep/physical_tests/ASRC_Physical_Test_Plan.pdf)
