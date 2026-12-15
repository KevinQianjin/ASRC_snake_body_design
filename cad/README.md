# CAD sources, prototype parts and reference models

For a bench build, start with the [installation guide](../docs/installation_guide.md). It gives quantities, materials, orientation, purchasable hardware and assembly order. Several studies use the same mesh names. Select parts by module, station and revision.

| Project | Geometry and use |
|---|---|
| Physical Test Suzhou · U1–U4 B and M5–M6 K5 Ø1.48 mm eyes and N8 Ø2.30 mm rod sockets | [Plate sequence](../Physical%20Test%20Suzhou/README.md#plate-sequence) · [STEP references](../Physical%20Test%20Suzhou/05_CAD/STEP/) · [Assembly](../docs/installation_guide.md#revision-b-split-body-build) · [Engineering evidence](../Physical%20Test%20Suzhou/06_Validation/README.md) |
| U bodies and four NiTi blades per module | [28 mm C-lane bodies and spring assembly](lanes_u4m2/guides_v2/README.md) · [Rotatable assembled U module](lanes_u4m2/guides_v2/U_spring_assembly.scad) · [Illustrated installation](../docs/installation_guide.md#2-install-the-u-module-leaf-springs) |
| M5 rotating guide at ±12 mm | [Machined body, forks and retained seats](lanes_u4m2/retained_seat_20261118/README.md) · [Relieved hub sectors](lanes_u4m2/m5_hub_relief_20261119/README.md) |
| M5 test fixtures | [Web coupon and carriage](lanes_u4m2/m5_seat_bench_20261119/README.md) · [P3 pin fixture](lanes_u4m2/p3_pin_fixture_20261119/README.md) |
| M6 guides | [0.25 mm bond-gap candidate for M6 ±12 mm](lanes_u4m2/m6_bond_gap_20261119/README.md) · [Crowned-land candidate (0.06 mm crown)](lanes_u4m2/m6_crowned_land_20261120/README.md) · [V3 guide family including the ±24 mm stations](lanes_u4m2/guides_v3/README.md) |
| Rope exits, anchors and end plates | [Flared end-disk profiles](lanes_u4m2/end_bellmouth_v1/README.md) · [Base, adapter and 28 mm C-lane parts](lanes_u4m2/guides_v2/README.md) · [Earlier 27 mm C-lane design](lanes_u4m2/README.md) |
| Source CAD and tank | [Original U STEP](modules/UniDirectional_96.step) · [Original M STEP](modules/Medium_Stiffness_96.step) · [Tank STEP](tank/tank-v2.step) · [Tank reference images](tank/reference_images/) |
| Earlier visualisations and model reference | [STEP-derived SCAD/STL viewing package](previews/u4m2/README.md) · [500 g solver reference](simulation_reference/u4m2_500g/README.md) · [Superseded prototype record](../archive/superseded_cad/full_length/NOT_THE_SIMULATED_DESIGN.md) |

For the corresponding solver and test outputs, use the [engineering project index](../docs/project_index.md). The [bench test programme](../nextstep/README.md) lists the measurements needed before selecting production hardware.
