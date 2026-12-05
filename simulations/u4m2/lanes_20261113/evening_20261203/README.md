# Evening 3 Dec 2026 — bend redistribution at the M5-contact pose (first stage, one pose)

Run start **2026-12-03 20:02:09 EST (2026-12-04 01:02:09 UTC)**. Source revision `adda0fd` (`claude/great-goodall-1wf2yh`, which contains `origin/main` `32b7852`). [Evening Report](../../../../reports/daily/Evening_Report_2026_12_03.md) · [Next-run handoff](HANDOFF.md) · [Summary figure](results/evening_20261203_summary.png) · [All checked states](results/checked_states.md) · [Previous evening study](../evening_20261202/README.md)

![Summary](results/evening_20261203_summary.png)

**Scope:** one archived pose per run, held at its archived head yaw/elevation, re-solved with new winch commands. This is **not** a motion replay and not a complete cycle. No CAD, guide, rope, mass or payload change. **500 g** head; no backbone end ferrule. Ideal rod plant + coupled M5/M6 body–rod contact model only; no hardware data.

## Why

The 29 Nov–2 Dec handoffs made bend redistribution Priority 1. The 2 Dec run showed that no edge fillet can carry the 23.9 N / 13.3 N `ring_0`/`ring_1` edge forces in PA12: the contact force has to fall to ≈ 2–9 N or to zero. The handoff target was M5 ≤ ~40° (no contact below ~44°, gap < 0.25 mm from 40.2°), M6 ≤ 29° (M6 crown strain screen), 500 g pointing held, tank gap ≥ 5 mm, and tensions of 2.5–250 N.

## Method

`redistribute.py` restores archived motion state 1,843 or 1,760 from `cycle_closeout_20261119/results/yaw_pitch/controller_states.npz`. It uses the archived plant (`replay.plant`: SharedRod, 8 cells per module, retained M5 station masses) and the archived fixed-winch rope law (`closed_loop_cycle.FeedbackDrive`, EA, 1 m free span).

**Each step:**
1. Compute the exact fixed-winch equilibrium sensitivity dz/dR = −H_w⁻¹ Jᵀ diag(∂T/∂R) and dT/dR, where H_w is the body Hessian at T plus the rope stiffness.
2. Linearise four measured outputs in the 12 rest lengths R by finite differences along dz/dR: the M5 and M6 FE end bends (the evening_20261129 `rod_rotations` metric) and the head yaw and elevation (`closed_loop_cycle.angles`).
3. Solve an LP in ΔR with:
   - a trust region;
   - tensions between 3 N and the cap;
   - head yaw and elevation restored to the archived values;
   - optionally, the allowance-adjusted tank clearance ≥ 5 + 1 mm (a linearised `inspect` construction);
   - optionally, caps on the summed B-group (M5-anchored) and C-group (M6-anchored) tension.
4. Re-equilibrate with Newton on the fixed-winch potential (Armijo line search).
5. Accept the step only if the angles stay within 0.5°, the objective does not worsen, the tensions stay in bounds and the tank gap stays ≥ 5 mm.

**Objectives:**
- `min_m5`: minimise M5, stopping at 40°.
- `minimax`: minimise max(M5 − 40°, M6 − 29°), stopping when both limits are met.

**Contact:** `check_edge.py` recomputes the two inputs of the unedited 30 Nov `EdgeContactModel` for each new state: the module end rotation and the ±12 mm guide-station wrenches from `guide_loads.record`, the same function that produced the archive. It then solves the edge-inclusive rod/bore contact (h = 1 mm, sharp edge, D0-frame wrenches) for M5 and M6.

**Path check:** `verify_forward.py` replays each recorded command path with the archived controller solver (`FeedbackDrive.solve`, bisection on failure) from the archived state. It applies the controller's own acceptance function (`closed_loop_cycle.inspect`).

**Checks** (all pass):
- `test_redistribute.py`: the archived state is a fixed point of the new Newton solver (Δz < 1e-8). dz/dR, dT/dR and the feature gradients match central finite differences of re-equilibrated states within 0.2–0.5%.
- `check_edge.py --reproduce 1843 1760`: it rebuilds the archived end rotation and station wrenches with **0.0** error and the archived contact forces exactly: **37.04 N** (23.81 / 13.23) and **37.15 N**.
- The forward replays of all four minimax paths that were checked complete, with deviations ≤ 1e-7 (degrees, N) from the recorded steps.

## Results (state 1,843 unless noted; full table in [checked_states.md](results/checked_states.md))

| Case | Peak T | Group sums A/B/C (N) | U1–U4 bend | M5 / M6 bend | Tank gap | M5 contact (NiTi peak) | M6 contact / gap |
|---|---:|---|---|---:|---:|---:|---|
| Archived 1,843 | 19 N | 25/47/43 | 2.1–2.4° | 79.9° / 44.7° | 23.3 mm | **37.0 N** (3.40%) | 0 / +0.95 mm |
| `min_m5`, 250 N cap | 154 N | 179/45/65 | 1.3° | **40.0°** / 83.8° | 8.5 mm | 7.3 N (2.56%) | **23.3 N** |
| `minimax`, 250 N cap | 250 N | 532/384/92 | 26–31° | **39.6° / 28.6°** | 5.9 mm | **127.3 N** (4.99%) | 0.31 N |
| `minimax`, 150 N cap | 150 N | 311/566/281 | 26–30° | **39.7° / 28.7°** | 5.9 mm | **306.4 N** (6.83%) | 29.3 N |
| `minimax`, 100 N cap (stalled, stopped by hand) | 100 N | — | 17–21° | 51.2° / 40.2° | 44.8 mm | not run | not run |
| `minimax`, B ≤ 100, C ≤ 100 N | 250 N | 537/100/100 | 25–30° | 42.5° / 31.4° | 6.0 mm | 37.4 N (3.63%) | 2.5 N |
| **`minimax`, B ≤ 50, C ≤ 50 N** | 250 N | 519/50/50 | 25–29° | **44.6° / 33.6°** | 6.0 mm | **6.1 N** (2.51%), `ring_1` only | **0 / +1.16 mm** |

State 1,760 behaves the same way:
- `min_m5`: M5 40.1° / M6 81.9°, M5 contact 8.0 N.
- `minimax`, 250 N: 39.6° / 28.6°, M5 contact 130.8 N, M6 2.7 N.

### Findings

1. **Bend can be moved out of M5 at a held head orientation, but only into M6 unless the U modules are used.**
   - In the U modules the M bending plane coincides with the stiff local axis: 1,850 against 139 N·m/rad per cell, and 5.39 N·m/rad for an M cell.
   - The locally steepest M5 reduction (`min_m5`) therefore moves the bend almost entirely into M6 (≈ 84°). That moves the contact to M6 (23.3 N).
2. **With the minimax objective the solver finds a 3-D reconfiguration that bends U1–U4 by 25–31° each** (they reach 9.0° at most in the archived 3,405-state mission; [envelope](results/archive_module_bend_envelope.json)). This reaches **M5 ≤ 40° and M6 ≤ 29° together**, at 150 N or 250 N peak tension, with the 5 mm tank floor active.
   - The head keeps its pointing, but its position moves **≈ 0.48–0.51 m**.
   - Without the tank constraint the same objective drives the body 32.7 mm into the tank wall ([kept](results/path_s1843_cap250_minimax_notank.jsonl)).
3. **The end-bend target is not a sufficient acceptance criterion: M5 contact follows the M5 guide-station load.**
   - The minimax states that meet both bend targets need large antagonistic B/C tensions. Those raise the M5 ±12 mm station forces from 27 N to 68–147 N and the M5 rod/bore contact to 127–306 N, 3.4–8.3× the archived 37 N.
   - With B and C each capped near their archived sums (≤ 50 N), the contact falls to **6.1 N** (−84%) at M5 44.6°. `ring_0` contact disappears, NiTi peak strain drops to 2.51% and the rod force to 7.8 N (from 20.9 N). M6 has no contact.
   - Here the bend targets are missed (M5 44.6° > 40°, M6 33.6° > 29°), because the tank floor becomes active.
   - With B and C ≤ 100 N the contact returns to the archived level (37.4 N) despite the lower bend.
4. The best state found (BC50) has 6.1 N on `ring_1`. That is still above the 2 Dec shakedown force for r_e ≤ 1 mm (≈ 2.2–4.7 N), but below the 2 mm value (8.8–9.2 N).

### Failures and limitations (kept visible)

- **Failed checks:**
  - A direct one-jump forward solve from the archived state to the final commands leaves the bellmouth model domain ([log](results/forward_check_onejump_FAILED.log)). The commands are only valid as the recorded **command path**, and that path replays.
  - The BC50 final state fails the controller acceptance by **0.0007 N**: its peak tension of 250.0007 N exceeds the 250 N ceiling. This comes from the LP linearisation.
  - No state meets every handoff acceptance item at once.
- **Superseded runs:**
  - In the first `min_m5` attempt the M6 bend ran into the C-rope bellmouth tangent-domain error and crashed. The state 1,760 run in that attempt overshot to M5 8° and M6 114°. All of it is kept in `results/superseded_v1/`.
  - The `min_m5` 100 N run oscillated at its tension bound until the budget ran out (angle error ≤ 0.11°).
- **Model limits:**
  - The U-module joint range, leaf-spring strain, U guide/rope clearance and rope/end-region interference at 25–31° U bend were **not** checked.
  - Rope/guide finite-radius contact and the transition path between the archived and redistributed poses were not assessed. The command path is a sequence of quasi-static equilibria, not a timed motion.
  - Contact uses the frictionless penalty model with D0-frame wrenches; the follower-wrench variant is still unresolved. Forces above ≈ 100 N are indicative only.
  - Positive fixed-winch tangent eigenvalues (0.36–0.62) are not proof of dynamic stability.

## Reproduce

Python 3.13.18; numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2, plus the archive chain (`trimesh tetgen==0.8.4 python-fcl numba clarabel cvxopt pymetis manifold3d shapely networkx rtree vtk triangle cadquery cadquery-ocp==7.8.1.1.post1`; installed in ≈ 3 min). Use `OMP_NUM_THREADS=1`. Each redistribution run takes 1–8 min on one core, and each contact check 0.3–2 min.

```sh
cd simulations/u4m2/lanes_20261113/evening_20261203
python3.13 test_redistribute.py
python3.13 redistribute.py --state 1843 --tmax 250                      # min_m5 (also --state 1760; --tmax 100)
python3.13 redistribute.py --state 1843 --tmax 250 --mode minimax       # also --tmax 150, --state 1760
python3.13 redistribute.py --state 1843 --tmax 250 --mode minimax --b-sum-max 50 --c-sum-max 50 --tag _BC50
python3.13 redistribute.py --state 1843 --tmax 250 --mode minimax --b-sum-max 100 --c-sum-max 100 --tag _BC100
python3.13 check_edge.py --module M5 --reproduce 1843 1760 --states results/final_*.npz --out results/edge_M5.jsonl
python3.13 check_edge.py --module M6 --reproduce 1843 --states results/final_*.npz --out results/edge_M6.jsonl
python3.13 verify_forward.py results/path_s1843_cap250_minimax.jsonl   # one path per call is fine
python3.13 station_wrench_table.py && python3.13 archive_u_envelope.py && python3.13 summarize.py
```

The `*_notank` runs used `--tank-min` disabled (the code before the tank constraint was added). They are kept as evidence only, and `--tank-min` cannot currently be switched off from the command line. The files were renamed after the run: `final_*_min_m5.npz`, `path_*_min_m5.jsonl` and `run_*_min_m5.log` were produced by the code version that did not yet carry the mode suffix in output names.
