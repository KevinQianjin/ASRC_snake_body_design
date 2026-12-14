# PA12 trial presets for Bambu Studio 2.8.2.61

**Software check only.** Bambu Lab does not recommend PA on the A1 mini. The stock Generic PA preset excludes this printer. The supplied PA preset is a custom experiment for unfilled white eSUN PA12, 1.75 mm, on the standard 0.4 mm stainless nozzle. No machine was connected. Do not bypass warnings. If a chamber or a bed above 80 °C is required, use compatible equipment. Follow the spool supplier's drying and ventilation guidance.

[Illustrated guide](../C6_PA12_Guide.pdf) · [Three JSON presets](Presets/) · [23 screenshots](Screenshots/) · [Slice record](Slice_check.json)

## Import once

1. Extract the download. Select **A1 mini / 0.4 mm / Standard**. Back up any existing custom presets that have the same names.
2. Open **File → Import → Import Configs**. Select the three files in Presets together. Check the [confirmation](Screenshots/03-Import-result.jpg).
3. Under **Prepare → Project Filaments → Custom**, select **eSUN PA12 Trial**. Verify [PA as the material type](Screenshots/08-PA12.jpg), the [280 °C nozzle and 80 °C PEI values](Screenshots/09-Temperatures.jpg) and the [0–15% part fan](Screenshots/10-Cooling.jpg).
4. Under **Process**, choose the preset below. To load a complete example use **File → Open Project** and retain the project settings. Importing geometry alone can leave the previous process selected. Check the actual printer, plate and material again before slicing. No print-ready G-code is provided.

| Process | Use | Layer | Infill | Brim |
|---|---|---:|---|---|
| 0.12 PA12 General - A1M | [Three-arm comb](Projects/01-General-Comb.3mf?raw=true) | 0.12 mm | 20% Gyroid | Auto |
| 0.10 PA12 C6 - A1M | [C01 trial and first A/B](Projects/02-C6-C01.3mf?raw=true) | 0.10 mm | 100% Rectilinear | Off |

Both use a 0.20 mm first layer, three Arachne walls, 0.40 mm nominal line width, 15% infill/wall overlap, zero XY compensation and no supports. Speeds are 15, 25 and 35 mm/s for first layer, outer and inner walls. The volume limit is 3 mm³/s and flow ratio is 1.00, uncalibrated. Part cooling stays off for three layers, then varies from 0% at 10 s to 15% at 6 s. Forced bridge cooling is off. Check overhangs for sagging. The C6 preset stores the Rectilinear choice as `zig-zag` in this version. [Verify the displayed pattern](Screenshots/17-C6-Infill.jpg).

## Preview before any physical test

- [Comb, layer 17](Screenshots/16-Comb.jpg) · 32 × 18 × 4 mm with a 4 mm hole. The 1.6, 2.0 and 2.4 mm arms had 4, 5 and 6 extrusion paths at X = 98 mm and Z = 2.12 mm. Total estimate **33 layers, 1.23 g, 23 min 10 s**. Check actual bonding after cooling. A continuous path in the preview cannot establish fusion.
- [C01 preview](Screenshots/23-C01-Preview.jpg) · All 14 original objects had first-layer paths. The largest coordinate change in the bounding boxes was below 0.00001 mm. Total estimate **29 layers, 6.20 g, 1 h 54 min 52 s**. This project replaces a second import of C01. Check every groove, the Q2 waist and the temporary paddles. [Use the M5 decision sequence](../07_M5_C6/README.md#what-to-print).
- Stop for peeling, splitting, cracking, curling, blockage or binding. Check drying and flow calibration. A thin arm can consist entirely of wall paths, so increasing fill alone may leave it unchanged. Do not force the pin or apply global hole expansion. Record actual readings in the [blank fit log](../07_M5_C6/Test_log.csv).

The two configured projects were sliced on Linux with Bambu Studio 2.8.2.61. Their estimated times include preparation. Neither project produced support paths or a slicer warning in that run. These results cannot validate printer compatibility, joint clearance, strength or load capacity. C02, C03 and C10 have only the earlier generic screen.
