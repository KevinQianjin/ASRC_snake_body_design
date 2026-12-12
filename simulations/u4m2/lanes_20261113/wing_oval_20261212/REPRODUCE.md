# Reproducing the single-oval checks

This folder is an experiment in the ASRC repository at `simulations/u4m2/lanes_20261113/wing_oval_20261212/`. Base source revision `17bffd992778b813bc5512098c68aeeea28f11ea`. The experiment and the sibling tension-search helpers are local additions. The replay bundle includes the registered scene, solver inputs and a subset of the upstream source tree in its original relative layout. No remote publication is required to open the HTML.

## Open the results

Use [ASRC-168-Oval-Replay.html](results/ASRC-168-Oval-Replay.html) in a current WebGL browser with gzip DecompressionStream support. No server or API key is needed. The viewer begins partway through the first pass to show an exposure. Use **Restart mission**, then **Play**, to watch insertion from below.

* [Balanced](results/balanced/) is the default. [Mixed](results/mixed/) prioritizes a lower peak load. [Active](results/) favours more steering passes. All use the same target list. The support always matters.
* Each results directory contains `passes.csv`, `captures.csv`, `commands.csv`, `fixture.csv`, `metrics.json`, `mission.json.gz` and `sweeps.json`. Times are simulation seconds, with a local clock per insertion. The elapsed capture time concatenates passes. Winch command lengths are in mm and tension columns are in N. The head point is the probe attachment. The lens lies at +12 mm and the front face at +66 mm along the reported axis. Yaw is measured from +X toward +Z, and pitch toward +Y.
* Fixture spans in the replay use stored positions. The extra check in `fixture.csv` encloses the intermediate motion to within 0.001 mm using a yaw sagitta bound. Absolute fixture positions and paths between setups require further engineering.
* The comparison threshold of 38° applies only when choosing between already screened passes for Balanced. It is not applied during the original shape search.

## Replay from saved inputs

The working environment was Linux x86-64, Python 3.12.14 and GCC 14.2.0. See [package versions](requirements.txt). A C++17 compiler is needed to rebuild the geometric checks. The offline HTML requires no Python environment.

Run these commands from this directory after installing the dependencies. Preserve the original relative directory structure of the source kit.

```sh
python validate.py
python recheck.py --geometry-only --variant all
python recheck.py --variant balanced
```

The first command cross-checks the data ledgers, source hashes, acquisition timing and support spans. It refreshes the three fixture CSVs. The second rebuilds the collision library under a temporary directory. It reuses stored equilibrium values and retests camera and heat rays, motion, entry and return. The last command also rebuilds equilibrium quantities and tangents at the supplied reduced states. It does not run a new inverse search. Use `--variant all` to check all three schedules with recomputed forces. The replay writes its temporary output outside the supplied results.

The main audit evaluated forces and stability at all distinct selected equilibrium checkpoints. Additional schedules reused matching state hashes. A separate clean geometric replay was run on all three schedules. The independent fixed-base receipts use a different adaptive solver and are not counted as extra detections. The browser check used offline Chromium, injecting the complete HTML bytes into a blank page because direct file navigation was unavailable in the managed test browser.

## Search provenance

All retained results are for the new bay. The [registration record](results/registration.json) and [CAD check](results/cad_check.json) include the native source hashes. The supplied STEP export and the mesh share the registered transforms. Untouched original source STEP files are not required for replay. Rebuilding the STEP from the native files requires the three original area STEP files under `STEP_DIR` matching those hashes.

The upstream search code expects the original repository, historical evidence and prepared native mesh inputs in its scratch area. Those older studies are not reproduced by the replay kit. The principal search steps below document the exploration rather than constituting a script to overwrite the archived output.

1. `bay.py` registers the panels and generates the enclosure. `assembly.py` exports and checks STEP. `optics.py` screens imaging opportunities against actual CAD face owners. The prior orientation supplies seeds only.
2. `target_search.py` ranked a bank of 1,082 poses. The first search found 131 loaded fits. Additional calls with `--skip-good --rank 1 --end 4` and selected archived leads increased fit diversity. The [245 fit records](results/search/free/) include unsuccessful attempts. `depart.py` tried fixed-base winch withdrawal, including smaller trust regions and the QP fallback. Both [partial and complete proposals](results/search/proposals/) are retained.
3. `verify_bay.py` applied the stricter adaptive fixed-base checks to selected trajectories. `profiles.py` recomputed loaded intermediate states, with maximum checkpoint motion targets of 4–6 mm depending on the family. The reflected lower-panel profile was separately rebuilt with mirrored rod coordinates and exchanged left/right rope channels.
4. `swept.cpp` and `bounds.hpp` implement the mesh queries and swept checks. The library used `g++ -O3 -std=c++17 -fPIC -shared swept.cpp`. `fixture.py`, `cast.py` and `curl.py` searched axial, movable support and actuated entries. `oval_spread.py` sampled gravity-preserving translations and yaws. The lower-panel searches began with 2,048 samples, then 16,384 on open targets, then 65,536 on A1-040. `anchors.py`, `connect.py`, `upperpack.py` and `prefer_steer.py` produced the [station trees](results/search/trees/).
5. `schedule_bay.py` enumerated covering subsets from the candidate library, ordered stations and checked shortcuts. `audit.py` evaluated the complete motions and `blend.py` rechecked the combined selection. `validate.py` verifies the reported ledger. `viewer.py`, `view.js`, `viewer.html` and `check_view.py` build and exercise the offline player. The support motion, elastic response between stored checkpoints, calculated temperatures and real fixture obstructions have not been validated on hardware.

The archived tree set contains the expanded steering search. The earlier Mixed selection is preserved exactly by its own `sweeps.json`. Replaying those plans is the reproducible comparison. Re-running an optimizer on a later, larger candidate set may find another solution.
