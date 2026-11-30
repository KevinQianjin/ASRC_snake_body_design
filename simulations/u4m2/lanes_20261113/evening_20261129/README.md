# Evening 29 Nov 2026 — matched M5 screen: crown gauge strain and rod/bore clearance

Run start **2026-11-29 20:01:51 EST (2026-11-30 01:01:51 UTC)**. Source revision `d4ab08bca6294785f03964937585ce4d9b5ae8d6` (`origin/main`, which contains the previous evening branch through PR #52). [Evening Report](../../../../reports/daily/Evening_Report_2026_11_29.md) · [Next-run handoff](HANDOFF.md) · [Summary figure](results/evening_20261129_summary.png) · [Previous evening study](../evening_20261128/README.md)

![Summary](results/evening_20261129_summary.png)

## Why this study

The 28 Nov evening study found that the M6 crown strain is set by M6 bend demand (47° FE end bend, 52° module bend), and that **M5 bends up to 90°** with the same `Medium_Stiffness_96` PA12 body. No matched M5 result existed. Two M5 checks were missing:

- the finite-gauge strain screen run on the same metric as M6;
- the rod/bore clearance. The ≥ 0.57 mm gap reported on 27 Nov is for **M6 loads only**.

This run fills both gaps without changing any physics model. It is Priority 1 of the [28 Nov handoff](../evening_20261128/HANDOFF.md).

## Method (reuse, with input substitution only)

1. **M5 mission loads.** `m5_rod_steps.py` repeats `evening_20261125/rod_steps.py` with the module index as a parameter (`body_bond.rod_rotations` hardcodes module 5 = M6). It is run over all 3,405 archived 500 g states (`cycle_closeout_20261119/results/yaw_pitch`).
   - **Check:** the M6 run reproduces the archived `rod_steps.npz` to **6.7e-16** (rotations) and **0** (wrenches).
   - **M5 values:** FE end bend up to **80.6°** (state 1,796), twist up to **17.2°**. Inner-guide station forces reach **27.6 N**, against 7.4 N for M6.
2. **Same FE body.** The FE crop (z = −44.9…40.9 mm) of `M5_lane_anchorB.stl` and `M6_lane_anchorC.stl` is **identical**: 0.0 mm vertex Hausdorff and the same 12,998 faces. The two STLs differ only beyond the crop planes, in the anchor ends. M5 and M6 also share the four mounted ribs (67.5/157.5/247.5/337.5°), the ±12 mm inner guides and the Ø1.80 mm NiTi rod with 15 mm sleeves and a 66 mm free length. [Identity check](results/m5_m6_body_identity.json)
   - **Consequence:** the archived M6 FE model (`native_control_lattice.stl`, NiTi sleeve backbone, 500 MPa bond, 15 linear load modes) applies unchanged. Only the load vectors differ.
3. **Gauge screen.** `module_gauges.py` runs `evening_20261128/attribution.py` unchanged in physics. Element-peak gauge sites are located at M5's own governing state, and the M6 peak sites are added as fixed sites.
   - **Check:** the same driver with M6 loads reproduces the archived **2.208% / 1.476%** exactly.
   - **Independent check:** archived M6 modal gauge tensors × M5 loads = **3.8712%**, identical to the new M5 run at the same site.
4. **Rod/bore clearance.** `m5_coupled.py` drives `morning_20261127/coupled_nonlinear.CoupledModel` unchanged: a corotational 7-segment lattice frame plus an extensible-elastica NiTi rod with unilateral bore contact. It runs with M5 loads over a stride-20 sweep, the per-phase maxima and the named states. Any state that does not converge is recorded as such, not dropped.
   - **Check:** the M6 run reproduces the archived morning values: 0.931 mm (step 1,866), 0.978 mm (h = 0.5 mm), 0.570 mm (follower wrench), 0 contacts in 186 states.
   - `linear_clearance.py` gives the linear superposition gap for comparison. `gap_anatomy.py` and `contact_refinement.py` inspect the contact states.

## Results

### 1. M5 crown and `ring_1` finite-gauge strain is 1.6–1.9× M6 (linear FE)

| Gauge (q7 tier, 147,498 tets) | M5 max | M6 max | M5/M6 | M5 states > 1.2% | M6 states > 1.2% | M5 governing phase |
|---|---:|---:|---:|---:|---:|---|
| Crown, own peak, 0.5 mm | **4.18%** (state 1,812) | 2.21% (1,884) | 1.89 | **1,600** | 1,077 | left yaw out/return |
| Crown, own peak, 1.0 mm | 2.37% | 1.26% | 1.87 | 986 | 153 | left yaw |
| Crown at M6 peak site, 0.5 mm | 3.87% | 2.21% | 1.75 | 1,711 | 1,077 | right/left yaw |
| `ring_1`, 0.5 mm | **2.37%** (1,779) | 1.48% (1,709) | 1.60 | 1,226 | 500 | left yaw |
| `ring_1`, 1.0 mm | 1.11% | 0.68% | 1.63 | 0 | 0 | left yaw |
| `ring3_arch`, 0.5 mm | 2.02% | 1.61% | 1.25 | 1,262 | 592 | pitch down |

- **Phase maxima, M5 crown 0.5 mm.** Loaded startup/straighten **1.73%**: M5 starts at a 46.9° FE bend, against 13.4° for M6. Insertion 0.31%, right yaw 3.79/3.83%, left yaw **4.18%**, pitch up 1.28%, pitch down 2.62%, withdrawal 0.31%.
- **Strain per degree** for bends > 10°: crown 0.5 mm **0.053%/°** for M5 vs 0.041%/° for M6. The first M5 state above 1.2% is at **27.7°**, against 27.2° for M6. M5 has a higher wrench share, so the strain-per-degree line is not common to both modules.
- **Load path at the M5 crown maximum.** End rotation gives **3.16%** on its own (bend-x 2.64%, bend-y 0.27%, twist 0.25%). The station-1 (+12 mm guide) force adds **+1.06%**, and guide wrenches alone give 1.40%. Removing the station moments changes the result by < 1% (4.14/4.18%). An ideal moment-free seat therefore cannot fix this either. Removing the station-1 force would give 3.12%.
- **Element-centroid peaks** (not gauge values): 7.16% at q7 and 7.46% at the fine tier, M5 crown. For comparison, the 18 Nov nonlinear M5 shell reported 9.6% local face strain at 72°. That is a different metric and is not directly comparable.
- **Mesh tiers.** Fine tier: q5 / 0.40 mm³ / 0.28 mm local edge, 224,448 tets, 7.5 GiB, 117 s. At the same fixed centres, the 0.5/1.0 mm gauges change by at most **1.3%**. The crown peak changes from 4.178 to 4.183%, and `ring_1` from 2.365 to 2.363%. The fine tier's own element-peak site moves by 0.25 mm and reads 4.38% (+4.8%). That is still within the 5% acceptance. [Summary JSON](results/summary.json)

### 2. M5 rod/bore clearance is not demonstrated: the coupled model predicts rod contact in ±175° yaw

**Stride-20 sweep, all 171 states completed** (`sweep_shard.py`, 2 shards, checkpointed; [rows](results/sweep_M5_shard0of2.jsonl), [rows](results/sweep_M5_shard1of2.jsonl)):

- **126 converged** (|g| ≤ 1e-5). **45 did not converge**; all 45 are yaw-phase states at 44–81° M5 bend, and they are reported, not dropped.
- Of the converged states, **17 have rod/bore contact** (51–81° bend, every one in a ±175° yaw phase). **21 are below the 0.25 mm acceptance.** The first falls below it at state 600 (42.9°, 0.10 mm).
- The worst converged gap is **−0.465 mm** at `ring_0`, state 1,780 (left yaw out, 81.0°). This is a node-only contact measure; see the anatomy below. The peak NiTi bending strain is **3.77%**.
- Per phase:

  | Phase | Minimum converged gap |
  |---|---:|
  | Startup | 1.53 mm (46.9°) |
  | Insertion / withdrawal | 2.78 / 2.76 mm |
  | Right yaw (out / return) | −0.21 / −0.45 mm |
  | Left yaw (out / return) | −0.47 / −0.46 mm |
  | Pitch up | 1.35 mm |
  | Pitch down / return | 0.63 / **0.37 mm** (64.8°, no contact) |

- Pitch down reaches 65° without contact, while yaw makes contact from ≈ 51°. The bend **direction** relative to the ring/rod geometry matters, not only the angle.

Key states (coupled model, h = 1 mm, D0-frame station wrenches):

| State (phase) | M5 D1 rotation | Min gap | Ring | Contact force | NiTi peak bending strain | Rod axial force | Converged |
|---|---:|---:|---|---:|---:|---:|---|
| 0 (straighten) | 46.9° | 1.528 mm | `ring_0` | 0.0 N | 1.45% | +1.7 N | yes |
| 166 (entry) | 8.2° | 2.783 mm | `ring_1` | 0.0 N | 0.29% | +0.1 N | yes |
| 825 (right_out) | 77.9° | -0.446 mm | `ring_0` | 17.1 N | 3.62% | +16.3 N | yes |
| 895 (right_out) | 80.9° | -0.464 mm | `ring_0` | 22.5 N | 3.76% | +17.8 N | yes |
| 931 (right_return) | 80.9° | -0.465 mm | `ring_0` | 22.7 N | 3.76% | +17.9 N | yes |
| 1001 (right_return) | 77.9° | -0.354 mm | `ring_0` | 273.4 N | 3.60% | +33.7 N | **no** (|g| = 3.9e+02; values are not equilibria) |
| 1709 (left_out) | 78.0° | -0.452 mm | `ring_0` | 89.2 N | 3.67% | +279.9 N | **no** (|g| = 3.5e+02; values are not equilibria) |
| 1779 (left_out) | 81.0° | -0.465 mm | `ring_0` | 22.7 N | 3.76% | +17.9 N | yes |
| 1796 (left_out) | 80.8° | -0.149 mm | `ring_1` | 74.9 N | 3.13% | +79.7 N | **no** (|g| = 1.5e+02; values are not equilibria) |
| 1812 (left_return) | 81.0° | -0.466 mm | `ring_0` | 23.1 N | 3.78% | +19.1 N | **no** (|g| = 9.6e-01; values are not equilibria) |
| 1813 (left_return) | 81.0° | -0.465 mm | `ring_0` | 22.8 N | 3.77% | +17.9 N | yes |
| 1843 (left_return) | 79.9° | -0.141 mm | `ring_1` | 13.3 N | 3.26% | +78.5 N | **no** (|g| = 1.2e+02; values are not equilibria) |
| 1866 (left_return) | 80.1° | -0.465 mm | `ring_0` | 17.9 N | 3.80% | +29.5 N | **no** (|g| = 6.3e+00; values are not equilibria) |
| 1869 (left_return) | 79.9° | -0.466 mm | `ring_0` | 22.6 N | 3.78% | +21.1 N | **no** (|g| = 8.0e-01; values are not equilibria) |
| 1884 (left_return) | 78.0° | -0.451 mm | `ring_0` | 18.6 N | 3.66% | +16.8 N | yes |
| 2390 (pitch_up) | 29.3° | 1.147 mm | `ring_1` | 0.0 N | 1.22% | +2.3 N | yes |
| 2391 (pitch_up_return) | 29.0° | 1.168 mm | `ring_1` | 0.0 N | 1.21% | +2.2 N | yes |
| 2819 (pitch_down) | 64.8° | 0.352 mm | `ring_1` | 0.0 N | 2.39% | +6.4 N | yes |
| 2820 (pitch_down_return) | 64.6° | 0.367 mm | `ring_1` | 0.0 N | 2.38% | +6.3 N | yes |
| 3099 (exit) | 8.1° | 2.762 mm | `ring_1` | 0.0 N | 0.29% | +0.1 N | yes |

The M6 reference from the same driver has a minimum gap of **0.931 mm** (`ring_1`, step 1,866). It reports no contact and a peak NiTi strain of 1.71%.

**Anatomy of the M5 contact (state 895, h = 1 mm, converged |g| = 1e-7).** Three rod nodes sit inside each of the `ring_0` and `ring_1` bore bands. They rest on the bore wall (node gap −0.0006 / −0.0005 mm) with a penalty contact force of 22.5 N. The rod then leaves each band at a larger radius (3.83 mm at the next node outside `ring_0`, against the 3.30 mm radial clearance). The reported **−0.46 mm** comes from a sub-sample between nodes at the band end (z = +1.43 of ±1.525 mm). It is the rod wrapping the **bore exit edge**. The model penalises nodes only and has no edge contact, so the −0.46 mm is a discretisation measure and **not** a physical penetration. It does show that the rod reaches both bore walls and would bear on the bore end edge. [Gap anatomy](results/gap_anatomy.json)

- **Convergence.** At h = 0.5 mm, step 895 does not converge (|g| = 574). With follower-frame station wrenches, the contact states do not converge at either h (|g| 4e2–2e4). Contact force, NiTi strain and rod axial force at M5 contact states are therefore **unresolved**. Only the *existence* of zero clearance is a robust result, because it appears in every converged D0-frame solution in the yaw phases. [Refinement runs](results/contact_refinement.json)
- **Linear superposition** (`linear_clearance.py`). M6: **0.650 mm** minimum (step 1,866, `ring_1`), consistent with the archived 0.664 mm. M5: **−6.7 mm**. This is physically meaningless: linear kinematics at 80° is invalid. Its only use is to confirm that the linear model cannot screen M5. For M5 states at ≤ 30° bend, the linear minimum is 0.84 mm. [Linear clearance](results/linear_clearance.json)

## Interpretation

- **M5, not M6, governs both PA12 strain and rod/bore clearance.**
- At 81° M5 bend, the Ø1.80 mm NiTi rod closes the 3.30 mm radial clearance at `ring_0` and `ring_1`. Contact means the hub-ring bore edge carries rod load. The 27 Nov hub-strain FE and this gauge screen both assume **no contact force**, so the M5 strain values above are unconservative in the contact states.
- The closed-loop 500 g path (pointing, rope tensions 2.90–21.55 N, tank gaps ≥ 7.09/7.45 mm) is a rod/controller result. It is unchanged, but it does not include rod-bore contact in M5.
- The only lever that scales both problems is **M5 bend demand** (≈ 81° of the ±175° yaw). Strain and gap both follow bend angle; guide wrenches add ~25% to the crown strain. This makes the 28 Nov Priority 2 (bend redistribution toward U1–U4) more urgent, and it now needs an M5 target as well as an M6 one.

## Limitations

- Linear elastic lattice FE beyond ~30° is a **screening estimate**. Nonlinear lattice response at 81° is not included.
- The M5 guide joint is modelled as the M6 bonded land. The installed M5 uses the retained ±12 mm assemblies (`m5_retained_seat_20261118`). Removing the station moments changes the crown gauge by < 1%, but local land rotation constraint is not bracketed.
- The coupled model uses the linear corotational lattice calibration (exact at ≤ 15°), node-only penalty bore contact and no bore-edge contact. Contact states do not converge under follower wrenches or at h = 0.5 mm.
- Gauges are numerical volume averages. 1.2% and 0.98% are screening references, not measured PA12 fatigue limits.
- No CAD, guide position, rope routing, mass, payload (500 g) or U4+M2 change, and no backbone end ferrule. No hardware data.

## Reproduce

Python 3.13; numpy 2.5.3, scipy 1.18.1, tetgen 0.8.4, cvxopt 1.3.3, pymetis 2025.2.2, trimesh 5.2.2, rtree 1.4.1, matplotlib 3.11.2 (cadquery 2.7.0 installed but not used). Host: 4 cores, 15 GiB.

```sh
cd simulations/u4m2/lanes_20261113/evening_20261129
python m5_rod_steps.py M6 M5                       # ~20 s; M6 must reproduce ../evening_20261125/results/rod_steps.npz
NC=../closeout_20261128/results/crown_cad/native_control_lattice.stl
R=d4ab08bca6294785f03964937585ce4d9b5ae8d6
OPENBLAS_NUM_THREADS=4 python module_gauges.py M5 --lattice $NC --peak-step 1796 --steps 1796 1843 1884 --revision $R --out results/m5_q7.json
OPENBLAS_NUM_THREADS=4 python module_gauges.py M6 --lattice $NC --peak-step 1869 --revision $R --out results/m6_q7_repro.json
OPENBLAS_NUM_THREADS=4 python module_gauges.py M5 --lattice $NC --peak-step 1812 --steps 1796 1812 1843 --quality 5 --volume 0.4 \
    --edge 0.28 --max-tets 320000 --extra-site m5_q7_crown_peak,-2.64,-9.45,-20.43 --extra-site m5_q7_ring_1,-3.79,-11.44,-5.19 \
    --revision $R --out results/m5_fine.json
python linear_clearance.py
OPENBLAS_NUM_THREADS=1 python m5_coupled.py M6 --out results/coupled_M6.json   # ~6.5 min
OPENBLAS_NUM_THREADS=1 python m5_coupled.py M5 --out results/coupled_M5.json   # slow: contact states retry
OPENBLAS_NUM_THREADS=1 python gap_anatomy.py
OPENBLAS_NUM_THREADS=1 python contact_refinement.py
python summarize.py && python plot_summary.py
```

Each q7 FE solve takes ~75 s and 5.0 GiB, and the fine tier ~117 s and 7.5 GiB. Run them one at a time. The `.npz` files next to each gauge JSON hold the per-mode 3×3×15 gauge tensors. The archived studies are read only, and all outputs go to this folder.
