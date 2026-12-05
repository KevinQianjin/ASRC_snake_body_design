# Evening Engineering Report — 2026-12-02

**Run:** the scheduled evening run at 20:01 US Eastern.
- **Start:** **2026-12-02 20:02:38 EST (2026-12-03 01:02:38 UTC)**.
- **Deadline (2 hours):** **22:02:38 EST (2026-12-03 03:02:38 UTC)**.
- **Model:** the configured model is Claude Opus 5.5. The session-metadata tool (`get_session`) was not available in this run, so the serving model could not be independently verified.

**Reporting interval:** from the previous evening run's start, **2026-12-01 20:02:07 EST (2026-12-02 01:02:07 UTC)**, to this run's start cutoff, **2026-12-02 20:02:38 EST (2026-12-03 01:02:38 UTC)**, plus this run's own results.

**Branch:** `claude/great-goodall-1wf2yh`. `origin/main` already contained it through PR #55, so before work began the branch was reset to `origin/main` at `32b7852` (a fast-forward of the branch content).

[Study and commands](../../simulations/u4m2/lanes_20261113/evening_20261202/README.md) · [Next-run handoff](../../simulations/u4m2/lanes_20261113/evening_20261202/HANDOFF.md) · [Summary figure](../../simulations/u4m2/lanes_20261113/evening_20261202/results/evening_20261202_summary.png) · [Previous Evening Report](Evening_Report_2026_12_01.md)

## Summary

- **The local contact stress where the M5 NiTi rod bears on the PA12 hub-ring bore exit edges is now resolved** for edge radii r_e = 0.05–2 mm. This was 1 Dec handoff Priority 1, first stage.
  - **Method:** a half-space boundary-element contact model on the exact rod/rounded-edge gap. It is driven by the 64 resolved contact states from 1 Dec, with envelope forces of 23.9 N on `ring_0` and 13.3 N on `ring_1`.
  - **Convergence:** the solver matches Hertz within 0.5%. The peak pressure converges within **0.10%** between the 128² and 256² grids, and the 0.5 mm strain indicator within 4.4%. The 5% acceptance passes.
- **The elastic contact stress exceeds the PA12 strength at every edge radius that fits the ring:**
  - **Peak pressure:** `ring_0` 814 MPa for a nearly sharp edge (0.05 mm), 303 MPa at 0.5 mm and 190 MPa at 2 mm. `ring_1` 609, 246 and 153 MPa.
  - **Maximum sub-surface von Mises:** **1.8–8.9×** the EOS PA12 tensile strength of 50 MPa.
  - **Shakedown:** peak pressure is **1.1–6.0×** the elastic-shakedown limit (136 MPa).
  - **Allowable force:** for the edge to stay below shakedown, the force would have to fall to ≈ **2.2 N** at r_e = 0.5 mm, **4.5–4.7 N** at 1 mm or **8.8–9.2 N** at 2 mm. The demand is 23.9 N and 13.3 N.
- **Conclusion for the designer gate:** an edge fillet or chamfer alone cannot make the present load acceptable. The PA12 edge is expected to yield, with an estimated plastic flattening of 14–118 µm, and to ratchet or wear under repeated ±175° yaw.
  - The effective levers are to **remove or reduce the contact force** (bend redistribution, now Priority 1), to provide a **conformal line contact** of roughly 1 mm or more of loaded rod length, or to use a **bearing material or insert** with its own NiTi-side check.
- The 0.5 mm hemisphere strain at the edge is **1.33–1.37% at `ring_0`** and 0.73–0.74% at `ring_1`, independent of r_e. This is a half-space lower bound, and `ring_0` already exceeds the 1.2% screen.
- No CAD, guide, rope, mass or 500 g payload change was made. No backbone end ferrule was added. There is no hardware data.

## 1. Repository updates in the interval (already on GitHub before this run)

Each change is counted once, even where it appears on more than one branch.

| When (ET / UTC) | Change | Where |
|---|---|---|
| 2026-12-01 20:10–20:45 EST (2 Dec 01:10–01:45 UTC) | **1 Dec Evening Report.** This came from the previous run and was already reported there. It added the resolved M5 bore-edge loads to the PA12 strain screen: `ring_1` 0.5 mm gauge 2.37 → 2.65%; the 1.0 mm gauge above 1.2% in 3 states; crown not raised; edge-local strain unresolved. | `b6caf4a`, `ac1e875`, `fc85f9e`, `da855ad` → PR #55 → `main` at 2026-12-01 21:29:51 EST (2 Dec 02:29:51 UTC), `7957a15` |
| 2026-12-02 04:36:10 EST (09:36:10 UTC) | **Wing-panel inspection routes, by the repository owner.** Published 60 verified wing-panel inspection routes and the large-turn replay. | `171d0aa` on `main` |
| 2026-12-02 14:51:47 EST (19:51:47 UTC) | **Three-entry wing fastener study, by the repository owner.** **90/168** fasteners have verified 500 g robot round trips on the three CAD panels, up from 60. All 168 have local acquisition records. Installed-wing verification remains 0/168. The commit adds a 63-entry inspection schedule, multi-fastener sorties of up to 9 fasteners per entry, and replays. | `32b7852` on `main`; [study](../../simulations/u4m2/lanes_20261113/wing_three_port_20261202/README.md) |

There is no 2 Dec Morning Report file in `reports/daily`. The owner's wing work above is the same-day engineering update. Other branches were checked: `codex/guide-validation`, `codex/tank-inspection-station`, `codex/u-leaf-mechanical-joint`, `codex/m5-active-reset-load-export` and the `m6-*` branches have no commits newer than 29 Nov. The wing study is a separate application workstream and does not change the M5 structure inputs used here.

## 2. Priority chosen and why

The 1 Dec handoff's Priority 1 was taken: **local rod-on-edge contact stress and the edge-geometry decision**. It is the open part of the rod/end-region interference that the user asked to prioritise. The 1 Dec far-field screen had converged, but the edge-local values depended on the assumed load patch by a factor of 2–2.5. The bore exit edge condition is not specified anywhere in the CAD or the build guide. Priority 2 (bend redistribution) remains a multi-stage controller study.

**Change to the previous plan:** the handoff suggested a 3D solid submodel driven by cut-boundary displacements. This first stage instead uses a verified half-space contact model on the exact edge geometry. It answers the decisive question (can an edge radius make the load acceptable?) in minutes, across seven radii and two rings. The 3D solid stage is handed over as Priority 3. Its free faces would only raise the stresses, so it cannot reverse the conclusion.

## 3. New work in this run

### 3.1 Model (`edge_submodel.py`)

- **Geometry** comes from the 1 Dec ring-frame export:
  - The rod axis direction comes from the two active contact samples. Tilt from the bore axis is 32.4° at `ring_0` and 15.5° at `ring_1`, consistent with the exported force directions of 32° and 16° from radial.
  - The bore is Ø8.40 mm, with exit faces at |z| = 1.525 mm and rod Ø1.80 mm. The 1 Dec CAD check found sharp exit edges at the STL resolution.
- **Edge:** the corner is rounded with radius r_e using an exact signed-distance function. The rod is placed to just touch the fillet. The tangent-plane gap between the rod cylinder and the edge is ray-cast exactly. The edge is a saddle: convex 1/r_e in the meridian, concave in the hoop.
- **Contact:** a half-space BEM (Love influence coefficients, FFT, Polonsky–Keer CG, force control, frictionless). E* = 1,750 MPa from PA12 at 1,530 MPa / 0.40 and NiTi at 40 GPa / 0.33, the repository values.
- **Sub-surface stress:** Boussinesq superposition gives the maximum von Mises stress on the depth line and a mean strain over a 0.5 mm hemisphere.
- **Forces:** the envelope over the 64 states is held fixed over r_e, which is conservative. The 30 Nov fillet re-solves (−7.6% / −15.5% at r_e 0.25 / 0.5 mm on `ring_0`) change the pressures by only 2.6–5.5%.

### 3.2 Verification

- **Hertz sphere on flat:** peak pressure, area and approach agree within 0.35%. The on-axis σ_z and σ_r agree within 0.5%.
- **Edge-gap curvatures on the real geometry:** they equal the analytic values within 0.005%. The contact normal is perpendicular to the rod.
- **Grid convergence, N = 128 versus 256, all 16 cases:** the peak pressure changes by **≤ 0.10%** and the hemisphere strain by ≤ 4.4%. **Passes** the handoff's 5% acceptance.

### 3.3 Results (envelope force, N = 256)

| r_e (mm) | `ring_0` peak p / max von Mises (MPa) | `ring_1` peak p / max von Mises (MPa) | a/r_e (`ring_0`) | Shakedown force, `ring_0` / `ring_1` (N) |
|---:|---:|---:|---:|---:|
| 0.05 | 814 / 447 | 609 / 316 | 6.4 (half-space invalid) | 0.11 / 0.15 |
| 0.10 | 595 / 332 | 466 / 250 | 3.0 (invalid) | 0.28 / 0.33 |
| 0.25 | 399 / 225 | 323 / 182 | 1.1 (invalid) | 0.94 / 0.98 |
| 0.50 | 303 / 173 | 246 / 140 | 0.50 | 2.15 / 2.23 |
| 1.0 | 236 / 136 | 191 / 110 | 0.22 | 4.53 / 4.72 |
| 1.5 | 207 / 119 | 168 / 96 | 0.17 | 6.74 / 7.05 |
| 2.0 | 190 / 109 | 153 / 88 | 0.15 | 8.76 / 9.21 |
| 5.0 (hypothetical; does not fit the 3.05 mm band) | 148 / 83 | 119 / 67 | 0.09 | 18.4 / 19.8 |

The demand is **23.9 N** on `ring_0` and **13.3 N** on `ring_1`. The maximum von Mises stress lies 0.03–0.12 mm below the surface. Where a/r_e > 0.5 the contact wraps the corner, so the half-space value is indicative only and under-estimates the elastic stress.

**Plastic flattening**, from a rigid-plastic estimate at H = 2.8 σ_y with σ_y = 50 or 40 MPa: `ring_0` 99–118 µm at r_e = 0.05 mm, 38–48 µm at 0.5 mm and 26–33 µm at 1 mm. `ring_1` 43–51, 20–26 and 14–18 µm. These are not creep or wear predictions.

**0.5 mm hemisphere strain at the edge:** `ring_0` 1.30–1.37%, `ring_1` 0.73–0.74%, for every r_e. The 1 Dec patch-dependent FE edge gauges bracketed these values: 1.12–2.69% at `ring_0` and 0.62–1.95% at `ring_1`. The definition differs, and the half-space omits the free faces, so this is a lower bound.

**NiTi side:** with PA12 yielding, the rod sees at most ≈ 110–140 MPa. A steel insert would raise the contact pressure by ≈ 7.7× through the E*^(2/3) scaling, to ≈ 1.8 GPa at r_e = 1 mm. Any insert proposal therefore needs its own NiTi contact check.

## 4. Baseline comparison and reproducibility

- **Baselines:** the 1 Dec edge-centred FE gauges (`evening_20261201/results/ring_contact_q7.json`, `ring_contact_fine.json`), which were patch- and mesh-dependent, and the 30 Nov edge-radius re-solves (`evening_20261130/results/edge_radius.jsonl`, `accept_h1.jsonl`). Archived studies were only read.
- **Source revision:** `32b7852`. Python 3.13 with numpy 2.5.3, scipy 1.18.1 and matplotlib 3.11.2. Host: 4 cores, 15 GiB. The full sweep takes ≈ 1.2 min and the summary ≈ 40 s.
- **Commands:** see the [study README](../../simulations/u4m2/lanes_20261113/evening_20261202/README.md#reproduce). All outputs are in `evening_20261202/`, and no archived output was overwritten.

## 5. Failed checks, unsuccessful runs and interrupted work (kept visible)

- **First sweep invalid, bug found and fixed.** The first gap function clipped the edge height to the tangent plane where the saddle-shaped edge rises above it, on the concave hoop side. The symptom was a peak pressure that grew 4–5% with every grid doubling, even for r_e = 2 mm. Those results were discarded and overwritten in the same output file before any use. After the fix, convergence is ≤ 0.10%, and a gap-curvature regression check was added to `test_edge_submodel.py`.
- **A first window-sizing pass** used a poor elliptical Hertz estimate, which gave contact over only ~25% of the window. It was replaced by a two-pass adaptive window.
- **An r_e = 10 mm hypothetical run failed:** the coarse pass found no contact on the fillet. It was dropped, because 10 mm cannot exist in a 3.05 mm band. The 5 mm case is kept only as a labelled hypothetical.
- **The 3D solid submodel was not built** (see §2). No full-motion replay was run, because no design change was adopted.

## 6. Remaining limitations

- The model is linear elastic, half-space and frictionless. It does not include plasticity, viscoelasticity or creep, wear, the corner's free faces, rod curvature (≈ 4% of the meridian curvature at r_e = 1 mm), or ring compliance at the cut.
- Forces come from the D0-frame, sharp-edge coupled model (h = 1 mm) on the **stride-20 targeted yaw subset, not a complete cycle**. The follower-wrench variant is unresolved.
- The only PA12 strength value is the EOS PA 2200 tensile strength (50 MPa). There is no compressive yield, hardness, creep or fatigue data for the printed lot. The shakedown and flattening screens are textbook idealisations.
- The NiTi peak strain of 3.3–3.4% still needs a supplier fatigue limit.
- These are ideal rod and contact-mechanics results only. There is no rigid CAD contact of the full assembly, no finite-radius rope contact, no actuator dynamics and no hardware evidence.

## 7. Next-run handoff (prioritised)

1. **Bend redistribution with the M5 target (first stage, one pose).** The edge cannot carry ≈ 24 N, so the contact force must be removed or reduced to below ≈ 2–9 N.
   - Re-solve state 1,843 or 1,760 with rope commands that shift bend into U1–U4.
   - **Accept when** M5 ≤ 40° and the edge-inclusive gap ≥ 0.25 mm, or the edge force is below the shakedown force for the chosen r_e. Also require M6 FE end bend ≤ 29°, 500 g pointing held, tank gap ≥ 5 mm and rope tensions within 2.5–250 N.
2. **Bearing-interface option screen.** Use `edge_submodel.py` to screen a flared conformal exit, a polymer liner and a metal insert, including the NiTi-side pressure.
   - **Accept when** each option is stated against cited material data, with a CAD-feasibility note: the band is 3.05 mm and the bore Ø8.40 mm.
   - Make no CAD change without designer approval, and no backbone end ferrule.
3. **3D solid edge submodel (second stage).** Build a corner solid with cut-boundary displacements from `ring_contact_fe.py` and the BEM pressure field.
   - **Accept when** the 0.5 mm edge gauge converges within 5% across two meshes and is compared with the half-space value of 1.33%.

**Constraints:**
- U4+M2 and the 500 g payload stay fixed.
- No backbone end ferrule without explicit authorisation.

**Resources:**
- This study needs only `numpy scipy matplotlib` under `python3.13`. The system `python3` is 3.11 with a broken PIL.
- The archived FE needs the full dependency list (≈ 2 min to install), 5.3–8 GiB per tier, and the tiers must run sequentially.

[Full handoff](../../simulations/u4m2/lanes_20261113/evening_20261202/HANDOFF.md)
