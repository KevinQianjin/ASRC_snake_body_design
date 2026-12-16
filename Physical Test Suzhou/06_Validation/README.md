# C10 validation and reproduction

Starting body revision [23c9522](https://github.com/KevinQianjin/ASRC_snake_body_design/commit/23c9522aa4cf76530337e5abab0f298419082964). [Environment](Source.json) · [Plate summaries](Slice_summary.csv) · [Per-project records](Slices/) · [Mesh and solid checks](CAD_solids.csv) · [Metal references](Metal_references.csv).

## Decision and traceability

A nominal 1 mm pin bound in the previous isolated printed eye. The next witness admitted the pin tightly. C10 uses the selected Q5 geometry in the K5 blades. The first M prototype has been assembled. Measurements across all 32 pin positions on M5 and M6 are still pending. The revision changes eight installed body meshes. The same 32 hardware addresses, 16 guide halves, four N8 disk sockets and 16 metal leaves remain. Older project prefixes on retained assets are stable IDs.

* All 43 STL files each form one closed volume. The 36 printable STEP solids and four separate NiTi references passed single-solid reimport and validity checks. [Profiles](K5_sections.json) retain the original STEP hashes and 13 section heights. The smallest sampled K5 inscribed diameter was 1.47989 mm. The narrowest sampled outside ligament was about 1.213 mm. These are geometric dimensions. They do not predict fracture or lifetime.
* Bambu Studio 2.8.2.61 reopened and sliced 22 unsliced 3MF projects. All 178 objects were present on their first layer. Object names, STL transforms, mesh closure, XY layouts and reported bounds were checked. Maximum transformed vertex discrepancy was below 0.000002 mm. Minimum plan-view bounding rectangle separation was 4.55 mm. No support features were generated. Inspect bridges on JT02N8, JT03, PL08N8, PL11N8 and PL17 in the preview. A zero warning count does not establish machine or material compatibility.
* [Pin eye estimates](Bore_summary.csv) cover 37 holes × 29 layers including five witness holes. The 32 build throats have minimum estimates from 1.42466 to 1.43223 mm. [Rod estimates](Rod_summary.csv) cover ten sockets × 149 layers. The four full disks have a minimum of 2.245063 mm. The estimate takes twice the nearest positive-extrusion path distance to the nominal centre minus local line width, with straight and arc moves. [Pin layers](Bore_layers.csv) and [rod layers](Rod_layers.csv) exclude thermal and deposition errors, adhesion, first-layer distortion, roughness, shrinkage and material compliance.
* [M fit](M_straight_and_local.json) uses installed meshes and nominal hardware in [local frames](M_check_inputs.json). M5 has 111 bodies and 6,105 pairs. M6 has 107 and 5,671. No overlap exceeded 0.0001 mm³ in the straight, unloaded models. Minimum mesh distances were 0.23995 mm between K5 and pin, 0.22000 mm from K5 to guide and 0.24985 mm from rod to disk. Centred geometric play is a reason to check looseness physically. Local Q5 motion at P1 across four M5 stations sampled −12° to +12° in 1° steps. None of the 2,200 local pair tests exceeded the volume threshold. This is a single detached coupon in a closed station. No whole-body motion or load qualification follows.
* Prior evidence for unchanged hardware and U parts is preserved in [U access](U_checks.json), [U pairs](U_pair_cad.json), [opposed-head data](../03_Assembly/U_head_pairs.csv), [B23](B23.json), [M seating](Seat_access.json) and [metal exports](step_check.json). Legacy T08/T09 labels inside the U checks denote the source U1–U3/U4 geometries. The undersized U4 approach produced eight conflicts. Retainer insertion after threading produced 24. Follow the assembly sequence. No earlier physical pass has been assumed.

## Recheck

From the kit root, run the following before filling in the Excel register. Run in a copy to keep the distributed checksums intact. The stock Python verifier checks hashes, assignments, counts, 3MF names, selected dimensions and stored results.

~~~sh
python 06_Validation/verify.py
python 06_Validation/check_m.py
~~~

To rebuild the two changed mesh types from the repository, use the package versions in Source.json and a new output directory. The original cutters keep the mouths and widen the central throats. Both rebuilt STL hashes were compared with the supplied meshes.

~~~sh
python 06_Validation/make_K5.py Archive/C9_N8/Reference/STEP rebuilt_K5
~~~

For the layer estimates, open the listed projects from Print_Queue.csv with the embedded settings. Slice with Studio 2.8.2.61 using one empty output directory per plate ID under scratch. Use the actual executable path in STUDIO. Run from the kit root. The exported machine code is temporary and must not be sent to a printer without machine-specific review.

~~~sh
python - <<'PY_REPLAY'
import csv, os, pathlib, subprocess
with open('Print_Queue.csv', encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
        out = pathlib.Path('scratch') / row['plate']
        out.mkdir(parents=True, exist_ok=False)
        subprocess.run([os.environ['STUDIO'], '--slice', '0', '--outputdir',
                        str(out.resolve()), str(pathlib.Path(row['path']).resolve())], check=True)
PY_REPLAY
python 06_Validation/check_bores.py scratch
~~~

These numerical checks do not establish physical fit, print quality, fatigue life, rope termination, rod retention, load capacity, final locking or dynamic behaviour.
