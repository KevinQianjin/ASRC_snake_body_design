# Next-run handoff — from the 1 December 2026 Evening Report

Prepared at **2026-12-01 20:45:35 EST (2026-12-02 01:45:35 UTC)**. Run started **2026-12-01 20:02:07 EST (2026-12-02 01:02:07 UTC)**.

[Evening Report](../../../../reports/daily/Evening_Report_2026_12_01.md) · [Study and commands](README.md) · [Previous evening handoff](../evening_20261130/HANDOFF.md)

## Closed in this run (simulation only; no hardware, no CAD change)

- **The resolved M5 bore-edge contact loads are in the M5 PA12 strain screen** (30 Nov Priority 1).
  - Fixed gauge sites converge between tiers (≤ 1.14%; acceptance < 5% passes).
  - `ring_1` 0.5 mm gauge **2.37 → 2.65%** (+12%); `ring_1` 1.0 mm gauge **1.10 → 1.21%, now above the 1.2% screen**.
  - Governing crown gauge unchanged or slightly lower (4.19 → 4.12%).
  - Envelope over all 64 resolved contact states (stride-20 yaw subset, q7): `ring_1` 0.5 mm max 2.36 → 2.63%; 1.0 mm `ring_1` > 1.2% in 3 states (max 1.219%, state 1,780).

## Not closed

- **Edge-local strain at the contact point is not resolved**: gauges centred on the edge read 0.6–2.7% depending on the load-patch assumption and change up to 21% between tiers; element peaks in the `ring_0` band reach 10.6–13.4% with a 0.5 mm patch.
- **The follower-wrench variant still does not converge** (30 Nov finding; not worked on this run).

## Priorities (next)

1. **Local rod-on-edge contact stress and the edge geometry decision (designer gate, first stage, ~60 min).**
   - **Why:** the far-field effect is now known (+12% at `ring_1`), but the strain at the bore exit edge itself is unresolved and could govern; the printed edge condition (sharp, chamfer or fillet) is undocumented. The 30 Nov model shows a 0.5 mm edge fillet lowers the contact force by 13%.
   - **How:** build a local 3D solid submodel of the `ring_0` +z and `ring_1` −z bore exit edges from the CAD lattice (≈ 3 mm region), with the Ø1.80 mm NiTi rod as a rigid or elastic cylinder in frictionless contact (penalty or Hertz line contact), loaded by the exported forces (`results/contact_loads_s1843.jsonl`), for edge radius 0 (with a small numerical round, e.g. 0.05 mm), 0.25 and 0.5 mm. Use boundary displacements from `ring_contact_fe.py` at the submodel cut.
   - **Accept when:** peak contact pressure and a 0.5 mm gauge at the edge converge within 5% across two submodel meshes for each edge radius; the result is stated against the 1.2% screen and against PA12 yield/fatigue data (if available — otherwise say so).
2. **Bend-redistribution feasibility with the M5 target (first stage, one pose)** — unchanged from 29/30 Nov.
   - **Target:** no M5 contact below ~44°; gap < 0.25 mm from 40.2°, so aim for M5 ≤ ~40°.
   - **How:** archived controller (`cycle_closeout_20261119/replay.py`, `length_cycle.LengthDrive`), re-solve state 1,843 or 1,760 with rope commands that shift bend into U1–U4; check with `evening_20261130/edge_contact.py`.
   - **Accept when** at the same pose: M5 ≤ 40° and edge-inclusive gap ≥ 0.25 mm; M6 FE end bend ≤ 29°; 500 g pointing held; tank gap ≥ 5 mm; rope tensions 2.5–250 N.
3. **Follower-wrench resolution.** Check the Hessian of the follower terms against a full finite difference of `grad(..., follower=True)`; try arc-length continuation in μ. If a limit point is genuine, report it as a stability finding.

## Constraints

- U4+M2 design and **500 g** head payload stay fixed (no 550 g).
- **No backbone end ferrule** without explicit user authorisation.
- NiTi 3.3–3.4% peak strain still needs a supplier fatigue limit before any bore/bend decision.

## Resource notes

- **Python:** Python 3.13; packages are not preinstalled. `pip install numpy scipy matplotlib trimesh tetgen==0.8.4 python-fcl numba clarabel cvxopt pymetis manifold3d shapely networkx rtree vtk triangle cadquery cadquery-ocp==7.8.1.1.post1` took ≈ 2 min.
- **FE:** q7 tier 103 s / 5.3 GiB; fine tier 169 s / 8.0 GiB (4 threads). Run FE tiers sequentially on the 15 GiB host.
- **Contact re-solves:** 0.5–3 min per state on one core (`OMP_NUM_THREADS=1`); outputs are resumable JSONL checkpoints. Exported ring-frame loads for 64 contact states are in `results/contact_loads_s*.jsonl` and `results/yaw_contact_loads_shard*of3.jsonl`.
