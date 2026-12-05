# Next-run handoff — from the 4 December 2026 Evening Report

The run started at **2026-12-04 20:02:20 EST (2026-12-05 01:02:20 UTC)**. The handoff was prepared at 20:45 EST (01:45 UTC). The pushed commit is recorded in the run completion message and on GitHub.

[Evening Report](../../../../reports/daily/Evening_Report_2026_12_04.md) · [Study and commands](README.md) · [Accepted states](results/accepted_states.md) · [Previous evening handoff](../evening_20261203/HANDOFF.md)

## Closed in this run (simulation only; no hardware or CAD change)

- **3 Dec Priority 1 (contact-aware redistribution, second stage) is met at states 1,843 and 1,760, and also at 880, 960, 1,700 and 1,880.**
  - **Method:** `min_bc` lowers the B rope sum from 42–47 N to 12–15 N at held 500 g pointing.
  - **Contact:** M5 rod/bore contact goes from 25.8–37.1 N to **0 N** (gap +0.09 to +0.28 mm), and M6 has none.
  - **Pointing and clearance:** head error ≤ 0.042°, tank gap ≥ 6.0 mm.
  - **Tensions:** 2.89–127 N.
  - **Controller and replay:** `checks_pass` is true, and all six command paths replay exactly.
  - **U bend:** U1–U4 ≤ 3.8°, inside the archived envelope. 3 Dec Priority 2 (U modules at 25–31°) is therefore **not needed** for these states.
- **New governing issue: the bend moves into M6 (59–62°), and the M6 PA12 crown 0.5 mm gauge strain rises.**
  - Native control: 1.89–2.21% → **2.64–2.76%**; 0.42 mm G1 crown: 2.48–2.62%.
  - Capping M6 at 50° keeps crown strain at 2.20–2.24% (the archived mission-maximum level). M5 contact is then 0.24–1.47 N, but at 1,843 and 1,760 this needs ≈ 249 N peak tension.

## Not closed

- No state yet removes M5 contact while holding M6 crown strain at or below the archived level and keeping tension moderate.
- The raised A-group tension (120–174 N sum, against ≈ 25 N archived) has no guide, U-guide, winch or rope-wear check.
- These are held poses only. No schedule across the contact windows (states 620–1,220 and 1,500–2,100) exists, and there is no motion replay.
- After the B + C plateau the `min_bc` objective drifts the A tension to the ceiling. It needs regularisation.
- No M5 PA12 crown-strain model exists. The follower-wrench contact variant is still unresolved.

## Priorities (next)

1. **Joint M5-contact / M6-crown optimisation at state 1,843 (then 1,760, 1,880).**
   - **Why:** the bend now trades between the M5 rod contact and the M6 PA12 crown strain. Both are failing items, and only their combination is decisive.
   - **How:**
     - In `redistribute_station.py`, add the M6 crown 0.5 mm gauge strain as a linearised constraint or objective. It is linear in the M6 inputs: superpose the stored modes in `evening_20261128/results/attr_native_control.npz`, as `m6_crown_check.principal` does, which costs about 1 ms per evaluation.
     - Add an A-group tension penalty, for example minimise B + C + 0.05·A.
     - Sweep the M6 crown limit at 2.2%, 2.0% and 1.8%, and report the M5 contact achieved.
     - Optionally add the U-module bend, bounded by the archived 9° envelope, as an extra degree of freedom.
   - **Accept when:**
     - M5 contact ≤ 2.2 N;
     - M6 contact is zero;
     - M6 crown ≤ 2.208%, the archived mission maximum;
     - head error ≤ 0.05° and tank gap ≥ 5 mm;
     - tensions 2.5–250 N with peak ≤ 150 N;
     - `checks_pass` is true.

     Otherwise, report the Pareto front (contact against crown strain against peak tension).
   - **Resources:** about 1–2 min per run plus 0.5–1.5 min per contact check. Run 4 in parallel; < 1 GiB each.
2. **Guide and rope loads under the raised A tension (desk + existing scripts, ≤ 30 min).**
   - **Why:** every accepted state raises the A-group sum 5–7× (to 120–174 N), and the A ropes run through the U guides.
   - **How:** evaluate `guide_loads.record` for U1–U4 at the six accepted states (saved in `results/steps_*.npz`). Compare with the archived mission maxima and the U guide/cage load results in `extreme_tests/round2_20261119/results/u_structure/`.
   - **Accept when** every U guide station force and moment has a stated margin against the archived maximum or the structural check, with its source.
3. **Contact-window schedule (first stage, one window).**
   - **Why:** the six held poses suggest one consistent tension pattern: B ≈ 12 N, C ≈ 34 N, A raised. It should be applied continuously across states 1,500–2,100.
   - **How:** start from the archived states and warm-start each state from the previous redistributed rest lengths. Run `check_steps` at a stride of 20, matching the 30 Nov yaw subset. Label the result a targeted subset.
   - **Accept when** every sampled state meets the Priority 1 acceptance items, or the failing states are listed.

## Constraints

- The U4+M2 design and the **500 g** head payload stay fixed. Do not use 550 g.
- **No backbone end ferrule** without explicit user authorisation.
- A NiTi supplier fatigue limit is still needed. The peak strain is now 2.28–2.48% at the accepted states (3.40% archived).

## Resource notes

- Install with `python3.13 -m pip install numpy scipy matplotlib trimesh tetgen==0.8.4 python-fcl numba clarabel cvxopt pymetis manifold3d shapely networkx rtree vtk triangle cadquery cadquery-ocp==7.8.1.1.post1`. This run took ≈ 1 min (the wheels may be cached).
- Use `OMP_NUM_THREADS=1` and one process per core (4 cores, 15 GiB on this run's host).
- The first `check_edge.inputs` call takes ≈ 12 s (numba compile); later calls take ≈ 20 ms.
