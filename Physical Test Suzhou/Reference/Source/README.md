# C8 geometry and file checks

Run from the root of the unmodified [C8 kit](../../README.md) in Python 3. Keep physical measurements in a separate copy of the register. Editing the supplied workbook changes its checksum.

## Inspect the release

```sh
python Reference/Source/verify_kit.py
```

This read-only check uses the standard library. It checks SHA-256 records, project paths, 3MF object names, the 279 numbered entries, matching N and K choices, station assignments and totals for all nine queues. It checks the recorded geometry and slice summaries. It does not run a slicer or measure a printed part.

## Recreate a blank register

Install XlsxWriter and openpyxl. Choose an unused output file.

```sh
python Reference/Source/workbook.py blank_C8.xlsx
```

Both input cells start on HOLD. Use a spreadsheet application with automatic calculation. See the [synthetic checks](../Checks/register_logic.csv) for example outputs. Keep real measurements and decisions separate from the synthetic checks.

## Repeat the axial slide check

The geometry checks used CadQuery 2.7.0, Manifold3D 3.5.5, trimesh 5.2.1 and NumPy 2.5.4. The following command needs the last three packages.

```sh
python Reference/Source/gauge.py > slide_check.json
```

Compare the 18 results with [slide.json](../Checks/slide.json). The centered nominal Ø1.80 mm gauge spans each straight module. Inspect overlap and lower mesh clearance for every combination. These calculations leave manufacturing tolerances, bow, surface roughness and retention untested.

## Rebuild C8 CAD

Use the [archived C7 directory](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/25a964005fc4f5b284430e20f89a98e67001582f/Physical%20Test%20Suzhou) or the extracted C7 kit including its STEP and STL references. In a checkout with the archive present, run the following in a POSIX shell. Use a new output directory so generated files cannot replace measurements or release data.

```sh
export C7="$PWD/Archive/2026-12-14_C7"
export P="$(mktemp -d)"
python Reference/Source/c8_cad.py
```

For the standalone download point C7 to the separate C7 kit first. The script creates 28 new CAD and mesh pairs under P/Reference. It checks section diameters, solid connectivity, volume and B-rep readback. Compare geometry against [cad.json](../Checks/cad.json). Export timestamps can change byte hashes. The released 3MFs contain the intended layouts.

## Estimate free diameter from toolpaths

Use [plates.json](../Checks/plates.json) for the project identifiers, placements and hashes. Work in separate scratch directories for C8 and C7. Split each release's plate dictionary into one JSON record per key at `records/KEY.json` relative to its scratch directory. Re-slice the supplied projects in Bambu Studio 2.8.2.61 with the recorded settings and automatic orientation and arrangement disabled. Save the plain toolpaths as `studio/KEY/plate_1.gcode` in each scratch directory.

* C7 needs PL08 and PL11.
* C8 needs C8-T01 plus JT02, PL08 and PL11 each with suffix N1, N2 and N3.

From the C8 scratch directory, set O to the C7 scratch directory and P to an empty output directory containing Reference/Checks. Run the [bore audit](bore_audit.py) by its absolute path. Compare both generated CSV files with [the summary](../Checks/bore_estimates.csv) and [the layer records](../Checks/bore_layers.csv). These are centered path estimates using commanded line widths. No printer G-code is supplied. See [the evidence notes](../README.md) for scope and limitations.
