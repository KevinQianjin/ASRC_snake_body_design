# Evening Engineering Report — 2026-11-28

**Run:** scheduled evening run (20:01 US Eastern). It started at **2026-11-28 20:01:43 EST (2026-11-29 01:01:43 UTC)**, with a 2-hour deadline of **22:01:43 EST (03:01:43 UTC)**. The first push (`69a1c2b`) completed at **20:31:09 EST (01:31:09 UTC)**, 29 min 26 s into the run. The configured execution model is Claude Opus 5.5. No session-metadata tool was available inside the run, so the serving model could not be independently verified.

**Reporting interval:** from the previous evening run's start, **2026-11-27 20:02:05 EST (2026-11-28 01:02:05 UTC)**, to this run's start cutoff, **2026-11-28 20:01:43 EST (2026-11-29 01:01:43 UTC)**, plus this run's own results.

**Branch:** `claude/great-goodall-1wf2yh`. `origin/main` already contained it (PR #51), so it was fast-forwarded to `origin/main` at `fd6277f` before work began.

[Study and commands](../../simulations/u4m2/lanes_20261113/evening_20261128/README.md) · [Next-run handoff](../../simulations/u4m2/lanes_20261113/evening_20261128/HANDOFF.md) · [Summary figure](../../simulations/u4m2/lanes_20261113/evening_20261128/results/evening_20261128_summary.png) · [Same-day closeout (M6 crown, U1, 500 g mission)](../../simulations/u4m2/lanes_20261113/closeout_20261128/README.md) · [Previous Evening Report](Evening_Report_2026_11_27.md)

## 1. Repository updates in the interval (already on GitHub before this run)

Each change is counted once, even where it appears on more than one branch.

| When (ET / UTC) | Change | Where |
|---|---|---|
| 2026-11-27 20:55–20:56 EST (28 Nov 01:55–01:56 UTC) | **27 Nov Evening Report** (previous run, already reported there). M6 hub pocket in native B-Rep, slot fill rejected, arch crown identified as the governing finite-gauge site. | `0bf1c98`, `e05b75e` → PR #51 → `main` 23:06:56 EST (04:06:56 UTC) |
| 2026-11-28 00:20:37 EST (05:20:37 UTC) | **M6 crown, U1 backstop and 500 g mission closeout** (run began 27 Nov 23:38 EST). The crown 0.5 mm gauge converged (3.22% / 1.62% changes, 2.05% finest). The R2.00 and 0.42 mm-depth native crown variants did not pass the 1.2% screen (reported 2.23% / 1.90%). The U1 recessed backstop was designed (+2.226 g). The full 3,405-state 500 g re-equilibration passed: 2.90–21.55 N, ±90° pitch at +89.946°/−90.072°, body/adapter interpolated gap ≥ 7.09/7.45 mm. | `fd6277f` on `main` |
| 2026-11-28 04:45 and 04:51 EST (09:45 and 09:51 UTC) | Tank-inspection station HTML: a two-opening camera survey and articulated M5/M6 camera-aiming view. Visualization only; no engineering inputs changed. Not merged into `main`, and not merged here. | `codex/tank-inspection-station` (`eaba3a5`, `4c65e3f`) |

No newer engineering commits exist on `codex/guide-validation` (unchanged since 2026-11-21) or on the `m6-*` branches (already in `main`). No same-day Morning Report file exists; the closeout above is the same-day engineering update.

## 2. Priority chosen and why

The closeout left a single open shortcoming: the M6 arch crown (and, more weakly, `ring_1`) exceeds the 1.2% gauge screen, and the two crown candidates failed. The previous handoff's Priorities 1 and 2 (converge the crown gauge, trial crown radius/section) were done by the closeout, and guide/body and rope/end interference are closed with margin (≥ 7 mm tank gaps, ≥ 0.57 mm rod-bore gap). Tonight's single priority was therefore:

- check whether **any crown-local geometry** can reach the screen;
- find **what drives the strain**, so the next design step targets the right lever.

## 3. New work in this run

### 3.1 Defect found in the archived 0.42 mm crown CAD and its result withdrawn

- **Cause.** `crown_variants.rib_patch` passed unit end tangents with `scale=True` to `makeSpline`. The profile overshoots the R1.50 arc by about **0.006 mm** near t ≈ 0.95. After fusion, its face crosses the original cylinder in a near-tangent seam, contrary to the "matched tangent" description.
- **B-Rep evidence.** The native B-Rep has a **30.0°** normal turn (30.4° at 0.70 mm) across the new EXTRUSION/CYLINDER edge. The unchanged STEP has none. On the FE surface, the concave facet turn is 38.6° (0.42 mm) and 56.3° (0.70 mm), against 5.0° for the control crown region. Seam elements peak at **10.3% / 12.5%**.
- **Effect on the closeout screen.** The gauge centred on the element peak sat on the seam, and the fixed gauges sat on the old, partly filled surface. Neither found the true shoulder hotspot. Re-gauged at the shoulder, the archived 0.42 mm model reaches **2.174%**: −1.5% from control, not the closeout's −13.8%.
- **Fix.** `depth_sweep_cad.py --g1` interpolates the same sin² profile with the analytic end derivatives at explicit parameters. The result has zero overshoot and no seam edge, and is a single valid solid after STEP round trip. Watertightness and connectivity of the lattice are checked, and the far field changes by < 0.0086 mm.

### 3.2 Corrected crown sections give only 4–6%

| Variant (q7 tier) | Max 0.5 mm crown gauge | vs control | States > 1.2% | `ring_1` 0.5 mm | Element peak | EI |
|---|---:|---:|---:|---:|---:|---:|
| Control | 2.208% | — | 1,077 | 1.476% | 3.66% | — |
| 0.42 mm G1 | 2.085% | −5.6% | 947 | 1.445% | 4.48% | +0.85% |
| 0.70 mm G1 | 2.119% | −4.0% | 969 | 1.468% | 4.78% | +1.10% |

On the finer q5 / 0.28 mm local tier, control is **2.201%** and 0.42 mm G1 is **2.112%** (−4.0%); the two tiers agree within 1.3%. Going from 0.42 to 0.70 mm makes the crown slightly worse, because the peak moves to the bump shoulder. `ring_1` stays at **1.44–1.48%** in every variant, so **no crown-local change can meet 1.2%**.

### 3.3 Load-path attribution and the M6 bend allowance

The governing crown strain at step 1,884 (2.208%) splits as follows:

| Load group | Contribution |
|---|---:|
| End bending about x | +1.87% |
| End bending about y | +0.20% |
| Guide station-1 force | +0.25% |
| Guide station-0 force | −0.11% |
| Moments and twist | ≈ 0 |

The rotation-only mission maximum is **2.07%** and the wrench-only maximum is **0.15%**. At the governing states of the other crown sites and `ring_1`, end rotation gives 92–120% of the principal strain and the net guide-wrench part is −20% to +7.5% (it partly relieves some sites). Strain rises about linearly with M6 FE end bend at **0.034–0.048%/°**: it exceeds 1.2% above **27.2–29.4°** and 0.98% above **21.0–23.0°**. The mission demands up to **47.3°**. About 87% of the > 1.2% states (935 of 1,077) fall in the ±175° yaw phases and the rest in pitch.

### 3.4 Module bend distribution

The archived equilibria give mission maxima of **U1–U4 ≤ 9.0°, M5 90.1°, M6 52.1°**. M6's full-module bend correlates with the FE end rotation at r = 0.9996; the FE planes span 85.8 of 96 mm, so 47.1° FE corresponds to 52.0° module bend.

**M5 uses the same Medium_Stiffness_96 PA12 body and bends 1.7× more.** The 18 Nov M5 shell study already reported 9.6% local face strain at the same crown position at 72°. M5 is therefore probably the most strained module, yet it lacks a matched finite-gauge result. This is a flag, not a computed value.

## 4. Baseline comparison and reproducibility

- The native-control rerun reproduces the closeout exactly: EI 66,675 / 66,693 N·mm², crown maximum 2.208% at step 1,884, `ring0_arch` 2.028%, 147,498 tets. The relative residual is ≤ 4e-13 in every solve.
- The source revision is `fd6277f`. Package versions and the full command list are in the [study README](../../simulations/u4m2/lanes_20261113/evening_20261128/README.md#reproduce).
- Archived closeout files were only read. New outputs are in `evening_20261128/`.
- Six q7 solves (~95 s, ≤ 5.0 GiB each) and two q5/0.28 solves (~140 s, 7.5 / 6.6 GiB) ran sequentially on a 4-core, 15 GiB host.

## 5. Failed checks, unsuccessful variants and interrupted studies (kept visible)

- **Withdrawn:** the closeout's 0.42 mm crown result (−13.8%), which was a seam artefact plus a missed hotspot. Its STEP should not be printed.
- **Failed screen:** every crown variant (0.42/0.70 mm, archived or G1) stays at 2.09–2.17% on the 0.5 mm gauge, against the 1.2% screen.
- **Not solved:** the 1.00 mm section with the archived profile meshed to 370,315 tets, over the 208k bounded-solve limit. A G1 version was not attempted because the 0.42 → 0.70 mm trend was already flat or adverse.
- **Not recomputed:** the rod/bore gap for the G1 variants. Their EI change (+0.85% / +1.10%) is similar to the closeout 0.42 mm case, which kept 0.669 mm.
- No full-motion replay was run, because no geometry or stiffness change was adopted.

## 6. Remaining limitations

- These are linear elastic projections of archived end rotations and guide wrenches. The large-rotation nonlinearity of the lattice at 47° is not modelled.
- The 0.5 mm gauges are numerical volume averages. The 1.2% / 0.98% values are screens, not measured PA12 fatigue data.
- The G1 profile is not curvature-continuous (G2).
- The M5 strain is inferred from shared geometry and an earlier shell study only.
- There is no hardware evidence, calibration or manufacturing readiness. The U4+M2 design, 500 g payload, masses, ropes and guides are unchanged, and no backbone end ferrule was added.

## 7. Next-run handoff (also in [`HANDOFF.md`](../../simulations/u4m2/lanes_20261113/evening_20261128/HANDOFF.md))

1. **Matched M5 gauge-strain screen.** M5 bends 90° with the same body, and no comparable metric exists for it. Accept when the M5 crown and `ring_1` 0.5/1.0 mm gauges over 3,405 states are reported with < 5% mesh-tier change and compared with M6.
2. **Bend-redistribution feasibility, first stage at step 1,884.** Strain scales with bend, and geometry gives only ~5%. Re-solve the governing pose with A/B/C commands that move bend into U1–U4. Accept when the M6 FE end bend is ≤ 29° while pointing, tank clearance ≥ 5 mm, rope tensions 2.5–250 N and U strain checks still pass. Only then plan a complete loaded startup → insertion → ±yaw → returns → withdrawal replay.
3. **Global strain-per-degree options, or a designer decision on the screen.** Options are lattice redesign or material. Alternatively, measured PA12 fatigue data could replace the 1.2% screen. The bench items (M6 crown DIC; U1 ±2/±5 N) remain the hardware gate.

**Resources:** Python 3.13 environment; one q5/0.28 solve uses ~7.5 GiB. Run FE cases sequentially.
