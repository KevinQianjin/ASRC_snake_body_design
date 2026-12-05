# Evening Engineering Report — 2026-12-03

**Run:** the scheduled evening run at 20:01 US Eastern.
- **Start:** **2026-12-03 20:02:09 EST (2026-12-04 01:02:09 UTC)**.
- **Deadline (2 hours):** **22:02:09 EST (2026-12-04 03:02:09 UTC)**.
- **Model:** the configured model is Claude Opus 5.5. The session-metadata tool (`get_session`) was not available in this run, so the serving model could not be independently verified.

**Reporting interval:** from the previous evening run's start, **2026-12-02 20:02:38 EST (2026-12-03 01:02:38 UTC)**, to this run's start cutoff, **2026-12-03 20:02:09 EST (2026-12-04 01:02:09 UTC)**, plus this run's own results.

**Branch:** `claude/great-goodall-1wf2yh` at `adda0fd`. It already contains `origin/main` (`32b7852`), so no merge was needed. `origin/main` does not yet contain the 2 Dec evening commits.

[Study and commands](../../simulations/u4m2/lanes_20261113/evening_20261203/README.md) · [Next-run handoff](../../simulations/u4m2/lanes_20261113/evening_20261203/HANDOFF.md) · [All checked states](../../simulations/u4m2/lanes_20261113/evening_20261203/results/checked_states.md) · [Summary figure](../../simulations/u4m2/lanes_20261113/evening_20261203/results/evening_20261203_summary.png) · [Previous Evening Report](Evening_Report_2026_12_02.md)

## Summary

- **Bend redistribution at the M5-contact pose was solved for the first time.** This was 2 Dec Priority 1, first stage, deferred since 29 Nov.
  - **Poses:** archived motion states 1,843 and 1,760, the left-yaw M5 contact envelope.
  - **Held quantities:** 500 g head yaw and elevation within ≤ 0.03°.
  - **Changed quantity:** the 12 winch commands, along a sequence of quasi-static fixed-winch equilibria.
- **Both bend targets can be met together:** M5 **39.6°** (from 79.9°) and M6 **28.6°** (from 44.7°), tank gap ≥ 5.9 mm, peak tension 150 N or 250 N. However:
  - this needs a 3-D reconfiguration with **U1–U4 at 25–31° each**, while the archived mission never exceeds 9° per U module;
  - the head moves ≈ **0.5 m** while keeping its pointing;
  - **the M5 rod/bore contact becomes much worse, 127–306 N against 37 N archived.** The large antagonistic B/C tensions raise the M5 guide-station forces from 27 N to 68–147 N.
- **New finding: M5 contact follows the M5 guide-station load (B + C rope tension), not the end bend alone.**
  - With the B and C sums each capped at 50 N, M5 contact falls to **6.1 N (−84%)** at M5 44.6°.
  - `ring_0` contact disappears, NiTi peak strain falls from 3.40% to 2.51% and rod force from 20.9 N to 7.8 N.
  - M6 has no contact (gap +1.16 mm).
  - **Missed:** the bend targets (M5 44.6° > 40°, M6 33.6° > 29°); the 2.2–4.7 N shakedown force for edge radii ≤ 1 mm; and the 250 N ceiling, by 0.0007 N.
- The locally steepest M5 reduction moves the bend into M6 instead (≈ 84°) and creates **23.3 N of M6 contact**. In the M bending plane the U modules are 343× stiffer per cell than M, so they only help through a 3-D reconfiguration.
- No CAD, guide, rope, mass or 500 g payload change was made. No backbone end ferrule was added. There is no hardware data.

## 1. Repository updates in the interval (already on GitHub before this run)

Each change is counted once.

| When (ET / UTC) | Change | Where |
|---|---|---|
| 2026-12-02 20:14:10 and 20:17:53 EST (3 Dec 01:14:10 / 01:17:53 UTC) | **2 Dec Evening Report.** This came from the previous run and was already reported there. The half-space BEM edge-contact submodel found PA12 bore-edge stress 1.8–8.9× the tensile strength for edge radii 0.05–2 mm; an edge fillet alone cannot carry the load. | `2efe51e`, `adda0fd` on `claude/great-goodall-1wf2yh` (not yet in `main`) |
| 2026-12-03 06:28:15 and 06:28:53 EST (11:28:15 / 11:28:53 UTC) | **Inspection demo labels, by another contributor.** The tank-inspection page now calls the archive a "sampled fuel-tank solver replay" with 303 sampled frames from the 3,405-state run. It states that the archive shows the test-fixture mission, not the 2 Dec wing fastener routes. HTML text only; no engineering inputs changed. | `633e42b`, `7e9587b` on `codex/tank-inspection-station` |

There is no 3 Dec Morning Report in `reports/daily`, and no other branch has newer commits. `codex/guide-validation` was last updated on 21 Nov and the `m6-*` branches on 26–27 Nov. `origin/main` is unchanged since `32b7852` (2 Dec 14:51:47 EST).

## 2. Priority chosen and why

The 2 Dec handoff Priority 1 was bend redistribution with the M5 target. The 2 Dec result made it decisive: no edge radius that fits the 3.05 mm ring can carry the 23.9 / 13.3 N edge forces in PA12, so the force itself must fall to ≈ 2–9 N or to zero. The acceptance was evaluated at the same pose:
- M5 ≤ 40° with no contact, or the edge force below the shakedown force;
- M6 ≤ 29°;
- 500 g pointing held;
- tank gap ≥ 5 mm;
- rope tensions 2.5–250 N.

Priorities 2 (bearing-interface screen) and 3 (3-D edge solid submodel) were not started. One priority was carried through to a decisive first stage instead.

## 3. New work in this run

### 3.1 Model (`redistribute.py`, `check_edge.py`, `verify_forward.py`)

- **Plant:** the archived 500 g plant (`cycle_closeout_20261119/replay.plant`: SharedRod, 8 cells per module, retained M5 inner-station masses, finite bellmouths, shared C passage) with the archived fixed-winch rope law (`FeedbackDrive`).
- **Solver:** each step solves an LP in the 12 rest lengths using the **exact fixed-winch equilibrium sensitivity** dz/dR = −H_w⁻¹ Jᵀ diag(∂T/∂R). It holds the head yaw and elevation at their archived values and bounds the tensions (3 N to the cap) with a trust region. It is then re-equilibrated with Newton on the fixed-winch potential.
  - **Objectives:** `min_m5` (minimise M5 to 40°) or `minimax` (minimise max(M5 − 40°, M6 − 29°)).
  - **Optional constraints:** the linearised tank clearance (≥ 5 + 1 mm), and caps on the summed B and C tensions.
  - The fixed-tension Hessian is indefinite at these states, so a tension-space formulation was not used.
- **Contact check:** the unedited 30 Nov `EdgeContactModel`. Its two inputs, the module end rotation and the ±12 mm guide-station wrenches, are recomputed for each new state with the same archive functions (`rod_rotations`, `guide_loads.record`). It is run for M5 and for M6.

### 3.2 Verification

- **`test_redistribute.py` (pass):**
  - the archived state is a fixed point of the new Newton solver (Δz < 1e-8, ΔT < 1e-6 N);
  - the analytic dz/dR, dT/dR and the feature gradients match central finite differences of re-equilibrated states within 0.2–0.5%.
- **Input reproduction:** the archived end rotation and station wrenches are rebuilt with **0.0** error. The archived contact is reproduced exactly: state 1,843 gives **37.04 N** (23.81 / 13.23 N) and state 1,760 gives **37.15 N**.
- **Forward replay with the archived controller solver** (`FeedbackDrive.solve`): all four minimax paths that were checked replay completely (76–198 steps), with deviations ≤ 1e-7 (degrees, N) from the recorded states. The controller's `inspect` acceptance passes for the 250 N and 150 N minimax states. It fails for BC50, by 0.0007 N over 250 N.

### 3.3 Results

| Case (state 1,843) | Peak T | A/B/C sums (N) | U1–U4 bend | M5 / M6 bend | Tank gap | M5 station F | **M5 contact** (NiTi) | M6 contact |
|---|---:|---|---|---:|---:|---:|---:|---|
| Archived | 19 N | 25/47/43 | 2.1–2.4° | 79.9° / 44.7° | 23.3 mm | 27–28 N | **37.0 N** (3.40%) | 0 (gap +0.95 mm) |
| `min_m5`, 250 N | 154 N | 179/45/65 | 1.3° | 40.0° / 83.8° | 8.5 mm | 16–18 N | 7.3 N (2.56%) | **23.3 N** |
| `minimax`, 250 N | 250 N | 532/384/92 | 26–31° | **39.6° / 28.6°** | 5.9 mm | 68–77 N | **127.3 N** (4.99%) | 0.3 N |
| `minimax`, 150 N | 150 N | 311/566/281 | 26–30° | **39.7° / 28.7°** | 5.9 mm | 130–147 N | **306.4 N** (6.83%) | 29.3 N |
| `minimax`, 100 N | 100 N | — | 17–21° | 51.2° / 40.2° (stalled) | 44.8 mm | — | — | — |
| `minimax`, B,C ≤ 100 N | 250 N | 537/100/100 | 25–30° | 42.5° / 31.4° | 6.0 mm | 29–33 N | 37.4 N (3.63%) | 2.5 N |
| **`minimax`, B,C ≤ 50 N** | 250 N | 519/50/50 | 25–29° | 44.6° / 33.6° | 6.0 mm | 15–17 N | **6.1 N** (2.51%) | **0** (gap +1.16 mm) |

State 1,760 gives the same picture:
- `min_m5`: 40.1° / 81.9°, M5 contact 8.0 N.
- `minimax`, 250 N: 39.6° / 28.6°, M5 contact 130.8 N, M6 2.7 N.

**Interpretation:**
- **The M5 bend can be moved, but the guide load decides the contact.**
  - The minimax path that meets both bend targets uses B ropes (anchored at the M5 end) and C ropes antagonistically. This raises the M5 station loads and so the contact.
  - Holding B and C near their archived sums transfers the work to the A ropes (anchored at the U4 end, up to 250 N). The contact then drops to 6.1 N.
  - The limiting constraint then becomes the tank floor, because the reconfigured body swings the head ≈ 0.48 m.
- **At the 2 Dec edge limits,** 6.1 N is below the r_e = 2 mm shakedown force (8.8–9.2 N) but above the 0.5–1 mm values (2.2–4.7 N).

## 4. Baseline comparison and reproducibility

- **Baselines:**
  - archived controller states 1,843 and 1,760 from `cycle_closeout_20261119/results/yaw_pitch`;
  - the 30 Nov contact values (37.04 / 37.15 N), reproduced exactly;
  - the archived per-module bend envelope over all 3,405 states ([`archive_module_bend_envelope.json`](../../simulations/u4m2/lanes_20261113/evening_20261203/results/archive_module_bend_envelope.json)): U1–U4 ≤ 9.0°, M5 ≤ 90.1° and M6 ≤ 52.1° (frame bend).
- **Software:** Python 3.13.18, numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2, plus the archived chain. The commands are in the [study README](../../simulations/u4m2/lanes_20261113/evening_20261203/README.md).
- **Run cost:** each redistribution run takes 1–8 min on one core, and each contact check 0.3–2 min. 15 redistribution runs (including 3 superseded) and 16 contact solves were made, at most 5 processes at a time on 4 cores.

## 5. Failed checks, unsuccessful runs and interrupted work (kept visible)

- **No state meets all acceptance items at once.**
- **First `min_m5` attempt crashed:** with large M6 bend the C-rope bellmouth tangent domain was exceeded. The uncapped state 1,760 run in that attempt overshot to M5 8° and M6 114°. Kept in `results/superseded_v1/`.
- **The `min_m5` 100 N run** oscillated at its tension bound until the budget ran out. Its final angle error is ≤ 0.11°, above the 0.05° stop tolerance.
- **Minimax without a tank constraint** reached M5 29.9° and M6 18.8°, but drove the body **32.7 mm into the tank wall**. Kept as `*_notank`.
- **The minimax 100 N run with the tank constraint stalled** at M5 51.2° / M6 40.2° and was stopped by hand at ≈ 20:33 EST. Its path file is kept, but no final state was saved.
- **A direct one-jump forward solve** from the archived state to the final commands leaves the bellmouth model domain ([log](../../simulations/u4m2/lanes_20261113/evening_20261203/results/forward_check_onejump_FAILED.log)). The commands are valid only as the recorded command path.
- **BC50 controller acceptance:** it fails by 0.0007 N (peak 250.0007 N > 250 N).
- **A cleanup command was refused:** a broad `rm` was blocked by the safety check. The superseded files were moved instead, and nothing was deleted.

## 6. Remaining limitations

- **U modules at 25–31° bend:** joint range or backstop, leaf-spring strain, guide/rope clearance and rope/end-region interference are unchecked. All useful states depend on this.
- **Motion path:** none exists. The ≈ 0.5 m head move changes the inspection viewpoint, and the command path is a sequence of quasi-static equilibria, not a timed motion.
- **Contact model:**
  - frictionless penalty contact with D0-frame wrenches; the follower-wrench variant is unresolved;
  - forces above ≈ 100 N are indicative only;
  - the material check of the 6.1 N state uses the 2 Dec half-space limits.
- **Stability and validation:** positive fixed-winch tangent eigenvalues (0.36–0.62) are not proof of dynamic stability, and there is no hardware or calibration data.

## 7. Next-run handoff (prioritised)

Full text: [HANDOFF.md](../../simulations/u4m2/lanes_20261113/evening_20261203/HANDOFF.md).

1. **Contact-aware redistribution (second stage).**
   - **How:** constrain the linearised M5 and M6 guide-station forces, or sweep the B/C caps at 20–40 N. Keep the tank floor and set the tension bound to 249 N. Check contact for M5 and M6.
   - **Accept when:** M5 contact is ≤ 2.2 N or zero, M6 has no contact, the angle error is ≤ 0.05°, the tank gap is ≥ 5 mm, tensions are 2.5–250 N and `inspect` passes. Otherwise report the minimum contact against the cap.
   - **Resources:** 4 cores, < 1 GiB each.
2. **U-module feasibility at 25–31° bend.**
   - **How:** use the backstop and leaf-joint CAD, the leaf strain and the U station screens on the saved `final_*.npz` states.
   - **Accept when** each module has a stated margin or violation.
3. **Command-path motion feasibility.**
   - **How:** step through the recorded path and record the tank gap, eigenvalue, tensions and a contact subset at each step. Label it a targeted subset.

**Constraints for all three:**
- U4+M2 and the 500 g payload stay fixed; no 550 g.
- No backbone end ferrule.
- NiTi fatigue data is still needed from the supplier.
