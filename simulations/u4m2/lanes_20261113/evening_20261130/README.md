# Evening 30 Nov 2026 — M5 rod/bore contact resolved with segment-to-bore and bore-edge contact

Run start **2026-11-30 20:02:17 EST (2026-12-01 01:02:17 UTC)**. Source revision `0f53068` (`origin/main`, PR #53, which contains the 29 Nov evening branch). [Evening Report](../../../../reports/daily/Evening_Report_2026_11_30.md) · [Next-run handoff](HANDOFF.md) · [Summary figure](results/evening_20261130_summary.png) · [Previous evening study](../evening_20261129/README.md)

![Summary](results/evening_20261130_summary.png)

## Why this study

The [29 Nov handoff](../evening_20261129/HANDOFF.md), Priority 1. The archived coupled body + NiTi-rod model (`morning_20261127/coupled_nonlinear.CoupledModel`) put the M5 rod on the `ring_0`/`ring_1` bores in ±175° yaw. However, its contact states did not converge at h = 0.5 mm or with follower wrenches, so contact force, NiTi strain and rod force were unresolved. Its contact penalises only rod **nodes inside a bore band**. A node that leaves the band stops feeling the ring, so the bore exit edge and the ring end face do not exist in that model.

## Method — `edge_contact.EdgeContactModel` (subclass; the archived file is not edited)

Inherited unchanged from the archived model:
- the body energy (7-segment corotational frame with archived `K_locals`);
- the extensible-elastica NiTi rod (Ø1.80 mm, E = 40 GPa, 66 mm free length, rigid at both sleeve tips);
- the ring bands (Ø8.40 bores, 3.05 mm long), mission loads (`evening_20261129/results/rod_steps_M5.npz`) and D0-frame station wrenches.

Replaced:

1. **Ring solid instead of a node-in-band test.** Each hub ring is the axisymmetric solid `{rho ≥ 4.20 mm, |z| ≤ 1.525 mm}` in its corotated frame, with an optional bore-edge fillet radius `r_edge`. The rod centre-line gap is `dist(point, ring solid) − 0.90 mm`.
   - The distance to a convex set is C¹ outside it, so the bore wall, the bore exit edge and the end face form one smooth contact surface.
2. **Segment (line) contact.** The penalty is integrated along every rod element at 8 points per element, using a per-length penalty `k_l = 2×10⁴ N/mm²`. Unlike the archived per-node penalty, this does not change with h.
3. **Exact contact torque on ring rotation vectors.** It uses the SO(3) left Jacobian; the archived form is valid only for small rotations.
4. **Hessian.** Body columns use central differences. The archived forward difference left O(10) N/mm noise on rod modes of ~0.02 N/mm stiffness, which stalled Newton. Body/rod coupling comes from the symmetry of the conservative rod + contact energy.
5. **Solver.** Adaptive load continuation from λ = 0 with contact always active, and Newton with Armijo line search on the total potential (eigenvalue-shifted only where the Hessian is indefinite). A final plain-Newton polish brings |g| to ≈ 1e-7.
6. **Follower wrenches.** Homotopy μ: 0 → 1 from the converged D0-frame solution.

Checks (`test_edge_contact.py`, all pass):
- the distance function matches the analytic value and its finite-difference gradient (sharp and filleted edges);
- the contact gradient equals the finite difference of the contact energy, including ring rotations at random poses;
- the full gradient equals the finite difference of the total potential.

## Results

### 1. M6 reproduction (exact)

The new solver converges to the archived M6 equilibria with |g| ≈ 4e-8. The configurations agree to 9.5e-9 mm ([check](results/m6_metric_check.txt)).

| M6 state | Archived gap (within band) | New gap (edge-inclusive) | NiTi peak | Rod force |
|---|---:|---:|---:|---:|
| 1,866 | 0.9312 mm | 0.9213 mm | 1.71% (archived 1.71%) | +3.52 N (archived +3.52 N) |
| 1,709 | 1.1099 mm | 1.0985 mm | 1.67% | +3.24 N |
| 1,869 | 0.9472 mm | 0.9371 mm | 1.71% | +3.51 N |

The archived within-band metric, evaluated on the new solution, returns exactly 0.9312 mm. The 0.01 mm reduction is the bore exit edge, which the archived metric ignored.

### 2. Handoff acceptance: states 895 and 1,779 (D0-frame wrenches, sharp edge)

| State | h (mm) | \|g\| | `ring_0` | `ring_1` | Σ\|F\| | NiTi peak | Rod axial force | Max penetration |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 895 | 1.0 | 6.9e-8 | 22.29 N | 12.17 N | 34.46 N | 3.34% | +19.80 N | 0.006 mm |
| 895 | 0.5 | 1.3e-7 | 23.69 N | 12.10 N | 35.79 N | 3.27% | +20.10 N | 0.008 mm |
| 1,779 | 1.0 | 9.9e-8 | 22.47 N | 12.28 N | 34.74 N | 3.35% | +19.84 N | 0.006 mm |
| 1,779 | 0.5 | 1.5e-6 | 23.85 N | 12.22 N | 36.07 N | 3.27% | +20.12 N | 0.008 mm |

- **Changes from h = 1.0 to h = 0.5 mm:**

  | State | Contact force | NiTi strain | Rod force |
  |---|---:|---:|---:|
  | 895 | +3.9% | −2.3% | +1.5% |
  | 1,779 | +3.8% | −2.3% | +1.4% |

  The < 5% criterion **passes for D0-frame wrenches**.
- **Edge, not wall, contact.** The contacting centre-line points lie at |z_local| ≈ 1.7–2.1 mm, beyond the 1.525 mm half-band.
  - The rod bows outward between the two rings and bears on the bore exit edges facing each other: `ring_0` at +z, `ring_1` at −z.
  - At `ring_0` the edge force is about 3.0 / −18.5 / +12.1 N (x/y/z, world). It has a large axial component.
- **Follower-wrench variant: fails** (see Failures).

### 3. Sensitivities (state 895; 1,779 within 1%)

| Variant | Σ\|F\| | NiTi peak | Rod force |
|---|---:|---:|---:|
| Baseline: sharp edge, k_l = 2×10⁴ N/mm² | 34.46 N | 3.34% | +19.80 N |
| k_l × 5 | 34.14 N (−0.9%) | 3.34% | +19.51 N |
| Bore-edge fillet 0.25 mm | 32.21 N (−6.5%) | 3.41% | +19.76 N |
| Bore-edge fillet 0.5 mm | 29.87 N (−13.3%) | 3.47% | +19.71 N |
| Legacy small-rotation contact torque | does not converge (λ = 0.487) | — | — |

The fillet radii are hypothetical: the printed hub-ring bore-edge condition is not documented in the CAD.

### 4. Other key M5 states (h = 1, D0, all converged)

| State | Phase | Bend | Gap | Σ\|F\| (`ring_0`/`ring_1`) | NiTi peak | Rod force |
|---|---|---:|---:|---:|---:|---:|
| 0 | startup | 46.9° | **+1.454 mm** | 0 | 1.45% | +1.73 N |
| 1,780 | left yaw | 81.0° | contact | 34.98 N (22.64 / 12.34) | 3.35% | +19.86 N |
| 1,812 | left yaw | 81.0° | contact | 35.27 N (22.81 / 12.46) | 3.36% | +20.03 N |
| 1,843 | left yaw | 79.9° | contact | **37.04 N** (23.81 / 13.23) | 3.40% | +20.95 N |
| 1,884 | left return | 78.0° | contact | 30.48 N (19.26 / 11.22) | 3.29% | +18.31 N |
| 2,819 | pitch down | 64.8° | **+0.335 mm** | 0 | 2.39% | +6.38 N |

In the 29 Nov run, 1,812 did not converge.

### 5. Targeted M5 yaw subset (70 states, **not a complete cycle**)

The subset is every stride-20 state where the archived model gave a gap < 0.5 mm or did not converge: 69 yaw states plus pitch-down state 2,820. Runs used h = 1 mm and a sharp edge.

- **Convergence:** **70 / 70 converge** (|g| ≤ 1.7e-7). The archived model converged 25 of the same 70.
- **Contact:**
  - 62 states are in contact, all in the four yaw phases;
  - `ring_1` engages first, at **44.1°** M5 FE end bend;
  - `ring_0` engages from **65.1°**;
  - the gap is below 0.25 mm from **40.2°**.
- **Envelope:**

  | Quantity | Maximum |
  |---|---:|
  | Σ\|F\| | **37.1 N** (`ring_0` 23.9 N, `ring_1` 13.3 N; state 1,760, 80.2°) |
  | NiTi peak bending strain | **3.40%** |
  | Rod axial force | +20.9 N |
  | Mean sleeve bond shear | 0.24 MPa |
  | Penetration | 0.008 mm |

- **Per phase:**

  | Phase | States | Max Σ\|F\| | Max NiTi |
  |---|---:|---:|---:|
  | Right out | 17 | 36.2 N | 3.38% |
  | Right return | 17 | 36.6 N | 3.39% |
  | Left out | 17 | 37.1 N | 3.40% |
  | Left return | 18 | 36.7 N | 3.39% |
  | Pitch down (2,820) | 1 | 0 (gap 0.349 mm) | 2.38% |

- **Comparison with the 17 archived converged contact states:**
  - the resolved contact force is 1.06–2.43× higher;
  - NiTi strain is 0.14 percentage points lower on average. Above ~65° the archived node model overstated it (3.76% vs 3.4%), because its rod wrapped the unmodelled edge.

### Failures and unresolved items

- **Follower-wrench homotopy stalls** (state 895):
  - at μ = 0.021 (h = 1) and μ = 0.137 (h = 0.5);
  - direct follower continuation also stalled at λ = 0.49;
  - 1,779 follower was not run.

  Whether this is the solver or a real loss of equilibrium under follower guide wrenches is not determined. Rows are in `results/follower.jsonl` and `results/accept_h1.jsonl`, with `converged: false`.
- **Superseded solver iterations:** three, kept under `results/superseded_solver_v*`.
- **Container restart:** at ≈ 20:37 EST it killed the running jobs. They were resumed from their JSONL checkpoints.


## Reproduce

Python 3.13.x with numpy 2.5.3 and scipy 1.18.1. The imported archive chain also needs `trimesh tetgen==0.8.4 python-fcl numba clarabel cvxopt pymetis manifold3d shapely networkx rtree vtk triangle cadquery cadquery-ocp==7.8.1.1.post1`. Use `OMP_NUM_THREADS=1` and one process per core.

```sh
cd simulations/u4m2/lanes_20261113/evening_20261130
python3.13 test_edge_contact.py
python3.13 edge_contact.py --module M6 --steps 1866 1709 1869 --out results/m6_repro.jsonl
python3.13 edge_contact.py --module M5 --steps 895 1779 --h 1.0 --out results/accept_h1.jsonl
python3.13 edge_contact.py --module M5 --steps 895 1779 --h 0.5 --out results/accept_h05.jsonl
python3.13 edge_contact.py --module M5 --steps 895 1779 --r_edge 0.25 0.5 --out results/edge_radius.jsonl
python3.13 edge_contact.py --module M5 --steps 895 1779 --k_l 1e5 --out results/penalty.jsonl
python3.13 edge_contact.py --module M5 --steps 895 --legacy_rot --out results/legacy_rot.jsonl
python3.13 edge_contact.py --module M5 --steps 1780 1812 1843 1884 2819 0 --out results/key_states.jsonl
python3.13 edge_contact.py --module M5 --steps 895 --h 1.0 0.5 --follower_only --out results/follower.jsonl
BUDGET=3300 ./yaw_subset.sh        # 4 checkpointed shards, results/yaw_subset_shard*of4.jsonl
python3.13 summarize.py            # results/summary.json + summary figure
```

All JSONL outputs are append-and-skip checkpoints; rerunning resumes. `results/superseded_solver_v2/` (which holds `v1/`) and `results/superseded_solver_v3/` keep the outputs of the three superseded solver iterations described in the Evening Report. They are evidence of the failed attempts and are not used in any result.
