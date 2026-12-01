# Evening Engineering Report — 2026-11-30

**Run:** scheduled evening run (20:01 US Eastern).
- **Start:** **2026-11-30 20:02:17 EST (2026-12-01 01:02:17 UTC)**.
- **Deadline (2 hours):** **22:02:17 EST (03:02:17 UTC)**.
- **Model:** the configured execution model is Claude Opus 5.5. The session's metadata tool was not available inside the run, so the serving model could not be independently verified.

**Reporting interval:** from the previous evening run's start, **2026-11-29 20:01:51 EST (2026-11-30 01:01:51 UTC)**, to this run's start cutoff, **2026-11-30 20:02:17 EST (2026-12-01 01:02:17 UTC)**, plus this run's own results.

**Branch:** `claude/great-goodall-1wf2yh`. `origin/main` already contained it (PR #53), so it was fast-forwarded to `origin/main` at `0f53068` before work began.

[Study and commands](../../simulations/u4m2/lanes_20261113/evening_20261130/README.md) · [Next-run handoff](../../simulations/u4m2/lanes_20261113/evening_20261130/HANDOFF.md) · [Summary figure](../../simulations/u4m2/lanes_20261113/evening_20261130/results/evening_20261130_summary.png) · [Previous Evening Report](Evening_Report_2026_11_29.md)

## Summary

- **The M5 rod/bore contact is now resolved for D0-frame station wrenches.** The archived coupled model had no bore edge, so its M5 contact states did not converge. A new segment-to-bore + bore-edge contact model replaces its contact law, and it reproduces the archived M6 equilibrium to 1e-8 mm.
- **States 895 and 1,779 converge at h = 1.0 and 0.5 mm.**
  - Contact force, NiTi strain and rod force change by ≤ 3.9% between the two, so the handoff's < 5% acceptance **passes**.
  - The rod bears on the **facing bore exit edges** of `ring_0` and `ring_1`, not on the bore wall.
- **Values at about 81° M5 bend:**
  - Σ\|F\| ≈ **35 N** (`ring_0` ≈ 22–24 N with ≈ 12 N axial; `ring_1` ≈ 12 N);
  - NiTi peak **3.3–3.4%** (the archived value was 3.76%);
  - rod force ≈ +20 N.
- **Targeted yaw subset (70 states, not a complete cycle):**
  - **70/70 converge** (archived: 25/70);
  - contact starts at **44.1°** (`ring_1`), and `ring_0` joins from 65.1°;
  - maxima are **37.1 N**, 3.40% and +20.9 N;
  - startup (1.45 mm) and pitch down (0.34 mm) stay clear.
- **Not resolved:**
  - the **follower-wrench** variant does not converge (the homotopy stalls at μ ≤ 0.14);
  - the edge loads are **not yet in any ring strain screen**, so the 29 Nov `ring_1`/crown gauges are unconservative for M5.
- No CAD, guide, rope, mass or 500 g payload change, no backbone end ferrule and no hardware data.

## 1. Repository updates in the interval (already on GitHub before this run)

Each change is counted once, even where it appears on more than one branch.

| When (ET / UTC) | Change | Where |
|---|---|---|
| 2026-11-29 21:20:58–21:21:07 EST (30 Nov 02:20:58–02:21:07 UTC) | **29 Nov Evening Report**, from the previous run and already reported there. M5 crown 0.5 mm gauge 4.18% (M6 2.21%); the archived coupled model puts the M5 NiTi rod on the `ring_0`/`ring_1` bores in ±175° yaw, with contact force unresolved. | `77f187c`, `477e9da` → PR #53 → `main` at 2026-11-30 03:12:48 EST (08:12:48 UTC), `0f53068` |

There is no 30 Nov Morning Report and no other engineering commit in the interval. Every other branch was checked: `codex/guide-validation` and the `m6-*` branches are already contained in `main`, `codex/tank-inspection-station` (visualization only) is unchanged since 29 Nov, and `claude/sharp-planck-drw6nf` equals `main`.

## 2. Priority chosen and why

The 29 Nov handoff's Priority 1, **resolve the M5 rod/bore contact properly**, was taken unchanged. The user priority is guide/body and rope/end-region interference. The M5 rod touching the hub-ring bores is exactly such an interference, and its force was unknown.
- Priority 2 (bend redistribution) needs a trusted contact model to evaluate its gap target.
- Priority 3 (designer gate on bore geometry) needs the contact forces and the edge-radius sensitivity that this run produces.

## 3. New work in this run

### 3.1 Why the archived contact model could not converge

The archived `CoupledModel` penalises rod **nodes** lying inside a 3.05 mm bore band. Diagnosis in this run found four defects:

1. **No bore exit edge or ring end face.** A node that slides past the band end stops feeling the ring, so the rod can wrap the edge with no resistance. The new model shows that the real M5 contact is exactly there: at the edge, not on the bore wall (§3.3).
2. **Contact torque on ring rotations uses the small-rotation form.** It is not the gradient of any energy at 20–40° ring rotation. Run in the new solver with that form alone, state 895 stops at λ = 0.49.
3. **Forward-difference body Hessian.** It carries O(10) N/mm noise, while the softest rod modes are ~0.02 N/mm. This alone stalls Newton.
4. **Contact switched on only after a contact-free solve.** Newton therefore starts from several millimetres of penetration.

### 3.2 New model: `EdgeContactModel` (subclass; archived file untouched)

Body and rod energies, calibration, ring geometry and loads are inherited unchanged. Each hub ring is the axisymmetric solid `{rho ≥ 4.20, |z| ≤ 1.525 mm}` in its corotated frame, with an optional bore-edge fillet.

| Feature | Detail |
|---|---|
| Contact distance | Centre-line distance to the ring solid, minus 0.90 mm. This is C¹, and covers wall, edge and face. |
| Contact type | Segment contact, 8 points per element, per-length penalty 2×10⁴ N/mm² |
| Ring-rotation torque | Exact SO(3) left Jacobian |
| Body Hessian | Central-difference |
| Solver | Energy-Armijo Newton with an eigenvalue shift only when indefinite, adaptive continuation, final Newton polish |
| Follower wrenches | D0 → follower homotopy |

Unit checks pass (`test_edge_contact.py`). They compare the distance function, the contact gradient (including ring rotations) and the full gradient against finite differences of the energy.

**Reproduction:** with M6 loads, the new solver converges (|g| ≈ 4e-8) to the archived equilibrium. The two configurations differ by ≤ 9.5e-9 mm.

| M6 state | Archived within-band gap | New edge-inclusive gap | NiTi peak | Rod force |
|---|---:|---:|---:|---:|
| 1,866 | 0.9312 mm | 0.9213 mm | 1.71% | +3.52 N |
| 1,709 | 1.1099 mm | 1.0985 mm | 1.67% | +3.24 N |
| 1,869 | 0.9472 mm | 0.9371 mm | 1.71% | +3.51 N |

- The archived within-band metric, evaluated on the new solution, gives exactly 0.9312 mm.
- The ~0.01 mm reduction is the bore exit edge, which the archived metric ignored.
- NiTi strain and rod force are identical to the archive.

### 3.3 M5 contact states resolved (handoff acceptance)

The tables below use D0-frame station wrenches and a sharp bore edge. All rows converge to |g| ≤ 1.5e-6.

| State | h | Bend | `ring_0` force | `ring_1` force | Σ\|F\| | NiTi peak | Rod axial force | Penetration |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 895 (right yaw) | 1.0 | 80.9° | 22.29 N | 12.17 N | 34.46 N | 3.34% | +19.80 N | 0.006 mm |
| 895 | 0.5 | 80.9° | 23.69 N | 12.10 N | 35.79 N | 3.27% | +20.10 N | 0.008 mm |
| 1,779 (left yaw) | 1.0 | 81.0° | 22.47 N | 12.28 N | 34.74 N | 3.35% | +19.84 N | 0.006 mm |
| 1,779 | 0.5 | 81.0° | 23.85 N | 12.22 N | 36.07 N | 3.27% | +20.12 N | 0.008 mm |

**Changes from h = 1.0 to h = 0.5 mm:**

| State | Contact force | NiTi strain | Rod force |
|---|---:|---:|---:|
| 895 | +3.9% | −2.3% | +1.5% |
| 1,779 | +3.8% | −2.3% | +1.4% |

The handoff's < 5% acceptance **passes for the D0-frame wrenches**.

**Where and how the rod bears:**
- The rod bears on the **bore exit edges that face each other**: the +z edge of `ring_0` and the −z edge of `ring_1`. The contacting centre-line points lie at |z_local| ≈ 1.7–2.1 mm, beyond the 1.525 mm half-band.
- The rod bows outward across the 13.5 mm gap between the two rings. Edge, not wall, contact is what the archived node-in-band test could not represent.
- At `ring_0` the force has a large **axial** component, about 12 N of 22 N. This is a ring-edge load direction that no previous strain screen has included.
- The archived values (h = 1, non-physical −0.46 mm "gap") were 22.5 N contact force, 3.76% NiTi strain and +17.8 N rod force. The new resolved values are 34.5 N, 3.34% and +19.8 N.

**Sensitivities (state 895; state 1,779 within 1%):**

| Variant | Σ\|F\| | Change | NiTi peak | Rod force |
|---|---:|---:|---:|---:|
| Sharp edge (baseline) | 34.46 N | — | 3.34% | +19.80 N |
| Penalty ×5 (10⁵ N/mm²) | 34.14 N | −0.9% | 3.34% | +19.51 N |
| Bore-edge fillet r = 0.25 mm | 32.21 N | −6.5% | 3.41% | +19.76 N |
| Bore-edge fillet r = 0.5 mm | 29.87 N | −13.3% | 3.47% | +19.71 N |

- The fillet values are **CAD-unverified**: the hub-ring bore-edge condition in the print is not documented.
- The penetration is 0.002–0.008 mm, so the penalty is effectively rigid.

**Other key states (h = 1, D0):**

| State | Phase | Bend | Gap / Σ\|F\| (`ring_0`/`ring_1`) | NiTi peak | Rod force |
|---|---|---:|---:|---:|---:|
| 0 | startup | 46.9° | +1.454 mm, no contact | 1.45% | +1.73 N |
| 1,780 | left yaw | 81.0° | 34.98 N (22.64 / 12.34) | 3.35% | +19.86 N |
| 1,812 | left yaw | 81.0° | 35.27 N (22.81 / 12.46) | 3.36% | +20.03 N |
| 1,843 | left yaw | 79.9° | **37.04 N** (23.81 / 13.23) | 3.40% | +20.95 N |
| 1,884 | left return | 78.0° | 30.48 N (19.26 / 11.22) | 3.29% | +18.31 N |
| 2,819 | pitch down | 64.8° | +0.335 mm, no contact | 2.39% | +6.38 N |

State 1,812 did not converge in the 29 Nov run.

### 3.4 Targeted M5 yaw subset (not a complete cycle)

This is a targeted subset, not a complete cycle. It covers the 70 stride-20 states where the archived model gave a gap < 0.5 mm or did not converge: 69 states in the right/left yaw out/return phases plus pitch-down state 2,820. Runs used h = 1 mm and a sharp edge, in 4 checkpointed shards.

- **Convergence:** **70/70 converge** (|g| ≤ 1.7e-7). The archived model converged only 25 of the same states.
- **Contact:**
  - 62 states are in contact, all in yaw;
  - `ring_1` engages first, at **44.1°** M5 FE end bend;
  - `ring_0` engages from **65.1°**;
  - the edge-inclusive gap is below 0.25 mm from **40.2°**.
- **Envelope:**

  | Quantity | Maximum |
  |---|---:|
  | Σ\|F\| | **37.1 N** (state 1,760, 80.2°; `ring_0` 23.9 N, `ring_1` 13.3 N) |
  | NiTi peak | **3.40%** |
  | Rod axial force | +20.9 N |
  | Mean sleeve bond shear | 0.24 MPa |
  | Penetration | 0.008 mm |

- **Per phase:**

  | Phase | Max Σ\|F\| | Max NiTi |
  |---|---:|---:|
  | Right out | 36.2 N | 3.38% |
  | Right return | 36.6 N | 3.39% |
  | Left out | 37.1 N | 3.40% |
  | Left return | 36.7 N | 3.39% |
  | Pitch down (2,820) | no contact (gap 0.349 mm) | — |

- **Against the 17 archived converged contact states:**
  - the resolved contact force is 1.06–2.43× higher;
  - NiTi strain is 0.14 percentage points lower on average. Above ~65° the archived node model overstated it (≈ 3.76% vs 3.40%), because its rod wrapped the unmodelled edge.

[Summary figure](../../simulations/u4m2/lanes_20261113/evening_20261130/results/evening_20261130_summary.png)

## 4. Baseline comparison and reproducibility

- **Baselines:** the archived 27 Nov coupled model and the 29 Nov M5 sweep (`evening_20261129/results/sweep_M5_shard*.jsonl`). The M6 equilibrium was reproduced to 1e-8 mm before any M5 result was taken.
- **Source revision:** `0f53068`. Python 3.13.18, numpy 2.5.3, scipy 1.18.1. The archive import chain also requires trimesh, tetgen 0.8.4, python-fcl, numba, clarabel, cvxopt, pymetis, manifold3d, shapely, networkx, rtree, vtk, triangle and cadquery (OCP 7.8.1.1.post1).
- **Commands:** listed in the [study README](../../simulations/u4m2/lanes_20261113/evening_20261130/README.md#reproduce).
- **Inputs:** archived studies were only read. All outputs are in `evening_20261130/`.

## 5. Failed checks, unsuccessful runs and interrupted work (kept visible)

- **Follower-wrench variant not resolved.** Starting from the converged D0 solutions, the D0 → follower homotopy stalls for state 895:
  - at μ = 0.021 for h = 1;
  - at μ = 0.137 for h = 0.5.
  The follower h = 1/0.5 acceptance therefore **fails**, and state 1,779 follower was not run (stopped to free CPU). Direct follower continuation also failed (λ = 0.49). Whether this is a solver limitation or a loss of equilibrium under follower guide wrenches at 81° is **not determined**.
- **Legacy small-rotation contact torque.** Kept only as a diagnostic: state 895 fails at λ = 0.487.
- **Three superseded solver iterations**, kept in `results/superseded_solver_v2/` (with `v1/`) and `results/superseded_solver_v3/`:
  1. a ‖g‖ merit;
  2. an always-on eigenvalue shift;
  3. no final polish.
  These stalled at |g| ≈ 1e-2 to 4e-5. Their outputs are evidence only.
- **Container restart at ≈ 20:37 EST.** All running jobs were killed. Completed JSONL checkpoints survived, and every unfinished case was relaunched from its checkpoint. A work-in-progress checkpoint was pushed at 20:38 EST.
- No full-motion replay was run, because no design change was adopted.

## 6. Remaining limitations

- **Coupled model limits:**
  - linear corotational lattice calibration, exact only at ≤ 15°;
  - frictionless contact;
  - rings treated as rigid solids of revolution (no lattice webs other than the four hub rings), with sharp edges unless stated;
  - no rod contact with the sleeve tips.
- The **ring-edge loads are not yet in any strain screen**. The 29 Nov `ring_1` (2.37%) and crown (4.18%) gauges assume zero rod contact force, so they are unconservative for M5 in the yaw phases.
- The NiTi peak bending strain of **3.3–3.5%** is above typical superelastic NiTi fatigue design strains (often quoted near 1–2% for high-cycle use). This is a design concern; no NiTi fatigue data for this wire exist in the repository.
- The 1.2% PA12 value is a screening reference, not a measured fatigue limit.
- There is no hardware evidence, calibration or manufacturing readiness.
- The U4+M2 design, 500 g payload, masses, ropes and guides are unchanged, and no backbone end ferrule was added.

## 7. Next-run handoff (also in [`HANDOFF.md`](../../simulations/u4m2/lanes_20261113/evening_20261130/HANDOFF.md))

1. **Put the resolved bore-edge loads into the hub-ring strain screen.** Apply the per-ring contact resultants from states 1,843, 1,760 and 1,812 as edge tractions in a copy of `module_gauges.py`.
   - **Accept when:**
     - `ring_0`/`ring_1`/crown 0.5 mm gauges are reported with and without contact;
     - the mesh tiers agree within 5%;
     - the result is stated against the 1.2% screen.
2. **Bend-redistribution feasibility, one pose.** The target is now **M5 ≤ ~40°** (no contact below 44.1°; gap < 0.25 mm from 40.2°), checked with `edge_contact.py`.
   - **Accept when** all of the following hold at the same pose:
     - the M6 FE end bend is ≤ 29°;
     - 500 g pointing is held;
     - the tank gap is ≥ 5 mm;
     - rope tensions are 2.5–250 N.
3. **Resolve the follower-wrench variant, then the designer gate.**
   - **Follower:** check the follower Hessian, then try arc-length continuation. Report any genuine limit point as a stability finding.
   - **Designer gate:** bore-edge fillet (0.5 mm gives −13% force) versus larger M5 bore versus bend budget.
   - **Constraints:** NiTi at 3.3–3.5% needs a supplier fatigue limit. No ferrule without authorisation.

**Resources:**
- use Python 3.13 with the listed packages, `OMP_NUM_THREADS=1` and one process per core;
- contact states take 1.5–5 min each (cold start); every output is a resumable JSONL checkpoint;
- push a checkpoint early, because containers can restart.

## 8. Run record

- **Handoff prepared:** 2026-11-30 21:12:39 EST (2026-12-01 02:12:39 UTC).
- **Compute:** 4 cores, 15 GiB, about 0.3 GB per solver process (no FE solves this run).
- **Edge-contact runs:**
  - 3 M6 reproduction states;
  - 4 acceptance states;
  - 4 edge-radius, 2 penalty and 1 legacy-torque sensitivity states;
  - 6 key states;
  - 3 follower attempts;
  - 70 yaw-subset states, about 45 min wall-clock on 4 shards.
- **Interruption:** container restart at ≈ 20:37 EST. Jobs were resumed from their JSONL checkpoints.
- **Pushes:**
  - work-in-progress checkpoint `446fe1a` at ≈ 20:38 EST (01:38 UTC);
  - report push: `2fc569c` to `claude/great-goodall-1wf2yh` at **2026-11-30 21:12:49 EST (2026-12-01 02:12:49 UTC)**, 70 min 32 s into the run. It was verified with `git rev-parse origin/claude/great-goodall-1wf2yh`.
