# Engineering reports and presentations

The [free-space steering, fracture and repeat-duty report](projects/extreme_tests/Free_Space_and_Service_Life_2026_11_20.md) contains the latest 500 g results from 20 November 2026. The [daily timeline](../README.md#daily-updates) summarises results, and the [project index](../docs/project_index.md) links each report to its CAD, simulation and data.

## Project reports

| Project | Reports |
|---|---|
| M6 crown, U1 joint and 500 g mission | [28 November engineering closeout](../simulations/u4m2/lanes_20261113/closeout_20261128/README.md) · [U1 fabrication and specimen sheets](../cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md) |
| Extreme tests and service life | [Free-space limits, repeated service and 25 Nov component-demand sensitivity](projects/extreme_tests/Free_Space_and_Service_Life_2026_11_20.md#component-demand-and-threshold-sensitivity-sweep-25-november-2026) · [Round 2 at 500 g](projects/extreme_tests/Extreme_Simulation_Round_2_2026_11_19.md) · [Round 1 results and methods](../simulations/u4m2/extreme_tests/round1_20261119/README.md) |
| Motion control | [Full yaw and ±90° pitch cycle, 19 November](projects/motion_control/Yaw_Pitch_Closeout_2026_11_19.md) · [Twelve-rope tension supplement](../simulations/u4m2/lanes_20261113/cycle_closeout_20261119/results/yaw_pitch/ROPE_TENSIONS.md) |
| Rope routing | [M5 seat and shared M5/M6 bore, 19 November](projects/rope_routing/M5_Seat_and_Shared_Bore_2026_11_19.md) |
| M5 structure | [Retained-seat design and assembly, 18 November](projects/m5_structure/M5_Retained_Seat_2026_11_18.md) · [Large-rotation joint tests, 18 November](projects/m5_structure/M5_Joint_Test_2026_11_18.md) |

## Daily editions

Scheduled morning and evening editions share a row for each reporting date. These publication files stay in [daily](daily/). The 14 November validation is published with its simulation archive.

| Date in 2026 | Subject | Read |
|---|---|---|
| 4 December | Evening: contact-aware redistribution at six held contact-window poses (500 g head pointing held). Lowering the B rope sum to 12–15 N removes M5 rod contact (25.8–37.1 N → 0 N) with U ≤ 3.8° and tensions ≤ 127 N. The bend moves into M6 (59–62°) and the M6 crown gauge strain rises to 2.64–2.76%. | [Evening Report](daily/Evening_Report_2026_12_04.md) |
| 3 December | Evening: bend redistribution at the M5-contact pose (states 1,843 and 1,760, head pointing held). M5 ≤ 40° and M6 ≤ 29° are reachable only with U1–U4 at 25–31°, and the M5 rod contact then rises to 127–306 N. M5 contact follows the B/C rope tension (guide-station load). With B and C ≤ 50 N it falls from 37 to 6.1 N at M5 44.6°. No state meets all acceptance items. | [Evening Report](daily/Evening_Report_2026_12_03.md) |
| 2 December | Evening: local contact stress at the M5 bore exit edges resolved (half-space contact model, converged within 0.10%). Peak pressure 190–814 MPa at `ring_0` for edge radii of 2–0.05 mm. The highest stress below the surface is 1.8–8.9× the 50 MPa PA12 strength. An edge radius alone cannot carry the 24 N rod force. | [Evening Report](daily/Evening_Report_2026_12_02.md) |
| 1 December | Evening: resolved M5 bore-edge contact loads added to the PA12 strain screen — `ring_1` 0.5 mm gauge 2.37 → 2.65% (+12%), 1.0 mm gauge now above 1.2% in 3 states; crown not raised (4.18 → 4.10%); tiers agree within 1.14%; edge-local strain unresolved | [Evening Report](daily/Evening_Report_2026_12_01.md) |
| 30 November | Evening: M5 rod/bore contact resolved with segment-to-bore and bore-edge contact. The rod bears on the facing `ring_0`/`ring_1` exit edges, up to 37.1 N; NiTi 3.40%; 70/70 yaw-subset states converge. The follower-wrench variant is unresolved. | [Evening Report](daily/Evening_Report_2026_11_30.md) |
| 29 November | Evening: matched M5 screen — crown 0.5 mm gauge 4.18% (M6 2.21%), `ring_1` 2.37%; coupled model puts the M5 NiTi rod on the `ring_0`/`ring_1` bores in ±175° yaw (contact force unresolved) | [Evening Report](daily/Evening_Report_2026_11_29.md) |
| 28 November | Evening: archived 0.42 mm crown CAD seam found and its −13.8% withdrawn; corrected sections −4 to −6%; M6 crown strain set by bend demand (allowable ≈ 27–29° vs 47.3°); M5 flagged | [Evening Report](daily/Evening_Report_2026_11_28.md) |
| 27 November | Morning: coupled nonlinear M6 body and NiTi backbone; hub-strain convergence and fillet study. Evening: hub pocket in native B-Rep, arch crown governs | [Morning Report](daily/Morning_Report_2026_11_27.md) · [Hub study](daily/Hub_Strain_and_Fillet_Study_2026_11_27.md) · [Evening Report](daily/Evening_Report_2026_11_27.md) |
| 26 November | Morning: NiTi backbone added to the M6 solid model, hub strain mesh-converged, stride-1 tilt closeout. Evening: CAD-consistent rod attachment (Ø1.85 mm sleeves, 66 mm free span) withdraws the `ring_0` contact flag; rod-to-bore gap ≥ 0.39 mm over the mission | [Morning Report](daily/Morning_Report_2026_11_26.md) · [Evening Report](daily/Evening_Report_2026_11_26.md) |
| 25 November | Whole-mission envelope of the bonded solid M6 model: bond demand, 0.2° tilt sweep and hub strain over all 3,405 states | [Evening Report](daily/Evening_Report_2026_11_25.md) |
| 24 November | Whole-body solid M6 model: stiffness validated, bond demand 1–3.5 MPa mean, solid-arm clearance at 0.2° tilt | [Evening Report](daily/Evening_Report_2026_11_24.md) |
| 23 November | Local solid M6 strut model; rod-map boundary conditions shown over-constrained | [Evening Report](daily/Evening_Report_2026_11_23.md) |
| 22 November | Crowned M6 bond-layer tractions and bond motion with 0.2° tilt | [Evening Report](daily/Evening_Report_2026_11_22.md) |
| 21 November | Full-mission crowned M6 certification, nominal and 0.2° tilt | [Evening Report](daily/Evening_Report_2026_11_21.md) |
| 20 November | Crowned M6 bond land and tilt tolerance | [Evening Report](daily/Evening_Report_2026_11_20.md) |
| 19 November | Wider M6 bonded sockets and assembly tilt | [Evening Report](daily/Evening_Report_2026_11_19.md) |
| 18 November | Rotating guide seats and real web contact | [Evening Report](daily/Evening_Report_2026_11_18.md) |
| 17 November | Rib-level guide joint and stiffness | [Evening Report](daily/Evening_Report_2026_11_17.md) |
| 16 November | Guide/web compatibility and constrained bellmouth paths | [Evening Report](daily/Evening_Report_2026_11_16.md) · [Morning Report](daily/Morning_Report_2026_11_16.md) |
| 15 November | Finite-rope end exits and V3 saddle refinement | [Evening Report](daily/Evening_Report_2026_11_15.md) · [Morning Report](daily/Morning_Report_2026_11_15.md) · [Original report address](daily/Report_2026_11_15.md) |
| 14 November | Guided 500 g cycle, mounting and end-routing failures | [Guided validation](../simulations/u4m2/lanes_20261113/GUIDED_VALIDATION.md) |
| 13 November | Separate rope lanes, bend limits and original module CAD | [PDF](daily/Report_2026_11_13.pdf) |
| 12 November | Tension-aware closed-loop round trip and exact 20° reference | [PDF](daily/Report_2026_11_12.pdf) · [Controller study](../simulations/u4m2/backbone_20261108/closed_loop_results/REPORT.md) |
| 11 November | Stable startup, 3 N operating pretension and model input sheet | [PDF](daily/Report_2026_11_11.pdf) · [Input sheet](../simulations/u4m2/backbone_20261108/model_data/MODEL_DATA.md) |
| 10 November | Coordinated winches and position-error sensitivity | [PDF](daily/Report_2026_11_10.pdf) |
| 9 November | Tank entry, pretension, three-dimensional clearance and yaw | [PDF](daily/Report_2026_11_09.pdf) |
| 8 November | M-module stiffness and NiTi backbone sizing | [PDF](daily/Report_2026_11_08.pdf) |
| 6 November | Loaded straightening and steering of the original M module | [PDF](daily/Report_2026_11_06.pdf) · [Word review](daily/ASRC_Latest_Simulation_Review_2026_11_06.docx) |
| 5 November | Original design and analysis | [PDF](daily/Report_2026_11_05.pdf) · [Word review](daily/ASRC_Simulation_Review_2026_11_05.docx) |

## Weekly presentations and motion replays

- **10 November 2026.** The weekly deck covers the steering problem, the NiTi backbone and the winch studies. [PowerPoint](weekly/Weekly_report_2026_11_10.pptx)
- **19 November 2026.** The interactive replay includes upward and downward pitch and all twelve rope forces. [3D replay](../simulations/u4m2/lanes_20261113/cycle_closeout_20261119/results/yaw_pitch/motion_viewer.html) · [Replay and tension instructions](../simulations/u4m2/lanes_20261113/cycle_closeout_20261119/README.md)
- **12 November 2026.** Earlier closed-loop visualisations remain with their model. [Full-cycle MP4](../simulations/u4m2/backbone_20261108/closed_loop_results/E75_full_cycle.mp4) · [Steering GIF](../simulations/u4m2/backbone_20261108/closed_loop_results/E75_steering.gif) · [Historical payload-sensitivity animation](../simulations/u4m2/backbone_20261108/closed_loop_results/payload550g_feedback_convergence.gif)

## Regenerating daily reports

The [report builders and their instructions](builders/README.md) specify Python, ReportLab and the Carlito fonts for the dated PDFs. For example, run `python reports/builders/build_report_2026_11_11.py` from the repository root. Use the [time conventions](../docs/time_conventions.md) for new morning and evening editions.
