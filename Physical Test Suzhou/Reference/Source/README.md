# Reproduce the N8 checks

Start from the unchanged [kit](../../README.md). Use a working copy of the register. Machine settings in the projects are experimental. No ready-to-run machine G-code is included.

## Verify the delivery

From the root of the extracted full kit, run the read-only check with a standard Python 3 installation.

    python Reference/Source/verify_kit.py

It checks the recorded file digests, internal 3MF names, the 225 part IDs, the three 22-plate selections, pin stations, nominal geometry and recorded slice and interference results. It does not run Bambu Studio. The check covers the supplied records and makes no statement about physical properties.

## Generate and check geometry

The source is [C8 at ad53aca](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/ad53acad630f06831423db6f0d999526e1e1108d/Physical%20Test%20Suzhou). Use that extracted kit as the first argument. The repository also keeps C8 under Archive/C8_ad53aca. Use a fresh output directory. The build used Python 3.12.14, CadQuery 2.7.0, manifold3d 3.5.5, NumPy 2.5.4 and trimesh 5.2.1.

    python Reference/Source/n8_cad.py /path/to/C8 /path/to/new_output
    python Reference/Source/gauge.py

The first script modifies only the centre cuts on the N3 disks and creates derived witnesses. It exports nine STEP/STL pairs with the [section checks](../Checks/cad.json). Compare geometry and measures, since STEP headers may vary between exports. The second prints the nominal rod passage results from the supplied mesh and placement records. The complete hardware-pair screen is a saved result from the assembly model, beyond the scope of the standalone passage script.

## Recalculate toolpath openings

Use Bambu Studio 2.8.2.61 to open each of the four projects listed in [the decision](../Checks/N8_decision.json) with its saved process and original coordinates. Slice the single plate in each. Use the generated plain plate_1.gcode from the slice output. Put the four files under studio/C9-N8, studio/JT02N8, studio/PL08N8 and studio/PL11N8 respectively. The script uses the centres and plate transforms in [the plate records](../Checks/plates.json). It expects this slicer's line-width and layer comments and relative extrusion moves. Choose a new output directory.

    python Reference/Source/bore_audit.py studio new_estimates

Compare both output CSVs with the reports under Checks. Toolpaths can change with settings, orientation or version. Physical dimensions must be measured separately.

## Make an empty workbook

The original uses XlsxWriter 3.2.9 and openpyxl 3.1.5. Pass an unused destination path to keep the original register intact.

    python Reference/Source/workbook.py New_Register.xlsx

The sample logic checks are made with synthetic values and are separate from actual inspection results.
