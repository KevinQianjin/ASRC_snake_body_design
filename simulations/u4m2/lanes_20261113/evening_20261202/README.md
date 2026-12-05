# Evening 2 Dec 2026 — local rod-on-bore-exit-edge contact stress in the M5 hub rings

Run start **2026-12-02 20:02:38 EST (2026-12-03 01:02:38 UTC)**. Source revision `32b7852e8ce51e35f0620700a85bd1cbf8274f6c` (`origin/main`, which contains the 1 Dec evening branch through PR #55). [Evening Report](../../../../reports/daily/Evening_Report_2026_12_02.md) · [Next-run handoff](HANDOFF.md) · [Summary figure](results/evening_20261202_summary.png) · [Previous evening study](../evening_20261201/README.md)

![Summary](results/evening_20261202_summary.png)

## Why this study

The 1 Dec run put the resolved M5 NiTi-rod/bore-edge contact forces into the PA12 hub-ring strain screen. The far-field effect converged (`ring_1` +12%), but the strain **at the contact edge itself** did not: edge-centred gauges read 0.6–2.7% depending on the assumed load patch, and element peaks reached 10.6–13.4%. That is a contact-stress problem: a Ø1.80 mm rod bearing on a sharp or slightly rounded PA12 edge. The bore exit edge condition (sharp, chamfer or fillet) is not specified in the CAD or the build guide. This study is Priority 1 of the [1 Dec handoff](../evening_20261201/HANDOFF.md), first stage. It resolves the local contact pressure and sub-surface stress as a function of the edge radius r_e and compares them with the only PA12 strength value the repository cites.

## Method (`edge_submodel.py`)

1. **Geometry from the 1 Dec ring-frame export** (`../evening_20261201/results/*contact_loads*.jsonl`, 64 contact states):
   - The local rod axis comes from the two active contact samples. Tilt from the bore axis is **32.4°** at `ring_0` and **15.5°** at `ring_1` (state 1,843).
   - The tilts match the force directions: the force on `ring_0` is 32° from radial and the force on `ring_1` is 16°.
   - Bore radius is 4.20 mm, with exit faces at |z| = 1.525 mm in the ring frame and rod radius 0.90 mm, as in the coupled model. The 1 Dec CAD check measured 4.196–4.198 mm faceted bores with sharp exit edges at the STL resolution.
2. **Rounded edge.** The PA12 corner {ρ ≥ R_b, z ≤ z_f} is rounded with radius r_e using an exact signed-distance function. The straight rod keeps its axis direction and is translated along the common normal until it touches the fillet.
   - The tangent-plane gap g(x, y) between the undeformed rod cylinder and the rounded edge is computed **exactly by ray casting**. No curvature approximation is used.
   - The edge is a **saddle**: convex 1/r_e in the meridian and concave in the hoop. The first implementation clipped the concave side to the tangent plane. That bug made the peak pressure grow 4–5% with every grid doubling. It was fixed before the reported runs.
3. **Normal contact** uses a half-space boundary-element model:
   - Love's uniform-rectangle influence coefficients, FFT convolution and Polonsky–Keer conjugate gradient, with force control and frictionless contact.
   - E* = 1,750 MPa, combining PA12 E = 1,530 MPa, ν = 0.40 (repository value) and NiTi E = 40 GPa, ν = 0.33 (coupled-model value).
   - Two passes: a coarse pass finds the contact extent, then the window is set to 1.4× that extent at N = 64, 128 and 256.
4. **Sub-surface stress** in the PA12 superposes Boussinesq point-load solutions (ν = 0.40) for the converged cell forces. It is evaluated on the depth line under the pressure peak to find the maximum von Mises stress. It is also evaluated on 1,500 points in a **0.5 mm hemisphere** at the peak, whose mean strain tensor gives a gauge-like indicator.
5. **Forces.** By default, the **envelope** force over the 64 resolved states is held fixed over r_e (conservative): **23.88 N** on `ring_0` and **13.26 N** on `ring_1`, both at state 1,760. State 1,843's own forces (23.81 / 13.23 N) give results within 0.1%. The 30 Nov fillet re-solves reduced the force by 7.6% / 4.6% at r_e = 0.25 mm and 15.5% / 9.1% at 0.5 mm. `summarize.py` applies these reductions as a p ∝ F^(1/3) correction.
6. **Screens** (`summarize.py`):
   - The only PA12 strength cited in the repository is the EOS PA 2200 **tensile strength of 50 MPa**. It is used as an upper bound for yield, and 40 MPa is a sensitivity case.
   - Point-contact elastic **shakedown** limit p0 = 4.7k with k = σ_y/√3 = 28.9 MPa gives 136 MPa.
   - Rigid-plastic **flattening** carries the force at H = 2.8 σ_y. The flattening depth is the gap level whose overlap area equals F/H.

## Verification (`test_edge_submodel.py`, all pass)

- Sphere on flat versus Hertz, at N = 64 and 128: peak pressure, contact area and approach agree within **0.35%**. On-axis σ_z and σ_r at z/a = 0.3, 0.5 and 0.8 agree within **0.5%**.
- The rounded-edge SDF is exact for a sharp corner and a fillet.
- On the real `ring_0` geometry with r_e = 1 mm, the tangent-plane gap curvatures equal 1/R_rod − cos α/ρ across the rod (saddle) and 1/r_e along it within 0.005%. The contact normal is perpendicular to the rod axis.
- **Mesh convergence, N = 128 versus 256, all 16 ring and radius cases:** peak pressure differs by at most **0.10%**, and the 0.5 mm hemisphere strain by at most **4.4%**, which is Monte-Carlo noise. The handoff's 5% acceptance **passes**.

## Results (envelope force; elastic; N = 256)

| Ring, r_e (mm) | Peak p (MPa) | Mean p (MPa) | Max von Mises (MPa) @ depth | a/r_e | Half-space valid | 0.5 mm hemisphere strain | Force for p0 = shakedown (N) |
|---|---:|---:|---:|---:|:-:|---:|---:|
| `ring_0` 0.05 | 814 | 532 | 447 @ 0.035 mm | 6.4 | no | 1.37% | 0.11 |
| `ring_0` 0.25 | 399 | 270 | 225 @ 0.072 | 1.1 | no | 1.33% | 0.94 |
| `ring_0` 0.5 | **303** | 204 | **173** @ 0.092 | 0.50 | yes | 1.33% | 2.15 |
| `ring_0` 1.0 | 236 | 158 | 136 @ 0.115 | 0.22 | yes | 1.34% | 4.53 |
| `ring_0` 2.0 | 190 | 127 | 109 @ 0.117 | 0.15 | yes | 1.34% | 8.76 |
| `ring_0` 5.0 (hypothetical) | 148 | 98 | 83 @ 0.121 | 0.09 | yes | 1.30% | 18.4 |
| `ring_1` 0.05 | 609 | 315 | 316 @ 0.028 | 5.2 | no | 0.74% | 0.15 |
| `ring_1` 0.25 | 323 | 213 | 182 @ 0.061 | 0.92 | no | 0.73% | 0.98 |
| `ring_1` 0.5 | **246** | 165 | **140** @ 0.076 | 0.42 | yes | 0.73% | 2.23 |
| `ring_1` 1.0 | 191 | 128 | 110 @ 0.095 | 0.19 | yes | 0.73% | 4.72 |
| `ring_1` 2.0 | 153 | 102 | 88 @ 0.097 | 0.12 | yes | 0.74% | 9.21 |
| `ring_1` 5.0 (hypothetical) | 119 | 79 | 67 @ 0.100 | 0.08 | yes | 0.73% | 19.8 |

The full table, including r_e = 0.1 and 1.5 mm, is in `results/summary.json` and `results/summarize.log`. The **"Half-space valid"** column requires a/r_e ≤ 0.5. For a/r_e > 0.5 the contact wraps the rounded corner, so the elastic half-space result is only indicative and **under-estimates** the true elastic stress.

### Findings

1. **Elastic stresses at the edge exceed the PA12 strength at every edge radius that fits the 3.05 mm ring band.**
   - The maximum sub-surface von Mises stress is **2.2–8.9×** the 50 MPa tensile strength at `ring_0` and **1.8–6.3×** at `ring_1` for r_e = 0.05–2 mm.
   - The peak pressure exceeds the shakedown limit by **1.4–6.0×** (`ring_0`) and **1.1–4.5×** (`ring_1`).
   - The 30 Nov fillet force reduction changes this by only 2.6–5.5%: `ring_0` r_e = 0.5 mm goes 303 → 286 MPa.
   - The elastic contact stress cannot be accepted at these loads. The PA12 edge is expected to yield. Under the repeated ±175° yaw cycle, the edge is expected to ratchet or wear.
2. **Allowable force.** Using Hertzian scaling p ∝ F^(1/3), the edge stays below the shakedown limit only up to ≈ **2.2 N at r_e = 0.5 mm**, 4.5–4.7 N at 1 mm and 8.8–9.2 N at 2 mm. The demand is **23.9 N** on `ring_0` and **13.3 N** on `ring_1`. First yield (von Mises = 50 MPa) occurs at only 0.6 N for r_e = 0.5 mm and 1.2 N for r_e = 1 mm.
3. **Expected plastic flattening** under the rigid-plastic estimate, at H = 140 MPa for σ_y = 50 or 112 MPa for σ_y = 40:

   | Ring | r_e = 0.05 mm | 0.5 mm | 1 mm |
   |---|---:|---:|---:|
   | `ring_0` | 99–118 µm | 38–48 µm | 26–33 µm |
   | `ring_1` | 43–51 µm | 20–26 µm | 14–18 µm |

   This small permanent set enlarges the effective bore exit. On its own it would not close the M5 contact problem. These values are not a creep or wear prediction.
4. **The 0.5 mm hemisphere strain is independent of r_e** (1.30–1.37% at `ring_0`, 0.73–0.74% at `ring_1`), as expected from Saint-Venant's principle.
   - It lies between the 1 Dec FE edge gauges for the two patch assumptions: 1.12–2.69% at `ring_0` and 0.62–1.95% at `ring_1`.
   - It is **not the same gauge definition**. The half-space also ignores the corner's two free faces, which raise the strain. Treat it as a lower bound.
   - On this indicator, `ring_0` already exceeds the 1.2% screen.
5. **NiTi side.** The rod sees the same peak pressure, at most 814 MPa for a sharp edge in the elastic model. In practice PA12 yielding limits the pressure to H ≈ 110–140 MPa, so the rod surface is not the limiting member against PA12. **A metal insert would change this.** Hertz scaling p ∝ E*^(2/3) puts a steel/NiTi pair at roughly 7.7× the PA12 pressures, ≈ 1.8 GPa at r_e = 1 mm. That would need its own NiTi contact check before it is proposed.

### Design implication (for the designer gate; no CAD change was made)

A fillet or chamfer on the PA12 bore exit edge cannot make the present contact force acceptable. The scaling relation p ∝ (F E*² / R²)^(1/3) shows the available levers, in order of effect:
- **Reduce the contact force:** handoff Priority 2, bend redistribution so that M5 stays ≤ ~40° and the rod does not reach the edges.
- **Spread it into a conformal line contact.** A line-contact estimate with R' ≈ 1.09 mm (rod against the concave bore) needs ≥ ~0.9 mm of uniformly loaded rod length for shakedown, and ≥ ~4.8 mm to stay below 50 MPa. A flared exit would need a profile matched to the rod's ≈ 26 mm bend radius. This is not verified.
- **Use a bearing material and insert** with its own strength data.

No backbone end ferrule is proposed.

## Limitations

- Linear elastic half-space BEM. Not modelled: plasticity, viscoelasticity or creep, friction, wear, the corner's free faces, rod curvature (≈ 26 mm bend radius, ≈ 4% of the meridian curvature at r_e = 1 mm), or the ring's own flexibility at the submodel cut.
- The handoff's suggestion to drive a 3D solid submodel with boundary displacements from `ring_contact_fe.py` was **not done**. This is a first-stage contact-mechanics submodel.
- Forces come from the D0-frame, frictionless, sharp-edge coupled model (h = 1 mm). The follower-wrench variant remains unresolved.
- The only PA12 strength value is the EOS tensile strength. The printed lot's compressive yield, its hardness and its fatigue and creep data are unknown. The shakedown and flattening screens are textbook idealisations.
- This is a stride-20 targeted yaw subset, not a complete cycle. No hardware data.

## Reproduce

Python 3.13.x with numpy 2.5.3, scipy 1.18.1 and matplotlib 3.11.2; this run used Python 3.13 on 4 cores and 15 GiB. The full sweep takes ≈ 1.2 min.

```sh
cd simulations/u4m2/lanes_20261113/evening_20261202
python3.13 test_edge_submodel.py
L="../evening_20261201/results/contact_loads_s1760.jsonl ../evening_20261201/results/contact_loads_s1812.jsonl ../evening_20261201/results/contact_loads_s1843.jsonl ../evening_20261201/results/yaw_contact_loads_shard0of3.jsonl ../evening_20261201/results/yaw_contact_loads_shard1of3.jsonl ../evening_20261201/results/yaw_contact_loads_shard2of3.jsonl"
python3.13 edge_submodel.py --loads $L --radii 0.05 0.1 0.25 0.5 1.0 1.5 2.0 --grids 64 128 256 --out results/edge_submodel_envelope.jsonl
python3.13 edge_submodel.py --loads $L --radii 5.0 --grids 128 256 --out results/edge_submodel_large_radius.jsonl
python3.13 edge_submodel.py --loads $L --step 1843 --force state --radii 0.05 0.25 0.5 1.0 --grids 128 --out results/edge_submodel_s1843_state.jsonl
python3.13 summarize.py
```
