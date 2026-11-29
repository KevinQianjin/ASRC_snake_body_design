# Evening 28 Nov 2026 — M6 crown: corrected section-depth CAD, load-path attribution and bend allowance

Run start **2026-11-28 20:01:43 EST (2026-11-29 01:01:43 UTC)**. Source revision `fd6277f55587daf773956bc81ef6a64d92a54ae2` (`origin/main`, which contains the previous evening branch). [Evening Report](../../../../reports/daily/Evening_Report_2026_11_28.md) · [Next-run handoff](HANDOFF.md) · [Summary figure](results/evening_20261128_summary.png) · [Previous closeout study](../closeout_20261128/README.md)

![Summary](results/evening_20261128_summary.png)

## Why this study

The 28 Nov closeout left the M6 arch crown at a **2.21%** maximum 0.5 mm gauge strain against a 1.2% screen. It reported that a 0.42 mm deeper section cut it by 13.8% and that a radius change moved the hotspot. Two questions were open: can a crown-local change reach the screen, and what drives the strain? This run reuses the closeout FE pipeline (`crown_mesh.py`) without changes: same lattice crop, NiTi sleeve backbone, 500 MPa bond, 15 linear load modes, 3,405 archived 500 g mission states and Sobol gauges. It adds only per-mode gauge tensors, extra gauge sites and a B-Rep seam check.

## Results

### 1. The archived 0.42 mm crown CAD has a crossing seam, and its −13.8% was a sampling artefact

- `crown_variants.rib_patch` passes **unit** end tangents with `scale=True` to `makeSpline`. The profile overshoots the R1.50 arc by about **0.006 mm** near its end (t ≈ 0.95). After fusion, the patch face crosses the original cylinder in a seam. The native B-Rep shows a **30.0°/30.4°** normal turn across the EXTRUSION/CYLINDER edge (0.42/0.70 mm). The unchanged native STEP has no such edge. The FE surface has a 38.6°/56.3° concave facet turn there; the control's crown region has 5.0°. [B-Rep edge check](results/crease_check_archived.json)
- The seam produces single-element strain peaks of **10.3% (0.42)** and **12.5% (0.70)**. The closeout's element-peak gauge was centred on this seam, and its fixed sites sat on the old, now partly filled surface. Neither sampled the real shoulder hotspot. Gauged at the shoulder location found in the corrected model, the **archived 0.42 mm mesh reaches 2.174%**. That is −1.5% vs control, not −13.8%. [Extra-site run](results/attr_depth_0p42_archived_xsites.json)
- **Fix:** `depth_sweep_cad.py --g1` interpolates the same sin² profile with the analytic end derivatives `R·Δθ·(−sin θ, cos θ)` at explicit parameters (`scale=False`). Overshoot: **0** (2e-16 mm). The EXTRUSION/CYLINDER seam edge disappears from the B-Rep. Each candidate is still a single valid solid after STEP round trip, and the far-field surface changes by < 0.0086 mm. [Corrected CAD and geometry record](results/crown_cad/) · [B-Rep check](results/crease_check_g1.json)

### 2. Corrected deeper sections reduce the crown by only 4–6%

| Variant (q7 / 0.85 mm³ / 0.39 mm edge) | Tets | Max 0.5 mm crown gauge | vs control | 1.0 mm gauge | States > 1.2% (crown) | Inner-ring (`ring_1`) 0.5 mm | Crown element peak | EI change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Native control | 147,498 | 2.208% | — | 1.264% | 1,077 | 1.476% | 3.66% | — |
| 0.42 archived (screen sites) | 145,138 | 1.903% | −13.8% | 1.011% | 774 | 1.459% | 10.34% (seam) | +0.87% |
| 0.42 archived (shoulder site) | same | **2.174%** | −1.5% | 1.152% | 1,013 | — | — | — |
| 0.70 archived | 172,481 | 1.771% | −19.8% | 0.928% | 690 | 1.436% | 12.54% (seam) | +1.11% |
| **0.42 G1 (corrected)** | 139,300 | **2.085%** | **−5.6%** | 1.102% | 947 | 1.445% | 4.48% | +0.85% |
| **0.70 G1 (corrected)** | 159,827 | **2.119%** | **−4.0%** | 1.083% | 969 | 1.468% | 4.78% | +1.10% |
| 1.00 (archived profile) | 370,315 | not solved | — | — | — | — | — | — |

The "archived" rows use the seam CAD, so their screen-site values are not valid design results. Finer tier (q5 / 0.40 mm³ / 0.28 mm local edge, 224k / 197k tets, 7.5 GiB / 6.6 GiB peak RSS): control **2.201%**, 0.42 G1 **2.112%** (−4.0%). The two tiers agree within 1.3% for each model. The deeper section moves the peak to the bump shoulder (`r ≈ 9.7 mm, |z| ≈ 20.46 mm`). Going from 0.42 to 0.70 mm makes it slightly worse. The inner-ring site (`ring_1`, `r ≈ 12 mm, z ≈ −5.2 mm`) stays at **1.44–1.48%** in every variant, so it already exceeds 1.2% on its own. **No crown-local change can pass the 1.2% screen.**

### 3. The strain is set by M6 bend demand, not by the guide loads

At the governing state (step 1,884), the control crown principal strain (2.208%) splits into:
- bending about x: **+1.87%**;
- bending about y: **+0.20%**;
- station-1 force: **+0.25%**;
- station-0 force: **−0.11%**;
- moments and twist: ≈ 0.

With only end rotations applied the mission maximum is **2.07%**; with only guide wrenches it is **0.15%**. At the governing states of the other crown sites and `ring_1`, end rotation gives 92–120% of the principal strain; the net guide-wrench part is −20% to +7.5%. Removing all guide wrenches would cut the governing crown value by at most ~6%, so moving guides or changing guide loads cannot fix this. [Attribution JSON](results/attr_native_control.json)

Across the 3,405 states, the governing gauge rises roughly linearly with the M6 FE end bend (**0.034–0.048% per degree** for bends > 10°):
- it exceeds **1.2%** for bends above **27.2–29.4°**;
- it exceeds **0.98%** for bends above **21.0–23.0°**.

The mission demands up to **47.3°**, in the ±175° yaw phases (right_out through left_return, 935 states > 1.2%) and in pitch (142 states). Meeting 1.2% at today's strain-per-degree would need about −40% M6 bend.

### 4. Module bend distribution (archived 500 g equilibria)

Relative rotation between module end frames (8 frames per module):

| Module | U1 | U2 | U3 | U4 | M5 | M6 |
|---|---:|---:|---:|---:|---:|---:|
| Mission max (deg) | 9.0 | 8.4 | 7.8 | 7.3 | **90.1** | **52.1** |
| At step 1,884 (deg) | 1.8 | 1.7 | 1.7 | 1.7 | 86.8 | 52.0 |

M6's 52° full-module bend correlates with the FE end rotation at r = 0.9996. The FE master planes span 85.8 of 96 mm, which explains 47.1° vs 52.0°. **M5 uses the same `Medium_Stiffness_96` body** (lane variant `M5_lane_anchorB.stl`, same volume within 0.7%) and bends **up to 90°**. The 18 Nov M5 shell study already reports 9.6% local face strain at the same crown position (`r = 9.60, z = −20.29 mm`) at 72° bend. M5, not M6, is therefore likely the most strained PA12 module. Its rotating-seat boundary conditions differ, and no matched 0.5 mm gauge result exists for it. This is flagged, not computed. [Module bends](results/module_bend.json)

## Limitations

- These are linear elastic FE projections of archived boundary rotations and guide wrenches. Nonlinear lattice response at 47° is not included; the 27 Nov morning coupled model covers only rod/bore contact.
- Gauges are numerical volume averages; the 1.2% and 0.98% values are screening references, not measured PA12 fatigue limits.
- The G1 profile is G1, not G2: the curvature jumps at the patch ends. The variants are research CAD, not adopted, and none was integrated into the lane-routed M6 CAD.
- The rod/bore gap was not recomputed for the new variants. The `+0.85%`/`+1.10%` EI change is below the closeout's 0.42 mm case, which kept the gap at 0.669 mm.
- No hardware data, no change to the 500 g payload, masses, ropes, guides or U4+M2 design, and no backbone end ferrule.

## Reproduce

Python 3.13; numpy 2.5.3, scipy 1.18.1, tetgen 0.8.4, cvxopt 1.3.3, pymetis 2025.2.2, trimesh 5.2.2, cadquery 2.7.0 with cadquery-ocp 7.8.1.1.post1, manifold3d 3.5.5, python-fcl, numba 0.68.1, clarabel, shapely, triangle, networkx, matplotlib 3.11.2. Host: 4 cores, 15 GiB. `OPENBLAS_NUM_THREADS=4`. Each q7 solve takes about 95 s and 5 GiB; each q5/0.28 solve about 140 s and 7.5 GiB.

```sh
cd simulations/u4m2/lanes_20261113/evening_20261128
CO=../closeout_20261128/results/crown_cad
python attribution.py --lattice $CO/native_control_lattice.stl --out results/attr_native_control.json
python attribution.py --lattice $CO/depth_0p42_lattice.stl --out results/attr_depth_0p42_archived.json
python attribution.py --lattice $CO/depth_0p42_lattice.stl --extra-site g1_0p42_peak,-3.634,-9.054,-20.459 \
    --extra-site g1_0p70_peak,-3.479,-9.205,-20.532 --out results/attr_depth_0p42_archived_xsites.json
python depth_sweep_cad.py 0.70 1.00          # archived profile (1.00 exceeds the 208k-tet bound)
python depth_sweep_cad.py 0.42 0.70 --g1     # corrected profile
for n in depth_0p70 depth_0p42_g1 depth_0p70_g1; do
    python attribution.py --lattice results/crown_cad/${n}_lattice.stl --out results/attr_${n}.json; done
python attribution.py --lattice $CO/native_control_lattice.stl --quality 5 --volume 0.4 --edge 0.28 --max-tets 320000 \
    --extra-site g1_0p42_peak,-3.634,-9.054,-20.459 --out results/fine_native_control.json
python attribution.py --lattice results/crown_cad/depth_0p42_g1_lattice.stl --quality 5 --volume 0.4 --edge 0.28 \
    --max-tets 320000 --extra-site g1_0p42_peak,-3.634,-9.054,-20.459 --out results/fine_depth_0p42_g1.json
python crease_check.py ../../../../cad/modules/Medium_Stiffness_96.step $CO/depth_0p42.step results/crown_cad/depth_0p70.step
mv results/crease_check.json results/crease_check_archived.json
python crease_check.py ../../../../cad/modules/Medium_Stiffness_96.step results/crown_cad/depth_0p42_g1.step results/crown_cad/depth_0p70_g1.step
mv results/crease_check.json results/crease_check_g1.json
python module_bend.py && python summarize.py && python plot_summary.py
```

`.npz` files next to each `attr_*.json` and `fine_*.json` hold the per-mode 3×3×15 gauge tensors for each site and radius. Archived closeout files are read only; all outputs go to this folder.
