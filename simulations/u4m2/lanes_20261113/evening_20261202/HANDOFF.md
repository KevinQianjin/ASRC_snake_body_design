# Next-run handoff — from the 2 December 2026 Evening Report

Prepared at **2026-12-02 20:17:49 EST (2026-12-03 01:17:49 UTC)**. The run started at **2026-12-02 20:02:38 EST (2026-12-03 01:02:38 UTC)**.

[Evening Report](../../../../reports/daily/Evening_Report_2026_12_02.md) · [Study and commands](README.md) · [Previous evening handoff](../evening_20261201/HANDOFF.md)

## Closed in this run (simulation only; no hardware or CAD change)

- **The local rod-on-bore-exit-edge contact stress is resolved for edge radii r_e = 0.05–2 mm.** This was 1 Dec Priority 1, first stage. The method is a half-space BEM on the exact tangent-plane gap.
  - Mesh convergence: peak pressure is within 0.10% between N = 128 and 256, and the 0.5 mm hemisphere strain within 4.4%. The 5% acceptance passes.
  - The solver matches Hertz within 0.5%.
- **Result:** at the envelope forces (23.9 N on `ring_0`, 13.3 N on `ring_1`), the elastic stress exceeds the PA12 50 MPa tensile strength at every radius.
  - Maximum von Mises is 109–447 MPa at `ring_0` and 88–316 MPa at `ring_1`.
  - Peak pressure is 1.1–6× the point-contact shakedown limit.
  - Even a 2 mm fillet gives shakedown only below ≈ 9 N.
  - **An edge fillet or chamfer alone cannot make the present contact load acceptable.**

## Not closed

- No 3D solid submodel includes the corner's free faces and the cut-boundary displacements from `ring_contact_fe.py`. The half-space under-estimates the stress, so the conclusion above does not change.
- There is no PA12 compressive-yield, hardness, creep or fatigue data for the printed lot. The screens use the EOS tensile strength.
- The follower-wrench variant is still unresolved, carried over from 30 Nov.

## Priorities (next)

1. **Bend redistribution with the M5 target (first stage, one pose).** This now decides the M5 edge problem, because the contact force must drop from ≈ 24 N to below ≈ 2–9 N, or reach zero.
   - **Target:** no M5 contact below ~44°, and a gap below 0.25 mm from 40.2°, so aim for M5 ≤ ~40°.
   - **How:** use the archived controller (`cycle_closeout_20261119/replay.py`, `length_cycle.LengthDrive`). Re-solve state 1,843 or 1,760 with rope commands that move bend into U1–U4. Check the result with `evening_20261130/edge_contact.py`. If any contact remains, check it with `evening_20261202/edge_submodel.py`.
   - **Accept when, at the same pose:**
     - M5 ≤ 40° and the edge-inclusive gap ≥ 0.25 mm, or the edge force is below the r_e shakedown force in `results/summary.json`;
     - M6 FE end bend ≤ 29°;
     - 500 g pointing is held;
     - tank gap ≥ 5 mm;
     - rope tensions are 2.5–250 N.
   - **Resources:** 1 core per re-solve, 0.5–3 min each. The archived chain needs the full dependency list below.
2. **Bearing-interface option screen (desk study plus BEM, ≤ 45 min).**
   - **Why:** if bend redistribution cannot remove the contact, the edge needs a conformal or bearing solution.
   - **How:** reuse `edge_submodel.py` with modified E*, ν and geometry for three options:
     - a flared PA12 exit matched to the ≈ 26 mm rod bend radius, as a line contact;
     - a PTFE- or PEEK-type liner;
     - a metal insert, including the NiTi-side contact pressure (≈ 1.8 GPa estimated for steel at r_e = 1 mm).
   - **Accept when** each option has its peak pressure, sub-surface stress and NiTi surface pressure stated against cited material data, together with a CAD-feasibility note: the ring band is 3.05 mm, the bore Ø8.40 mm. Do not change the CAD without designer approval. No backbone end ferrule.
3. **3D solid edge submodel (second stage of this study).** Build a corner solid ≈ 3 mm in extent from the CAD lattice with a rounded edge. Drive it with cut-boundary displacements from `ring_contact_fe.py` and apply the BEM pressure field from this run.
   - **Accept when** the 0.5 mm gauge at the edge converges within 5% across two meshes, and it is compared with the half-space hemisphere value (1.33% at `ring_0`).
   - **Resources:** q7 FE 5.3 GiB, fine 8 GiB. Run sequentially on 15 GiB.

## Constraints

- The U4+M2 design and the **500 g** head payload stay fixed. Do not use 550 g.
- **No backbone end ferrule** without explicit user authorisation.
- NiTi peak strain of 3.3–3.4% still needs a supplier fatigue limit.

## Resource notes

- This study only needs `pip install numpy scipy matplotlib` for Python 3.13 (`python3.13 -m pip`; the default `python3` is 3.11 with a broken PIL). The full sweep takes ≈ 1.2 min and the summary ≈ 40 s.
- The archived coupled and FE chains need `numpy scipy matplotlib trimesh tetgen==0.8.4 python-fcl numba clarabel cvxopt pymetis manifold3d shapely networkx rtree vtk triangle cadquery cadquery-ocp==7.8.1.1.post1`, which take ≈ 2 min to install.
