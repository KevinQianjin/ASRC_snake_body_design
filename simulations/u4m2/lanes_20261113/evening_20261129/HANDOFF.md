# Next-run handoff — from the 29 November 2026 Evening Report

Prepared at **2026-11-29 21:20:52 EST (2026-11-30 02:20:52 UTC)**. Run started **2026-11-29 20:01:51 EST (2026-11-30 01:01:51 UTC)**.

[Evening Report](../../../../reports/daily/Evening_Report_2026_11_29.md) · [Study and commands](README.md) · [Previous evening handoff](../evening_20261128/HANDOFF.md)

## Closed in this run (simulation only; no hardware, no CAD change)

- **The M5 matched gauge screen is done.** M5 uses the same FE lattice crop as M6 (0.0 mm Hausdorff), so the M6 FE model applies with M5 loads.
  - Crown 0.5 mm gauge: **4.18%** for M5 vs 2.21% for M6 (1.89×). States above 1.2%: 1,600 vs 1,077.
  - `ring_1` 0.5 mm gauge: **2.37%** vs 1.48%.
  - Mesh tiers agree within 1.3% at fixed sites, and 4.8% at the moving own-peak site.
  - M5 starts the loaded startup at a 46.9° FE bend (crown 1.73%).
- **M5 rod/bore clearance is not demonstrated.** The unchanged 27 Nov coupled model, driven with M5 loads, puts the NiTi rod on the `ring_0`/`ring_1` bore walls in ±175° yaw (≈ 51–81° bend).
  - The gap falls below 0.25 mm already near 43°.
  - M6 reproduces 0.931 mm with no contact.
  - Contact force, NiTi strain and rod axial force are **unresolved** in the contact states. These states do not converge at h = 0.5 mm or under follower wrenches, and the model has no bore-edge contact.
  - Sweep coverage: all 171 stride-20 states completed; 126 converged; 45 not converged (yaw, 44–81°); 17 converged contact states (51–81°); 21 converged states below 0.25 mm (first at 42.9°).

## Priorities (next)

1. **Resolve M5 rod/bore contact properly (simulation, ~60–80 min).**
   - **Why:** the gap is zero in every converged yaw state at ≥ 51° bend (17 states). The hub-ring bore edge would then carry rod load that no strain model includes. The current node-only penalty contact cannot converge there.
   - **How:**
     - Add segment-to-bore contact with an end-edge (chamfer/fillet) model to a *copy* of `CoupledModel` (do not edit the archived file).
     - Use continuation in the bend angle from the last converged state, with an augmented-Lagrangian or semismooth Newton method instead of a pure penalty.
     - Start with states 895, 1,779, 1,812 and 1,843.
     - Then feed the converged bore-edge forces into `module_gauges.py` as extra ring loads, or at least bound the ring strain from them.
   - **Accept when:** states 895/1,779 converge at h = 1.0 and 0.5 mm (|g| ≤ 1e-5), with the D0 and follower variants reported. The contact force, NiTi peak strain (the h = 1 D0 value is 3.76%) and rod axial force must change by < 5% between the two h values.
2. **Bend-redistribution feasibility, now with an M5 target (first stage).**
   - **Why:** strain and gap both track M5/M6 bend; geometry alone gave ~5% on M6. M5 carries ~81° and M6 ~47° in ±175° yaw, while U1–U4 carry ≤ 9°.
   - **How:** use the archived controller (`cycle_closeout_20261119/replay.py`, `length_cycle.LengthDrive`). Re-solve **one** governing pose (state 1,812 or 1,884) with modified rope commands that shift bend into U1–U4.
   - **Accept when** all of the following hold at the same pose:
     - M5 FE end bend ≤ ~40°, keeping the coupled gap ≥ 0.25 mm (from this run: 0.39 mm at 39°, 0.10 mm at 43°);
     - M6 FE end bend ≤ 29°;
     - 500 g head pointing is held, the body/adapter tank gap is ≥ 5 mm, and rope tensions stay within 2.5–250 N.
   - Only then plan a complete loaded startup → insertion → right yaw → return → left yaw → return → withdrawal replay.
3. **Designer decision gate: M5 bore/rod geometry or bend budget.**
   - The 3.30 mm radial bore clearance (Ø8.40 bore, Ø1.80 rod) is the lever if bend redistribution is insufficient.
   - Options:
     - larger hub-ring bores or bore-end fillets in M5 only, checked against `ring_1` web strain;
     - a shorter bonded sleeve, giving a longer free span.
   - Any change must be re-checked in the linear FE (EI), the coupled model and the closed-loop replay before adoption.
   - **No backbone end ferrule** without explicit user authorisation. The 500 g payload and U4+M2 design stay fixed.

## Resource notes

- Python 3.13 (`python3` is 3.11 without packages). Install: `cadquery cadquery-ocp==7.8.1.1.post1 tetgen==0.8.4 cvxopt pymetis trimesh manifold3d python-fcl numba clarabel matplotlib shapely triangle networkx rtree`. `rtree` is required by `body_solid.lattice()` (trimesh plane capping).
- q7 FE: ~75 s, 5.0 GiB. Fine tier (q5/0.28): ~117 s, 7.5 GiB. Run FE one at a time on 4 cores / 15 GiB.
- The coupled model is fast in non-contact states (< 1 s). It takes ~1 min per M5 contact state, because all four retry levels fail. Use `sweep_shard.py`: it checkpoints to JSONL and resumes. The serial `m5_coupled.py M5` sweep hit its 40 min timeout and wrote no JSON; its key-state lines are in `results/coupled_M5.log`.
