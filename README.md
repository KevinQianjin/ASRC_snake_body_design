# ASRC · Inspection in Motion

[![License · All Rights Reserved](docs/media/all-rights-reserved.svg)](LICENSE)

A tendon-driven snake robot for inspecting fasteners inside aircraft fuel tanks.

<a id="interactive-design-handover"></a>

**[Project website](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/)** · [3D mission replay](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/inspection.html) · [60-second film](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/film.html) · [Engineering Q&A](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#qa) · [Contents](#contents)

## First Physical Prototypes

**Suzhou · December 2026**  |  We printed and assembled the first U and M modules as two separate prototypes.

| U module · Unidirectional stiffness | M module · Multidirectional stiffness |
|:---:|:---:|
| [![Assembled U prototype with white PA12 leaf springs and printed end disks](Physical%20Test%20Suzhou/First_Prototypes/images/U_Module.jpg)](Physical%20Test%20Suzhou/First_Prototypes/images/U_Module.jpg) | [![Assembled M prototype with four guide stations around the central backbone](Physical%20Test%20Suzhou/First_Prototypes/images/M_Module.jpg)](Physical%20Test%20Suzhou/First_Prototypes/images/M_Module.jpg) |
| Experimental PA12 leaf springs | Split guides and central backbone |

> [!IMPORTANT]
> **The U prototype uses 3D-printed PA12 leaf springs for bench trials only.** The final design still specifies shaped NiTi springs. Stiffness, retention and load capacity require physical tests.

[**See the build photos**](Physical%20Test%20Suzhou/First_Prototypes/README.md) · [Exploded views](Physical%20Test%20Suzhou/README.md#exploded-views) · [Full C10 print kit](Physical%20Test%20Suzhou/ASRC_C10_Final_Print.zip?raw=true) · [37-page assembly guide](Physical%20Test%20Suzhou/Print_and_Assembly_Guide.pdf) · [Physical test plan](nextstep/physical_tests/ASRC_Physical_Test_Plan.pdf)

## Latest Simulation Results

The U4+M2 model enters through one downward-facing oval. During each visit the rear mount stays fixed while the arm steers and slides between stationary camera positions.

| Fasteners reached in simulation | Visits | External moves | Modeled time | Modeled head load |
|---:|---:|---:|---:|---:|
| **168 / 168** | **19** | 18 | **45 min 20 s** | **500 g** |

Each target has a simulated camera and heating opportunity. The route still needs validation on hardware, including installed-wing access, thermal image quality and defect detection.

[Read the study](simulations/u4m2/lanes_20261113/wing_stationary_20261212/README.md) · [Illustrated plan (PDF)](simulations/u4m2/lanes_20261113/wing_stationary_20261212/delivery/ASRC-168-Fixed-Mount-Plan.pdf) · [Schedule and tendon forces (Excel)](simulations/u4m2/lanes_20261113/wing_stationary_20261212/delivery/ASRC-168-Fixed-Mount-Schedule.xlsx?raw=true) · [Reproduction kit (ZIP)](simulations/u4m2/lanes_20261113/wing_stationary_20261212/delivery/ASRC-168-Fixed-Mount-Evidence.zip?raw=true)

[Find a fastener](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/inspection.html?target=A1-036) · [Compare the five schedules](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/mission-report.html#comparison) · [4K, HD, trailers and Blender project](docs/media/inspection-in-motion/reach-the-unreachable/README.md) · [Project directory](#project-directory-and-archives)

## Development Progress

| Milestone | Current evidence |
|---|---|
| Mechanical design and print preparation | C10 geometry and 22 plate layouts checked |
| Inspection route simulation | All 168 designated fasteners reached under nominal limits |
| First U and M prototypes | One of each assembled in Suzhou |
| [Bench validation](Physical%20Test%20Suzhou/First_Prototypes/Prototype_Status.md) | [R3 three-axis fixture](#r3-single-module-test-bench) available for unloaded fitting. Quantitative measurements pending |
| Complete U4+M2 assembly and 500 g trial | Pending |
| Physical tank inspection | Pending |

## Contents

1. **[Design overview](#design-overview)**
   - [1.1 Latest simulation result](#latest-simulation-result)
     - [1.1.1 Wing inspection routes](#wing-inspection-routes)
     - [1.1.2 M5 contact and structural trade-off](#m5-contact-and-structural-trade-off)
   - [1.2 Robot configuration](#robot-configuration)

2. **[Motion and control](#motion-and-control)**
   - [2.1 Full motion cycle and rope tensions](#full-motion-cycle-and-rope-tensions)
     - [2.1.1 Tracking and tank clearance](#tracking-and-tank-clearance)
     - [2.1.2 Rope tensions at the four turns](#rope-tensions-at-the-four-turns)
   - [2.2 Steering envelope](#steering-envelope)
   - [2.3 Rope routing and reversal](#rope-routing-and-reversal)

3. **[Inspection coverage](#inspection-coverage)**
   - [3.1 Wing fasteners](#wing-fasteners)
     - [3.1.1 Verified routes by area](#verified-routes-by-area)
     - [3.1.2 Access limits and mission schedule](#access-limits-and-mission-schedule)
     - [3.1.3 Visit and time comparison](#visit-and-time-comparison)
     - [3.1.4 Inspection history](#inspection-history)
   - [3.2 Intact test tank](#intact-test-tank)

4. **[Mechanical design and durability](#mechanical-design-and-durability)**
   - [4.1 U modules and NiTi joint](#u-modules-and-niti-joint)
   - [4.2 M5 seats and M6 guides](#m5-seats-and-m6-guides)
     - [4.2.1 M5 seats and bore contact](#m5-seats-and-bore-contact)
     - [4.2.2 M6 guides and crown strain](#m6-guides-and-crown-strain)
   - [4.3 Strength and service life](#strength-and-service-life)

5. **[Prototype](#prototype)**
   - [First prototypes in Suzhou](#first-physical-prototypes) · [Development progress](#development-progress)
   - [5.1 Fabrication and assembly readiness](#fabrication-and-assembly-readiness)
   - [5.2 Physical test sequence](#physical-test-sequence)
     - [5.2.1 U1 first article](#u1-first-article)
     - [5.2.2 M5, M6 and transmission](#m5-m6-and-transmission)
     - [5.2.3 Inspection and complete arm](#inspection-and-complete-arm)
   - [5.3 Test plan and scorecard](#test-plan-and-scorecard)

6. **[Physical Test Suzhou](#physical-test-suzhou)**
   - [Animated U, M and guide assemblies](Physical%20Test%20Suzhou/README.md#exploded-views)
   - [6.1 Print order and individual projects](Physical%20Test%20Suzhou/README.md#plate-sequence)
   - [6.2 U1–U4 mechanical retention](docs/installation_guide.md#u1-with-stock-m2-hardware)
   - [6.3 M5 and M6 station assignments](Physical%20Test%20Suzhou/README.md#station-allocation)
   - [6.4 PA12 settings and checks](Physical%20Test%20Suzhou/README.md#bambu-studio)
   - [6.5 Screws, nuts and pins](Physical%20Test%20Suzhou/README.md#stock-hardware)
   - [6.6 Test K5 eyes and GB seats](Physical%20Test%20Suzhou/README.md#pin-fit)
   - [6.7 Fit both straight NiTi rods](Physical%20Test%20Suzhou/README.md#rod-fit)
   - [6.8 Assembly and measurements](docs/installation_guide.md#revision-b-split-body-build)
   - [6.9 R3 single-module test bench](#r3-single-module-test-bench)
   - [6.10 Superseded Suzhou builds](Physical%20Test%20Suzhou/Archive/README.md)

7. **[Project directory and archives](#project-directory-and-archives)**
   - [7.1 Design files and simulations](#design-files-and-simulations)
   - [7.2 Reports and test records](#reports-and-test-records)

## Design overview

The latest inspection study began on **12 December 2026**. The separate structural study and the [physical test plan](nextstep/physical_tests/ASRC_Physical_Test_Plan.pdf) remain applicable. The project has no hardware release.

### Latest simulation result

#### Wing inspection routes

**12 December 2026 · Single-oval mission.** The 19-visit schedule retains twelve groups and reorganizes another 68 fasteners from eight visits into seven. Each visit serves 3–29 targets. Visit 15 crosses from A2-035 on the upper skin to A1-036 on the lower skin. Five extra waypoints resolve a rejected probe sweep. A1-052 completes the list at 45:06.507. The arm finishes withdrawing at 45:19.946.

- [24,043 logged states and 24,755 sweep checks](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/summary.json) cover entry, in-bay travel, withdrawal and 18 exterior transfers. The rear frame rotates 0° during each visit. The maximum simulated rear displacement is below 0.000001 mm.
- [The full trajectory](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/segments.csv) reaches 2.50073–25.99927 N across 12 tendons. The largest M5 and M6 bends are 97.99932° and 23.99960°. The nominal limits are 2.5–26 N, 98° and 24° respectively.
- [Margin sensitivity](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/additional_guards.csv) changes the interpretation. Only **46 of 168** stationary poses retain an additional 0.01 N in force, 0.01° in bend, 0.01 mm in clearance and 0.01 mm in front range simultaneously. This diagnostic gives no hardware safety factor.
- The [3,405-step reference cycle](#full-motion-cycle-and-rope-tensions) below is a different experiment. Its peak load, tank clearances and time base do not apply to the 19-visit scan.

<a id="4-december-2026"></a>
<a id="4-december-2026--evening-report-contact-aware-bend-redistribution"></a>
<a id="latest-simulation-result--4-december-2026"></a>

#### M5 contact and structural trade-off

**4 December 2026.** **M5 rod contact cleared at six simulated holds.** At six poses in the ±175° yaw manoeuvres, changing how the winches shared the load cleared the NiTi backbone rod from the M5 bore. The sum of the four M5-anchored B-rope tensions fell from 42–47 N to 12–15 N. The 500 g head kept its pointing direction while its position moved 30–67 mm.

| Quantity at the six selected poses | Result with the revised commands |
| --- | --- |
| Backbone contact | M5 contact force fell from 25.8–37.1 N to **0 N**, with **0.088–0.283 mm** of clearance. M6 also stayed clear at all six poses. |
| Head and tank | Pointing error ≤ **0.042°** and tank clearance ≥ **6.0 mm**. Peak NiTi rod strain fell from a previous maximum of 3.40% to **2.28–2.48%**. |
| Rope and structure | Peak rope tension rose from about 18 N to **69–127 N**. M6 bent to **59–62°** and its PA12 crown strain rose from 1.89–2.21% to **2.64–2.76%** on the 0.5 mm gauge. The screening value is 1.2%. |
| Alternative tested | Capping M6 bend at about 50° reduced crown strain to **2.20–2.24%**, left **0.24–1.47 N** of M5 contact, and required about **249 N** peak rope tension at two key poses. |

This study used a 250 N controller ceiling. The earlier wing study used a 30 N ceiling. The 19-visit schedule uses a 26 N ceiling. A usable command sequence must limit M5 contact, M6 strain and A-rope tension together and then complete a full-motion replay. The six holds have no hardware validation. [Evening report](reports/daily/Evening_Report_2026_12_04.md) · [Six accepted poses](simulations/u4m2/lanes_20261113/evening_20261204/results/accepted_states.md) · [Study and reproduction commands](simulations/u4m2/lanes_20261113/evening_20261204/README.md)

### Robot configuration

Four PA12 U modules and two M modules form a **576 mm** front. Each module is **96 mm** long. Each U module has four NiTi leaf springs. Each M module has its own **Ø1.80 mm NiTi backbone**, with a 66 mm free span between the end sleeves. The head and adapter share the **500 g** budget.

| Rope group | Lane radius | Termination |
| --- | ---: | --- |
| A, four Ø2 mm ropes | 21 mm | U4 distal disk |
| B, four Ø2 mm ropes | 24 mm | M5 distal disk |
| C, four Ø2 mm ropes | 28 mm | M6 distal disk through the shared M5/M6 passage |

M5 and M6 each have stations at −24, −12, +12 and +24 mm from the module centre. The inner M5 pair uses retained rotating seats. The other six stations use fixed guides. The archived motion cycle used 0.15 mm inner M6 bond gaps. The fit candidate uses 0.25 mm sockets at those two stations. The clearance model of the front uses a 63 mm body envelope and separate adapter geometry. The final sensor housing, harness and telescopic rear still need measured interfaces. [Configuration and assembly](docs/installation_guide.md#build-configuration) · [Module and guide CAD](cad/README.md) · [Design limitations](docs/limitations.md)

[Back to contents](#contents)

## Motion and control

### Full motion cycle and rope tensions

The nominal closed loop reached **1,380/1,380** reference targets through loaded straightening, insertion, right and left yaw with returns, upward and downward pitch with returns, and withdrawal. Neutral elevation is +20°. On 28 November the solver replayed the archived winch lengths with the U1 trial's added mass and original effective stiffness. That recheck covers **3,405 states in 11 phases**, distinct from the six revised M5 holds above. [Closed-loop report](reports/projects/motion_control/Yaw_Pitch_Closeout_2026_11_19.md) · [Fixed-winch recheck](simulations/u4m2/lanes_20261113/closeout_20261128/README.md)

#### Tracking and tank clearance

| 500 g recheck | Result |
| --- | --- |
| Head motion | Both ±175° yaw turns and both ±90° pitch targets were completed. Signed forward/up pitch reached **+89.946° / −90.072°**. The worst 3D pointing error over the cycle was **0.507°**. |
| All twelve ropes | **2.901–21.554 N** over 40,860 readings. The minimum was C-down at loaded start, step 0. The maximum was C-up during the upward-pitch return, step 2,432. |
| Wall clearance after allowance | Minimum body/adapter bounds were **8.055 / 8.629 mm** at the sampled poses and **7.089 / 7.446 mm** across the 3,404 interpolated intervals. Both stayed above the 5 mm criterion. |
| Numerical stability and sensitivity | **18/18** independent CAD and tangent checks passed. A positive tangent establishes local quasi-static stability. In a separate pitch-up test, reducing rope axial stiffness by 20% dropped C-down to **1.389 N**, below the 2.5 N floor. |

#### Rope tensions at the four turns

At the four turns, the entries below give **up / right / down / left** tension in newtons for each rope group. The CSV also includes every return, winch command and head pose. [Event rows](simulations/u4m2/lanes_20261113/closeout_20261128/results/mission/events.csv) · [Full per-step data](simulations/u4m2/lanes_20261113/closeout_20261128/results/mission/per_step.csv.gz) · [Force and clearance plot](simulations/u4m2/lanes_20261113/closeout_20261128/results/mission/mission_overview.png)

| Turn | A ropes (N) | B ropes (N) | C ropes (N) |
| --- | --- | --- | --- |
| Right yaw +175° | 12.63 / 7.48 / 3.05 / 3.35 | 17.61 / 14.04 / 3.16 / 10.51 | 17.07 / 8.74 / 3.14 / 12.99 |
| Left yaw −175° | 12.29 / 3.35 / 3.07 / 7.65 | 17.70 / 10.52 / 3.22 / 14.12 | 17.06 / 13.25 / 3.15 / 8.97 |
| Pitch up +90° | 3.04 / 3.09 / 3.05 / 3.01 | 14.43 / 3.22 / 3.49 / 3.26 | 21.20 / 3.12 / 3.60 / 3.09 |
| Pitch down −90° | 3.00 / 3.09 / 3.09 / 3.00 | 3.64 / 3.21 / 7.94 / 3.27 | 3.49 / 3.13 / 16.81 / 3.10 |

### Steering envelope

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

### Rope routing and reversal

The four C ropes cross from M5 to M6 through individual Ø2.50 mm shared bores. At **217 saved poses × four ropes**, the model checked the complete Ø2 mm rope against both end surfaces. The worst signed gap was **−0.002293 mm**, within the **0.005 mm** mesh allowance at intended bearing contact. All 217 holds re-equilibrated at the same winch lengths. Physical friction and wear at the bellmouths remain unmeasured. [Shared-bore result and pull-through fixture](reports/projects/rope_routing/M5_Seat_and_Shared_Bore_2026_11_19.md) · [Rope and CAD checks](simulations/u4m2/lanes_20261113/shared_bore_20261119/results/summary.json)

With assumed friction **0.15** and drum play **0.10 mm**, the original commands fell below the 2.5 N tension floor at **794/3,405** states. A direction-aware take-up passed **7,084/7,084** first-mission states in the matched model. Simply reversing startup for the next block allowed tension to fall to **2.305 N**, with **186** breaches. An active reset raised the second-block minimum to **2.901 N** with **zero** breaches. Winch-side and distal force during reversal still need simultaneous measurement. [Transmission and take-up results](reports/projects/extreme_tests/Extreme_Simulation_Round_2_2026_11_19.md) · [Repeated-duty results](reports/projects/extreme_tests/Free_Space_and_Service_Life_2026_11_20.md#repeated-normal-duty-and-working-life)

[Back to contents](#contents)

## Inspection coverage

### Wing fasteners

[![Map of 168 fastener centers and visit assignments across the lower skin, upper skin and end panel](simulations/u4m2/lanes_20261113/wing_stationary_20261212/delivery/Coverage.png)](simulations/u4m2/lanes_20261113/wing_stationary_20261212/delivery/ASRC-168-Fixed-Mount-Plan.pdf)

#### Verified routes by area

| Registered panel | Target IDs | Simulated captures in shared visits | Remaining |
|---|---:|---:|---:|
| A1 · Lower skin | 80 | 80 | 0 |
| A2 · Upper skin | 63 | 63 | 0 |
| A3 · End panel | 25 | 25 | 0 |
| **Total** | **168** | **168** | **0** |

Each ID has a [separate capture record](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/captures.csv) with five camera rays, five heating rays and a nine-point working-distance check. The set count says nothing about the percentage of tank surface scanned. The three CAD panels share a frame. Missing walls use 5 mm simulation closures. Both circular openings are blocked.

#### Access limits and mission schedule

[The 19 visits](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/visits.csv) begin and end below the tank. Each hold reserves 1.5 s for settling and 10 s for heating and imaging. The nominal clock includes 32:12 of dwell and 13:07.95 of motion. Actual latching, setup, acceleration and thermal recovery times remain unknown. [All 18 external transfers](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/transfers.csv) occur after full withdrawal.

Sixteen visits use axial movement during scanning. Allow **204.39 mm** for the largest scan span, **576.94 mm** for the largest single visit including insertion and withdrawal, and **588.06 mm** across the entire schedule including exterior changes. Verify fixture travel, support stiffness, feed alignment and external obstructions before a bench run.

#### Visit and time comparison

| Rear fixed during each visit | Insertions | Peak internal span | Nominal time |
|---|---:|---:|---:|
| [Depth locked during scans](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/locked/visits.csv) | 29 | 0 mm | 51:39.68 |
| [Short feed](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/short/visits.csv) | 23 | 38.40 mm | 48:43.50 |
| [Moderate feed](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/balance/visits.csv) | 22 | 84.07 mm | 46:57.28 |
| [Previous rapid schedule](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/fast/visits.csv) | 20 | 203.00 mm | 45:55.23 |
| [Selected schedule](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/visits.csv) | **19** | **204.39 mm** | **45:19.95** |

The selected schedule saves **35.28 seconds** over the previous 20 visits. A [19-ID incompatibility witness](simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/selection.json) and an integer assignment agree on the minimum for **365 saved candidate visits**. Alternative mounting positions or newly solved poses could change this minimum.

#### Inspection history

| Earlier experiment | Why it differs |
|---|---|
| [90](simulations/u4m2/lanes_20261113/wing_three_port_20261202/README.md) · [114](simulations/u4m2/lanes_20261113/wing_access_20261211/README.md) · [127](simulations/u4m2/lanes_20261113/wing_steering_20261212/README.md) · [144](simulations/u4m2/lanes_20261113/wing_corridors_20261212/README.md) | Individual round trips on source panels under different access assumptions. [Earlier 127-target replay](simulations/u4m2/lanes_20261113/wing_steering_20261212/results/ASRC-Wing-Inspection-2026-12-12.html?raw=true). |
| [Round opening trials](simulations/u4m2/lanes_20261113/wing_tension_20261212/README.md) | Alternative access and relaxed loading. The selected schedule uses the oval only. |
| [17 visits](simulations/u4m2/lanes_20261113/wing_oval_20261212/README.md) · [14 visits](simulations/u4m2/lanes_20261113/wing_limits_20261212/README.md) · [12 visits](simulations/u4m2/lanes_20261113/wing_reserve_20261212/README.md) | The rear support could move during scanning. The shorter counts require a different mechanism. |

### Intact test tank

The separate, two-opening test fixture has **345 fasteners** and a defined **4.933 m²** wall mask. The handover replay credits **73/345** fasteners with a complete simulated route and geometric capture. It records **442 exposures across 184 passes**. On the 5 mm area grid, **0.6084 m²** was captured, or **12.33%** against the **95%** objective.

Of the 272 open bolts, 52 have a qualifying probe pose but lack a complete route, 218 failed the enclosure or final optical check in the sampled poses, and two lacked a qualifying camera-and-heater pose. The nominal camera visibility upper bound for this mask is **92.13%**. The induction coil supplies heat and the infrared camera observes the response. Physical defect sensitivity remains unmeasured. [Intact-tank replay and audit](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/fastener-inspection.html#fixture-audit) · [345-bolt evidence register](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/assets/test-tank-fastener-checks.csv)

[Back to contents](#contents)

## Mechanical design and durability

### U modules and NiTi joint

In the four-blade U1 load-sharing model at step 1,510, the blades carried **41.53 N** and the PA12 cage **50.79 N** of compression. Peak tensile blade strain was **0.492%** for the stated tab and cage stiffness assumptions. Physical tab stiffness and cage load share still need measurement. [Load-sharing model and results](simulations/u4m2/extreme_tests/round2_20261119/results/u_structure/u_assembly.json)

The first mechanical joint fits **one U1 NiTi Leaf 02**. Its two PA12 seats, shoulder keys and recessed proximal shoe transfer compression into the lip of its own disk. In straight CAD, the heel travels **0.060 mm** to the shoe and the shoe travels **0.050 mm** to the lip. At lip contact, **0.07776 mm** remains to the seated screw head and **0.090 mm** to the mating face. Nominal reversal play across both ends is **0.610 mm**. The mass estimate adds **2.226 g** at U1. The other blade positions still need separate fit and load evidence. [Joint sections and fit checks](cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md) · [Leaf 02 machining geometry](cad/manufacturing_setup/U_leaf_spring_02.step)

### M5 seats and M6 guides

#### M5 seats and bore contact

| Component and question | Result and remaining limit |
| --- | --- |
| **M5 retained seats.** Can the guide follow the web? | A **0.15 mm hub chamfer** moved the nearest pair from the returning rib and hub to the rib and fork in the critical bend. At the +12 mm station the refined gap increased from **0.04152 to 0.07483 mm**. The seat uses a Ø0.60 mm pin. In the separate P3 fixture, reducing the pilot bore from Ø1.50 to Ø1.46 mm reduced nominal free reversal by **67%**. Pin restraint and web motion need two-view bench measurements. [Seat comparison](reports/projects/rope_routing/M5_Seat_and_Shared_Bore_2026_11_19.md) · [P3 fixture results](simulations/u4m2/lanes_20261113/p3_pin_fixture_20261119/README.md) |
| **M5 rod and PA12 bore.** Where does contact concentrate? | In the archived yaw states the rod bears on two facing bore edges. The local elastic screen gave peak pressure of **190–814 MPa** at ring 0 for edge radii from 0.05 to 2 mm. The maximum subsurface stress was **1.8–8.9×** the 50 MPa PA12 reference. Rounding alone left an overload. Across the 64 resolved contact states in the M5 strain study, the contact-loaded 0.5 mm gauge reached **4.10%** at the crown and **2.63%** at ring 1. [Resolved edge loads](reports/daily/Evening_Report_2026_11_30.md) · [PA12 strain envelope](reports/daily/Evening_Report_2026_12_01.md) · [Local stress study](reports/daily/Evening_Report_2026_12_02.md) |

#### M6 guides and crown strain

| Component and question | Result and remaining limit |
| --- | --- |
| **M6 guides and adhesive.** Does the guide clear the moving body? | The **0.25 mm** inner socket candidate cleared the nominal body at both stations over **3,405 states**. Refined tilt checks near the phase minima found **0 contacts in 776 probes** at the tested ±0.2° tilts. The crowned land's smallest reported gap across the two stations was **0.0784 mm**. Modelled area-mean axial bond shear was **2.48 / 3.60 MPa** at assumed adhesive shear moduli of 0.5 / 1.5 GPa. As-printed tolerances, cured tilt and adhesive resistance remain open. [Whole-mission bond loads](reports/daily/Evening_Report_2026_11_25.md) · [Tilt checks](reports/daily/Morning_Report_2026_11_26.md) |
| **M6 backbone and crown.** Where does the body strain govern? | The coupled 183-state study found **no rod/bore contact** and up to **1.71%** NiTi bending strain. On the archived mission the corrected 0.42 mm crown profile reduced PA12 gauge strain from **2.208% to 2.085%** on one mesh and **2.201% to 2.112%** on the finer tier. The supported reduction is **4–6%**. Both exceed the 1.2% screen. The revised December holds raise crown strain further. [Backbone clearance and support](reports/daily/Morning_Report_2026_11_27.md) · [Corrected crown comparison](reports/daily/Evening_Report_2026_11_28.md) |

Guide position also affects steering. In a separate compliant-support model at three loaded holds, M6 C-rope hole centres moved **2.07–2.18 mm**. With the original winch lengths the head missed by **1.509–1.563°**. Recentering the routing and correcting the winches brought the error to **0.028–0.197°** in those six cases. [Guide displacement and command corrections](simulations/u4m2/extreme_tests/round2_20261119/results/motion_limits/disturbed_holds.json)

### Strength and service life

| Question | What the available evidence supports |
| --- | --- |
| Where is the structural risk highest? | At −175° yaw on the studied outward leg, the M5 steel pin reached **382.1 MPa** elastic bending demand and a PA12 web reached **8.92%** local tensile strain. A separate normal-duty left-return case produced **372.6 MPa** pin demand. The remote web and supported pin are distinct measurement locations. |
| Is there a fracture angle or a system safety factor? | Using **205 MPa** as an annealed-304 comparison gives a pin yield-to-demand ratio of **0.54** at −175°. That reference was first crossed on the sampled left-out path between **−109.688° and −110.625°**. Installed pin grade, PA12 fracture strain, rope/crimp pullout and adhesive strength remain unmeasured. Hardware fracture angle and system safety factor are open. |
| How long will it operate? | For **10,000** modelled active-reset blocks, the governing C-up winch-end rope channel requires **5.722 N alternating capacity at one million cycles**, under the slope-5 damage law. An assumed 5 N specimen capacity gives about 5,095 blocks for that one mode. An installed service life needs matched fatigue curves, wear, slip, creep and tests to failure or recorded runout. |

[Strength, fracture and repeated-duty report](reports/projects/extreme_tests/Free_Space_and_Service_Life_2026_11_20.md) · [Component demand table](simulations/u4m2/extreme_tests/design_limit_sweep_20261122/component_stress_sweep.csv) · [Fatigue channels](simulations/u4m2/extreme_tests/design_limit_sweep_20261122/fatigue_demand.csv)

[Back to contents](#contents)

<a id="prototype-cad-status"></a>
<a id="next-steps"></a>

## Prototype

The [first two module builds](Physical%20Test%20Suzhou/First_Prototypes/README.md) document the Suzhou assembly milestone. The U prototype uses trial PA12 springs. Use the specified NiTi parts for the metal leaf test below and keep the two sets of measurements separate.

### Fabrication and assembly readiness

The one-piece reference has **62 prototype PA12 pieces across 23 part entries**. For the new split bodies, use [Physical Test Suzhou](#physical-test-suzhou) and its separate parts list. All 32 audited geometry entries were watertight. Nominal checks passed on seven face joints, twelve straight rope routes and two backbone passages. **None of the six one-piece fixed guide frames has a verified rigid installation path** among the tested translations. Split sectors have geometric paths at the four ±24 mm stations. The two inner M6 stations, sector joining, tool access and tolerance still need verification. These results support coupon manufacture and fit trials. Full-arm assembly and loaded operation remain open. [Print list and assembly guide](docs/installation_guide.md) · [Part-by-part CAD audit](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/assets/release/build-verification.json) · [Split-guide trials](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/assets/release/guide-split-screen.json)

### Physical test sequence

The 10 December plan starts with the U1 Leaf 02 and two printed PA12 seats. Use the exact Leaf 02 STEP for this sample. The available profile DXF was derived from Leaf 01. The machining handoff still needs the selected machine, postprocessor, material lot and finishing process. [NiTi machining handoff](docs/niti_file_to_machine_setup.md) · [U1 parts and fixture](cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/README.md)

#### U1 first article

Test three slow reversals at ±2 N in the exposed fixture, then ±5 N if clear, then ±2 N with the mating witness. Confirm the shoe reaches its own PA12 lip first. Both measured gaps must stay positive after subtracting their individual uncertainties. Record local motion, backlash, stiffness, permanent set and damage. The scorecard is on **HOLD** awaiting physical readings. Passing advances that design to a supported whole-U fit trial.

#### M5, M6 and transmission

Measure signed P3 pin and web motion, M6 guide movement and crown strain, bond slip, and rope force on both ends through reversal. Use calibrated, synchronised channels before progressing to a loaded assembly.

#### Inspection and complete arm

Verify the heating and imaging recipe on known sound and defective coupons. Then run the 500 g dry cycle with the actual head and harness, twelve rope loads, 3D pose, gaps and per-target images. Repeated-duty specimens establish life and failure mode.

### Test plan and scorecard

[Printable test plan (PDF)](nextstep/physical_tests/ASRC_Physical_Test_Plan.pdf) · [Editable plan (Word)](nextstep/physical_tests/ASRC_Physical_Test_Plan.docx) · [Measurement workbook and scorecard (Excel)](nextstep/physical_tests/ASRC_Bench_Measurements.xlsx)

[Back to contents](#contents)

## Physical Test Suzhou

**C10 · U1–U4 option B with shaped NiTi · M5 and M6 with K5 Ø1.48 mm and N8 Ø2.30 mm**

[**Download the C10 print kit**](Physical%20Test%20Suzhou/ASRC_C10_Final_Print.zip?raw=true) · [Exploded views and plate sequence](Physical%20Test%20Suzhou/README.md#exploded-views) · [Guide](Physical%20Test%20Suzhou/Print_and_Assembly_Guide.pdf) · [Register](Physical%20Test%20Suzhou/Build_Register.xlsx?raw=true) · [Labels](Physical%20Test%20Suzhou/Part_Labels.pdf) · [Stock hardware](Physical%20Test%20Suzhou/README.md#stock-hardware)

Start with the C9-N8 rod coupons. Test the Ø1 × 6 mm pins in the Ø1.48 mm Q5 and K5 holes, then check both guide types. Keep the guide seats at 1.32 × 1.24 mm and the four NiTi rod sockets at Ø2.30 mm. Record the actual fit before moving to each full plate.

| Step | Files | What to check |
|---|---|---|
| 1 · Test | [Eight stages](Physical%20Test%20Suzhou/README.md#trial-parts) and [63 bench checks](Physical%20Test%20Suzhou/01_Connection_Tests/Bench.csv) | Test the bare rods, both pivot types, rib seats, tabs and supported interfaces. |
| 2 · Print | [14 build plates](Physical%20Test%20Suzhou/README.md#full-queue) and [part IDs](Physical%20Test%20Suzhou/Part_Index.csv) | 116 body prints, 18 reusable tools and two interface samples. Build plates total 289.06 g and 74 h 39 min. |
| 3 · Fit | [Assembly sequence](docs/installation_guide.md#revision-b-split-body-build) and [32 pin positions](Physical%20Test%20Suzhou/03_Assembly/Pins_32.csv) | Check pin play and removal, dry seating and 12 opposed screw-head pairs. |

[Validation](Physical%20Test%20Suzhou/06_Validation/README.md) covers all 22 projects, 178 objects and 11,776 straight M geometry pairs. The smallest K5 toolpath estimate is 1.425 mm. Actual fit and retention still require testing. Keep the build unloaded. [Held interfaces](Physical%20Test%20Suzhou/03_Assembly/Connections_988.csv) · [Separate PA12 leaf experiment](Physical%20Test%20Suzhou/Experimental/PA12_Leaf_Bench_Only/README.md) · [Archive](Physical%20Test%20Suzhou/Archive/README.md)

### R3 single-module test bench

[**R3 bench and 3D views**](Physical%20Test%20Suzhou/Bench_R3/README.md) · [Three trial plates](Physical%20Test%20Suzhou/Bench_R3/ASRC_Bench_R3_Start.zip?raw=true) · [Full bench kit](Physical%20Test%20Suzhou/Bench_R3/ASRC_Bench_R3.zip?raw=true) · [22-page guide](Physical%20Test%20Suzhou/Bench_R3/05_Assembly_Guide/R3_Print_and_Assembly.pdf)

Fit one U or M module at a time. Start with **BT01** (28.88 g of PLA+). The example three-axis queue includes the trials and dummy, totalling **18 plates, 45 pieces, 1,160.36 g and 41 h 39 min** in the slicer. Measure the instruments before choosing shims.

The bidirectional force gauge pushes on P04 for X and Y bending and on P05 for Z compression. **Unloaded fitting only.** P25 checks eye fit only. No load rating or physical measurement is available.

[Back to contents](#contents)

<a id="daily-updates"></a>
<a id="earlier-results"></a>
<a id="earlier-studies"></a>
<a id="project-index"></a>

## Project directory and archives

### Design files and simulations

| Looking for | Start here |
| --- | --- |
| A component, input or supplier file | [Project index](docs/project_index.md) · [CAD catalogue](cad/README.md) · [Material data](data/materials/README.md) · [Repository map](docs/repository_map.md) |
| Project films and editable 3D scenes | [Reach the Unreachable](docs/media/inspection-in-motion/reach-the-unreachable/README.md) · [Frame guide](docs/media/inspection-in-motion/reach-the-unreachable/ASRC_Frame_Guide.jpg) · [Archive](docs/media/inspection-in-motion/README.md) |
| A solver, dataset or replay | [Simulation catalogue](simulations/README.md) · [3D mission handover](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/#mission) · [Offline free-space replay](simulations/u4m2/extreme_tests/free_space_20261120/results/replay/ASRC-500g-3D-Replay.zip?raw=true) |

### Reports and test records

| Looking for | Start here |
| --- | --- |
| A report or an earlier result | [Daily editions by date](reports/README.md#daily-editions) · [Weekly presentations and replays](reports/README.md#weekly-presentations-and-motion-replays) · [Original dated timeline and source links](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/e68cad93d62559ca4e3002bbd1e5fc598b481b6b/README.md#daily-updates) |
| Suzhou split-body trial | [Print package and plate maps](Physical%20Test%20Suzhou/README.md) · [Fit procedure](docs/installation_guide.md#revision-b-split-body-build) · [CAD checks](cad/lanes_u4m2/split_B/README.md) |
| A prototype decision or test | [Physical bench programme](nextstep/README.md#physical-bench-tests) · [Design limitations](docs/limitations.md) |

[Back to contents](#contents)

---

**Copyright © 2026 CHEN Qianjin and Michelangelo.** [All Rights Reserved.](LICENSE)

For research collaboration, licensing or permission to reuse materials, please contact the copyright holders.
