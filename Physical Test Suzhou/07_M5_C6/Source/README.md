# Regenerating the C6 geometry and numerical screens

Use an independent checkout of KevinQianjin/ASRC_snake_body_design at d7ba8cf15f193c3f217451ac928fee09a2a98af4. G must point to that checkout with the real CAD and saved simulation files present. The programs read its split_B utilities and source geometry. A different checkout can change the reconstructed contours or sampled results.

C6 uses Python 3.12, the package versions in versions.txt and PrusaSlicer 2.9.2. In a clean virtual environment, start from this extracted Source directory. Keep the rebuild separate from the delivered files. Commands below use Bash.

```bash
export G=/absolute/path/to/ASRC_snake_body_design
export F="$PWD/rebuilt"
export C6_SLICER=/absolute/path/to/prusa-slicer
export PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1
python -m pip install -r versions.txt
python make_c6.py
python assembly_c6.py
python trial.py
python beds_c6.py
python optional.py
python gcode_check.py
python seat_tracks.py
python static.py
python workflow.py
python articulation.py
python floating.py
python build_viewer.py
```

The first command after dependency setup builds all individual solid models. STEP and STL are in the output directory. The withdrawn F1 control is only created in the separate local excluded-F1 directory for comparison. Do not print it. Plate generation uses the assembly and strict 3MF reader in split_B/plates.py. Slicer output under the local slices directory is temporary diagnostic data. Never send that generic G-code to any printer.

The station origin is the guide midplane. Local +X is radial, +Y tangential along the pin, +Z is the module axis. Screw length is measured under the head. A and B are opposite-handed when printed. The reference M5 views only include inner station hardware. Output assemblies use nominal envelopes for head, shank, socket and nut. The static checks apply to the released meshes and straight stock envelopes. The moving checks sample the unbonded sequence. These programs do not regenerate the formatted field manual or manifest.

The baseline fit contains the original split-B ring and end-disk interfaces. Changing hole diameters, pin dimensions, groove depth or clamp positions requires rebuilding the geometry, rerunning the checks and reviewing physical tolerances. The slot calculation clips width-buffered XY paths to the finite pin length, then estimates the radial gap to a centred pin using layer tops. It provides no friction, strength or wear data.
