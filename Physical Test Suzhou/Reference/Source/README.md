# Rebuild and check the all-module Suzhou trial

Use an independent full source checkout at [183506aa32fb3117a19a5eb0e6602a9d739db0f6](https://github.com/KevinQianjin/ASRC_snake_body_design/tree/183506aa32fb3117a19a5eb0e6602a9d739db0f6). That revision contains the original split_B helpers, previous C6 tools, exact trial meshes and the PA12 project settings at their original paths. The new layout archives those inputs. Do not point G at the reorganized tree.

Copy this Source directory into a clean scratch directory. Use Python 3.12 and a clean virtual environment. Install PrusaSlicer 2.9.2 and Bambu Studio 2.8.2.61 with their resources. Set the executable paths to working command-line launchers. Each build needs empty output, slices and studio directories because the Studio stage caches completed conversions. Run from the scratch copy of Source.

```bash
set -eu
export G=/absolute/path/to/pinned-checkout
export F="$PWD/rebuilt"
export PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export C6_SLICER=/absolute/path/to/prusa-slicer
export BAMBU_STUDIO=/absolute/path/to/bambu-studio
export PYTHONPATH="$G/Physical Test Suzhou/07_M5_C6/Source:$G/cad/lanes_u4m2/split_B"
python -m pip install -r versions.txt
python modm.py
python wrench.py
python mk_u.py
python motion.py
python plates_new.py
python tracks.py
python studio_check.py
python studio_paths.py
python register.py
```

The intermediate Plates directory contains only geometry. Projects contains the numbered layouts after importing the saved PA12 configuration and re-slicing. Compare counts, transforms, settings, solid volumes and diagnostic values. ZIP timestamps and STEP headers may differ. Never send intermediate machine code to a printer. Lists and placement cover the default queue. Use [the release guide](../../Print_Guide.pdf) for the physical order and trial conditions.

The scripts build the engineering geometry, evidence and lists. The PDF, packaging and editorial material are separate. The [T01](../Checks/T01_screen.json), [NiTi](../Checks/step_check.json) and [disk seating](../Checks/face_clearance.json) records are carried over unchanged from the pinned checkout. The negative controls in U_checks intentionally retain collisions. Inspect hits and above_threshold in the other cases before accepting any new run.
