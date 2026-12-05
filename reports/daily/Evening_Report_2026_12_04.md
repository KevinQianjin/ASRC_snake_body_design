# Evening Engineering Report — 2026-12-04

**Run:** the scheduled evening run at 20:01 US Eastern.
- **Start:** **2026-12-04 20:02:20 EST (2026-12-05 01:02:20 UTC)**.
- **Deadline (2 hours):** **22:02:20 EST (2026-12-05 03:02:20 UTC)**. Expensive work had to stop by 21:37 EST (02:37 UTC).
- **Model:** the configured model is Claude Opus 5.5. The session-metadata tool (`get_session`) was not available in this run, so the serving model could not be independently verified.

**Reporting interval:** from the previous evening run's start, **2026-12-03 20:02:09 EST (2026-12-04 01:02:09 UTC)**, to this run's start cutoff, **2026-12-04 20:02:20 EST (2026-12-05 01:02:20 UTC)**, plus this run's own results.

**Branch:** `claude/great-goodall-1wf2yh` at `925d207`. It already contains `origin/main` (`32b7852`), so no merge was needed. `origin/main` does not yet contain the 2–3 Dec evening commits.

[Study and commands](../../simulations/u4m2/lanes_20261113/evening_20261204/README.md) · [Next-run handoff](../../simulations/u4m2/lanes_20261113/evening_20261204/HANDOFF.md) · [Accepted states](../../simulations/u4m2/lanes_20261113/evening_20261204/results/accepted_states.md) · [Summary figure](../../simulations/u4m2/lanes_20261113/evening_20261204/results/evening_20261204_summary.png) · [Previous Evening Report](Evening_Report_2026_12_03.md)

## Summary

- **The 3 Dec Priority 1 acceptance is met for the first time in the rod/contact model, at both target states (1,843 and 1,760) and at four more contact-window states (880, 960, 1,700 and 1,880).**
  - **Method:** a new `min_bc` mode lowers the B (M5-anchored) rope sum from 42–47 N to 12–15 N while holding the 500 g head yaw and elevation.
  - **M5 rod/bore contact:** 25.8–37.1 N → **0 N** (positive gap +0.09 to +0.28 mm).
  - **M6:** no contact (gap ≥ +0.67 mm).
  - **Pointing, clearance and tension:** head error ≤ 0.042°, tank gap ≥ 6.0 mm, tensions 2.89–127 N, controller `checks_pass` true.
  - **NiTi:** peak strain falls from 3.40% to 2.28–2.48%.
  - **U modules:** U1–U4 stay at ≤ 3.8°, inside the archived 9° envelope. The 3 Dec solutions needed 25–31°.
- **Cost:**
  - The A-group tension sum rises from ≈ 25 N to 120–174 N, and the peak tension from ≈ 18 N to 69–127 N.
  - The head moves 30–67 mm.
  - The bend moves from M5 (76–80° → 60–64°) to M6 (44.6–47.1° → **59–62°**).
- **New governing issue: M6 PA12 crown strain.**
  - **Change:** the 0.5 mm gauge strain at the native-control crown rises from 1.89–2.21% to **2.64–2.76%**. That is above the archived 3,405-state mission maximum of 2.208%, and every value, old and new, exceeds the 1.2% screen.
  - **M6 ≤ 50° cap:** crown strain stays at 2.20–2.24% and M5 contact is 0.24–1.47 N, but at 1,843 and 1,760 that needs ≈ 249 N peak tension.
  - **M6 ≤ 47° cap:** M5 contact stays at 5.8 N.
- **Coverage:** six held poses (targeted subset). This is not a motion replay or a cycle. No CAD, guide, rope, mass or 500 g payload change. No backbone end ferrule. There is no hardware data.

## 1. Repository updates in the interval (already on GitHub before this run)

Each change is counted once.

| When (ET / UTC) | Change | Where |
|---|---|---|
| 2026-12-03 20:53:24 and 20:53:36 EST (4 Dec 01:53:24 / 01:53:36 UTC) | **3 Dec Evening Report**, from the previous run and already reported there. Bend redistribution at states 1,843 and 1,760: M5 ≤ 40° and M6 ≤ 29° need U1–U4 at 25–31° and raise M5 contact to 127–306 N. M5 contact follows the B/C tension; with B and C ≤ 50 N it is 6.1 N. | `c1f65e9`, `925d207` on `claude/great-goodall-1wf2yh` (not yet in `main`) |

- There is no 4 Dec Morning Report in `reports/daily`.
- No other branch has commits in the interval:
  - `codex/tank-inspection-station` was last updated on 3 Dec at 06:28 EST;
  - `codex/guide-validation` on 21 Nov;
  - the `m6-*` branches on 26–27 Nov.
- `origin/main` is unchanged since `32b7852` (2 Dec 14:51:47 EST).

## 2. Priority chosen and why

The 3 Dec handoff Priority 1 was contact-aware redistribution at the same two poses. The 3 Dec evidence made it decisive: M5 contact follows the M5 guide-station load (B + C tension), so constraining the bend alone cannot remove it.

**Acceptance:**
- M5 contact ≤ 2.2 N or zero, and no M6 contact;
- head error ≤ 0.05°;
- tank gap ≥ 5 mm;
- tensions 2.5–250 N;
- `checks_pass` true.

**Material change to the plan:** the handoff suggested B/C cap sweeps or a station-force constraint on the existing minimax objective.
- Those runs were done, but at caps of 20–25 N, or with a 10 N station-force cap, they **stall**: lowering B/C raises the minimax bend objective, so every step is rejected.
- A new objective, minimising B + C directly, converged in 1–1.5 min per pose. It was then extended to four more contact-window states, because there was time.
- Priority 2 (U modules at 25–31°) was not needed: the accepted states keep U bend at ≤ 3.8°.

## 3. New work in this run

### 3.1 Model changes (`evening_20261204/`)

**`redistribute_station.py`:** a copy of the 3 Dec solver. The plant, rope law, exact fixed-winch sensitivity, LP/Newton loop and acceptance are unchanged. Additions:
1. **`--mode min_bc`:** minimise the summed B + C tension at held pointing, with optional M5/M6 bend ceilings.
2. **Station-force caps:** linearised caps on the M5/M6 ±12 mm guide-station forces.
3. **Ramped group caps:** the 3 Dec hard caps are infeasible when the cap is below the archived sum.
4. **Infeasible-LP retry** at the maximum trust radius.
5. **No one-step recovery of a tension lower bound.**
6. **Per-step checkpoints** (`steps_*.npz`).

**`check_steps.py`:** the unedited 30 Nov edge-inclusive contact model, applied at the saved steps.

**`m6_crown_check.py` and `m6_crown_m6max.py`:** M6 crown and inner-ring gauge strain by superposing the 28 Nov stored linear gauge modes. No new FE solve is needed.

**`verify_forward.py`:** the 3 Dec replay; only the import path changed.

### 3.2 Verification

- The M6 contact inputs recomputed for the six source states match the archived `rod_steps.npz` to ≤ 4.4e-16. The M5 inputs and the 37.04 N archived contact were reproduced exactly on 3 Dec with the same function.
- The M6 crown superposition reproduces the 28 Nov mission maxima for every site, gauge radius and both crown variants to 1e-17.
- All six `min_bc` command paths replay completely with the archived controller solver.
  - The maximum deviation from the recorded steps is ≤ 2.9e-7 (degrees, N).
  - Every recorded step passes the controller acceptance: tank gap ≥ 5.9 mm and minimum fixed-winch eigenvalue ≥ 0.176.

### 3.3 Results

**Accepted states.** The selection rule takes the step meeting every acceptance item with the lowest peak tension. Archived M5 contact is from the 30 Nov yaw subset (3 Dec reproduction for 1,843).

| State | Archived M5 contact | M5 / M6 bend | U1–U4 | Sums A/B/C (N) | Tensions (N) | Head err | Tank gap | M5 contact / gap | M6 contact | M6 crown 0.5 mm (control) |
|---:|---:|---|---|---|---|---:|---:|---|---|---:|
| 880 | 36.2 N | 61.7° / 62.2° | 1.3–1.6° | 137/12/34 | 2.89–111.8 | 0.002° | 6.0 mm | **0** / +0.230 mm | **0** | 2.02 → 2.65% |
| 960 | 36.6 N | 61.7° / 62.1° | 1.4–1.8° | 143/12/34 | 2.90–115.3 | 0.002° | 6.0 mm | **0** / +0.236 mm | **0** | 1.91 → 2.64% |
| 1,700 | 25.8 N | 60.3° / 60.7° | 3.0–3.8° | 174/12/34 | 2.93–126.8 | 0.009° | 16.9 mm | **0** / +0.283 mm | **0** | 2.19 → 2.74% |
| 1,760 | 37.1 N | 63.8° / 60.7° | 1.2–1.6° | 135/13/34 | 2.90–72.9 | 0.014° | 10.5 mm | **0** / +0.125 mm | **0** | 1.89 → 2.68% |
| 1,843 | 37.0 N | 61.8° / 62.4° | 1.4–1.8° | 120/12/34 | 2.90–91.9 | 0.016° | 9.6 mm | **0** / +0.221 mm | **0** | 1.98 → 2.76% |
| 1,880 | 31.8 N | 64.3° / 59.2° | 2.3–2.9° | 121/15/33 | 2.96–69.1 | 0.042° | 14.9 mm | **0** / +0.088 mm | **0** | 2.21 → 2.64% |

**Contact along the paths.** M5 contact falls monotonically along every path (see the [figure](../../simulations/u4m2/lanes_20261113/evening_20261204/results/evening_20261204_summary.png)). It drops below 2.2 N once the M5 station forces fall to ≈ 11–12 N from 26–28 N, and reaches zero at M5 ≈ 64°.

**Trade-off at state 1,843:**

| Variant | M6 bend | M5 contact | M6 crown (control) | Peak tension |
|---|---:|---:|---:|---:|
| `--m6-max 47` | 47.1° | 5.8 N | 2.06% | 152 N |
| `--m6-max 50` | 50.1° | 1.22 N | 2.20% | 249 N |
| uncapped, step 7 | 62.4° | **0** | 2.76% | 92 N |

States 1,760 and 1,880 with M6 ≤ 50°:
- **1,760:** 1.47 N contact at 249 N peak tension; crown strain 2.20%.
- **1,880:** 0.24 N contact at 249.5 N, crown strain 2.24%. It already reaches 1.57 N at 117 N peak tension (step 8).

**B/C cap sweep (minimax objective)** at a 249 N tension cap:
- **B, C ≤ 30 N:** M5 contact is 2.48 N (1,843) and 2.52 N (1,760), at M5 65° and with U ≤ 7.3°.
- **B, C ≤ 40 N:** 2.59 N at M5 45.3°, but U bends 24.5–29.3°.
- **Cap 50 N (3 Dec baseline):** 6.1 N.

## 4. Baseline comparison and reproducibility

| Item | Archived (cycle_closeout_20261119) | 3 Dec best (BC50) | **4 Dec accepted (1,843, step 7)** |
|---|---:|---:|---:|
| M5 contact | 37.0 N | 6.1 N | **0 N** (+0.221 mm) |
| M6 contact | 0 | 0 | 0 |
| NiTi M5 peak strain | 3.40% | 2.51% | 2.37% |
| M5 / M6 FE bend | 79.9° / 44.7° | 44.6° / 33.6° | 61.8° / 62.4° |
| U1–U4 | 2.1–2.4° | 25–29° | 1.4–1.8° |
| Peak tension | 18.7 N | 250.0007 N (failed the ceiling) | 91.9 N |
| A/B/C sums | 25/47/43 N | 519/50/50 N | 120/12/34 N |
| M6 crown 0.5 mm (control) | 1.98% | not computed | **2.76%** |
| `checks_pass` | yes | no (0.0007 N over) | yes |

**Source and environment:**
- **Source revision:** `925d207`.
- **Software:** Python 3.13.18, numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2, `OMP_NUM_THREADS=1`.
- **Host:** 4 cores and 15 GiB; each process used < 1 GiB.

**Commands:** listed in the [study README](../../simulations/u4m2/lanes_20261113/evening_20261204/README.md#reproduce).

**Archive integrity:** no archived study output was overwritten. All new outputs are in `evening_20261204/results`, and the 3 Dec `verify_forward.py` was copied rather than run in place, because it writes to its own folder.

## 5. Failed checks, unsuccessful runs and interrupted work (kept visible)

- **Hard caps infeasible:** the original hard B/C caps of 20 and 30 N are LP-infeasible from the archived state at 1,843. The logs are kept in `results/failed_start_above_cap/`.
- **Minimax runs stalled:** minimax with B, C ≤ 20 N (ramped), B, C ≤ 25 N (ramped), or the M5 station-force cap at 10 N. All were stopped by hand after repeated rejections and are kept in `results/stalled_minimax/`.
- **B40 hit the 200-step limit:** the minimax B, C ≤ 40 N run stopped at M5 45.3°.
- **`min_bc` A-tension drift:** after the B + C plateau (≈ 46 N), `min_bc` keeps raising A to the 249 N ceiling (A sum ≈ 830 N) for negligible gain. The final states are not used; the accepted states are earlier steps.
- **Pointing during the transition:** along the command paths the head error reaches 0.33–0.49° at intermediate steps. Only the accepted states are within 0.05°.
- **No combined state found:** no state satisfies the M5 contact limit and keeps the M6 crown strain at or below the archived level at moderate tension.

## 6. Remaining limitations

- **Model:** ideal rod plant; frictionless penalty contact with D0-frame wrenches (the follower variant is still unresolved); no finite-radius rope/guide contact.
- **Raised A tension:** the guide, U-guide, winch and rope-wear consequences are not assessed.
- **M5 body strain:** no M5 PA12 crown-strain model exists. M5 body strain should fall with the lower M5 bend, but this is not computed.
- **M6 crown strain:** the linear superposition used is valid for the 28 Nov linear model. Strains near 2.7% are beyond the PA12 endurance band (0.98–1.18%) used in earlier reports.
- **Coverage:** six held poses are a targeted subset. There is no continuous schedule across the contact windows and no motion replay. Positive tangent eigenvalues are not proof of dynamic stability.
- **No hardware data:** no calibration, measurement or physical validation.

## 7. Next-run handoff (prioritised)

Full version: [HANDOFF.md](../../simulations/u4m2/lanes_20261113/evening_20261204/HANDOFF.md).

1. **Joint M5-contact / M6-crown optimisation at 1,843, then 1,760 and 1,880.**
   - **How:** add the M6 crown gauge strain (≈ 1 ms by superposing the stored modes) and an A-tension penalty to `redistribute_station.py`, then sweep the crown limit at 2.2%, 2.0% and 1.8%.
   - **Accept when:** M5 contact ≤ 2.2 N, M6 contact zero, M6 crown ≤ 2.208%, head error ≤ 0.05°, tank gap ≥ 5 mm, peak tension ≤ 150 N and `checks_pass` true. Otherwise report the Pareto front.
2. **U guide and rope loads under the raised A tension (≤ 30 min).**
   - **How:** evaluate `guide_loads.record` for U1–U4 at the six accepted states, and compare with the archived maxima and the round-2 U structure loads.
   - **Accept when:** each U guide station has a stated margin against the archived maximum or the structural check, with its source.
3. **Contact-window schedule, first stage (states 1,500–2,100, stride 20, warm-started).**
   - **Accept when:** every sampled state meets the Priority 1 items, or the failing states are listed. Label the result a targeted subset.

**Blockers and resources:**
- There are no blockers.
- Each redistribution run takes 1–2 min and each contact check 0.5–1.5 min, both on one core. Run 4 processes in parallel, each under 1 GiB.
- The constraints still apply: 500 g payload, no backbone end ferrule, and the U4+M2 design.
