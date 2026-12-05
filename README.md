# ASRC snake-body design

ASRC is a tendon-driven robot for fuel-tank inspection. Its U4+M2 front has four U modules, two M modules and twelve Ø2 mm ropes. The six 96 mm modules span 576 mm. The inspection head and adapter share a **500 g** mass budget.

**[Open the interactive 500 g design handover](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/)**

[Latest engineering results](#4-december-2026) · [Project index](#project-index) · [Prototype and assembly](#prototype) · [Next bench tests](#next-steps) · [Reports and presentations](reports/README.md)

## Interactive design handover

| Task | Open |
| --- | --- |
| Ask about the design, a component, or a simulation result. Choose a concise, engineering, or technical answer with links to the underlying records. | [Engineering Q&A](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#qa) |
| Replay the 3,405-state mission, including ±175° yaw and ±90° pitch. Select a step to read the twelve rope tensions and inspect the body and adapter gaps. | [Mission replay](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#mission) · [Rope loads](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#loads) · [Clearance](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#clearance) |
| Inspect the M5 bore-edge loads, the corrected M6 crown comparison, and the conditional strength and fatigue estimates. | [M5 contact](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#m5-contact) · [Strength and life](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#life) · [Free-space limits](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#limits) |
| Find a wing target by ID. The simulation records 168 local acquisitions, 90 source-panel round trips and 0 installed-wing verifications across 168 targets. The test-tank fixture has its own results. | [Wing target finder](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#wing-fastener-finder) · [Wing report and data](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/wing-fastener-report.html) · [Test-tank audit](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/fastener-inspection.html#fixture-audit) |
| Locate the prototype components and trace the files behind each result. | [Build and fit checks](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#build) · [Evidence register](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#evidence) |

[Archived standalone handover (89.4 MiB)](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/a1a3518c0746d4959204807147f7fe5f7bee9c54/reports/ASRC-500g-Design-Handover.html)

## Project index

| Project | CAD, results and instructions |
| --- | --- |
| [Wing fastener inspection](docs/project_index.md#wing-fastener-inspection) | [Three-opening study](simulations/u4m2/lanes_20261113/wing_three_port_20261202/README.md) · [Per-fastener and per-opening results](simulations/u4m2/lanes_20261113/wing_three_port_20261202/results/target_port_status.csv) · [Shared-fixture inspection sequences](simulations/u4m2/lanes_20261113/wing_three_port_20261202/results/connected_pairs.json) |
| [U modules and NiTi springs](docs/project_index.md#u-modules-and-niti-springs) | [Leaf-spring installation](docs/installation_guide.md#2-install-the-u-module-leaf-springs) · [U1 recessed backstop](cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md) · [Cage and blade loads](simulations/u4m2/extreme_tests/round2_20261119/results/u_structure/u_assembly.json) |
| [M5 structure and rotating seats](docs/project_index.md#m5-structure-and-rotating-seats) | [Bore-edge contact study](simulations/u4m2/lanes_20261113/evening_20261130/README.md) · [Edge contact stress](simulations/u4m2/lanes_20261113/evening_20261202/README.md) · [Contact-aware redistribution](simulations/u4m2/lanes_20261113/evening_20261204/README.md) · [Retained-seat CAD](cad/lanes_u4m2/retained_seat_20261118/README.md) · [Pin and web checks](simulations/u4m2/extreme_tests/round2_20261119/results/m5_structure/) |
| [M6 guides and bonded mounts](docs/project_index.md#m6-guides-and-bonded-mounts) | [0.25 mm socket candidate](cad/lanes_u4m2/m6_bond_gap_20261119/README.md) · [Crowned land](cad/lanes_u4m2/m6_crowned_land_20261120/README.md) · [Corrected crown strain](reports/daily/Evening_Report_2026_11_28.md#32-corrected-crown-sections-give-only-46) |
| [Rope routing and winch transmission](docs/project_index.md#rope-routing-and-winch-transmission) | [Shared-bore routing](reports/projects/rope_routing/M5_Seat_and_Shared_Bore_2026_11_19.md) · [Reversal tests](simulations/u4m2/extreme_tests/round2_20261119/results/rope_control/) |
| [Motion control and tank clearance](docs/project_index.md#motion-control-and-tank-clearance) | [Full-cycle report](reports/projects/motion_control/Yaw_Pitch_Closeout_2026_11_19.md) · [Twelve-rope tension appendix](simulations/u4m2/lanes_20261113/cycle_closeout_20261119/results/yaw_pitch/ROPE_TENSIONS.md) · [500 g fixed-winch data](simulations/u4m2/lanes_20261113/closeout_20261128/results/mission/per_step.csv.gz) |
| [Extreme tests, strength and service life](docs/project_index.md#extreme-tests-strength-and-service-life) | [Free-space and repeated-duty results](reports/projects/extreme_tests/Free_Space_and_Service_Life_2026_11_20.md) · [3D replay ZIP](simulations/u4m2/extreme_tests/free_space_20261120/results/replay/ASRC-500g-3D-Replay.zip?raw=true) · [Extreme-test index](simulations/u4m2/extreme_tests/README.md) |
| [Prototype fabrication and assembly](docs/project_index.md#prototype-fabrication-and-assembly) | [Print list](docs/installation_guide.md#full-front-print-list) · [Materials and hardware](docs/installation_guide.md#materials-and-hardware) · [Assembly sequence](docs/installation_guide.md#assembly) |

[Full project index](docs/project_index.md) · [Repository map](docs/repository_map.md)

## Daily updates

Dates follow the US Eastern calendar. Each entry links to its report or original study. [Report archive](reports/README.md) · [Time conventions](docs/time_conventions.md)

## 4 December 2026

<a id="4-december-2026--evening-report-contact-aware-bend-redistribution"></a>

### Evening Report — contact-aware bend redistribution removes the M5 rod contact

The 12 winch commands were re-solved at six archived ±175° yaw poses inside the M5 contact windows (states 880, 960, 1,700, 1,760, 1,843 and 1,880). The aim was to minimise the B + C rope tension, which governs the M5 guide-station load, while the 500 g head keeps its pointing. These are held poses on quasi-static command paths using the archived rod plant, rope law and controller acceptance, a targeted subset rather than a motion replay.

**Run start** 4 December 2026 at 20:02:20 EST (5 December 2026 at 01:02:20 UTC).

| Check | Result |
| --- | --- |
| Is the 3 Dec acceptance met? | **Yes, at all six poses in the rod/contact model.** M5 rod/bore contact falls from **25.8–37.1 N to 0 N** (gap +0.09 to +0.28 mm) with no M6 contact. Head error is ≤ 0.042°, tank gap ≥ 6.0 mm, tensions 2.89–127 N, and the controller acceptance passes. |
| How? | The B rope sum (M5-anchored) falls from 42–47 N to **12–15 N**, and the M5 guide-station forces from 26–28 N to ≈ 11 N. The NiTi rod peak strain falls from 3.40% to 2.28–2.48%. U1–U4 stay at ≤ 3.8°, inside the archived 9° envelope. |
| Cost | The A-group tension sum rises from ≈ 25 N to 120–174 N and the peak tension from ≈ 18 N to 69–127 N. The head moves 30–67 mm. **The bend moves into M6 (44.6–47.1° → 59–62°).** |
| New governing issue | **M6 PA12 crown strain** (0.5 mm gauge) rises from 1.89–2.21% to **2.64–2.76%**, above the archived mission maximum of 2.208%. Capping M6 at 50° keeps it at 2.20–2.24%, with 0.24–1.47 N M5 contact, but needs ≈ 249 N peak tension at states 1,843 and 1,760. |
| Verification | All six command paths replay with the archived solver (≤ 2.9e-7 deviation). Archived M6 inputs and the 28 Nov crown-strain mission maxima are reproduced exactly. |

Stalled or failed:
- Minimax runs with B/C caps ≤ 25 N or a 10 N station-force cap.
- The hard caps at 20 and 30 N, which are infeasible from the archived state.

Next: joint M5-contact / M6-crown optimisation with an A-tension penalty, then U guide loads under the raised A tension. No CAD change; 500 g payload; no backbone end ferrule; no hardware data.

[Evening Report](reports/daily/Evening_Report_2026_12_04.md) · [Study and commands](simulations/u4m2/lanes_20261113/evening_20261204/README.md) · [Accepted states](simulations/u4m2/lanes_20261113/evening_20261204/results/accepted_states.md) · [Summary figure](simulations/u4m2/lanes_20261113/evening_20261204/results/evening_20261204_summary.png) · [Handoff](simulations/u4m2/lanes_20261113/evening_20261204/HANDOFF.md)

## 3 December 2026

<a id="3-december-2026--evening-report-bend-redistribution-at-the-m5-contact-pose"></a>

### Evening Report — bend redistribution at the M5-contact pose

Re-solving the winch commands at states 1,843 and 1,760 reached M5 ≤ 40° and M6 ≤ 29° at held 500 g pointing. This needed U1–U4 at 25–31°, and M5 contact then rose to 127–306 N. M5 contact follows the B/C tension (guide-station load). With B and C ≤ 50 N it is 6.1 N (archived 37 N). No state met every acceptance item.

[Evening Report](reports/daily/Evening_Report_2026_12_03.md) · [Study and commands](simulations/u4m2/lanes_20261113/evening_20261203/README.md) · [All checked states](simulations/u4m2/lanes_20261113/evening_20261203/results/checked_states.md) · [Handoff](simulations/u4m2/lanes_20261113/evening_20261203/HANDOFF.md)

## 2 December 2026

<a id="2-december-2026--evening-report-m5-bore-edge-contact-stress"></a>

### Evening Report — local contact stress at the M5 bore exit edges

A half-space contact model resolved the stress where the M5 NiTi rod bears on the PA12 hub-ring bore exit edges (23.9 N `ring_0`, 13.3 N `ring_1`). For every edge radius from 0.05 to 2 mm, the stress below the surface is 1.8–8.9× the PA12 tensile strength. A rod force of only ≈ 2.2 N (0.5 mm radius) to 9 N (2 mm radius) would be tolerable. Rounding the edge alone cannot fix it. Grid change ≤ 0.10%, Hertz check within 0.5%.

[Evening Report](reports/daily/Evening_Report_2026_12_02.md) · [Study and commands](simulations/u4m2/lanes_20261113/evening_20261202/README.md) · [Summary figure](simulations/u4m2/lanes_20261113/evening_20261202/results/evening_20261202_summary.png) · [Handoff](simulations/u4m2/lanes_20261113/evening_20261202/HANDOFF.md)

### Three-entry search for the 168 wing fasteners

**90/168** fasteners have individually verified 500 g robot round trips on the original three CAD panels, up from **60**. Coverage is **31/80** in Area 1, **36/63** in Area 2, **23/25** in Area 3. All 168 have local thermal-probe acquisition records. The remaining **78** need a complete source-panel path. Installed-wing verification remains **0/168**. Tank-wall surface coverage needs a registered enclosure and a measurable wall area.

- Each of the **108** previously open fasteners was screened at the oval and both circular openings. The initial search evaluated **1,207,908** shape and viewing-window combinations. The loaded model includes the smaller inner diameters of **87 mm** and **80 mm**.
- At **A1-063**, the head turns **166.16°**, changes yaw and pitch by **+166.56° / -46.85°**, and moves **330.8 mm** relative to the carriage. Axial travel during steering totals **344.0 mm**.
- At **A2-059**, the snake moves its head **39.9 mm** relative to the carriage with **0.0 mm** of axial travel during steering. The full simulated round trip takes **33.89 s** and reaches **29.950 N**.
- **A3-023** gained a complete route by inserting a fixed-winch waypoint and adjusting axial feed where the continuous clearance check had failed. The head turns **109.75°**. It finishes the exposure at **32.89 s** and returns fully outside at **54.28 s**. [Replay A3-023](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/wing-fastener-inspection.html?target=A3-023)
- One fixture can inspect **A2-014 and A2-011** in **43.49 s** with one entry and one withdrawal. Each rivet receives its own ten-second exposure. [Play both inspections](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/wing-fastener-inspection.html?pair=A2-014_A2-011)
- The longest sequence acquires **9 different fasteners in one entry** and returns outside in **145.32 s**. The verified subset fits into **63 entries** using these route options. Its **48.12 min** duration covers robot motion and exposure, with exterior relocation timed separately in future work. [Play the multi-fastener route](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/wing-fastener-inspection.html?pair=A3-002_A3-006_A3-007_A3-008_A3-009_A3-012_A3-013_A3-017_A3-020) · [Full entry schedule](simulations/u4m2/lanes_20261113/wing_three_port_20261202/results/inspection_schedule.json)
- Each passing replay displays the head trajectory, 12 rope tensions and target status during the 1.5 s settling and 10 s heating and imaging interval. **6** additional fasteners have a loaded inspection pose awaiting a complete route.

[Play the 3D routes](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/wing-fastener-inspection.html) · [Engineering report](simulations/u4m2/lanes_20261113/wing_three_port_20261202/README.md) · [168-fastener register](simulations/u4m2/lanes_20261113/wing_three_port_20261202/results/target_register.csv) · [All 504 fastener–opening results](simulations/u4m2/lanes_20261113/wing_three_port_20261202/results/target_port_status.csv) · [Offline replay](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/downloads/ASRC-Wing-Three-Port-2026-12-02.html) · [Evidence download](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/downloads/ASRC-Wing-Three-Port-2026-12-02-Evidence.zip)

Evidence cutoff **2026-12-02 14:44:22 EST (2026-12-02 19:44:22 UTC)**. Earlier on 2 December the revised oval model increased coverage from 34 to 54. Six large-turn routes then raised it to 60. [Earlier 54-route study](simulations/u4m2/lanes_20261113/wing_path_search_20261202/README.md) · [60-route large-turn report](simulations/u4m2/lanes_20261113/wing_large_turn_20261202/README.md) · [A1-065 video](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/assets/wing-large-turn/A1-065.mp4)

## 1 December 2026

<a id="1-december-2026--evening-report-m5-bore-edge-loads-in-the-strain-screen"></a>

### Evening Report — M5 bore-edge contact loads in the PA12 strain screen

The resolved rod and bore-edge contact loads were added to the M5 hub-ring strain screen. The `ring_1` 0.5 mm gauge rose from 2.37% to 2.65%. The 1.0 mm gauge rose from 1.10% to 1.21%, above the 1.2% screen. The governing crown gauge did not rise (4.19% to 4.12%). Mesh tiers agree within 1.14%. The strain at the edge itself was not resolved; the 2 December evening study resolves it.

[Evening Report](reports/daily/Evening_Report_2026_12_01.md) · [Study](simulations/u4m2/lanes_20261113/evening_20261201/README.md) · [Handoff](simulations/u4m2/lanes_20261113/evening_20261201/HANDOFF.md)

<a id="earlier-results"></a>

## 30 November 2026

<a id="30-november-2026--evening-report-m5-bore-edge-contact-resolved"></a>

The segment-to-bore and bore-edge contact model resolved the M5 NiTi rod bearing on the facing `ring_0`/`ring_1` exit edges: 70 of 70 sampled yaw-subset states converged, up to 37.1 N summed contact force at 80.2° M5 bend, NiTi 3.40%. The follower-wrench solve remains unresolved.

[Evening Report](reports/daily/Evening_Report_2026_11_30.md) · [Study](simulations/u4m2/lanes_20261113/evening_20261130/README.md) · [Handoff](simulations/u4m2/lanes_20261113/evening_20261130/HANDOFF.md) · [Interactive state 1760](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/?m5=1760#m5-contact)

## 29 November 2026

<a id="29-november-2026--evening-report-m5-governs"></a>

The matched 0.5 mm gauge screen identified M5 as the governing crown case at 4.18% versus 2.21% for M6. The coupled model flagged M5 bore contact in the ±175° yaw phases.

[Evening Report](reports/daily/Evening_Report_2026_11_29.md) · [Study](simulations/u4m2/lanes_20261113/evening_20261129/README.md)

## 28 November 2026

<a id="28-november-2026--evening-report-m6-crown-bend-demand"></a>

The M6 crown study withdrew the 13.8% strain reduction after finding a CAD seam. The corrected sections reduce strain by about 4–6% and still exceed the 1.2% screening reference.

[Evening Report](reports/daily/Evening_Report_2026_11_28.md)

<a id="28-november-2026--engineering-closeout"></a>

The U1 recessed backstop gained a fit-trial design. The 500 g fixed-winch recheck covered 3,405 states through ±90° pitch and bilateral yaw.

[Engineering closeout](simulations/u4m2/lanes_20261113/closeout_20261128/README.md) · [U1 fit-trial CAD and fixtures](cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md) · [Per-step data](simulations/u4m2/lanes_20261113/closeout_20261128/results/mission/per_step.csv.gz)

## 27 November 2026

<a id="27-november-2026--evening-report-hub-pocket-in-native-b-rep"></a>

The native M6 hub study identified the arch crown as the governing finite-gauge site.

[Evening Report](reports/daily/Evening_Report_2026_11_27.md)

<a id="27-november-2026--morning-report-coupled-nonlinear-body-and-backbone"></a>

The coupled M6 lattice and NiTi backbone retained positive bore clearance in the tested poses. The hub study isolated a strain hotspot and rejected two collar variants.

[Morning Report](reports/daily/Morning_Report_2026_11_27.md) · [Hub strain and fillet study](reports/daily/Hub_Strain_and_Fillet_Study_2026_11_27.md)

## 26 November 2026

<a id="26-november-2026--evening-report-niti-backbone-vs-hub-ring-bore"></a>

CAD-consistent M6 sleeve supports withdrew the earlier bore-contact flag for the tested model. The governing reported gap was 0.39 mm at `ring_1`.

[Evening Report](reports/daily/Evening_Report_2026_11_26.md)

<a id="26-november-2026--m6-niti-backbone-hub-strain-and-stride-1-tilt-closeout"></a>

The morning study refined the M6 hub strain and repeated the minimum-gap checks at stride 1.

[Morning Report](reports/daily/Morning_Report_2026_11_26.md)

## 25 November 2026

<a id="25-november-2026--evening-report-whole-mission-envelope"></a>

The bonded M6 solid-model study screened bond demand, clearance under 0.2° tilt and hub strain over all 3,405 mission states. Fabrication and load-threshold notes supported the bench work.

[Evening Report](reports/daily/Evening_Report_2026_11_25.md) · [U-leaf manufacturing plan](reports/niti_manufacturing_polyu_report.md) · [Wire-EDM setup](cad/manufacturing_setup/README.md) · [Component demand sweep](reports/projects/extreme_tests/Free_Space_and_Service_Life_2026_11_20.md#component-demand-and-threshold-sensitivity-sweep-25-november-2026)

## 24 November 2026

<a id="24-november-2026--evening-report-whole-body-solid-m6-model"></a>

The whole-body M6 solid model checked stiffness, distributed bond demand and guide clearance under sampled assembly tilt.

[Evening Report](reports/daily/Evening_Report_2026_11_24.md)

## 23 November 2026

<a id="23-november-2026--evening-report-solid-m6-strut-model"></a>

The M6 solid-strut study showed that imposing the rod-model motion at the strut cut faces over-constrained the local model.

[Evening Report](reports/daily/Evening_Report_2026_11_23.md)

## 22 November 2026

<a id="22-november-2026--evening-report-crowned-m6-bond-layer"></a>

The crowned M6 bond-layer study compared local tractions and guide motion and checked clearance under sampled ±0.2° rigid tilts.

[Evening Report](reports/daily/Evening_Report_2026_11_22.md)

## 21 November 2026

<a id="21-november-2026--evening-report-full-mission-crowned-m6-certification"></a>

The crowned M6 land cleared the full simulated mission and the sampled 0.2° tilt cases. The standalone 500 g handover was published.

[Evening Report](reports/daily/Evening_Report_2026_11_21.md) · [Offline handover](reports/ASRC-500g-Design-Handover.html)

## 20 November 2026

<a id="20-november-2026--evening-report-crowned-m6-bond-land"></a>

The crowned M6 socket increased the modelled tilt to first contact. The free-space steering and duty studies recorded directional limits, component failure thresholds and conditional fatigue estimates.

[Evening Report](reports/daily/Evening_Report_2026_11_20.md) · [Free-space and service-life study](reports/projects/extreme_tests/Free_Space_and_Service_Life_2026_11_20.md) · [Round 2 results](reports/projects/extreme_tests/Extreme_Simulation_Round_2_2026_11_19.md)

<a id="19-november-2026--second-extreme-test-round-at-500-g"></a>
<a id="19-november-2026--evening-report-wider-m6-guide-bond-gap"></a>
<a id="19-november-2026--first-extreme-tests-at-500-g"></a>
<a id="19-november-2026--500-g-full-cycle-with-90-and-90-pitch"></a>

## 19 November 2026

The 500 g motion study covered loaded straightening, insertion, ±175° yaw, ±90° pitch and withdrawal with all twelve rope tensions recorded. The extreme tests and shared-bore study identified governing simulated load cases and prototype fit checks.

[Evening Report](reports/daily/Evening_Report_2026_11_19.md) · [Full motion cycle](reports/projects/motion_control/Yaw_Pitch_Closeout_2026_11_19.md) · [Twelve-rope data](simulations/u4m2/lanes_20261113/cycle_closeout_20261119/results/yaw_pitch/ROPE_TENSIONS.md) · [Round 1 results](simulations/u4m2/extreme_tests/round1_20261119/README.md) · [Seat and shared bore](reports/projects/rope_routing/M5_Seat_and_Shared_Bore_2026_11_19.md)

<a id="18-november-2026--evening-report-retained-rotating-seat"></a>
<a id="18-november-2026--validation-test-plan-for-the-500-g-front"></a>

## 18 November 2026

Loaded M5 web tests informed the rotating seat, retention hardware, fork clearance and driver access.

[Evening Report](reports/daily/Evening_Report_2026_11_18.md) · [Large-rotation joint test](reports/projects/m5_structure/M5_Joint_Test_2026_11_18.md) · [Retained-seat report](reports/projects/m5_structure/M5_Retained_Seat_2026_11_18.md)

<a id="17-november-2026--evening-report-latest-rib-level-model-of-the-guide-joint"></a>

## 17 November 2026

A model of eight actual M5 ribs showed how a rigid bonded guide changes the module's bending and torsional stiffness.

[Evening Report](reports/daily/Evening_Report_2026_11_17.md)

## 16 November 2026

The morning solver connected end fillets to guide centres for the full rope diameter. The evening study compared guide/web interference across the saved poses.

[Evening Report](reports/daily/Evening_Report_2026_11_16.md) · [Morning Report](reports/daily/Morning_Report_2026_11_16.md)

## 15 November 2026

V3 saddles reduced guide/web interference, with residual contact in bent poses. The evening study introduced flared bellmouth exits for the Ø2 mm ropes.

[Evening Report](reports/daily/Evening_Report_2026_11_15.md) · [Morning Report](reports/daily/Morning_Report_2026_11_15.md)

## 14 November 2026

The guided 500 g cycle exported hole loads and motion states. Separate CAD checks found interference at bent guide mounts and rope penetration in the end regions.

[Guided validation](simulations/u4m2/lanes_20261113/GUIDED_VALIDATION.md)

## 13 November 2026

Separate 21/24/27 mm rope lanes were tested on the original lane-routed front. Large bends exposed a chord-routing limit in M5. Later designs moved the C lane to 28 mm.

[Daily report](reports/daily/Report_2026_11_13.pdf) · [Original lane study](simulations/u4m2/lanes_20261113/README.md)

<a id="closed-loop-simulation-update-12-november-2026"></a>

## 12 November 2026

An exact 20° reference and tension-aware arrival improved the closed-loop round trip. Four of five parameter cases passed the recorded checks.

[Daily report](reports/daily/Report_2026_11_12.pdf) · [Controller results](simulations/u4m2/backbone_20261108/closed_loop_v3_results/)

## 11 November 2026

A stable startup and 3 N operating pretension allowed the nominal open-loop round trip to meet its checks. The team also published the model inputs.

[Daily report](reports/daily/Report_2026_11_11.pdf) · [Model data sheet](simulations/u4m2/backbone_20261108/model_data/MODEL_DATA.md)

## 10 November 2026

Coordinated winch commands connected the discrete steering poses. The sensitivity study quantified how winch position errors affect pointing.

[Daily report](reports/daily/Report_2026_11_10.pdf) · [Weekly presentation](reports/weekly/Weekly_report_2026_11_10.pptx)

## 9 November 2026

The study checked three-dimensional tank entry, rope pretension and the force required to hold elevation while steering.

[Daily report](reports/daily/Report_2026_11_09.pdf)

## 8 November 2026

The stiffness study sized a NiTi backbone for each M module and identified bending, axial and torsional tests for the physical module.

[Daily report](reports/daily/Report_2026_11_08.pdf) · [Stiffness sweep](simulations/u4m2/m_axial_sweep_20261108/README.md)

<a id="previous-baseline-studies-6-november-2026-current-m-module"></a>

## 6 November 2026

Loaded straightening and tank-entry studies showed the limits of the original M module.

[Daily report](reports/daily/Report_2026_11_06.pdf) · [Spatial steering study](simulations/u4m2/steering_63mm_20261106/README.md)

## 5 November 2026

The design review documented the early robot configuration and its simulation assumptions.

[Daily report](reports/daily/Report_2026_11_05.pdf)

## 4 November 2026

The repository gained rear-backbone comparisons and a four-rope inverse study across five to eleven front modules.

[Rear-backbone study](simulations/shared/legacy_models/README_rear_backbone.md) · [Four-rope study](archive/legacy_studies/four_rope_inverse_5_to_11/README.md)

## 3 November 2026

The initial uploads included the rope-driven model, material inputs and the 500 g tip-load comparison.

[Original rope model](simulations/shared/legacy_models/README_ropes.md) · [Saved 500 g results](simulations/shared/legacy_models/rope_results_tip500g/)

<a id="prototype-cad-status"></a>

## Prototype

Start with the U1 single-leaf fit trial, the M5 retained-seat coupon and P3 fixture, and the M6 guide fit at −12 mm. Compare the 0.25 mm M6 socket with the crowned land and measure the land profile and bonded tilt.

- [Illustrated installation guide](docs/installation_guide.md) · [First test parts](docs/installation_guide.md#first-test-parts) · [Rotatable U-module CAD](cad/lanes_u4m2/guides_v2/U_spring_assembly.scad)
- [U1 recessed backstop and fit-trial sheets](cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md) · [M5 P3 fixture](cad/lanes_u4m2/p3_pin_fixture_20261119/README.md) · [M6 crowned-land CAD](cad/lanes_u4m2/m6_crowned_land_20261120/README.md)

<a id="next-steps"></a>

### Bench priorities

Measure U1 load transfer and backlash, M6 bore motion and bonded tilt, rope force at both ends during reversal, and pin, web and tab response under archived service loads. [Test sequence and acceptance checks](nextstep/README.md)

<a id="geometry-and-input-data"></a>
<a id="earlier-studies"></a>

## Project references

[Current design](docs/current_design.md) · [Limitations](docs/limitations.md) · [500 g validation plan](docs/500g_validation_plan.md) · [Research history](docs/history.md) · [Earlier studies](archive/README.md) · [Reports and presentations](reports/README.md)
