# Next-run handoff — from the 30 November 2026 Evening Report

Prepared at **2026-11-30 21:12:39 EST (2026-12-01 02:12:39 UTC)**. Run started **2026-11-30 20:02:17 EST (2026-12-01 01:02:17 UTC)**.

[Evening Report](../../../../reports/daily/Evening_Report_2026_11_30.md) · [Study and commands](README.md) · [Previous evening handoff](../evening_20261129/HANDOFF.md)

## Closed in this run (simulation only; no hardware, no CAD change)

- **M5 rod/bore contact is resolved for D0-frame station wrenches.** The new segment-to-bore + bore-edge model (`edge_contact.py`) reproduces the archived M6 equilibrium to 1e-8 mm.
  - States 895 and 1,779 converge at h = 1.0 and 0.5 mm, and every acceptance quantity changes by < 5% between them:

    | State | Contact force | NiTi strain | Rod force |
    |---|---:|---:|---:|
    | 895 | +3.9% | −2.3% | +1.5% |
    | 1,779 | +3.8% | −2.3% | +1.4% |
  - The rod bears on the **facing bore exit edges** of `ring_0` (+z) and `ring_1` (−z).
  - At about 81°: Σ\|F\| ≈ 35 N (`ring_0` ≈ 22–24 N, with ≈ 12 N axial; `ring_1` ≈ 12 N), NiTi peak 3.3–3.4%, rod force ≈ +20 N.
- **Targeted yaw subset (70 states, not a complete cycle): 70/70 converge** (archived model: 25/70).
  - Contact starts at 44.1° (`ring_1`), and `ring_0` joins from 65.1°.
  - Maxima: 37.1 N contact force, 3.40% NiTi strain and +20.9 N rod force.
  - Startup (1.45 mm) and pitch down (0.335–0.349 mm) have no contact.

## Not closed

- **The follower-wrench variant does not converge:** the D0 → follower homotopy stalls at μ = 0.02–0.14 for state 895. This is unresolved.
- **The contact loads are not in any ring/body strain screen yet.**

## Priorities (next)

1. **Put the resolved bore-edge loads into the hub-ring strain screen (simulation, ~60 min).**
   - **Why:**
     - the 29 Nov `ring_1` (2.37%) and crown (4.18%) gauges assume zero rod contact force;
     - the rod now pushes ≈ 24 N (`ring_0`) and ≈ 13 N (`ring_1`) onto the inner bore-exit edges, with a large axial part, in every yaw state above ~65°;
     - no earlier screen has included this load path.
   - **How:**
     - take the per-ring contact resultant and its location (`rings[*].force_vec_world_N`, `contact_z_local_mm`) from `results/key_states.jsonl` at states 1,843, 1,760 and 1,812;
     - transform each into the ring's corotated frame;
     - apply it as a distributed edge traction on the CAD bore exit edge in `evening_20261129/module_gauges.py` (a copy; linear FE, q7 then fine tier), superposed with the M5 mission loads.
   - **Accept when:**
     - `ring_0`/`ring_1` 0.5 mm gauge and crown gauge are reported with and without contact traction at all three states;
     - mesh tiers agree within 5% at fixed sites;
     - the result is stated against the 1.2% screen.
2. **Bend-redistribution feasibility with the M5 target (first stage, one pose).** This is unchanged from the 29 Nov handoff, but now has a sharper target.
   - **Target:** **no M5 contact below ~44°**. The gap is below 0.25 mm from 40.2°, so aim for M5 ≤ ~40°.
   - **How:** use the archived controller (`cycle_closeout_20261119/replay.py`, `length_cycle.LengthDrive`) and re-solve state 1,843 or 1,760 with rope commands that shift bend into U1–U4. Check the result with `edge_contact.py`, not with the archived node-contact model.
   - **Accept when** all of the following hold at the same pose:
     - M5 ≤ 40° and edge-inclusive gap ≥ 0.25 mm;
     - M6 FE end bend ≤ 29°;
     - 500 g pointing is held;
     - the tank gap is ≥ 5 mm;
     - rope tensions stay within 2.5–250 N.
3. **Follower-wrench resolution, then the designer gate.**
   - **Why:** the follower variant stalls immediately (μ ≤ 0.14).
   - **How:**
     - check the Hessian of the follower wrench terms against a full finite difference of `grad(..., follower=True)`;
     - try arc-length (Riks) continuation in μ.

     If a limit point is genuine, report it as a stability finding. Do not drop it.
   - **Designer gate** (needs the Priority 1 strain): a bore-edge fillet (0.5 mm lowers the force by 13%) versus a larger M5 bore versus the bend budget.
   - **Constraints:**
     - the NiTi peak strain of 3.3–3.5% needs a supplier fatigue limit before any decision;
     - **no backbone end ferrule** without explicit user authorisation;
     - the 500 g payload and U4+M2 design stay fixed.

## Resource notes

- **Python:** use Python 3.13 (`python3` is 3.11 without packages). The archive import chain needs `trimesh tetgen==0.8.4 python-fcl numba clarabel cvxopt pymetis manifold3d shapely networkx rtree vtk triangle cadquery cadquery-ocp==7.8.1.1.post1` plus numpy/scipy/matplotlib.
- **Threads:** run with `OMP_NUM_THREADS=1`, one process per core (4 cores, about 0.3 GB each).
- **Edge-contact cost:** cold-start contact states take ~1.5–3 min at h = 1 and ~3–5 min at h = 0.5. Non-contact states take 20–40 s. Every CLI output is a resumable JSONL checkpoint.
- **Container restarts happen** (one at ≈ 20:37 EST this run). Push a checkpoint commit early.
