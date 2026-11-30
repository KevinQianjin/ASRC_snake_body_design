# Evening Engineering Report — 2026-11-29

**Run:** scheduled evening run (20:01 US Eastern).
- **Start:** **2026-11-29 20:01:51 EST (2026-11-30 01:01:51 UTC)**.
- **Deadline (2 hours):** **22:01:51 EST (03:01:51 UTC)**.
- **Model:** the configured execution model is Claude Opus 5.5. No session-metadata tool was available inside the run, so the serving model could not be independently verified.

**Reporting interval:** from the previous evening run's start, **2026-11-28 20:01:43 EST (2026-11-29 01:01:43 UTC)**, to this run's start cutoff, **2026-11-29 20:01:51 EST (2026-11-30 01:01:51 UTC)**, plus this run's own results.

**Branch:** `claude/great-goodall-1wf2yh`. `origin/main` already contained it (PR #52), so it was fast-forwarded to `origin/main` at `d4ab08b` before work began.

[Study and commands](../../simulations/u4m2/lanes_20261113/evening_20261129/README.md) · [Next-run handoff](../../simulations/u4m2/lanes_20261113/evening_20261129/HANDOFF.md) · [Summary figure](../../simulations/u4m2/lanes_20261113/evening_20261129/results/evening_20261129_summary.png) · [Previous Evening Report](Evening_Report_2026_11_28.md)

## Summary

- **M5, not M6, is the governing module.** On the identical PA12 lattice FE model:
  - the M5 crown 0.5 mm gauge reaches **4.18%**, against **2.21%** for M6;
  - `ring_1` reaches **2.37%**, against 1.48%;
  - 1,600 of the 3,405 mission states exceed the 1.2% screen.
- **M5 rod/bore clearance is not demonstrated.** The archived coupled body + NiTi rod model (it gives 0.93 mm and no contact for M6) puts the M5 rod **on the `ring_0`/`ring_1` bore walls** in the ±175° yaw phases (≈ 51–81° M5 bend). The gap already falls below the 0.25 mm acceptance near **43°**.
- **Contact force is not quantified.** The contact force, NiTi strain and rod force in those states do not converge in the present contact model.
- No CAD, guide, rope, mass or 500 g payload change, and no hardware data.

## 1. Repository updates in the interval (already on GitHub before this run)

Each change is counted once, even where it appears on more than one branch.

| When (ET / UTC) | Change | Where |
|---|---|---|
| 2026-11-28 20:31:05–20:31:15 EST (29 Nov 01:31:05–01:31:15 UTC) | **28 Nov Evening Report**, from the previous run and already reported there. The archived 0.42 mm crown CAD seam was found and its −13.8% result withdrawn. Corrected G1 sections give only −4 to −6%. The M6 crown strain is set by bend demand (exceeds 1.2% above ≈ 27–29° M6 FE bend). Module bends: M5 90°, M6 52°. | `69a1c2b`, `8bdb31a` → PR #52 → `main` at 2026-11-29 06:12:49 EST (11:12:49 UTC), `d4ab08b` |
| 2026-11-29 10:07:24 EST (15:07:24 UTC) | Tank-inspection station HTML: animated surveys of four main-wing tanks and external transfers. Visualization only; no engineering inputs changed. Not merged into `main`, and not merged here. | `codex/tank-inspection-station` (`1a3ead3`) |

There is no 29 Nov Morning Report and no other engineering commit in the interval. `codex/guide-validation` and the `m6-*` branches are already contained in `main`.

## 2. Priority chosen and why

The 28 Nov handoff's Priority 1 was a **matched M5 gauge-strain screen**. M5 bends 90° with the same body, and no comparable metric existed for it. While planning, a second gap became apparent. The "rod/bore interference closed with ≥ 0.57 mm" statement in earlier reports came from the 27 Nov coupled model run **only with M6 loads**. The same model had never been run for M5, whose bend is 1.7× larger.

Both checks reuse archived, verified models with a single input substitution (M5 loads), so they fit the work window. The user priority on rope/end and guide/body interference made the M5 clearance check essential. Priority 2 (bend redistribution) was deferred. Its acceptance targets now depend on tonight's M5 results.

## 3. New work in this run

### 3.1 M5 mission loads

`m5_rod_steps.py` generalises the archived `rod_steps.py`, which hardcoded module 5 (M6), to any module index.
- **Reproduction check:** the M6 run reproduces the archived file to **6.7e-16** (rotations) and **0** (wrenches).
- **M5 over 3,405 states:**
  - FE end bend up to **80.6°**;
  - twist up to **17.2°**;
  - inner-guide station force up to **27.6 N** (M6: 7.4 N) and station moment up to **58.5 N·mm** (M6: 19.8 N·mm).
- **Startup:** M5 begins the loaded startup at a **46.9°** bend (M6: 13.4°).

### 3.2 Same FE body for M5 and M6

The FE crop (z = −44.9…40.9 mm) of `M5_lane_anchorB.stl` and `M6_lane_anchorC.stl` is **identical**: 0.0 mm vertex Hausdorff and 12,998 faces each. A 40,000-point surface comparison finds differences only beyond the crop planes, in the anchor ends.

The modules also share the four mounted ribs, the ±12 mm inner guides and the NiTi rod/sleeve. The archived M6 FE model therefore applies unchanged.
- **Driver check:** the new M6 run reproduces the archived 2.208% / 1.476% exactly.
- **Independent check:** archived M6 modal gauge tensors × M5 loads = **3.8712%**, identical to the new M5 FE run.

### 3.3 Matched gauge screen (linear FE, 3,405 states)

| Gauge | M5 | M6 | M5/M6 | States > 1.2% (M5 / M6) |
|---|---:|---:|---:|---:|
| Crown 0.5 mm (own peak) | **4.18%** @ 1,812 | 2.21% @ 1,884 | 1.89 | 1,600 / 1,077 |
| Crown 1.0 mm | 2.37% | 1.26% | 1.87 | 986 / 153 |
| Crown at M6 peak site 0.5 mm | 3.87% | 2.21% | 1.75 | 1,711 / 1,077 |
| `ring_1` 0.5 mm | **2.37%** @ 1,779 | 1.48% @ 1,709 | 1.60 | 1,226 / 500 |
| `ring_1` 1.0 mm | 1.11% | 0.68% | 1.63 | 0 / 0 |
| `ring3_arch` 0.5 mm | 2.02% | 1.61% | 1.25 | 1,262 / 592 |

- **Mesh tiers.**

  | Tier | Settings | Tets | Peak memory | Solve time |
  |---|---|---:|---:|---:|
  | q7 | — | 147,498 | 5.0 GiB | 72 s |
  | Fine | q5 / 0.40 mm³ / 0.28 mm local | 224,448 | 7.5 GiB | 117 s |

  At fixed centres the 0.5 and 1.0 mm gauges change by at most **1.3%**. The fine tier's own element-peak site moves by 0.25 mm and reads 4.38% (+4.8%). Both are within the 5% acceptance.
- **Phase maxima (M5 crown, 0.5 mm):**

  | Phase | Crown 0.5 mm |
  |---|---:|
  | Startup | 1.73% |
  | Insertion | 0.31% |
  | Right yaw (out / return) | 3.79% / 3.83% |
  | Left yaw | **4.18%** |
  | Pitch up | 1.28% |
  | Pitch down | 2.62% |
  | Withdrawal | 0.31% |

  Every phase except insertion and withdrawal exceeds 1.2% for M5.
- **Load path at the M5 crown maximum:**
  - end rotation alone gives **3.16%**, and the +12 mm guide force adds **+1.06%**;
  - removing the station moments changes the result by < 1%, so a moment-free seat would not help;
  - the guide-wrench share (~25%) is larger than M6's (~6%);
  - M5 strain per degree is 0.053%/° (M6: 0.041%/°). The first state above 1.2% is at **27.7°** (M6: 27.2°).
- Element-centroid peaks are 7.2% (q7) and 7.5% (fine). These are not gauge values. The 18 Nov nonlinear shell's 9.6% at 72° uses a different metric.

### 3.4 M5 rod/bore clearance (coupled corotational body + NiTi elastica, unchanged model)

- **Reproduction check:** the M6 run of the same driver reproduces the archived morning values exactly:

  | Variant | Minimum gap | NiTi peak |
  |---|---:|---:|
  | h = 1.0 mm | 0.931 mm | 1.71% |
  | h = 0.5 mm | 0.978 mm | — |
  | Follower wrench | 0.570 mm | — |

  All 186 states converge with no contact.
- **M5 stride-20 sweep:** all **171** states completed (checkpointed, two shards). **126 converged** and **45 did not**; all 45 are yaw states at 44–81°. **17 converged states have rod/bore contact**, all in ±175° yaw at 51–81°, and **21 are below 0.25 mm**, the first at 42.9° (0.10 mm). The worst gap is −0.465 mm at `ring_0`, state 1,780 (81.0°). Pitch down reaches 65° and keeps **0.37 mm** with no contact, so bend direction matters as well as angle. Startup (46.9°) keeps 1.53 mm.
- **Key M5 states (h = 1 mm, D0-frame wrenches, converged):**

  | State (phase) | D1 rotation | Gap | NiTi peak | Rod force | Contact |
  |---|---:|---:|---:|---:|---:|
  | 0 (startup) | 46.9° | 1.53 mm | 1.45% | +1.7 N | none |
  | 895 / 931 (right yaw) | 80.9° | **−0.46 mm** (`ring_0`) | 3.76% | +17.8 N | 22.5 N |
  | 1,779 / 1,813 (left yaw) | 81.0° | **−0.47 mm** (`ring_0`) | 3.76% | +17.9 N | 22.7 N |
  | 1,884 (left return) | 78.0° | −0.45 mm | 3.66% | +16.8 N | 18.6 N |
  | 2,819 (pitch down) | 64.8° | **0.35 mm** (`ring_1`) | 2.39% | +6.4 N | none |
  | 2,390 (pitch up) | 29.3° | 1.15 mm | 1.22% | +2.3 N | none |

  States 1,709, 1,796, 1,812, 1,866 and 1,869 did not converge. They are recorded as failed, not dropped.
- **What the negative gap means.** At state 895, three rod nodes in each of the `ring_0` and `ring_1` bands rest on the bore wall (−0.0006 mm). The rod then leaves each band at 3.83 mm radius, wrapping the **bore exit edge**. The −0.46 mm comes from sub-samples between nodes at the band end. The node-only penalty with no edge contact cannot resist there, so −0.46 mm is not a physical penetration. Zero clearance and bore-edge bearing are the robust result.
- **Refinement:**
  - At h = 0.5 and 0.25 mm, and with follower-frame station wrenches at any h, the contact states do **not converge** (|g| 19 to 2e4).
  - Contact force, NiTi strain (3.76% at h = 1) and rod axial force in the contact states are therefore **unresolved**.
  - `contact_refinement.py` was stopped by its 30 min timeout during h = 0.25 mm. Its rows are kept and parsed from the log.
- **Linear superposition check:**
  - M6: 0.650 mm, consistent with the archived 0.664 mm.
  - M5: −6.7 mm, which is invalid at 80° and shows that the linear model cannot screen M5.

## 4. Baseline comparison and reproducibility

- **Baselines:** the 28 Nov M6 attribution (`attr_native_control.json`, 2.208%) and the 27 Nov morning coupled sweep (0.931 mm). Both were reproduced exactly before the M5 substitution.
- **Source revision:** `d4ab08b`. Python 3.13, numpy 2.5.3, scipy 1.18.1, tetgen 0.8.4, cvxopt 1.3.3, pymetis 2025.2.2, trimesh 5.2.2, rtree 1.4.1, matplotlib 3.11.2. The full commands are in the [study README](../../simulations/u4m2/lanes_20261113/evening_20261129/README.md#reproduce).
- **Inputs:** archived studies were only read. All outputs are in `evening_20261129/`.

## 5. Failed checks, unsuccessful runs and interrupted work (kept visible)

- **Failed acceptance:** the M5 rod/bore gap is below 0.25 mm (zero clearance) in the ±175° yaw phases. M5 crown and `ring_1` gauges fail the 1.2% screen in 1,600 / 1,226 states.
- **Non-convergence:** M5 contact states fail at h = 0.5/0.25 mm and under follower wrenches, as do several D0 states at h = 1 mm. These are listed in `summary.json` (`not_converged_steps`).
- **Interrupted runs:**
  - the serial `m5_coupled.py M5` sweep hit its 40 min timeout and wrote no JSON. It was replaced by the checkpointed `sweep_shard.py`. The key-state lines remain in `coupled_M5.log`.
  - `contact_refinement.py` timed out during h = 0.25 mm.
- No full-motion replay was run, because no design change was adopted.

## 6. Remaining limitations

- The lattice FE is linear. Beyond ~30° it is a screening estimate; at 81° the nonlinear response is not modelled.
- The M5 retained ±12 mm guide assemblies are represented by the M6 bonded-land model. The station-moment sensitivity is < 1%, but local land-rotation constraint is not bracketed.
- **Coupled model limits:**
  - linear corotational calibration, exact only at ≤ 15°;
  - node-only penalty bore contact, with no edge contact;
  - no friction.
- The gauge screens assume no rod contact force, so in the M5 contact states they are unconservative.
- The 1.2% / 0.98% values are screening references, not measured PA12 fatigue limits.
- There is no hardware evidence, calibration or manufacturing readiness.
- The U4+M2 design, 500 g payload, masses, ropes and guides are unchanged, and no backbone end ferrule was added.

## 7. Next-run handoff (also in [`HANDOFF.md`](../../simulations/u4m2/lanes_20261113/evening_20261129/HANDOFF.md))

1. **Resolve M5 rod/bore contact** with segment-to-bore and bore-edge contact and continuation, in a copy of the coupled model.
   - **Accept when:** states 895/1,779 converge at h = 1.0 and 0.5 mm (D0 and follower), and contact force, NiTi strain and rod force change by < 5% between the two.
2. **Bend-redistribution feasibility with an M5 target (first stage, one pose).**
   - **Accept when:** M5 ≤ ~40° (gap ≥ 0.25 mm), M6 ≤ 29°, 500 g pointing is held, the tank gap is ≥ 5 mm and rope tensions are 2.5–250 N.
3. **Designer gate: M5 bore/rod geometry or bend budget.** The 3.30 mm radial clearance is the lever if redistribution is insufficient. No ferrule without authorisation.

**Resources:** use Python 3.13 and add `rtree`. Run FE solves one at a time (≤ 7.5 GiB). M5 contact states take ~1 min each, so use the checkpointed `sweep_shard.py`.

## 8. Run record

- **Handoff prepared:** 2026-11-29 21:20:52 EST (2026-11-30 02:20:52 UTC).
- **Compute:** three FE solves, run sequentially (two q7 at ~75 s / 5.0 GiB; one fine at 117 s / 7.5 GiB).
- **Coupled model:** about 40 min of CPU for the M5 sweep (2 shards) plus the key states.
- **First push:** `77f187c` to `claude/great-goodall-1wf2yh` at **2026-11-29 21:21:01 EST (2026-11-30 02:21:01 UTC)**, 79 min 10 s into the run. It was verified with `git rev-parse origin/claude/great-goodall-1wf2yh`.
