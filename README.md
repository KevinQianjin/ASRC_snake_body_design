# ASRC snake-body design

ASRC is a tendon-driven robot for fuel-tank inspection. Four U modules and two M modules form a 576 mm steerable front. Twelve ropes steer the inspection head and adapter, which share a **500 g** payload budget.

<a id="interactive-design-handover"></a>
<a id="project-index"></a>

**[Open the interactive design handover](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/)** · [Project index](docs/project_index.md) · [Physical test plan and assembly](#prototype)

<a id="4-december-2026"></a>
<a id="4-december-2026--evening-report-contact-aware-bend-redistribution"></a>

## Latest simulation result — 4 December 2026

Changing how the winches shared the load cleared the NiTi backbone rod from the M5 bore at **all six simulated holds** selected from the ±175° yaw manoeuvres. The head kept its pointing direction, but moved **30–67 mm** as more of the bend shifted into M6.

| Quantity at the six accepted poses | Simulation result |
| --- | --- |
| M5 rod-to-bore contact | Contact force fell from **25.8–37.1 N to 0 N**. The remaining gap was **0.088–0.283 mm**. |
| Head pointing and tank clearance | Pointing error was at most **0.042°**. Minimum tank clearance was **6.0 mm**. |
| Rope tension and M6 strain | Peak rope tension reached **69–127 N**, up from about **18 N**. M6 PA12 crown strain rose from **1.89–2.21%** to **2.64–2.76%** on the 0.5 mm gauge, above the **1.2%** screening value. |

The open design question is whether the rod can stay clear with lower rope tension and M6 crown strain. Full-motion replay and hardware validation of these revised commands remain open. [Evening report](reports/daily/Evening_Report_2026_12_04.md) · [Six-pose data](simulations/u4m2/lanes_20261113/evening_20261204/results/accepted_states.md) · [Study and reproduction commands](simulations/u4m2/lanes_20261113/evening_20261204/README.md)

<a id="prototype-cad-status"></a>
<a id="next-steps"></a>

## Prototype

The physical test plan was published on **10 December 2026**. The first U1 trial checks whether the retaining shoe seats against its PA12 lip while staying clear of both the screw head and the adjoining disk. The scorecard starts on **HOLD** pending bench measurements.

[Printable plan (PDF)](nextstep/physical_tests/ASRC_Physical_Test_Plan.pdf) · [Editable plan (Word)](nextstep/physical_tests/ASRC_Physical_Test_Plan.docx) · [Bench scorecard (Excel)](nextstep/physical_tests/ASRC_Bench_Measurements.xlsx)

[Print list and assembly guide](docs/installation_guide.md) · [U1 joint and fixture CAD](cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md)

<a id="daily-updates"></a>
<a id="earlier-studies"></a>

## Earlier results

[Daily reports by date](reports/README.md#daily-editions) · [Weekly presentations and replays](reports/README.md#weekly-presentations-and-motion-replays) · [Wing fastener inspection routes](simulations/u4m2/lanes_20261113/wing_three_port_20261202/README.md) · [Previous timeline with the original data links](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/e68cad93d62559ca4e3002bbd1e5fc598b481b6b/README.md#daily-updates)
