<a name="asrc--inspection-in-motion"></a><a name="interactive-design-handover"></a>

# ASRC · Aircraft fuel tank inspection

A tendon-driven snake arm for thermal inspection of fasteners inside aircraft fuel tanks.

<a name="contents"></a>

<p>
<a href="https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/media/readme/ASRC_website_mobile.svg">
    <img src="docs/media/readme/ASRC_website.svg" width="100%" alt="Explore the ASRC interactive website — Inspection in Motion">
  </picture>
</a>
</p>

**[Website ↗](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/)** · [3D replay](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/inspection.html) · [Film](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/film.html) · [The Robot](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/robot.html) · [Ask DeepSeek](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#qa) · [C10 kit](#prototype) · [R3 bench](#r3-single-module-test-bench) · [Data](#engineering-records)

<p>
<a href="https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/inspection.html?target=A1-036">
  <picture>
    <source media="(max-width: 600px) and (prefers-reduced-motion: reduce)" srcset="docs/media/readme/Visit_15_mobile.png">
    <source media="(max-width: 600px)" srcset="docs/media/readme/Visit_15_mobile.webp" type="image/webp">
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/readme/Visit_15.png">
    <img src="docs/media/readme/Visit_15.gif" width="100%" alt="Visit 15 simulation. The probe turns from upper fastener A2-035 to lower fastener A1-036 as the shaft advances 180.48 mm. The chart tracks M5 and M6 bending and twelve tendon tensions.">
  </picture>
</a>
</p>

*Visit 15 · Upper to lower skin in 6.032 s with the rear mount fixed. [Frame data](docs/media/readme/Visit_15_frames.csv) · [Method](#visit-15)*

**Simulation** · With a **500 g** head, the arm reaches **168 of 168** listed fasteners in **19 visits** through one oval opening. The modeled mission takes **45 min 20 s**. Thermal detection remains untested.

**Hardware** · The team assembled one U and one M module in Suzhou. The U prototype uses PA12 leaves for fit checks. Full-arm load tests with the specified NiTi springs are pending.

<a name="design-overview"></a><a name="robot-configuration"></a>

## The arm

Four U modules provide directional stiffness. Two M modules steer the tip in multiple directions. Each module is 96 mm long, giving a **576 mm body**. The 500 g allowance includes the head and adapter.

**Base → U1–U4 → M5 → M6 → Head**

<p>
<a href="docs/media/readme/Arm_exploded.webp?raw=true">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/readme/Arm_layout.png">
    <img src="docs/media/readme/Arm_exploded.webp" width="100%" alt="The 576 mm C10 arm separates into U1–U4, M5 and M6. The disks, ribs, rings, NiTi springs and rods, guides and hardware spread apart, then reassemble.">
  </picture>
</a>
</p>

*C10 exploded view · 38 parts per U module and 103 per M module. The base, head and tendon paths are schematic. [Static drawing](docs/media/readme/Arm_layout.png?raw=true) · [Assembly guide](Physical%20Test%20Suzhou/03_Assembly/README.md)*

Twelve tendons run in three groups of four. Group A ends at U4, B at M5 and C at M6. The arm can advance along its support while bending inside the tank.

<details>
<summary><strong>Tendon paths and backbone dimensions</strong></summary>

The six modules contain **358 parts** in total. These include [116 printed parts](Physical%20Test%20Suzhou/03_Assembly/Installed_116.csv), 16 NiTi springs, two NiTi rods and [224 screws, nuts and pins](Physical%20Test%20Suzhou/README.md#stock-hardware). The animation exaggerates the gaps for visibility and cannot establish assembly clearances.

Each U module calls for four shaped NiTi leaf springs. M5 and M6 each have a separate Ø1.80 mm NiTi rod with a 66 mm free span. Each M module has guide stations at ±12 and ±24 mm from its centre.

| Rope group | Lane radius | Termination |
| --- | ---: | --- |
| A, four Ø2 mm ropes | 21 mm | U4 distal disk |
| B, four Ø2 mm ropes | 24 mm | M5 distal disk |
| C, four Ø2 mm ropes | 28 mm | M6 distal disk through the shared M5/M6 passage |

The model uses a 63 mm body envelope. The archived motion cycle used 0.15 mm inner M6 bond gaps. The 0.25 mm sockets belong to a separate one-piece trial. Use the C10 drawings for the split-body hardware.

[Configuration and assembly](docs/installation_guide.md#build-configuration) · [Module and guide CAD](cad/README.md) · [Design limitations](docs/limitations.md)

</details>

<a name="latest-simulation-results"></a><a name="latest-simulation-result"></a><a name="wing-inspection-routes"></a><a name="inspection-coverage"></a><a name="wing-fasteners"></a><a name="verified-routes-by-area"></a>

## One opening, 19 visits

The arm enters from below through the large oval. The rear mount stays fixed until the arm withdraws. The arm bends and extends to aim the heater and infrared camera at each fastener. It holds still for each simulated exposure. Both circular ports stay closed. The model uses 5 mm closures where the source CAD lacks walls.

<p>
<a href="simulations/u4m2/lanes_20261113/wing_stationary_20261212/delivery/ASRC-168-Fixed-Mount-Plan.pdf">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/readme/Mission_168.png">
    <img src="docs/media/readme/Mission_168.gif" width="100%" alt="Cumulative simulation of 168 completed holds in 19 visits. The lower skin has 80 targets, the upper skin 63 and the end panel 25.">
  </picture>
</a>
</p>

*Each dot fills when a simulated hold ends. Amber marks the current visit, green marks previous visits and the ring marks the latest target. The clock advances at about 145× between the opening and closing pauses. [Visit map](simulations/u4m2/lanes_20261113/wing_stationary_20261212/delivery/Coverage.png) · [Target coordinates](simulations/u4m2/lanes_20261113/wing_oval_20261212/results/bay/targets.json)*

### Visit 15

One insertion covers **18 fasteners**. After the sixteenth hold, the arm advances **180.48 mm** along its axis and turns from A2-035 to A1-036. The move takes **6.032 s**. The next hold adds 1.5 s for settling and 10 s for heating and imaging.

| Model event | Mission time | M5 bend | M6 bend | Highest tendon tension |
| --- | ---: | ---: | ---: | ---: |
| Leave A2-035 | 38:33.384 | 51.507° | 22.821° | A left · 25.7557 N |
| Reach A1-036 | 38:39.416 | 92.831° | 23.999° | B left · 25.9989 N |

The A1-036 hold ends at **38:50.916**. At this pose B left has only **0.0011 N** to spare below the 26 N limit. The animation rounds this reading to 26.0 N.

<details>
<summary><strong>Animation method and source data</strong></summary>

The opening animation follows Mode A between commands 637 and 656. The turquoise trace follows the centre of the probe face in an orthographic view. Horizontal lines mark the two target elevations. Time and feed start at zero when the arm leaves A2-035. The pauses at each end help readers compare poses.

- **Motion and forces.** The plot uses 97 frames selected from 609 states including the starting pose. The first timestamp uses the release of command 637 after its stationary hold. Each frame uses one recorded sample for the head pose, feed, M5 and M6 bends and all 12 tendon tensions. The bars span 0–26 N. The specified operating range is 2.5–26 N.
- **Arm geometry.** The rendering interpolates the body between 20 saved arm shapes and aligns the ends to each sampled probe and root pose. The [C10 meshes](Physical%20Test%20Suzhou/05_CAD/STL/) and [placed parts](Physical%20Test%20Suzhou/03_Assembly/Placement.json) illustrate the module layout. The probe uses the 24 × 32 × 66 mm envelope. The graphic omits small hardware and simplifies the tendon paths. It cannot establish contact clearance, joint strength or the performance of the printed modules.
- **Coverage.** Each of the 168 events comes from the recorded capture order. Each panel uses its own projection and scale. The outlines indicate panel extents. The two circular ports stay closed. The bottom strip tracks progress through the 19 visits.

[Frame values (CSV)](docs/media/readme/Visit_15_frames.csv) · [Commands](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/commands.csv) · [Loaded states](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/samples.csv.gz) · [Arm shapes](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/replay.npz) · [Panel geometry](simulations/u4m2/lanes_20261113/wing_oval_20261212/results/bay/source_evidence.json)

</details>

[Replay A1-036](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/inspection.html?target=A1-036) · [Capture records](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/captures.csv) · [Visit schedule](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/visits.csv)

### Inspection criteria and margins

The schedule covers **80** lower skin fasteners, **63** upper skin fasteners and **25** end panel fasteners. At each hold, five camera rays and five heating rays must reach the intended fastener first. The model also checks the front clearance at nine points. The target count describes simulated poses. Surface coverage, thermograms and defect detection still require separate tests.

| Mode A check | Model result | Acceptance limit |
| --- | ---: | ---: |
| Tendon tension | 2.500731–25.999267 N | 2.5–26 N |
| Peak M5 bend | 97.999317° | ≤ 98° |
| Peak M6 bend | 23.999599° | ≤ 24° |
| Probe working distance at holds | 6.154531–27.999351 mm | 3–28 mm |

**Margin sensitivity** · All 168 holds pass the nominal checks. Only **46 of 168** retain an additional 0.01 N of tension margin, 0.01° of bend margin and 0.01 mm each of clearance and working distance. This sensitivity check cannot predict the hardware pass rate.

[Margin data](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/additional_guards.csv) · [Full study](simulations/u4m2/lanes_20261113/wing_stationary_20261212/README.md) · [Tendon forces](simulations/u4m2/lanes_20261113/wing_stationary_20261212/delivery/ASRC-168-Fixed-Mount-Schedule.xlsx?raw=true)

<a name="first-physical-prototypes"></a><a name="prototype-cad-status"></a>

## Prototype

We printed these parts in eSUN PA12 on a Bambu Lab A1 mini and assembled the modules separately.

<p align="center">
<a href="Physical%20Test%20Suzhou/First_Prototypes/README.md"><img src="Physical%20Test%20Suzhou/First_Prototypes/images/U_Module.jpg" alt="Left, U module with experimental white PA12 leaf springs" width="48%"></a>
<a href="Physical%20Test%20Suzhou/First_Prototypes/Prototype_Status.md"><img src="Physical%20Test%20Suzhou/First_Prototypes/images/M_Module.jpg" alt="Right, M module with split guides around a central backbone" width="48%"></a>
</p>

**Left · U module.** The white PA12 leaf springs are temporary parts for fit checks. The specified design uses shaped NiTi springs.

**Right · M module.** Split guides surround a central backbone. Pin retention, play and rod fit still need measurements.

[Build photos](Physical%20Test%20Suzhou/First_Prototypes/README.md) · [Test status](Physical%20Test%20Suzhou/First_Prototypes/Prototype_Status.md) · [Exploded views](Physical%20Test%20Suzhou/README.md#exploded-views)

<details>
<summary><strong>Exploded CAD views · U1 and M5</strong></summary>

<p>
<a href="Physical%20Test%20Suzhou/03_Assembly/Exploded_Views/README.md">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/media/readme/U1_M5.png">
    <img src="docs/media/readme/U1_M5.gif" width="100%" alt="Exploded C10 assemblies. U1 shows the four specified NiTi leaves in amber, and M5 shows the split guides around a central rod.">
  </picture>
</a>
</p>

**[U1 · 38 parts](Physical%20Test%20Suzhou/03_Assembly/Exploded_Views/U1_Exploded.gif)** · Amber marks the four shaped NiTi springs specified for the U module. The white springs in the prototype photograph are PA12 fit samples.

**[M5 · 103 parts](Physical%20Test%20Suzhou/03_Assembly/Exploded_Views/M5_Exploded.gif)** · Eight guide halves form four stations around the central rod. The pins move with the blades in this illustration.

The parts move apart to show how they fit together. Follow the [assembly procedure](Physical%20Test%20Suzhou/03_Assembly/README.md) for installation order and fit checks.

</details>

### Physical Test Suzhou

**C10 · Module parts**

Start with the C9-N8 coupons to check both NiTi rods. Next check the Ø1 mm pins in the K5 blades and both guide types. Keep the assemblies unloaded.

[Module print package](Physical%20Test%20Suzhou/ASRC_C10_Final_Print.zip?raw=true) · [37-page assembly guide](Physical%20Test%20Suzhou/Print_and_Assembly_Guide.pdf) · [Fit register](Physical%20Test%20Suzhou/Build_Register.xlsx?raw=true)

<details>
<summary><strong>C10 part numbers, print order and fit checks</strong></summary>

**C10 · U1–U4 option B with shaped NiTi · M5 and M6 with K5 Ø1.48 mm and N8 Ø2.30 mm**

Start with the C9-N8 rod coupons. Test the Ø1 × 6 mm pins in the Ø1.48 mm Q5 and K5 holes, then check both guide types. Keep the guide seats at 1.32 × 1.24 mm and the four NiTi rod sockets at Ø2.30 mm. Record the actual fit before moving to each full plate.

| Step | Files | What to check |
|---|---|---|
| 1 · Test | [Eight stages](Physical%20Test%20Suzhou/README.md#trial-parts) and [63 bench checks](Physical%20Test%20Suzhou/01_Connection_Tests/Bench.csv) | Test the bare rods, both pivot types, rib seats, tabs and supported interfaces. |
| 2 · Print | [14 build plates](Physical%20Test%20Suzhou/README.md#full-queue) and [part IDs](Physical%20Test%20Suzhou/Part_Index.csv) | 116 body prints, 18 reusable tools and two interface samples. Build plates total 289.06 g and 74 h 39 min. |
| 3 · Fit | [Assembly sequence](docs/installation_guide.md#revision-b-split-body-build) and [32 pin positions](Physical%20Test%20Suzhou/03_Assembly/Pins_32.csv) | Check pin play and removal, dry seating and 12 opposed screw-head pairs. |

[Validation](Physical%20Test%20Suzhou/06_Validation/README.md) covers all 22 projects, 178 objects and 11,776 straight M geometry pairs. The smallest K5 toolpath estimate is 1.425 mm. Actual fit and retention still require testing. Keep the build unloaded. [Held interfaces](Physical%20Test%20Suzhou/03_Assembly/Connections_988.csv) · [Separate PA12 leaf experiment](Physical%20Test%20Suzhou/Experimental/PA12_Leaf_Bench_Only/README.md) · [Archive](Physical%20Test%20Suzhou/Archive/README.md)

- [Print order and individual projects](Physical%20Test%20Suzhou/README.md#plate-sequence)
- [U1–U4 mechanical retention](docs/installation_guide.md#u1-with-stock-m2-hardware)
- [M5 and M6 station assignments](Physical%20Test%20Suzhou/README.md#station-allocation)
- [PA12 settings and checks](Physical%20Test%20Suzhou/README.md#bambu-studio)
- [Screws, nuts and pins](Physical%20Test%20Suzhou/README.md#stock-hardware)
- [Test K5 eyes and GB seats](Physical%20Test%20Suzhou/README.md#pin-fit)
- [Fit both straight NiTi rods](Physical%20Test%20Suzhou/README.md#rod-fit)
- [Assembly and measurements](docs/installation_guide.md#revision-b-split-body-build)

[Part labels](Physical%20Test%20Suzhou/Part_Labels.pdf) · [Bench checklist](Physical%20Test%20Suzhou/01_Connection_Tests/Bench.csv)

</details>

### R3 single-module test bench

[![R3 CAD model showing a vertical module between the displacement indicator and force gauge](Physical%20Test%20Suzhou/Bench_R3/05_Assembly_Guide/Bench_XY.jpg)](Physical%20Test%20Suzhou/Bench_R3/README.md)

**R3 CAD model · Unloaded fitting only.** The fixture holds one module at a time. A bidirectional gauge pushes on the cap for X and Y bending and for Z compression. The optional P25 eye has no tensile load rating.

Start with **BT01** in PLA+. Measure the gauge and indicator before selecting shims. The example three-axis queue includes 45 parts on 18 plates. The slicer estimates 1,160.36 g of PLA+ and 41 h 39 min of printing.

[Trial plates](Physical%20Test%20Suzhou/Bench_R3/ASRC_Bench_R3_Start.zip?raw=true) · [Bench kit](Physical%20Test%20Suzhou/Bench_R3/ASRC_Bench_R3.zip?raw=true) · [22-page guide](Physical%20Test%20Suzhou/Bench_R3/05_Assembly_Guide/R3_Print_and_Assembly.pdf) · [Measurements](Physical%20Test%20Suzhou/Bench_R3/07_Physical_Test/R3_Measurements.xlsx?raw=true)

<a name="development-progress"></a><a name="next-steps"></a><a name="physical-test-sequence"></a><a name="test-plan-and-scorecard"></a>

## Next physical tests

1. **Fit and recovery.** Record end gaps, pin movement and return to zero. Test the NiTi leaf separately from the PA12 trial.
2. **Module mechanics.** Calibrate force and displacement against a rigid reference before loading. Measure M5 contact, M6 crown strain and tension on both sides of each reversing drive.
3. **Inspection.** Check the heating and imaging procedure on known sound and defective samples. Qualify the assembled arm with its head, wiring and twelve instrumented tendons before a tank trial.

[Physical test plan](nextstep/physical_tests/ASRC_Physical_Test_Plan.pdf) · [Measurement scorecard](nextstep/physical_tests/ASRC_Bench_Measurements.xlsx) · [Open issues](docs/limitations.md)

<a name="motion-and-control"></a><a name="mechanical-design-and-durability"></a>

## Engineering records

These three simulations use a 500 g head load. Their force limits and motion sequences differ.

| Study | Result | Scope |
|---|---|---|
| [Wing route](simulations/u4m2/lanes_20261113/wing_stationary_20261212/README.md) | 168 targets in 19 visits | 26 N tendon limit |
| [Steering cycle](simulations/u4m2/lanes_20261113/closeout_20261128/README.md) | ±175° yaw and ±90° pitch | 3,405 states, 21.554 N peak |
| [M5 contact](simulations/u4m2/lanes_20261113/evening_20261204/README.md) | Rod contact cleared at six holds | 250 N solver limit, 69–127 N peaks |

The six M5 solutions exceed the wing route’s tension limit. In a separate study, the [corrected M6 crown](reports/daily/Evening_Report_2026_11_28.md) reached **2.112% strain** on the finer mesh, above the 1.2% screening value. Physical load capacity, service life and thermal detection performance remain open.

<a name="access-limits-and-mission-schedule"></a><a name="visit-and-time-comparison"></a>

<details>
<summary><strong>01 · Route timing, limits and alternative schedules</strong></summary>

**The 19-visit route** · Twelve groups carry over from the 20-visit plan. The remaining 68 fasteners move from eight visits to seven. Each visit serves 3–29 targets. Visit 15 crosses from A2-035 on the upper skin to A1-036 on the lower skin. Five extra waypoints resolve a rejected probe sweep. A1-052 completes the list at 45:06.507. The arm finishes withdrawing at 45:19.946.

- [24,043 logged states and 24,755 sweep checks](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/summary.json) cover entry, in-bay travel, withdrawal and 18 exterior transfers. The rear frame rotates 0° during each visit. The maximum simulated rear displacement is below 0.000001 mm.
- [The full trajectory](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/segments.csv) reaches 2.50073–25.99927 N across 12 tendons. The largest M5 and M6 bends are 97.99932° and 23.99960°. The nominal limits are 2.5–26 N, 98° and 24° respectively.

**Access and timing**

[The 19 visits](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/visits.csv) begin and end below the tank. Each hold reserves 1.5 s for settling and 10 s for heating and imaging. The nominal clock includes 32:12 of dwell and 13:07.95 of motion. Actual latching, setup, acceleration and thermal recovery times remain unknown. [All 18 external transfers](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/transfers.csv) occur after full withdrawal.

Sixteen visits use axial movement during scanning. Allow **204.39 mm** for the largest scan span, **576.94 mm** for the largest single visit including insertion and withdrawal, and **588.06 mm** across the entire schedule including exterior changes. Verify fixture travel, support stiffness, feed alignment and external obstructions before a bench run.

**Visit and time comparison**

| Rear fixed during each visit | Insertions | Peak internal span | Nominal time |
|---|---:|---:|---:|
| [Depth locked during scans](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/locked/visits.csv) | 29 | 0 mm | 51:39.68 |
| [Short feed](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/short/visits.csv) | 23 | 38.40 mm | 48:43.50 |
| [Moderate feed](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/balance/visits.csv) | 22 | 84.07 mm | 46:57.28 |
| [Previous rapid schedule](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/fast/visits.csv) | 20 | 203.00 mm | 45:55.23 |
| [Selected schedule](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/visits.csv) | **19** | **204.39 mm** | **45:19.95** |

The selected schedule saves **35.28 seconds** over the previous 20 visits. A [19-ID incompatibility witness](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/selection.json) and an integer assignment agree on the minimum for **365 saved candidate visits**. Alternative mounting positions or newly solved poses could change this minimum.

**Sensitivity to setup time** · Under the alternative timing assumptions in the study, including 30 s of setup at each of 18 transfers, the estimate rises to 57 min 14.59 s. [Timing scenarios](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/clock_scenarios.csv)

[Read the study](simulations/u4m2/lanes_20261113/wing_stationary_20261212/README.md) · [Illustrated plan (PDF)](simulations/u4m2/lanes_20261113/wing_stationary_20261212/delivery/ASRC-168-Fixed-Mount-Plan.pdf) · [Schedule and tendon forces (Excel)](simulations/u4m2/lanes_20261113/wing_stationary_20261212/delivery/ASRC-168-Fixed-Mount-Schedule.xlsx?raw=true) · [Reproduction kit (ZIP)](simulations/u4m2/lanes_20261113/wing_stationary_20261212/delivery/ASRC-168-Fixed-Mount-Evidence.zip?raw=true) · [Compare schedules](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/mission-report.html#comparison)

</details>

<a name="full-motion-cycle-and-rope-tensions"></a><a name="tracking-and-tank-clearance"></a><a name="rope-tensions-at-the-four-turns"></a><a name="steering-envelope"></a><a name="rope-routing-and-reversal"></a>

<details>
<summary><strong>02 · Steering cycle, all twelve tendon forces and clearance</strong></summary>

The nominal closed loop reached **1,380/1,380** reference targets through loaded straightening, insertion, right and left yaw with returns, upward and downward pitch with returns, and withdrawal. Neutral elevation is +20°. On 28 November the solver replayed the archived winch lengths with the U1 trial’s added mass and original effective stiffness. That recheck covers **3,405 states in 11 phases**, distinct from the six M5 holds. [Closed-loop report](reports/projects/motion_control/Yaw_Pitch_Closeout_2026_11_19.md) · [Fixed-winch recheck](simulations/u4m2/lanes_20261113/closeout_20261128/README.md)

**Tracking and tank clearance**

| 500 g recheck | Result |
| --- | --- |
| Head motion | Both ±175° yaw turns and both ±90° pitch targets were completed. Signed forward/up pitch reached **+89.946° / −90.072°**. The worst 3D pointing error over the cycle was **0.507°**. |
| All twelve ropes | **2.901–21.554 N** over 40,860 readings. The minimum was C-down at loaded start, step 0. The maximum was C-up during the upward-pitch return, step 2,432. |
| Wall clearance after allowance | Minimum body/adapter bounds were **8.055 / 8.629 mm** at the sampled poses and **7.089 / 7.446 mm** across the 3,404 interpolated intervals. Both stayed above the 5 mm criterion. |
| Numerical stability and sensitivity | **18/18** independent CAD and tangent checks passed. A positive tangent establishes local quasi-static stability. In a separate pitch-up test, reducing rope axial stiffness by 20% dropped C-down to **1.389 N**, below the 2.5 N floor. |

[![Tendon tensions and clearances during the separate 3,405-state reference cycle](simulations/u4m2/lanes_20261113/closeout_20261128/results/mission/mission_overview.png)](simulations/u4m2/lanes_20261113/closeout_20261128/results/mission/mission_overview.png)

**Rope tensions at the four turns**

At the four turns, the entries below give **up / right / down / left** tension in newtons for each rope group. The CSV also includes every return, winch command and head pose. [Event rows](simulations/u4m2/lanes_20261113/closeout_20261128/results/mission/events.csv) · [Full per-step data](simulations/u4m2/lanes_20261113/closeout_20261128/results/mission/per_step.csv.gz) · [Force and clearance plot](simulations/u4m2/lanes_20261113/closeout_20261128/results/mission/mission_overview.png)

| Turn | A ropes (N) | B ropes (N) | C ropes (N) |
| --- | --- | --- | --- |
| Right yaw +175° | 12.63 / 7.48 / 3.05 / 3.35 | 17.61 / 14.04 / 3.16 / 10.51 | 17.07 / 8.74 / 3.14 / 12.99 |
| Left yaw −175° | 12.29 / 3.35 / 3.07 / 7.65 | 17.70 / 10.52 / 3.22 / 14.12 | 17.06 / 13.25 / 3.15 / 8.97 |
| Pitch up +90° | 3.04 / 3.09 / 3.05 / 3.01 | 14.43 / 3.22 / 3.49 / 3.26 | 21.20 / 3.12 / 3.60 / 3.09 |
| Pitch down −90° | 3.00 / 3.09 / 3.09 / 3.00 | 3.64 / 3.21 / 7.94 / 3.27 | 3.49 / 3.13 / 16.81 / 3.10 |

**Steering envelope**

With the **tank removed** and the 500 g head retained, the model followed the four main steering branches outward and back. Yaw is accumulated heading. Pitch follows a signed meridian from the +20° neutral direction. The first limiting check on these branches was the remaining rope wrap at an M5 or M6 exit.

| Commanded branch | Last accepted on the 8-cell path | Local 16-cell check, last pass / first fail |
| --- | ---: | --- |
| Right / left yaw at +20° elevation | +296° / −296° | +297° / +298° and −297° / −298° |
| Upward pitch at zero yaw | +215° | +215° / +216° |
| Downward pitch at zero yaw | −149° | −149° / −150° |
| Pitch up / down at +175° yaw | +113° / −7° | +112° / +113° and −7° / −8° |
| Pitch up / down at −175° yaw | +115° / −7° | +114° / +115° and −7° / −8° |
| Pitch toward the opposite axis at +180° yaw | −19° | −19° / −20° |

A separate fine-mesh check put the head axis **179.999965°** from neutral. Inside the tank, yaw and pitch restrict each other. At the +15 mm clamp station the tested pitch interval at +175° yaw was **−86° to +30°**. At +45 mm the same starting yaw failed the entry or clearance check. A trial +2° fixture tilt reduced one hold's gap to **4.463 mm**. At unchanged commands a trial ±2 N lateral harness load produced up to **44.26°** of pointing error across two holds. Two small-signal holds gave first-mode estimates of **0.58 and 1.40 Hz** with assumed inertia, damping and actuator lag. Dynamic stability, fracture and maximum hardware travel still need physical tests. [Free-space results and nine routes](reports/projects/extreme_tests/Free_Space_and_Service_Life_2026_11_20.md) · [Fine-grid limits](simulations/u4m2/extreme_tests/free_space_20261120/results/mesh/refined_transitions.json) · [Installed motion map](reports/projects/extreme_tests/Extreme_Simulation_Round_2_2026_11_19.md)

**Rope routing and reversal**

The four C ropes cross from M5 to M6 through individual Ø2.50 mm shared bores. At **217 saved poses × four ropes**, the model checked the complete Ø2 mm rope against both end surfaces. The worst signed gap was **−0.002293 mm**, within the **0.005 mm** mesh allowance at intended bearing contact. All 217 holds re-equilibrated at the same winch lengths. Physical friction and wear at the bellmouths remain unmeasured. [Shared-bore result and pull-through fixture](reports/projects/rope_routing/M5_Seat_and_Shared_Bore_2026_11_19.md) · [Rope and CAD checks](simulations/u4m2/lanes_20261113/shared_bore_20261119/results/summary.json)

With assumed friction **0.15** and drum play **0.10 mm**, the original commands fell below the 2.5 N tension floor at **794/3,405** states. A direction-aware take-up passed **7,084/7,084** first-mission states in the matched model. Simply reversing startup for the next block allowed tension to fall to **2.305 N**, with **186** breaches. An active reset raised the second-block minimum to **2.901 N** with **zero** breaches. Winch-side and distal force during reversal still need simultaneous measurement. [Transmission and take-up results](reports/projects/extreme_tests/Extreme_Simulation_Round_2_2026_11_19.md) · [Repeated-duty results](reports/projects/extreme_tests/Free_Space_and_Service_Life_2026_11_20.md#repeated-normal-duty-and-working-life)

</details>

<a name="m5-contact-and-structural-trade-off"></a><a name="4-december-2026"></a><a name="4-december-2026--evening-report-contact-aware-bend-redistribution"></a><a name="latest-simulation-result--4-december-2026"></a><a name="m5-seats-and-m6-guides"></a><a name="m5-seats-and-bore-contact"></a><a name="m6-guides-and-crown-strain"></a>

<details>
<summary><strong>03 · M5 contact, archived seats and corrected M6 strain</strong></summary>

**Six held poses**

**4 December 2026.** **M5 rod contact cleared at six simulated holds.** At six poses in the ±175° yaw manoeuvres, changing how the winches shared the load cleared the NiTi backbone rod from the M5 bore. The sum of the four M5-anchored B-rope tensions fell from 42–47 N to 12–15 N. The 500 g head kept its pointing direction while its position moved 30–67 mm.

| Quantity at the six selected poses | Result with the revised commands |
| --- | --- |
| Backbone contact | M5 contact force fell from 25.8–37.1 N to **0 N**, with **0.088–0.283 mm** of clearance. M6 also stayed clear at all six poses. |
| Head and tank | Pointing error ≤ **0.042°** and tank clearance ≥ **6.0 mm**. Peak NiTi rod strain fell from a previous maximum of 3.40% to **2.28–2.48%**. |
| Rope and structure | Peak rope tension rose from about 18 N to **69–127 N**. M6 bent to **59–62°** and its PA12 crown strain rose from 1.89–2.21% to **2.64–2.76%** on the 0.5 mm gauge. The screening value is 1.2%. |
| Alternative tested | Capping M6 bend at about 50° reduced crown strain to **2.20–2.24%**, left **0.24–1.47 N** of M5 contact, and required about **249 N** peak rope tension at two key poses. |

This study used a 250 N controller ceiling. The earlier wing study used a 30 N ceiling. The 19-visit schedule uses a 26 N ceiling. A usable command sequence must limit M5 contact, M6 strain and A-rope tension together and then complete a full-motion replay. The six holds have no hardware validation. [Evening report](reports/daily/Evening_Report_2026_12_04.md) · [Six accepted poses](simulations/u4m2/lanes_20261113/evening_20261204/results/accepted_states.md) · [Study and reproduction commands](simulations/u4m2/lanes_20261113/evening_20261204/README.md)

**Earlier hardware models** · The Ø0.60 mm seat pin and bonded guide trials below describe earlier studies. Use the C10 register for the current physical build.

**M5 seats and bore contact**

| Component and question | Result and remaining limit |
| --- | --- |
| **M5 retained seats.** Can the guide follow the web? | A **0.15 mm hub chamfer** moved the nearest pair from the returning rib and hub to the rib and fork in the critical bend. At the +12 mm station the refined gap increased from **0.04152 to 0.07483 mm**. The seat uses a Ø0.60 mm pin. In the separate P3 fixture, reducing the pilot bore from Ø1.50 to Ø1.46 mm reduced nominal free reversal by **67%**. Pin restraint and web motion need two-view bench measurements. [Seat comparison](reports/projects/rope_routing/M5_Seat_and_Shared_Bore_2026_11_19.md) · [P3 fixture results](simulations/u4m2/lanes_20261113/p3_pin_fixture_20261119/README.md) |
| **M5 rod and PA12 bore.** Where does contact concentrate? | In the archived yaw states the rod bears on two facing bore edges. The local elastic screen gave peak pressure of **190–814 MPa** at ring 0 for edge radii from 0.05 to 2 mm. The maximum subsurface stress was **1.8–8.9×** the 50 MPa PA12 reference. Rounding alone left an overload. Across the 64 resolved contact states in the M5 strain study, the contact-loaded 0.5 mm gauge reached **4.10%** at the crown and **2.63%** at ring 1. [Resolved edge loads](reports/daily/Evening_Report_2026_11_30.md) · [PA12 strain envelope](reports/daily/Evening_Report_2026_12_01.md) · [Local stress study](reports/daily/Evening_Report_2026_12_02.md) |

**M6 guides and crown strain**

| Component and question | Result and remaining limit |
| --- | --- |
| **M6 guides and adhesive.** Does the guide clear the moving body? | The **0.25 mm** inner socket candidate cleared the nominal body at both stations over **3,405 states**. Refined tilt checks near the phase minima found **0 contacts in 776 probes** at the tested ±0.2° tilts. The crowned land's smallest reported gap across the two stations was **0.0784 mm**. Modelled area-mean axial bond shear was **2.48 / 3.60 MPa** at assumed adhesive shear moduli of 0.5 / 1.5 GPa. As-printed tolerances, cured tilt and adhesive resistance remain open. [Whole-mission bond loads](reports/daily/Evening_Report_2026_11_25.md) · [Tilt checks](reports/daily/Morning_Report_2026_11_26.md) |
| **M6 backbone and crown.** Where does the body strain govern? | The coupled 183-state study found **no rod/bore contact** and up to **1.71%** NiTi bending strain. On the archived mission the corrected 0.42 mm crown profile reduced PA12 gauge strain from **2.208% to 2.085%** on one mesh and **2.201% to 2.112%** on the finer tier. The supported reduction is **4–6%**. Both exceed the 1.2% screen. The revised December holds raise crown strain further. [Backbone clearance and support](reports/daily/Morning_Report_2026_11_27.md) · [Corrected crown comparison](reports/daily/Evening_Report_2026_11_28.md) |

Guide position also affects steering. In a separate compliant-support model at three loaded holds, M6 C-rope hole centres moved **2.07–2.18 mm**. With the original winch lengths the head missed by **1.509–1.563°**. Recentering the routing and correcting the winches brought the error to **0.028–0.197°** in those six cases. [Guide displacement and command corrections](simulations/u4m2/extreme_tests/round2_20261119/results/motion_limits/disturbed_holds.json)

</details>

<a name="u-modules-and-niti-joint"></a><a name="strength-and-service-life"></a>

<details>
<summary><strong>04 · U1 load sharing, strength and service life</strong></summary>

**U1 spring models**

In the four-blade U1 load-sharing model at step 1,510, the blades carried **41.53 N** and the PA12 cage **50.79 N** of compression. Peak tensile blade strain was **0.492%** for the stated tab and cage stiffness assumptions. Physical tab stiffness and cage load share still need measurement. [Load-sharing model and results](simulations/u4m2/extreme_tests/round2_20261119/results/u_structure/u_assembly.json)

The single-leaf study below uses a recessed M1.6 joint. C10 uses M2 × 8 countersunk screws and B20 tabs. See the [C10 hardware instructions](docs/installation_guide.md#u1-with-stock-m2-hardware) before choosing fasteners.

The first mechanical joint fits **one U1 NiTi Leaf 02**. Its two PA12 seats, shoulder keys and recessed proximal shoe transfer compression into the lip of its own disk. In straight CAD, the heel travels **0.060 mm** to the shoe and the shoe travels **0.050 mm** to the lip. At lip contact, **0.07776 mm** remains to the seated screw head and **0.090 mm** to the mating face. Nominal reversal play across both ends is **0.610 mm**. The mass estimate adds **2.226 g** at U1. The other blade positions still need separate fit and load evidence. [Joint sections and fit checks](cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md) · [Leaf 02 machining geometry](cad/manufacturing_setup/U_leaf_spring_02.step)

**Strength and service life**

| Question | What the available evidence supports |
| --- | --- |
| Where is the structural risk highest? | At −175° yaw on the studied outward leg, the M5 steel pin reached **382.1 MPa** elastic bending demand and a PA12 web reached **8.92%** local tensile strain. A separate normal-duty left-return case produced **372.6 MPa** pin demand. The remote web and supported pin are distinct measurement locations. |
| Is there a fracture angle or a system safety factor? | Using **205 MPa** as an annealed-304 comparison gives a pin yield-to-demand ratio of **0.54** at −175°. That reference was first crossed on the sampled left-out path between **−109.688° and −110.625°**. Installed pin grade, PA12 fracture strain, rope/crimp pullout and adhesive strength remain unmeasured. Hardware fracture angle and system safety factor are open. |
| How long will it operate? | For **10,000** modelled active-reset blocks, the governing C-up winch-end rope channel requires **5.722 N alternating capacity at one million cycles**, under the slope-5 damage law. An assumed 5 N specimen capacity gives about 5,095 blocks for that one mode. An installed service life needs matched fatigue curves, wear, slip, creep and tests to failure or recorded runout. |

[Strength, fracture and repeated-duty report](reports/projects/extreme_tests/Free_Space_and_Service_Life_2026_11_20.md) · [Component demand table](simulations/u4m2/extreme_tests/design_limit_sweep_20261122/component_stress_sweep.csv) · [Fatigue channels](simulations/u4m2/extreme_tests/design_limit_sweep_20261122/fatigue_demand.csv)

</details>

<a name="fabrication-and-assembly-readiness"></a><a name="u1-first-article"></a><a name="m5-m6-and-transmission"></a><a name="inspection-and-complete-arm"></a>

<details>
<summary><strong>05 · Earlier fixtures and the separate NiTi test plan</strong></summary>

**Archived one-piece geometry**

The one-piece reference has **62 prototype PA12 pieces across 23 part entries**. For the new split bodies, use [Physical Test Suzhou](#physical-test-suzhou) and its separate parts list. All 32 audited geometry entries were watertight. Nominal checks passed on seven face joints, twelve straight rope routes and two backbone passages. **None of the six one-piece fixed guide frames has a verified rigid installation path** among the tested translations. Split sectors have geometric paths at the four ±24 mm stations. For that earlier design the two inner M6 stations, sector joining, tool access and tolerance still need verification. These results support coupon manufacture and fit trials. Full-arm assembly and loaded operation remain open. [Print list and assembly guide](docs/installation_guide.md) · [Part-by-part CAD audit](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/assets/release/build-verification.json) · [Split-guide trials](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/assets/release/guide-split-screen.json)

**Dedicated NiTi first article** · The following load sequence applies only to the separate first-article fixture and its own test plan. R3 remains limited to unloaded fitting.

The 10 December plan starts with the U1 Leaf 02 and two printed PA12 seats. Use the exact Leaf 02 STEP for this sample. The available profile DXF was derived from Leaf 01. The machining handoff still needs the selected machine, postprocessor, material lot and finishing process. [NiTi machining handoff](docs/niti_file_to_machine_setup.md) · [U1 parts and fixture](cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md)

**U1 first article**

Test three slow reversals at ±2 N in the exposed fixture, then ±5 N if clear, then ±2 N with the mating witness. Confirm the shoe reaches its own PA12 lip first. Both measured gaps must stay positive after subtracting their individual uncertainties. Record local motion, backlash, stiffness, permanent set and damage. The scorecard is on **HOLD** awaiting physical readings. Passing advances that design to a supported whole-U fit trial.

**M5, M6 and transmission**

Measure signed P3 pin and web motion, M6 guide movement and crown strain, bond slip, and rope force on both ends through reversal. Use calibrated, synchronised channels before progressing to a loaded assembly.

**Inspection and complete arm**

Verify the heating and imaging recipe on known sound and defective coupons. Then run the 500 g dry cycle with the actual head and harness, twelve rope loads, 3D pose, gaps and per-target images. Repeated-duty specimens establish life and failure mode.

[Printable test plan (PDF)](nextstep/physical_tests/ASRC_Physical_Test_Plan.pdf) · [Editable plan (Word)](nextstep/physical_tests/ASRC_Physical_Test_Plan.docx) · [Measurement workbook and scorecard (Excel)](nextstep/physical_tests/ASRC_Bench_Measurements.xlsx)

</details>

<a name="inspection-history"></a><a name="intact-test-tank"></a>

<details>
<summary><strong>06 · Earlier routes and the separate 345-fastener tank</strong></summary>

**Earlier access assumptions**

| Earlier experiment | Why it differs |
|---|---|
| [90](simulations/u4m2/lanes_20261113/wing_three_port_20261202/README.md) · [114](simulations/u4m2/lanes_20261113/wing_access_20261211/README.md) · [127](simulations/u4m2/lanes_20261113/wing_steering_20261212/README.md) · [144](simulations/u4m2/lanes_20261113/wing_corridors_20261212/README.md) | Individual round trips on source panels under different access assumptions. [Earlier 127-target replay](simulations/u4m2/lanes_20261113/wing_steering_20261212/results/ASRC-Wing-Inspection-2026-12-12.html?raw=true). |
| [Round opening trials](simulations/u4m2/lanes_20261113/wing_tension_20261212/README.md) | Alternative access and relaxed loading. The selected schedule uses the oval only. |
| [17 visits](simulations/u4m2/lanes_20261113/wing_oval_20261212/README.md) · [14 visits](simulations/u4m2/lanes_20261113/wing_limits_20261212/README.md) · [12 visits](simulations/u4m2/lanes_20261113/wing_reserve_20261212/README.md) | The rear support could move during scanning. The shorter counts require a different mechanism. |

**Intact test tank**

The separate, two-opening test fixture has **345 fasteners** and a defined **4.933 m²** wall mask. The handover replay credits **73/345** fasteners with a complete simulated route and geometric capture. It records **442 exposures across 184 passes**. On the 5 mm area grid, **0.6084 m²** was captured, or **12.33%** against the **95%** objective.

Of the 272 open bolts, 52 have a qualifying probe pose but lack a complete route, 218 failed the enclosure or final optical check in the sampled poses, and two lacked a qualifying camera-and-heater pose. The nominal camera visibility upper bound for this mask is **92.13%**. The induction coil supplies heat and the infrared camera observes the response. Physical defect sensitivity remains unmeasured. [Intact-tank replay and audit](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/fastener-inspection.html#fixture-audit) · [345-bolt evidence register](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/assets/test-tank-fastener-checks.csv)

</details>

<a name="daily-updates"></a><a name="earlier-results"></a><a name="earlier-studies"></a><a name="project-index"></a><a name="project-directory-and-archives"></a><a name="design-files-and-simulations"></a><a name="reports-and-test-records"></a>

[Project website](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/) · [60-second film](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/film.html) · [Engineering Q&A](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#qa) · [Report catalogue](reports/README.md)

<details>
<summary><strong>Project directory and archives</strong></summary>

**Design files and simulations**

| Looking for | Start here |
| --- | --- |
| A component, input or supplier file | [Project index](docs/project_index.md) · [CAD catalogue](cad/README.md) · [Material data](data/materials/README.md) · [Repository map](docs/repository_map.md) |
| Project films and editable 3D scenes | [Reach the Unreachable](docs/media/inspection-in-motion/reach-the-unreachable/README.md) · [Frame guide](docs/media/inspection-in-motion/reach-the-unreachable/ASRC_Frame_Guide.jpg) · [Archive](docs/media/inspection-in-motion/README.md) |
| A solver, dataset or replay | [Simulation catalogue](simulations/README.md) · [3D mission handover](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#mission) · [Offline free-space replay](simulations/u4m2/extreme_tests/free_space_20261120/results/replay/ASRC-500g-3D-Replay.zip?raw=true) |

**Reports and test records**

| Looking for | Start here |
| --- | --- |
| A report or an earlier result | [Daily editions by date](reports/README.md#daily-editions) · [Weekly presentations and replays](reports/README.md#weekly-presentations-and-motion-replays) · [Original dated timeline and source links](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/e68cad93d62559ca4e3002bbd1e5fc598b481b6b/README.md#daily-updates) |
| Suzhou split-body trial | [Print package and plate maps](Physical%20Test%20Suzhou/README.md) · [Fit procedure](docs/installation_guide.md#revision-b-split-body-build) · [CAD checks](cad/lanes_u4m2/split_B/README.md) |
| A prototype decision or test | [Physical bench programme](nextstep/README.md#physical-bench-tests) · [Design limitations](docs/limitations.md) |

</details>

[Back to top](#asrc--inspection-in-motion)

---

[![License · All Rights Reserved](docs/media/all-rights-reserved.svg)](LICENSE)

**Copyright © 2026 CHEN Qianjin and Michelangelo.**

For research collaboration, licensing or permission to reuse materials, please contact the copyright holders.
