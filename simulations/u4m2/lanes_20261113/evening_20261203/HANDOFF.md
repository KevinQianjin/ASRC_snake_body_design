# Next-run handoff — from the 3 December 2026 Evening Report

Prepared and pushed at **2026-12-03 20:53 EST (2026-12-04 01:53 UTC)** (commit `c1f65e9`). The run started at **2026-12-03 20:02:09 EST (2026-12-04 01:02:09 UTC)**.

[Evening Report](../../../../reports/daily/Evening_Report_2026_12_03.md) · [Study and commands](README.md) · [Checked states](results/checked_states.md) · [Previous evening handoff](../evening_20261202/HANDOFF.md)

## Closed in this run (simulation only; no hardware or CAD change)

- **Bend redistribution, first stage (one pose), is done for states 1,843 and 1,760.** This was 2 Dec Priority 1.
- **Both bend targets can be met at the held 500 g head orientation.** M5 39.6° and M6 28.6° are reached with a 150 N or 250 N peak tension and the 5 mm tank floor. This requires a 3-D reconfiguration with U1–U4 at 25–31° each, and the head moves ≈ 0.5 m.
- **Meeting the bend targets does not remove the contact.**
  - Those states need large B/C tensions (B-group sum 384–566 N), and the M5 rod/bore contact rises to **127–306 N**. The archived value is 37 N.
  - **M5 contact follows the M5 guide-station force (B + C tension), not the end bend alone.**
- **Best state found:** with the B and C sums each capped at 50 N, M5 contact falls to **6.1 N** (−84%) and M6 has no contact.
  - M5 is 44.6° and M6 33.6°, so both bend targets are missed; the tank floor is active.
  - The peak tension is 250.0007 N, 0.0007 N over the 250 N ceiling.
  - U1–U4 bend 25–29°.

## Not closed

- No state meets all acceptance items at once.
- U-module structural and rope checks at 25–31° bend are missing: joint range or backstop, leaf-spring strain, U guide/rope clearance and rope/end-region interference. The archived mission never exceeds 9° per U module.
- There is no motion path between the archived pose and the redistributed pose. The command path exists only as quasi-static equilibria and moves the head ≈ 0.5 m.
- The follower-wrench contact variant is still unresolved (carried over from 30 Nov).

## Priorities (next)

1. **Contact-aware redistribution (second stage, same two poses).**
   - **Why:** the decisive quantity is the M5 contact force, which depends on the B/C tensions (station wrenches) as much as on the bend.
   - **How:**
     - Add the M5 and M6 guide-station force magnitudes (from `check_edge.inputs`, ≈ 0.3 s per state) as linearised LP constraints in `redistribute.py`. For example, max station force ≤ 15 N.
     - Alternatively, sweep the B/C caps (20, 30, 40 N) and keep the tank floor.
     - Run `check_edge.py` for M5 and M6 on each final state.
     - Tighten the tension bound to 249 N so the result clears the controller acceptance.
   - **Accept when, at state 1,843 and state 1,760:**
     - M5 contact is ≤ 2.2 N (the r_e 0.5 mm shakedown force) or zero, and M6 has no contact;
     - the head orientation error is ≤ 0.05°;
     - the tank gap is ≥ 5 mm;
     - tensions are 2.5–250 N;
     - `inspect` `checks_pass` is true.

     If this proves infeasible, report the minimum contact force achieved against the B/C cap.
   - **Resources:** 1 core per run, 3–8 min each, plus 0.3–2 min per contact check. Run 4 in parallel on 4 cores; memory is not limiting (< 1 GiB each).
2. **U-module feasibility at 25–31° bend (desk + existing models, ≤ 45 min).**
   - **Why:** every useful redistributed state relies on U bend far outside the archived envelope.
   - **How:** check the U1 recessed backstop and leaf-joint range against the CAD in `cad/lanes_u4m2/u_leaf_mechanical_joint`. Estimate the leaf-spring strain with the U-module homogenised stiffness, and check U guide/rope clearance with the existing station screens (`cycle_closeout_20261119/stations.py`) on the saved `final_*.npz` states.
   - **Accept when** each U module's bend has a stated margin or a stated violation, with its source.
3. **Command-path motion feasibility (first stage).**
   - **Why:** the redistributed pose moves the head ≈ 0.5 m. Doing this during the yaw sweep changes the inspection viewpoint and the tank clearance along the way.
   - **How:** replay the recorded command path (`verify_forward.py`) and record the tank gap, node motion and contact (subset) at each step. Then decide whether to blend the redistribution into the ±175° yaw legs, which would be a later full replay.
   - **Accept when** every intermediate state has tank gap ≥ 5 mm, positive fixed-winch eigenvalue and tensions in range. The result must be labelled a targeted subset, not a complete cycle.

## Constraints

- The U4+M2 design and the **500 g** head payload stay fixed. Do not use 550 g.
- **No backbone end ferrule** without explicit user authorisation.
- NiTi peak strain of 2.5–3.4% still needs a supplier fatigue limit.

## Resource notes

- Install with `python3.13 -m pip install numpy scipy matplotlib trimesh tetgen==0.8.4 python-fcl numba clarabel cvxopt pymetis manifold3d shapely networkx rtree vtk triangle cadquery cadquery-ocp==7.8.1.1.post1`, which takes ≈ 3 min. `cadquery-ocp` is needed for the tank mesh (`FastTank`).
- The default `python3` is 3.11 with a broken PIL; use `python3.13`.
- Use `OMP_NUM_THREADS=1` and one process per core (4 cores, 15 GiB on this run's host).
