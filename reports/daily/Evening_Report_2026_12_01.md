# Evening Engineering Report — 2026-12-01

**Run:** scheduled evening run (20:01 US Eastern).
- **Start:** **2026-12-01 20:02:07 EST (2026-12-02 01:02:07 UTC)**.
- **Deadline (2 hours):** **22:02:07 EST (03:02:07 UTC)**.
- **Model:** the configured execution model is Claude Opus 5.5. The session metadata tool was not available inside the run, so the serving model could not be independently verified.

**Reporting interval:** from the previous evening run's start, **2026-11-30 20:02:17 EST (2026-12-01 01:02:17 UTC)**, to this run's start cutoff, **2026-12-01 20:02:07 EST (2026-12-02 01:02:07 UTC)**, plus this run's own results.

**Branch:** `claude/great-goodall-1wf2yh`. `origin/main` already contained it (PR #54), so it was fast-forwarded to `origin/main` at `c62f34a` before work began.

[Study and commands](../../simulations/u4m2/lanes_20261113/evening_20261201/README.md) · [Next-run handoff](../../simulations/u4m2/lanes_20261113/evening_20261201/HANDOFF.md) · [Summary figure](../../simulations/u4m2/lanes_20261113/evening_20261201/results/evening_20261201_summary.png) · [Previous Evening Report](Evening_Report_2026_11_30.md)

## Summary

- **The resolved M5 rod/bore-edge contact loads are now in the M5 PA12 strain screen** (30 Nov handoff Priority 1). The 30 Nov edge-contact model was re-solved unchanged at the peak states 1,760, 1,812 and 1,843; its contact forces were exported in each hub ring's corotated frame and applied as edge tractions on the CAD bore exit edges in the archived linear FE body, together with the rod's reaction at its sleeves.
- **`ring_1` gauge rises ≈ 12%:** 0.5 mm gauge **2.37 → 2.65%**; the 1.0 mm gauge rises **1.10 → 1.21%** and now **exceeds the 1.2% screen** (it was below it in every earlier screen). Almost all of the rise comes from the `ring_1` contact force itself.
- **The governing crown gauge does not rise** (4.19 → 4.12%, −1.8%): the `ring_0` contact is on the opposite side of the ring from the crown peak. The crown remains the governing site at ≈ 4.1–4.2% (0.5 mm).
- **Mesh tiers agree within 1.14%** at all fixed gauge sites (q7 147,498 tets vs fine 228,446 tets, refined at the crowns and the contact edges): the handoff's 5% acceptance **passes**.
- **At the contact edge itself the strain is not resolved.** Gauges centred on the edge read 0.6–2.7% depending on the assumed load patch (0.5 vs 1.0 mm) and change up to 21% between tiers; the fine-tier element peak in the `ring_0` band reaches 10.6–13.4% with a 0.5 mm patch. This is a rod-on-edge contact-stress problem that needs a contact model and the real edge radius.
- **Envelope over all 64 resolved contact states** (stride-20 yaw subset, q7): `ring_1` 0.5 mm max **2.36 → 2.63%**; the 1.0 mm `ring_1` gauge exceeds 1.2% in **3 states** (max 1.219%, state 1,780), none before; the crown envelope falls 4.18 → 4.10%.
- The CAD bore exit edges agree with the contact model's edges to 0.020–0.024 mm. No CAD, guide, rope, mass or 500 g payload change, no backbone end ferrule and no hardware data.

## 1. Repository updates in the interval (already on GitHub before this run)

Each change is counted once, even where it appears on more than one branch.

| When (ET / UTC) | Change | Where |
|---|---|---|
| 2026-11-30 20:38–21:12 EST (1 Dec 01:38–02:12 UTC) | **30 Nov Evening Report**, from the previous run and already reported there: M5 rod/bore contact resolved with segment-to-bore and bore-edge contact (70/70 yaw-subset states, up to 37.1 N on the facing `ring_0`/`ring_1` exit edges, NiTi 3.40%); follower-wrench variant unresolved. | `446fe1a`, `2fc569c`, `248a822` → PR #54 → `main` at 2026-11-30 21:56:27 EST (1 Dec 02:56:27 UTC), `359f3b9` |
| 2026-12-01 09:33:59 EST (14:33:59 UTC) | **README reorganisation by the repository owner**: engineering README restructured (interactive handover table, project index, daily updates, prototype section). No simulation or CAD change. | `c62f34a` on `main` |

There is no 1 Dec Morning Report and no other engineering commit in the interval. Other branches were checked: `codex/guide-validation` and the `m6-*` branches are contained in `main`; `codex/tank-inspection-station` (visualisation only) is unchanged since 29 Nov.

## 2. Priority chosen and why

The 30 Nov handoff's Priority 1 was taken unchanged: **put the resolved bore-edge loads into the hub-ring strain screen.** The user priority is guide/body and rope/end-region interference; the M5 rod touching the hub-ring bore edges is such an interference, and the 29 Nov `ring_1`/crown gauges assumed zero rod contact force. It also feeds the designer gate (Priority 3: fillet vs larger bore vs bend budget), and Priority 2 (bend redistribution) is a longer, multi-stage controller study that would not finish usefully in this window.

## 3. New work in this run

### 3.1 Contact loads in ring frames

`contact_loads.py` re-solves each requested state with the 30 Nov `EdgeContactModel` **unchanged** (h = 1 mm, sharp edge, D0-frame station wrenches) and exports, per ring and active contact sample, the contact point on the ring solid and the force on the ring in the ring's corotated frame.

| State | M5 bend | `ring_0` force (local, N) | `ring_1` force (local, N) | Σ\|F\| |
|---|---:|---|---|---:|
| 1,760 (left yaw) | 80.2° | (1.17, 20.15, −12.77), \|F\| 23.88 at azimuth +86.7° | (0.64, −12.74, 3.64), \|F\| 13.26 at −87.2° | 37.15 N |
| 1,812 (left yaw) | 81.0° | (2.21, 19.20, −12.12), 22.81 at +83.4° | (0.36, −12.02, 3.25), 12.46 at −88.3° | 35.27 N |
| 1,843 (left yaw) | 79.9° | (0.33, 20.12, −12.73), 23.81 at +89.1° | (0.85, −12.69, 3.65), 13.23 at −86.2° | 37.04 N |

- The re-solves reproduce the archived 30 Nov rows exactly (`test_contact_export.py`, 1e-6 relative).
- All contact points are on the bore exit corners (ρ = 4.20 mm, `ring_0` +z edge, `ring_1` −z edge). The `ring_0` load is radially outward plus a large axial part (−12.1…−12.8 N); the `ring_1` load is mostly radial.
- **CAD check:** in the archived FE lattice cropped from `M5_lane_anchorB.stl`, the bore radius is 4.196–4.198 mm and the exit edges are at z = −16.97 / −6.476 mm; the model edge points lie **0.020 / 0.024 mm** from the CAD surface.

### 3.2 FE screen with contact tractions

`ring_contact_fe.py` keeps the 29 Nov `module_gauges.py` body and physics and adds one load column per (state, ring, patch radius) to the same factorisation:
- each contact force is spread over the FE surface nodes within **R_p = 0.5 or 1.0 mm** of the edge point (resultant preserved);
- the opposite force on the NiTi rod returns to the body through the sleeves (fixed-fixed beam split between z = ±33 mm; D1 share 0.15–0.35 transverse applied to the D1 master, D0 share to the clamp);
- gauges: the archived 0.5/1.0 mm Sobol gauges at the 29 Nov fixed sites, plus new gauges centred on the contact edge points.

Without contact the q7 tier reproduces the 29 Nov values at these states (crown own peak **4.18%** at 1,812; `ring_1` 2.36%).

**Fixed gauge sites** (max over the three states; fine tier, q7 in brackets):

| Gauge site | Radius | No contact | With contact (R_p 0.5 / 1.0) | Change |
|---|---:|---:|---:|---:|
| Crown, M5 own peak | 0.5 mm | 4.19% (4.18) | 4.12 / 4.11% (4.10 / 4.10) | −1.8% |
| Crown, M6 peak site | 0.5 mm | 3.85% (3.85) | 4.02 / 4.01% (4.02 / 4.02) | +4.4% |
| `ring_0` arch | 0.5 mm | 4.04% (4.02) | 4.04 / 4.04% (4.02 / 4.02) | 0.0% |
| **`ring_1`, M5 peak site** | 0.5 mm | 2.37% (2.36) | **2.64 / 2.65%** (2.63 / 2.63) | **+11.7%** |
| `ring_1`, M6 peak site | 0.5 mm | 2.29% (2.31) | 2.57 / 2.58% (2.59 / 2.59) | +12.4% |
| Crown, M5 own peak | 1.0 mm | 2.36% (2.37) | 2.30 / 2.29% (2.31 / 2.30) | −2.5% |
| **`ring_1`, M5 peak site** | 1.0 mm | 1.10% (1.11) | **1.21 / 1.21%** (1.22 / 1.22) | +10%, **now > 1.2%** |
| `ring_1`, M6 peak site | 1.0 mm | 1.08% (1.07) | 1.20 / 1.20% (1.18 / 1.19) | +11% |

- **Tier agreement:** ≤ 1.14% at every fixed site, radius, state and variant (acceptance < 5%: **pass**). Patch sensitivity at fixed sites ≤ 0.01 percentage point.
- **Attribution:** `ring_1` contact alone gives 0.30–0.32% at the 0.5 mm `ring_1` gauge (same side of the ring, ≈ 20° away); `ring_0` contact alone 0.03–0.04%. At the crown own-peak site each contact force alone gives ≈ 0.1% and they partially cancel the mission strain.

**Gauges on the contact edge** (state 1,843) — reported as indicators, not screen values:

| Edge | Radius | No contact | q7, R_p 0.5 / 1.0 | fine, R_p 0.5 / 1.0 |
|---|---:|---:|---:|---:|
| `ring_0` +z exit edge | 0.5 mm | 0.83% | 2.49 / 1.36% | 2.69 / 1.12% |
| `ring_0` +z exit edge | 1.0 mm | 0.59% | 1.05 / 0.87% | 1.00 / 0.79% |
| `ring_1` −z exit edge | 0.5 mm | 0.13% | 1.95 / 0.74% | 1.63 / 0.62% |
| `ring_1` −z exit edge | 1.0 mm | 0.10% | 0.50 / 0.36% | 0.47 / 0.37% |

These change by a factor ≈ 2–2.5 with the patch assumption and by up to **21%** between tiers, so they are **not converged**. Element-centroid peaks in the `ring_0` band rise from 7.3–7.5% to **10.6–13.4%** with R_p = 0.5 mm (fine tier), but stay at the crown (7.2–7.4%) with R_p = 1.0 mm.

### 3.3 Envelope over all 64 resolved contact states (q7, R_p = 0.5 mm)

The ring-frame loads were exported for all 61 other contact states of the 30 Nov yaw subset (3 checkpointed shards, 61/61 converged, all reproducing the archived rows) and solved in one q7 factorisation with 128 contact columns (139 s, 7.6 GiB). This is the **stride-20 targeted yaw subset, not a complete cycle**; states without contact are unchanged by construction.

| Gauge site (q7, R_p 0.5) | Radius | Max, no contact | Max, with contact | States > 1.2% (no / with) | Largest rise |
|---|---:|---:|---:|---:|---:|
| Crown, M5 own peak | 0.5 mm | 4.18% (1,812) | 4.10% (1,812) | 55 / 55 | — (max falls) |
| Crown, M6 peak site | 0.5 mm | 3.86% (980) | 4.03% (980) | 59 / 59 | +5.3% (1,843) |
| `ring_0` arch | 0.5 mm | 4.02% (1,812) | 4.02% (1,812) | 56 / 56 | +1.7% |
| **`ring_1`, M5 peak site** | 0.5 mm | 2.36% (1,812) | **2.63%** (1,780) | 49 / 49 | **+14.1%** (940) |
| **`ring_1`, M5 peak site** | 1.0 mm | 1.11% (1,812) | **1.22%** (1,780) | **0 / 3** | +12.9% (940) |
| `ring_1`, M6 peak site | 1.0 mm | 1.07% (1,780) | 1.19% (1,780) | 0 / 0 | +13.2% (940) |

- The 1.0 mm `ring_1` gauge crosses the 1.2% screen in **3 sampled states** (1,780: 1.219%, 1,812: 1.217%, 1,820: 1.207%, all left yaw at ≈ 81°); none crossed it without contact.
- The 0.5 mm `ring_1` envelope rises from **2.36% to 2.63%**; the governing crown envelope falls slightly (4.18 → 4.10%) and remains the governing PA12 site.
- The relative rise is largest at mid-angle contact states (state 940, +14%) where the base strain is lower; the absolute maxima remain at ≈ 80–81°.

## 4. Baseline comparison and reproducibility

- **Baselines:** 29 Nov M5 q7/fine gauge screen (`evening_20261129/results/m5_q7.json`, `m5_fine.json`) and 30 Nov edge-contact rows (`evening_20261130/results/key_states.jsonl`, `yaw_subset_shard*of4.jsonl`). Both were reproduced before any new result was taken.
- **Source revision:** `c62f34a`. Python 3.13, numpy, scipy, trimesh, tetgen 0.8.4, cvxopt, pymetis and the archived import chain (versions as installed by pip on 1 Dec 2026; see the study README).
- **Resources:** q7 FE 103 s / 5.3 GiB; fine FE 169 s / 8.0 GiB; contact re-solves 2–3 min per high-angle state on one core.
- **Commands:** [study README](../../simulations/u4m2/lanes_20261113/evening_20261201/README.md#reproduce). Archived studies were only read; all outputs are in `evening_20261201/`.

## 5. Failed checks, unsuccessful runs and interrupted work (kept visible)

- **First FE launch failed:** the q7 mesh has only 2 lattice **corner** nodes within 0.5 mm of the `ring_1` edge point, which tripped the patch assertion. Fixed by using all P2 nodes (corner and mid-side) on the CAD lattice surface; the failed attempt produced no result file.
- **Edge-local strain is not converged** (patch and mesh dependent, see §3.2). The handoff acceptance (< 5% between tiers) passes only for the fixed sites.
- No full-motion replay was run: no design change was adopted.

## 6. Remaining limitations

- Linear small-strain FE in the reference frame with corotated ring loads; frictionless contact; **sharp** bore edge (the printed edge condition is undocumented); D0-frame station wrenches only — the **follower-wrench** variant is still unresolved.
- The rod/edge contact stress needs a local contact model with the actual edge radius; the distributed-traction FE only bounds the far field.
- The rod's sleeve reactions use the linear fixed-fixed beam split, not the coupled model's own sleeve reactions.
- The 1.2% value is the existing screening reference; there is no PA12 `Medium_Stiffness_96` fatigue or strength data at these strains, and NiTi 3.3–3.4% peak strain still needs a supplier fatigue limit.
- Ideal rod/controller/envelope results only; no rigid CAD contact of the full assembly, no rope finite-radius contact here, no actuator dynamics, no hardware evidence.

## 7. Next-run handoff (prioritised)

1. **Local rod-on-edge contact stress and the edge-geometry decision (designer gate, first stage).** The far-field effect is now known, but the strain at the bore exit edge is unresolved and the printed edge condition is undocumented. Build a local solid submodel of the two exit edges with the Ø1.80 mm rod in frictionless contact, loaded by the exported forces, for edge radius ≈ 0 / 0.25 / 0.5 mm. **Accept when** peak pressure and a 0.5 mm edge gauge converge within 5% across two submodel meshes per radius, stated against the 1.2% screen.
2. **Bend-redistribution feasibility (one pose).** Re-solve state 1,843 or 1,760 with rope commands that shift bend into U1–U4. **Accept when** M5 ≤ 40° with edge-inclusive gap ≥ 0.25 mm, M6 FE end bend ≤ 29°, 500 g pointing held, tank gap ≥ 5 mm and rope tensions within 2.5–250 N at the same pose.
3. **Follower-wrench resolution.** Finite-difference check of the follower Hessian terms, then arc-length continuation in μ; report a genuine limit point as a stability finding.

**Constraints:** U4+M2 and 500 g payload fixed; no backbone end ferrule without explicit authorisation; NiTi 3.3–3.4% still needs a supplier fatigue limit. **Resources:** packages must be pip-installed (~2 min); q7 FE 5.3 GiB, fine 8.0 GiB, run tiers sequentially.

[Full handoff](../../simulations/u4m2/lanes_20261113/evening_20261201/HANDOFF.md)
