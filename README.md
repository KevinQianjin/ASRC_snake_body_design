# ASRC snake-body design

ASRC is a tendon-driven robot for fuel-tank inspection. Its U4+M2 front has four U modules, two M modules and twelve Ø2 mm ropes. The six 96 mm modules span 576 mm. The inspection head and adapter share a **500 g** mass budget.

**[Open the interactive 500 g design handover](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/)**

[Latest engineering results](#30-november-2026) · [Project index](#project-index) · [Prototype and assembly](#prototype) · [Next bench tests](#next-steps) · [Reports and presentations](reports/README.md)

## Interactive design handover

| Task | Open |
| --- | --- |
| Ask about the design, a component, or a simulation result. Choose a concise, engineering, or technical answer with links to the underlying records. | [Engineering Q&A](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#qa) |
| Replay the 3,405-state mission, including ±175° yaw and ±90° pitch. Select a step to read the twelve rope tensions and inspect the body and adapter gaps. | [Mission replay](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#mission) · [Rope loads](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#loads) · [Clearance](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#clearance) |
| Inspect the M5 bore-edge loads, the corrected M6 crown comparison, and the conditional strength and fatigue estimates. | [M5 contact](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#m5-contact) · [Strength and life](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#life) · [Free-space limits](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#limits) |
| Find a wing target by ID. The simulation records 168 local acquisitions, 34 source-panel round trips and 0 installed-wing verifications across 168 targets. The test-tank fixture has its own results. | [Wing target finder](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#wing-fastener-finder) · [Wing report and CSV](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/wing-fastener-report.html) · [Test-tank audit](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/fastener-inspection.html#fixture-audit) |
| Locate the prototype components and trace the files behind each result. | [Build and fit checks](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#build) · [Evidence register](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#evidence) |

[Archived standalone handover (89.4 MiB)](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/a1a3518c0746d4959204807147f7fe5f7bee9c54/reports/ASRC-500g-Design-Handover.html)

## Project index

| Project | CAD, results and instructions |
| --- | --- |
| [U modules and NiTi springs](docs/project_index.md#u-modules-and-niti-springs) | [Leaf-spring installation](docs/installation_guide.md#2-install-the-u-module-leaf-springs) · [U1 recessed backstop](cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md) · [Cage and blade loads](simulations/u4m2/extreme_tests/round2_20261119/results/u_structure/u_assembly.json) |
| [M5 structure and rotating seats](docs/project_index.md#m5-structure-and-rotating-seats) | [Bore-edge contact study](simulations/u4m2/lanes_20261113/evening_20261130/README.md) · [Retained-seat CAD](cad/lanes_u4m2/retained_seat_20261118/README.md) · [Pin and web checks](simulations/u4m2/extreme_tests/round2_20261119/results/m5_structure/) |
| [M6 guides and bonded mounts](docs/project_index.md#m6-guides-and-bonded-mounts) | [0.25 mm socket candidate](cad/lanes_u4m2/m6_bond_gap_20261119/README.md) · [Crowned land](cad/lanes_u4m2/m6_crowned_land_20261120/README.md) · [Corrected crown strain](reports/daily/Evening_Report_2026_11_28.md#32-corrected-crown-sections-give-only-46) |
| [Rope routing and winch transmission](docs/project_index.md#rope-routing-and-winch-transmission) | [Shared-bore routing](reports/projects/rope_routing/M5_Seat_and_Shared_Bore_2026_11_19.md) · [Reversal tests](simulations/u4m2/extreme_tests/round2_20261119/results/rope_control/) |
| [Motion control and tank clearance](docs/project_index.md#motion-control-and-tank-clearance) | [Full-cycle report](reports/projects/motion_control/Yaw_Pitch_Closeout_2026_11_19.md) · [Twelve-rope tension appendix](simulations/u4m2/lanes_20261113/cycle_closeout_20261119/results/yaw_pitch/ROPE_TENSIONS.md) · [500 g fixed-winch data](simulations/u4m2/lanes_20261113/closeout_20261128/results/mission/per_step.csv.gz) |
| [Extreme tests, strength and service life](docs/project_index.md#extreme-tests-strength-and-service-life) | [Free-space and repeated-duty results](reports/projects/extreme_tests/Free_Space_and_Service_Life_2026_11_20.md) · [3D replay ZIP](simulations/u4m2/extreme_tests/free_space_20261120/results/replay/ASRC-500g-3D-Replay.zip?raw=true) · [Extreme-test index](simulations/u4m2/extreme_tests/README.md) |
| [Prototype fabrication and assembly](docs/project_index.md#prototype-fabrication-and-assembly) | [Print list](docs/installation_guide.md#full-front-print-list) · [Materials and hardware](docs/installation_guide.md#materials-and-hardware) · [Assembly sequence](docs/installation_guide.md#assembly) |

[Full project index](docs/project_index.md) · [Repository map](docs/repository_map.md)

## Daily updates

Dates follow the US Eastern calendar. Each entry links to its report or original study. [Report archive](reports/README.md) · [Time conventions](docs/time_conventions.md)

## 30 November 2026

<a id="30-november-2026--evening-report-m5-bore-edge-contact-resolved"></a>

### Evening Report — M5 NiTi rod and bore-edge contact

The contact model now resolves how the bent M5 NiTi rod bears on the facing exit edges of the two hub-ring bores under fixed D0-frame station loads. The updated segment-to-solid calculation includes the bore wall, exit edge and end face. The archived M6 equilibrium reproduced within 1e-8 mm.

**Run start** 30 November 2026 at 20:02:17 EST (1 December 2026 at 01:02:17 UTC).

| Check | Result |
| --- | --- |
| Targeted yaw and pitch-down subset | **70 of 70** sampled states converged, up from **25 of 70** with the archived formulation on the same subset. |
| Two discretizations at key states | At states 895 and 1,779, reducing rod spacing from 1.0 mm to 0.5 mm changed contact force, NiTi strain and rod axial force by at most **3.9%**. |
| First sampled edge contact | **44.1°** at `ring_1` and **65.1°** at `ring_0`, using the M5 module's FE end bend. |
| Largest sampled force | **37.1 N** summed across the two contact force magnitudes at state 1,760, where M5 bends 80.2°. `ring_0` contributes about 23.9 N and `ring_1` about 13.3 N. |
| Largest sampled NiTi response | **3.40%** bending strain and **+20.9 N** mean axial force. |

The study covers 69 sampled yaw and yaw-return states and one pitch-down state. It uses frictionless contact and a sharp bore edge. The follower-wrench solve remains unresolved. The earlier M5 PA12 strain screen excludes the bore-edge reactions, and hardware verification remains open.

**Next checks**

1. Apply both bore-edge reactions to the M5 hub-ring and crown strain model and compare the results across mesh tiers.
2. Test bend redistribution at a critical loaded pose while checking pointing, tank clearance and rope tension for the 500 g head.
3. Resolve the follower-wrench case and review the bore geometry and fatigue assumptions against the resulting loads.

[Evening Report](reports/daily/Evening_Report_2026_11_30.md) · [Model and reproduction commands](simulations/u4m2/lanes_20261113/evening_20261130/README.md) · [Summary figure](simulations/u4m2/lanes_20261113/evening_20261130/results/evening_20261130_summary.png) · [Handoff](simulations/u4m2/lanes_20261113/evening_20261130/HANDOFF.md) · [State 1760 solver record](simulations/u4m2/lanes_20261113/evening_20261130/results/yaw_subset_shard0of4.jsonl#L15) · [Interactive state 1760](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/?m5=1760#m5-contact)

<a id="earlier-results"></a>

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
