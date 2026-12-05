# Evening 4 Dec 2026 — contact-aware bend redistribution (second stage, six held poses)

Run start **2026-12-04 20:02:20 EST (2026-12-05 01:02:20 UTC)**. Source revision `925d207` (`claude/great-goodall-1wf2yh`, which contains `origin/main` `32b7852`). [Evening Report](../../../../reports/daily/Evening_Report_2026_12_04.md) · [Next-run handoff](HANDOFF.md) · [Summary figure](results/evening_20261204_summary.png) · [Accepted states](results/accepted_states.md) · [Previous evening study](../evening_20261203/README.md)

![Summary](results/evening_20261204_summary.png)

**Scope:**
- Six archived ±175° yaw poses inside the M5 contact windows: states 880 and 960 (+168° yaw), and 1,700, 1,760, 1,843 and 1,880 (−150° to −169° yaw).
- At each pose the 500 g head yaw and elevation are held and the 12 winch commands are re-solved.
- This is a **held-pose, quasi-static command-path study (targeted subset)**. It is not a motion replay and not a complete cycle.
- No CAD, guide position, rope routing, mass or payload change. **500 g** head; no backbone end ferrule.
- Models: the ideal rod plant, the edge-inclusive M5/M6 rod/bore contact model, and the stored linear M6 crown-gauge modes. There is no hardware data.

## Why

3 Dec Priority 1 asked for contact-aware redistribution. The 3 Dec run showed that M5 rod/bore contact follows the M5 guide-station load, i.e. the B + C rope tension, more than the end bend.

**Acceptance at states 1,843 and 1,760:**
- M5 contact ≤ 2.2 N or zero, and no M6 contact;
- head orientation error ≤ 0.05°;
- tank gap ≥ 5 mm;
- tensions 2.5–250 N;
- `inspect` `checks_pass` true.

## Method

**Redistribution solver:** `redistribute_station.py` is a copy of `evening_20261203/redistribute.py`. The plant, rope law, equilibrium sensitivity, LP/Newton loop and acceptance tests are unchanged. Additions, all marked "4 Dec" in the code:
1. **`--mode min_bc`:** minimise the summed B + C tension, i.e. the M5- and M6-anchored ropes that load the M5 guide stations. The head yaw and elevation are held, the tension bounds and the 5 + 1 mm tank floor stay, and `--m5-max` / `--m6-max` add optional bend ceilings.
2. **Linearised caps on the M5/M6 ±12 mm guide-station force:** `--station-max`, computed with `check_edge.inputs`.
3. **Ramped B/C group caps (`--cap-ramp`):** the 3 Dec hard cap is LP-infeasible from the archived state when the cap is below the archived sum.
4. **`--grow-on-infeasible`:** retry an infeasible LP once at the maximum trust radius.
5. **Lower-bound relaxation:** a tension that is already below 3 N is not forced back in a single step; the 2.5 N acceptance still applies.
6. **Step checkpoints:** every accepted step is saved to `steps_*.npz`.

**Contact:** `check_steps.py` runs the unedited 30 Nov `EdgeContactModel` with the settings of `evening_20261203/check_edge.py` (h = 1 mm, sharp edge, D0-frame wrenches). It evaluates M5 at every accepted step and M6 at every second step plus the last.

**Path check:** `verify_forward.py` is the 3 Dec replay script; only its import path changed. It replays each recorded command path from the archived state with the archived `FeedbackDrive.solve` and applies `closed_loop_cycle.inspect`.

**M6 crown strain:** `m6_crown_check.py` and `m6_crown_m6max.py` superpose the 28 Nov stored per-mode 0.5/1.0 mm gauge tensors (`evening_20261128/results/attr_*.npz`, q7 tier). Two variants are evaluated: the native control and the 0.42 mm G1 crown. The inputs are the recomputed M6 end rotation and the ±12 mm station wrenches.

**Selection rule (`summarize.py`):** among the steps where both M5 and M6 contact were computed, the step meeting every acceptance item with the lowest peak tension.

## Checks (all pass)

- **Contact inputs:** `check_edge.inputs` reproduces the archived M6 inputs (`evening_20261125/results/rod_steps.npz`) at all six source states to ≤ 4.4e-16. The archived M5 inputs and the 37.04 N contact were reproduced on 3 Dec with the same function.
- **M6 crown superposition:** it reproduces the 28 Nov 3,405-state mission maxima of every site and gauge radius to 1e-17. For example, the control `peak_whole_lattice` 0.5 mm gauge gives 2.208%.
- **Forward replays:** all six min_bc command paths replay completely with the archived solver.
  - The maximum deviation from the recorded steps is ≤ 2.9e-7 (degrees, N).
  - The controller acceptance passes at each final state.
  - [Replays](results/forward_replay_min_bc.log) · [more replays](results/forward_replay_min_bc_more.log)
- **Every recorded step on every min_bc path has `checks_pass` true:** tank gap ≥ 5.9 mm and minimum fixed-winch eigenvalue ≥ 0.176.

## Results

### Accepted states: every 3 Dec Priority-1 acceptance item met ([table](results/accepted_states.md))

| State (archived M5 contact) | Step | M5 / M6 FE bend | U1–U4 | Sums A/B/C (N) | Tensions (N) | Head err | Tank gap | M5 contact / gap | M6 contact / gap | NiTi M5 / M6 |
|---|---:|---|---|---|---|---:|---:|---|---|---|
| 880 (36.2 N) | 11 | 61.7° / 62.2° | 1.3–1.6° | 137/12/34 | 2.89–111.8 | 0.002° | 6.0 mm | **0** / +0.230 mm | **0** / +0.680 mm | 2.37% / 2.14% |
| 960 (36.6 N) | 8 | 61.7° / 62.1° | 1.4–1.8° | 143/12/34 | 2.90–115.3 | 0.002° | 6.0 mm | **0** / +0.236 mm | **0** / +0.684 mm | 2.36% / 2.13% |
| 1,700 (25.8 N) | 5 | 60.3° / 60.7° | 3.0–3.8° | 174/12/34 | 2.93–126.8 | 0.009° | 16.9 mm | **0** / +0.283 mm | **0** / +0.743 mm | 2.28% / 2.09% |
| 1,760 (37.1 N) | 9 | 63.8° / 60.7° | 1.2–1.6° | 135/13/34 | 2.90–72.9 | 0.014° | 10.5 mm | **0** / +0.125 mm | **0** / +0.753 mm | 2.46% / 2.07% |
| 1,843 (37.0 N) | 7 | 61.8° / 62.4° | 1.4–1.8° | 120/12/34 | 2.90–91.9 | 0.016° | 9.6 mm | **0** / +0.221 mm | **0** / +0.667 mm | 2.37% / 2.15% |
| 1,880 (31.8 N) | 6 | 64.3° / 59.2° | 2.3–2.9° | 121/15/33 | 2.96–69.1 | 0.042° | 14.9 mm | **0** / +0.088 mm | **0** / +0.826 mm | 2.48% / 2.01% |

The archived states have:
- peak tension 17.6–18.7 N;
- group sums of ≈ 23–26 / 42–47 / 38–44 N;
- M5 76–80° and M6 44.6–47.1°;
- U1–U4 ≤ 3.4°;
- NiTi M5 peak strain 3.40%.

### Findings

1. **M5 rod/bore contact can be removed completely at all six poses.**
   - **Method:** lower the B and C rope tension at held head pointing. B falls from 42–47 N to 12–15 N; C stays ≈ 34 N.
   - **Contact:** 25.8–37.1 N → **0 N**, with a positive M5 gap of 0.09–0.28 mm and no M6 contact (gap ≥ +0.67 mm).
   - **NiTi rod:** peak M5 strain falls from 3.40% to 2.28–2.48%.
   - **Cost:**
     - The A-group sum rises from ≈ 25 N to **120–174 N**, and the peak tension from ≈ 18 N to **69–127 N**.
     - The head moves 30–67 mm while keeping its pointing.
     - The tank gap falls from 10.6–28.9 mm to 6.0–16.9 mm.
   - Unlike the 3 Dec bend-target solutions, the U modules stay **inside the archived envelope (≤ 3.8° vs 9.0°)**. The 25–31° U-bend feasibility question (3 Dec Priority 2) therefore does not arise for these states.
2. **The bend moves from M5 to M6.** M5 falls from 76–80° to 60–64°, while M6 rises from 44.6–47.1° to **59–62°**. The B/C reduction relaxes the M5 end, and the head pointing constraint then requires M6 to bend more.
3. **M6 PA12 crown strain rises: this is the new governing issue.**
   - **Native control crown, 0.5 mm gauge:** 1.89–2.21% archived → **2.64–2.76%**. That is +20–41%, and above the archived 3,405-state mission maximum of 2.208%.
   - **0.42 mm G1 crown:** 1.81–2.08% → 2.48–2.62%.
   - **Inner rings:** 1.28–1.47% → 1.79–1.89%.
   - Every value, archived and new, is above the 1.2% screen ([data](results/m6_crown_strain.json)).
4. **M6-capped variant (`--m6-max 50`)** ([crown strain](results/m6_crown_strain_M6max.json)):
   - **Contact:** M5 falls to 1.22 N (state 1,843), 1.47 N (1,760) and 0.24 N (1,880). That is below the 2.2 N shakedown force, but not zero.
   - **Crown strain:** 2.20–2.24%, at the archived mission-maximum level.
   - **Cost:** at 1,843 and 1,760 the contact only falls below 2.2 N near the 250 N tension ceiling, with A sums of 770–835 N. At 1,880 it reaches 1.57 N at 117 N peak tension (step 8).
   - **With `--m6-max 47`** (1,843), M5 contact stays at 5.8 N.
5. **Trade-off at state 1,843:**

   | M6 bend | M5 contact | M6 crown (control) | Peak tension |
   |---|---:|---:|---:|
   | 47° | 5.8 N | 2.06% | 152 N |
   | 50° | 1.2 N | 2.20% | 249 N |
   | 62° | 0 N | 2.76% | 92 N |

   No state found here satisfies the M5 contact and an M6 crown strain at or below the archived level together at moderate tension.

### B/C cap sweep (minimax objective, peak tension ≤ 249 N)

| Case | M5 / M6 | U1–U4 | Sums A/B/C | M5 contact (NiTi) | M6 | Note |
|---|---|---|---|---|---|---|
| 1,843, B ≤ 40, C ≤ 40 N | 45.3° / 34.3° | 24.5–29.3° | 513/40/40 | 2.59 N (2.13%) | 0 / +1.56 mm | Stopped at the 200-step limit; U bend far outside the archived envelope |
| 1,843, B ≤ 30, C ≤ 30 N (ramped cap) | 65.0° / 52.5° | 5.6–7.2° | 705/30/30 | 2.48 N (2.79%) | 0 / +1.15 mm | Stationary |
| 1,760, B ≤ 30, C ≤ 30 N | 65.4° / 52.6° | 5.6–7.3° | 704/30/30 | 2.52 N (2.81%) | 0 / +1.15 mm | Stationary |
| 1,843, B, C ≤ 20, 25 N; M5 station ≤ 10 N | — | — | — | — | — | **Stalled**; see failures |

## Failures and limitations (kept visible)

- **Failed and stalled runs:**
  - The original hard B/C caps of 20 and 30 N are **LP-infeasible from the archived state** at 1,843 ([logs](results/failed_start_above_cap/)).
  - Minimax with B/C ≤ 20 or 25 N, or with an M5 station-force cap of 10 N, **stalled**: every step was rejected because lowering B/C raises the minimax bend objective. The runs were stopped by hand and are kept in [`stalled_minimax/`](results/stalled_minimax/).
  - The B40 run hit its 200-step limit.
- **min_bc drift:** after the B + C plateau (≈ 46 N), min_bc keeps raising the A-group tension up to the 249 N ceiling (A sum ≈ 830 N) for negligible gain. The accepted states are therefore earlier steps, chosen by the rule above. A tension-regularised objective is needed before a schedule is built.
- **Pointing during the transition:** the head orientation error along the command paths reaches 0.33–0.49° at intermediate steps. Only the accepted states are within 0.05°.
- **Contact checks are incomplete at some steps:** M5 was checked at every step for 880, 960, 1,700 and 1,880, and at alternate steps plus selected odd steps for 1,843 and 1,760. M6 was checked at alternate steps plus the last.
- **Model limits:**
  - Ideal rod, frictionless penalty contact, D0-frame wrenches; the follower-wrench variant is unresolved.
  - Rope/guide finite-radius contact and the guide forces of the raised A-group tension (U guides, base winch) were **not** assessed.
  - There is no matched M5 PA12 crown-strain model; M5 strain should fall with M5 bend, but this is not computed.
  - Positive fixed-winch tangent eigenvalues (≥ 0.176) are not proof of dynamic stability.
- **Coverage:** six held poses, not the full contact windows (states 620–1,220 and 1,500–2,100), and no motion or cycle replay.

## Reproduce

Python 3.13.18; numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2, plus the archive chain (`python3.13 -m pip install numpy scipy matplotlib trimesh tetgen==0.8.4 python-fcl numba clarabel cvxopt pymetis manifold3d shapely networkx rtree vtk triangle cadquery cadquery-ocp==7.8.1.1.post1`). Use `OMP_NUM_THREADS=1`, one process per core (4 cores, 15 GiB; each process < 1 GiB).

```sh
cd simulations/u4m2/lanes_20261113/evening_20261204
# min_bc command paths (≈ 1–1.5 min each)
for s in 1843 1760 880 960 1700 1880; do python3.13 redistribute_station.py --state $s --tmax 249 --mode min_bc --bc-goal 24 --grow-on-infeasible --budget 1200; done
# M6-capped variants
python3.13 redistribute_station.py --state 1843 --tmax 249 --mode min_bc --bc-goal 24 --m6-max 50 --grow-on-infeasible --budget 600 --tag _M6max50   # also 1760, 1880; --m6-max 47 on 1843
# B/C cap sweep (original 3 Dec solver for 1760 B30 and 1843 B40; ramped cap for 1843 B30)
(cd ../evening_20261203 && python3.13 redistribute.py --state 1843 --tmax 249 --mode minimax --b-sum-max 40 --c-sum-max 40 --tag _B40C40 --budget 1200 --out ../evening_20261204/results)
python3.13 redistribute_station.py --state 1843 --tmax 249 --mode minimax --b-sum-max 30 --c-sum-max 30 --tag _B30C30_ramp --budget 1200
# contact (≈ 30–100 s per state)
python3.13 check_steps.py results/steps_s1843_cap249_min_bc.npz --module M5 --every 2 --last --out results/edge_M5_s1843_min_bc_steps.jsonl
python3.13 check_steps.py results/steps_s1843_cap249_min_bc.npz --module M5 --steps 7 3 --out results/edge_M5_s1843_min_bc_steps.jsonl
python3.13 ../evening_20261203/check_edge.py --module M5 --states results/final_s1843_cap249_minimax_B40C40.npz --out results/edge_M5_B40.jsonl
# path replay, summary, M6 crown strain
python3.13 verify_forward.py results/path_s1843_cap249_min_bc.jsonl results/path_s1760_cap249_min_bc.jsonl
python3.13 summarize.py && python3.13 m6_crown_check.py && python3.13 m6_crown_m6max.py
```
