# Reproduce the constrained inspection study

Working source base `17bffd992778b813bc5512098c68aeeea28f11ea` with the local single-oval study, limited-load search and their supporting code. The self-contained kit preserves the relative repository layout. No new hardware measurements were taken.

## Start here

* Open the [HTML](results/ASRC-168-Constrained-Replay.html) locally in a current browser with WebGL and gzip DecompressionStream. At first it shows an exposure in progress. Use **Restart mission** and **Play** for the approach from below. Change schedules to compare the earlier balanced, first constrained, grouped and selected plans. Use a target ID to jump to a record. The sliders screen entire passes by the stored command peaks. They never recompute or modify the route.
* The HTML needs no network, API key, external file or Python installation. [Browser test](results/browser.txt) used the complete HTML in an offline Chromium page at desktop and mobile sizes. The four schedules, view counts, channel counts, camera controls, three tighter limits, progress and export controls were exercised.
* Extract the full kit before running any command. Use Linux with a C++17 compiler, Python 3.12 and the [model dependency versions](../wing_oval_20261212/requirements.txt). The working versions were Python 3.12.14 and GCC 14.2.0. For the optional PDF install ReportLab 4.4.9. Set `ASRC_FONT_DIR` to a folder containing Liberation Sans Regular and Bold TTF files if they are outside the usual Linux directory. The browser test uses Playwright with Chromium.
* Run from `simulations/u4m2/lanes_20261113/wing_limits_20261212` in a copy of the extracted kit. Keep assertions enabled. To verify archive integrity first, run `sha256sum -c SHA256SUMS` from the extraction root.

## Verification

```sh
python validate_caps.py
python recheck_caps.py --rank-only
python recheck_caps.py --geometry-only
python recheck_caps.py --half
```

1. [Ledger check](results/validation.txt) cross-checks all three constrained schedules, the earlier baselines, CAD and state hashes, fastener IDs, hold durations, return poses, travel budgets and pass limits. It checks every midpoint ID, force channel, residual, tangent and sweep return code plus the 13 exterior timing rows. It refreshes the derived fixture, rear support, comparison, headroom and limit tables.
2. [Ranking check](results/ranking_check.txt) re-evaluates all 14 final row partitions using saved station paths, tests the exact target union and recomputes the open exterior setup order. This operation verifies times and ranking. Only the selected candidate proceeds to the final full mission audit in this comparison.
3. [Geometry replay](results/geometry_replay.txt) compiles the original sweep library in a temporary directory and repeats the 969 moves and all 168 imaging checks using archived equilibrium data. The source STEP and registered collision mesh are separate artifacts. The sweep uses the mesh.
4. The final command rebuilds all forces and tangent stiffness from the saved rod coordinates and winch lengths at the selected checkpoints, then solves 328 new fixed-winch midpoint equilibria. It avoids a new inverse search. Omit `--half` to skip the midpoint rerun. Add `--variant all` to recheck all three schedules, with midpoint coverage for the selected schedule only.

The production audits used independent force reconstruction or matching, hash-checked state receipts. The [midpoint run](results/midpoint_checks.txt) covers all active transitions. The portable kit additionally reproduced the complete selected geometry, the full ranking and [all eight midpoint solutions in Run 02](results/portable_sample.txt). The complete combined `--half` command was not repeated in that clean directory. The replay uses temporary outputs. Identical costs may yield a different traversal order on other optimizer versions.

The following optional commands rebuild the viewer and brief and test the saved replay.

```sh
python viewer_caps.py
python brief.py
python check_caps_view.py
```

## Data conventions

* [Pass table](results/passes.csv) gives the ordered targets and profile key. [Capture table](results/captures.csv) gives per-target timing, orientation, standoff, optical results and 12 loads. Times in each pass are seconds from its start. The cumulative capture clock excludes exterior repositioning.
* [Command table](results/commands.csv) starts at time zero for each pass. Later lines give the endpoint and clearance bounds for the preceding stage. A, B and C each have up, right, down and left channels. N denotes tension and mm denotes paid-out rest length or Cartesian distance. The head point is the probe attachment. The lens is 12 mm forward and the front face is 66 mm forward. Y is up. Yaw runs from +X toward +Z and pitch toward +Y.
* [Midpoints](results/midpoints.csv) use the zero-based profile index and its immediate successor. Reversing an entry reuses the same equilibrium sequence. A zero return code on each half indicates a successful envelope check. The maximum node difference is relative to the chord midpoint. [Headroom](results/headroom.csv) uses the original saved command samples. Midpoints are reported separately.
* [State inputs](results/states/) serve all three constrained plans. Match the hashes in the corresponding metrics file. A historical `infN` name identifies the original seed family. Final acceptance always tests actual forces, even for reused profiles. `ASRC_FREE_M6=1` lets the generic evaluator inspect the complete search domain. The constrained audit explicitly rejects over-limit values.
* [Search archive](results/search/) contains the single-oval inputs, explored fits, reached station trees, route alternatives and selected logs. It includes rejected proposals. Only the audited schedules and their ledgers count toward coverage. A negative two in the joint fit logs means the probe clearance guard failed. The Boolean is the optical check. A profile log line beginning with `certified` covers the state reconstruction alone.

## Method and selected experiments

The [prior single-oval notes](../wing_oval_20261212/REPRODUCE.md) describe panel registration and mesh provenance. The current search retains those transforms and the same U4 + M2 plant. The fit and refit scripts use constrained corrections to the force state, paid-out lengths, mounting orientation and root placement. The joint fitter shares a gravity-loaded shape between multiple poses. The entry and exit searches test interpolated geometry against the registered bay. The network solver compares shortcuts, closes shortest paths and solves tours using integer programming and subtour cuts. The final selector minimizes within-pass time, using exterior time to break ties. The chosen plan also has the lowest estimated combined time in that set.

To explore the two unsuccessful stricter M5 fits, prepare independent scratch space and run the following commands from the study directory. The first trial keeps the inclination fixed. The second tests its mirror. Both are local fits, with no new coverage credited.

```sh
export J="$(mktemp -d)" L="$(mktemp -d)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 ASRC_FREE_M6=1
export PYTHONPATH="$PWD:$PWD/../wing_oval_20261212:$PWD/../wing_tension_20261212:$PWD/../wing_corridors_20261212:$PWD/../wing_steering_20261212:$PWD/../wing_access_20261211:$PWD/../wing_three_port_20261202"
cp -R results/search/inputs/. "$J/"
cp -R results/search/profiles results/search/grid results/search/trees "$L/"
mkdir -p "$L/proposals" "$L/cache"
g++ -O3 -std=c++17 -fPIC -shared ../wing_oval_20261212/swept.cpp -o "$J/swept.so"
python jointfit.py A1-020 3 6 10 14 20 26 34 36 38 --start A1-020_p --label mild --safe .18 --pull .24 --m5 99.78 --m6 26.8 --steps 11
python jointfit.py A1-020 40 46 52 58 62 70 74 76 --start A1-020_p --label mirrorMild --safe .18 --pull .24 --m5 99.78 --m6 26.8 --steps 11
```

Both trial commands were also run from the packaged source. The [repeat trace](results/search/logs/repeated_m5.txt) shows the same final forces, angles and rejection flags as the two original trials. Early costs differ because the final proposal scorer penalizes M5 over the comparison ceiling. Those costs are search diagnostics and receive no coverage credit.

The search was iterative. Some exploratory scripts require additional earlier scratch products or source CAD. Use the saved solutions and replay commands to verify the stated result. Running the exploratory selectors directly can replace local result files. Keep the archive unchanged.
