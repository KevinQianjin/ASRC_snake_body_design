# R3 verification notes

The scope is a single C10 module at a time, using the nominal C10 interfaces from revision b2144d5. The existing specimen files are unchanged. The U prototype with substitute PA12 leaves is a separate test variant. Recheck every physical module, both end faces and all bought hardware. These checks establish a prototype printing and dry-fit package only.

## File interpretation

- The printable part source is in `../03_CAD/Source/design.py`. To regenerate individual geometry, copy the script into an empty working directory and run `python design.py`. The build used Python 3.12.14, CadQuery 2.7.0, NumPy 2.3.5 and trimesh 5.2.1. It writes a new ASRC_Bench_R3 subtree relative to the working directory. It generates individual STEP, STL and Parts.json only. Close the loop on fit and slicing again after any edit.
- Local engineering coordinates are retained in the STEP files. Each STL is reoriented to print and moved to the positive octant. The STL_to_design matrix in Parts.json reverses this transformation. Print_Queue.csv and Part_Index.csv govern plate quantities including reusable parts and conditional rims.
- The three assembly STEP files show fixture geometry and simplified purchased envelopes. The separate interactive viewer adds hardware, gauge and specimen context for placement. Neither a generic envelope nor a labelled contact location establishes compatibility with a purchased instrument. Dimensions are mm.
- Solid_checks.csv records individual mesh closure, connected components and mesh volume against the original CAD. The individual STEP exports were reimported and their solid validity and relative volume error checked below 0.00002. The three assembly STEP files were also reimported.
- Toolpaths.csv and Slices document 24 Bambu Studio 2.8.2.61 project slices, including alternative sizes, configuration-specific parts and a dry-fit eye. Project SHA-256, placement, mesh checks, first-layer object count, bridge entries, support use and estimates are recorded. The projects contain no printer motion code. Always reslice with the actual printer and examine bridges and first-layer contact. Time and material are estimates.

## Rigid geometry screen

Fit_sweep.json records 57 cases. Axis X and Y are indexed transverse configurations. Z is axial compression. C is the slide centre measured from the specimen station, which is 164 mm from the left beam end. The 6,978 narrow-phase intersections exclude pairs within the specimen, the intended M3-to-block thread engagement and pairs rejected by a bounding-box broad phase. An overlap above 0.0001 cubic mm triggered a flag. The largest computed residual was 0.00000486 cubic mm. This numerical threshold is unrelated to manufacturing tolerance.

- Nine seated configurations cover X, Y and Z with M5, U1 PA12 and the printed dummy.
- Twenty-four interface cases cover both ends of U1–U4, U1 PA12, U4 PA12, M5 and M6 with each of three rim diameters. These isolate the end interfaces in the Z configuration.
- One isolated P25 interface case excludes the gauge and drive. There is no tensile load approval.
- Eighteen dry carriage cases sample C from 164 to 180 in 2 mm steps for X and Z, comparing moving to stationary parts. Specimen, end fixtures and measurement contacts are excluded. Continuous swept clearance and loaded motion were not established.
- Five additional seated Z cases use a 6, 12, 18, 24 or 30 mm rear spacer with an adjusted probe reach. The nominal case uses zero. Gauge body 140 × 68 × 36 mm, shaft height 18 mm and bottom shims totalling 5 mm are examples. Other bodies need their own screen.
- The calculations omit thread details, detailed T-slot engagement, clamping force, tolerances, creep, rope routing, loaded deflection and general wrench access.

## Access and measurement limits

Nut_space.csv preserves 24 obstructed straight tool envelopes out of 64. P31_path.csv replaces the straight approach with five bounding solids per hole scenario, for 32 scenarios. Side entry is radial at 5 mm back from the inner disk face, then the nut approaches the seat axially. Gap reporting is capped at 2 mm. The 0.001 mm nut seating offset is intentional. The minimum carrier clearance is about 0.147 mm. Burrs or dimensional error may consume this entire margin. Dry-fit BT01 and withdraw P31 before any use. P31 is a placement aid.

## Scope and reproduction

Comparison.csv compares the R2 recommended print queue against the R3 queues. Nominal R3 assumes BR02, BS01 and BS03. The selected R3 queue includes all seven connection checks on three plates, a reusable set of seven items from these plates, the witness and all three fixture orientations. R2 included duplicates and the whole shim and eye set. R3 saves 457.49 g and 19 h 03 min 32 s in the recommended queues. Part redesign, packing, conditional selection and slicing all contribute. Printing all shims and the optional eye as well brings R3 to 1202.16 g with one rim size. Slice estimates assume 1.25 g/cm³. Allow for actual filament, purges, retries and manual dwell between plates.

The 3MFs are editable project files. Each was opened and sliced from the saved project with the Bambu Studio CLI, with no reported slicing errors or supports. The headless exporter could not open a Wayland display, so native thumbnails may be absent. The PDF includes all 24 plate maps. Treat bridge entries as prompts for inspection. The placement checks compare the saved meshes and project transforms with the source files. The offline viewer was exercised with Chromium for X, Y, Z, dummy, end fittings, pan, zoom, mobile layout and static fallback.

## Single-part displacement study

FE/Cases.csv contains 96 rows covering two versions, two mesh sizes, two material approximations and twelve load cases across eight component roles. FE/Ratios.csv compares the finer results and reports the absolute change from each coarse result relative to the fine one. P07 denotes the axial role. R3 uses P02 here. The P08 example represents one leg, with P09 its mirror. FE/Legs.csv gives an additional comparison with forces shared between three attachment pads. Each force set balances 10 N and a moment of 1240 N mm relative to the base, using the minimum-norm solution. The rejected three-wall, 15% core variant has the same solid CAD as the chosen four-wall 18% variant. Only the material approximation changes.

Each STEP solid was tetrahedralized by Gmsh 4.13 using linear tetrahedra, nominal maximum element sizes 3.4 and 2.45 mm, minimum 0.44 times the maximum. Main study mesh volume was checked against CAD within 2%. Boundary nodes on idealized mounting patches were fixed. Result mm is the work-conjugate displacement u dot F divided by the reference force, not a peak point displacement. The moment cases use opposite 13.784 N resultants, approximately 10 N at a 102 mm arm. The mast uses 0.5 N. Other checks use a reference 10 N. Exact masks and directions are in fem.py. These are hypothetical loads.

The solid model uses E = 2000 MPa and Poisson ratio 0.35. The skin_core approximation retains those values in a band near the surface and multiplies the core modulus by infill fraction to the power 1.5. Centroids are classified by distance to a lattice of sampled surface points in print coordinates scaled by nominal wall thickness (0.42 mm per wall) and face sheet thickness (1.0 or 0.96 mm). It does not resolve individual deposited roads. Joint slip, clearance, preload, printed anisotropy, contact, creep, strength and the compliance of the complete bench remain unmeasured.

At the finer mesh the estimated skin_core displacement ratios span 39.4% to 96.7% of R2. In particular the R3 fork case changes by 24.1% with mesh refinement, exceeding the 3.3% difference between designs. Small improvements remain unresolved. The mast estimate is 0.02182 mm at 0.5 N. This can exceed two 0.01 mm display increments. Check the actual indicator contact force and calibrate with an independent rigid reference at the same geometry, preload and direction. Never use the printed witness or these calculated values as a quantitative compliance correction. No working load or safety factor follows from this screen.

### Repeating the comparative study

Extract the full R3 download in a clean folder. Extract [the R2 comparison inputs](FE/Reference_R2.zip) beside ASRC_Bench_R3, then copy the three scripts in 06_Validation/FE to the parent of both folders and run them there. If using a checkout, copy Bench_R3 into that clean folder as ASRC_Bench_R3 first. The R2 archive contains only the eight historical solids and their catalog entries for analysis. Use Python 3.12 with NumPy, SciPy, CVXOPT with CHOLMOD and the Gmsh 4.13 shared library on the library search path. Run sequentially. The command writes individual raw records in tasks and caches meshes in cache. Only the R3 tree is required for standalone R3 cases. The shared-load scripts also use R2.

```sh
python fem.py R2 3.4 P02 P07 P08 P10 P11 P13 P19 P23
python fem.py R2 2.45 P02 P07 P08 P10 P11 P13 P19 P23
python fem.py R3 3.4 P02 P07 P08 P10 P11 P13 P19 P23
python fem.py R3 2.45 P02 P07 P08 P10 P11 P13 P19 P23
python paircheck.py
python pairtrial.py
```

The raw CAD generator produces individual parts only. Revision b2144d5 provides the C10 reference specimen geometry. Module files have not been revised as part of this bench. Use the supplied 3MF projects for printing and the assembly STEP files and viewer for placement.
