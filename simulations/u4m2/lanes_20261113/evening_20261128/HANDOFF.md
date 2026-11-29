# Next-run handoff — from the 28 November 2026 Evening Report

Prepared at **2026-11-28 20:40 EST (2026-11-29 01:40 UTC)**. Run started **2026-11-28 20:01:43 EST (2026-11-29 01:01:43 UTC)**.

[Evening Report](../../../../reports/daily/Evening_Report_2026_11_28.md) · [Study and commands](README.md) · [Previous closeout](../closeout_20261128/README.md) · [Previous evening handoff](../evening_20261127/HANDOFF.md)

## Closed in this run (linear FE and CAD only; no hardware)

- The archived 0.42 mm crown CAD (`closeout_20261128/results/crown_cad/depth_0p42.step`) has a seam: the spline overshoots the R1.50 arc by about 0.006 mm, leaving a 30° B-Rep normal turn and a 10.3% element artefact. Its "−13.8%" result is **withdrawn**. The real shoulder gauge is 2.174% (−1.5%).
- The corrected (G1) 0.42 and 0.70 mm sections reduce the crown 0.5 mm gauge by only **−5.6% / −4.0%**. The finer tier gives −4.0% for 0.42 mm. `ring_1` stays at 1.44–1.48% in every variant, so crown-local geometry cannot meet the 1.2% screen.
- End bending rotation gives **92–120%** of the governing principal strain at the critical sites; the net guide-wrench part is −20% to +7.5%. The governing gauge exceeds 1.2% for M6 FE end bends above **≈ 27–29°** and 0.98% above **≈ 21–23°**. The mission demands **47.3°**.
- Module bend maxima: U1–U4 ≤ 9°, **M5 90.1°**, **M6 52.1°**. M5 uses the same Medium_Stiffness_96 body.

## Priorities (next)

1. **Matched M5 gauge-strain screen (simulation, ~60 min).**
   - **Why:** M5 bends up to 90° (1.7× M6) with the same PA12 body. The 18 Nov shell study found 9.6% local face strain at the same crown position at 72°. A finite-gauge M5 value comparable to M6's 2.2% does not exist, so the worst module is probably unassessed.
   - **How:** reuse `attribution.py`/`crown_mesh.gauges` with the M5 lane body and the M5 rotating-seat boundary conditions from `m5_large_rotation_20261118`. Take M5 end rotations from the archived equilibria (`module_bend.npz` gives the magnitudes; rebuild vectors with `mission_screen.replay.plant().base.kinematic_metrics`). Linear FE beyond ~30° should be labelled a screening estimate, or a nonlinear shell/solid used instead.
   - **Accept when:** the M5 0.5/1.0 mm crown and `ring_1` gauges over all 3,405 states are reported with mesh-tier agreement < 5% and compared with M6 on the same metric.
2. **Bend-redistribution feasibility for the ±175° yaw posture (planning study, ~80 min, first stage).**
   - **Why:** strain scales with module bend, so geometry alone gives only ~5%. The U section carries ≤ 9° while M5/M6 carry ~140°.
   - **How:** first stage — use the archived controller (`cycle_closeout_20261119/replay.py`, `length_cycle.LengthDrive`) to re-solve **one** governing pose (step 1,884) with modified A/B/C rope commands that shift bend into U1–U4 (check UniDirectional bending planes first). Re-check 500 g head pointing, body/adapter tank clearance ≥ 5 mm, rope tensions 2.5–250 N and U leaf-spring strain.
   - **Accept when:** a pose with M6 FE end bend ≤ 29° (and M5 bend reported) meets the same clearance, pointing and tension checks. Only then plan a complete loaded startup → insertion → right yaw → return → left yaw → return → withdrawal replay.
3. **Global M6/M5 lattice strain-per-degree options, or a designer decision on the screen (design gating).**
   - Options include a longer arch, thinner rib near the crown with a larger radius over the full rib width, or a lower-modulus/higher-endurance material. Feed any EI change into the rod model before motion replays.
   - Alternatively, the designer replaces the 1.2% screen with measured PA12 fatigue data. The bench items queued in the closeout (M6 crown DIC at steps 1,709/1,869/1,884, U1 ±2/±5 N) remain the hardware gate.
   - **Do not** use `closeout_20261128/results/crown_cad/depth_0p42.step` for printing; use the G1 versions only as research CAD.

## Resource notes

- Python 3.13 (`pip` targets 3.13; `python3` is 3.11 and lacks the packages). Install: `cadquery cadquery-ocp==7.8.1.1.post1 tetgen==0.8.4 cvxopt pymetis trimesh manifold3d python-fcl numba clarabel matplotlib shapely triangle networkx`.
- q7 solve: ~95 s, 5 GiB; q5/0.28 local solve: ~140 s, 7.5 GiB on a 4-core, 15 GiB host. The archived-profile 1.00 mm crown meshed to 370k tets and was not solved.
- `crown_mesh.py` records `source_revision` as a fixed string. `attribution.py` takes `--revision` instead.
