# Evening 1 Dec 2026 — M5 hub-ring strain screen with the resolved bore-edge contact loads

Run start **2026-12-01 20:02:07 EST (2026-12-02 01:02:07 UTC)**. Source revision `c62f34a3b1747b73dfa7991fae23ec6f506720bd` (`origin/main`, which contains the 30 Nov evening branch through PR #54). [Evening Report](../../../../reports/daily/Evening_Report_2026_12_01.md) · [Next-run handoff](HANDOFF.md) · [Summary figure](results/evening_20261201_summary.png) · [Previous evening study](../evening_20261130/README.md)

![Summary](results/evening_20261201_summary.png)

## Why this study

The 30 Nov run resolved the M5 NiTi rod / hub-ring contact: in ±175° yaw above ~65° M5 bend the rod bears on the **facing bore exit edges** of `ring_0` (≈ 24 N, about half of it axial) and `ring_1` (≈ 13 N). The 29 Nov M5 PA12 strain screen (crown 0.5 mm gauge 4.18%, `ring_1` 2.37%) assumed **zero** rod contact force, so it was unconservative for exactly these states. This study is Priority 1 of the [30 Nov handoff](../evening_20261130/HANDOFF.md): put those contact loads into the hub-ring strain screen.

## Method

1. **Contact loads in ring frames** (`contact_loads.py`). The 30 Nov `EdgeContactModel` is used unchanged (h = 1 mm, sharp edge, penalty 2×10⁴ N/mm², D0-frame station wrenches). Each requested state is re-solved and, per ring and active contact sample, the rod centre-line point, the nearest ring-solid point and the force **on the ring** are exported in the ring's corotated frame (= the undeformed FE frame of the linear body screen).
   - **Check** (`test_contact_export.py`): every re-solved state reproduces the archived 30 Nov row (contact force, NiTi strain) to 1e-6 relative; the ring-frame resultants have the archived magnitudes; every contact point lies exactly on a bore exit corner (ρ = 4.20 mm, |z| = 1.525 mm).
   - **Contact geometry at the peak states:** `ring_0` +z exit edge at azimuth +83…+89°, force ≈ (0.3…2.2, +19.2…+20.2, −12.1…−12.8) N (radially outward plus axial toward −z); `ring_1` −z exit edge at azimuth −86…−88°, force ≈ (0.4…0.9, −12.0…−12.7, +3.3…+3.7) N.
   - **CAD check:** in the archived FE lattice (`closeout_20261128/results/crown_cad/native_control_lattice.stl`, cropped from `M5_lane_anchorB.stl`) the faceted bore radius is 4.196–4.198 mm and the exit edges are at z = −16.97 mm (`ring_0` +z) and −6.476 mm (`ring_1` −z). The contact model's edge points are **0.020 / 0.024 mm** from the CAD surface.
2. **FE screen** (`ring_contact_fe.py`). Same body and physics as `evening_20261129/module_gauges.py` (M5 lane STL crop, native control lattice, P2 tets, NiTi sleeve backbone, 500 MPa bond on the four mounted ribs of the ±12 mm guides, prescribed D1 rotations), solved in the same factorisation with the 15 archived unit columns **plus one column per (state, ring, patch radius)**:
   - each contact sample force is spread over the FE surface nodes (corner and mid-side P2 nodes on the lattice surface) within a patch radius **R_p = 0.5 or 1.0 mm** of the edge point, weights 1 − (d/R_p)², resultant preserved (q7: 10–14 nodes at 0.5 mm, 33–37 at 1.0 mm; fine: 189–199 and 708–787);
   - the equal and opposite force on the rod is returned to the body through the rod's sleeves: the archived backbone is fixed-fixed between z = −33 and +33 mm, so its +33 mm share (transverse a²(a+3b)/L³ ≈ 0.15–0.35, axial a/L) goes to the D1 master translations in the D1 frame and the D0 share to the clamp; D1 rotations are prescribed, so the reaction moment is absorbed;
   - strain at a state = archived 15-column field × archived loads + that state's contact columns. Gauges are the archived 0.5/1.0 mm Sobol gauges at the 29 Nov fixed sites plus new gauges centred **on the contact edge points**.
   - **Check:** without contact, the q7 tier reproduces the 29 Nov values at the same states (crown own peak 4.18% at 1,812; `ring_1` M5 peak site 2.36%).
3. **Mesh tiers.** q7 (147,498 tets, as 29 Nov) and fine (q5 / 0.40 mm³ / 0.28 mm local edge, with crown_mesh's local surface refinement applied at the crowns **and** at the contact edge points; 228,446 tets).

## Results (states 1,760, 1,812, 1,843; D0-frame wrenches; linear FE)

### 1. Fixed gauge sites — converged (tiers agree within 1.1%)

Maximum over the three states, fine tier (q7 in brackets):

| Gauge site | Radius | No contact | With contact (R_p 0.5 / 1.0 mm) | Change |
|---|---:|---:|---:|---:|
| Crown, M5 own peak | 0.5 mm | 4.19% (4.18) | 4.12 / 4.11% (4.10 / 4.10) | **−1.8%** |
| Crown, M6 peak site | 0.5 mm | 3.85% (3.85) | 4.02 / 4.01% (4.02 / 4.02) | +4.4% |
| `ring_0` arch | 0.5 mm | 4.04% (4.02) | 4.04 / 4.04% (4.02 / 4.02) | 0.0% |
| `ring_1`, M5 peak site | 0.5 mm | 2.37% (2.36) | **2.64 / 2.65%** (2.63 / 2.63) | **+11.7%** |
| `ring_1`, M6 peak site | 0.5 mm | 2.29% (2.31) | 2.57 / 2.58% (2.59 / 2.59) | +12.4% |
| Crown, M5 own peak | 1.0 mm | 2.36% (2.37) | 2.30 / 2.29% (2.31 / 2.30) | −2.5% |
| `ring_1`, M5 peak site | 1.0 mm | 1.10% (1.11) | **1.21 / 1.21%** (1.22 / 1.22) | +10% — **now above the 1.2% screen** |
| `ring_1`, M6 peak site | 1.0 mm | 1.08% (1.07) | 1.20 / 1.20% (1.18 / 1.19) | +11% |

- Between tiers the fixed-site gauges change by at most **1.14%** (all sites, radii, states and variants): the handoff's 5% acceptance **passes**.
- The fixed sites are insensitive to the patch radius (≤ 0.01 percentage point).
- **`ring_1` load path:** the `ring_1` contact force alone produces 0.30–0.32% at the 0.5 mm `ring_1` gauge, `ring_0` contact only 0.03–0.04%. The `ring_1` gauge sits on the same side (azimuth ≈ −108°) as the `ring_1` contact point (≈ −87°).
- **Crown:** the governing crown gauge does **not** rise. `ring_0` contact is on the opposite side (+87°) of the crown peak (≈ −106°). At the M6 peak site the `ring_1` contact adds ≈ 0.3% (3.85 → 4.02%), still below the M5 own-peak value.

### 2. At the contact edge — local, not mesh- or patch-converged

| Gauge on the edge point (state 1,843) | Radius | No contact | q7, R_p 0.5 / 1.0 | fine, R_p 0.5 / 1.0 |
|---|---:|---:|---:|---:|
| `ring_0` +z exit edge | 0.5 mm | 0.83% | 2.49 / 1.36% | 2.69 / 1.12% |
| `ring_0` +z exit edge | 1.0 mm | 0.59% | 1.05 / 0.87% | 1.00 / 0.79% |
| `ring_1` −z exit edge | 0.5 mm | 0.13% | 1.95 / 0.74% | 1.63 / 0.62% |
| `ring_1` −z exit edge | 1.0 mm | 0.10% | 0.50 / 0.36% | 0.47 / 0.37% |

- These gauges depend on the assumed patch (factor ≈ 2–2.5 at 0.5 mm) and change by up to **21%** between tiers. They measure a **contact-stress** problem (Ø1.80 mm rod on a sharp or slightly rounded PA12 edge), which a distributed-traction linear FE does not resolve. They are reported as indicators, not as screen values.
- The 0.5 mm edge gauges already exceed 1.2% for R_p = 0.5 mm, and the fine-tier element-centroid peak in the `ring_0` band rises from 7.3–7.5% to **10.6–13.4%** with R_p = 0.5 mm (7.2–7.4% at R_p = 1.0 mm, where the band maximum stays at the crown). In the `ring_1` band it rises from 5.0–5.3% to 5.6–5.9% for either patch.

### 3. Mission envelope over the contact states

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

## Limitations

- Linear small-strain FE in the reference frame with corotated ring loads; frictionless contact; sharp bore edge (CAD edge condition unknown); D0-frame station wrenches only (the follower-wrench variant remains unresolved).
- The contact force is a point/line load on an edge; its local stress needs a contact (Hertz/edge) model and the real edge radius. The fixed-site results are robust to the patch assumption, the edge-local results are not.
- The rod's reaction at its sleeves uses the linear fixed-fixed beam split; the coupled model's actual sleeve reactions were not exported.
- No material strength, fatigue data or hardware evidence for PA12 `Medium_Stiffness_96` at these strains; the 1.2% screen is the existing screening value.

## Reproduce

Python 3.13 with numpy, scipy, matplotlib, trimesh, tetgen 0.8.4, cvxopt, pymetis, rtree, manifold3d, shapely, networkx, python-fcl, numba, clarabel, vtk, triangle, cadquery and cadquery-ocp 7.8.1.1.post1 (the archived import chain). Host: 4 cores, 15 GiB.

```sh
cd simulations/u4m2/lanes_20261113/evening_20261201
for s in 1843 1760 1812; do OMP_NUM_THREADS=1 python3.13 contact_loads.py --steps $s --out results/contact_loads_s$s.jsonl & done; wait  # ~3 min
python3.13 test_contact_export.py
NC=../closeout_20261128/results/crown_cad/native_control_lattice.stl; R=c62f34a3b1747b73dfa7991fae23ec6f506720bd
C="results/contact_loads_s1760.jsonl results/contact_loads_s1812.jsonl results/contact_loads_s1843.jsonl"
OPENBLAS_NUM_THREADS=4 python3.13 ring_contact_fe.py --contact $C --lattice $NC --revision $R --out results/ring_contact_q7.json   # ~2 min, 5.3 GiB
OPENBLAS_NUM_THREADS=4 python3.13 ring_contact_fe.py --contact $C --lattice $NC --revision $R --quality 5 --volume 0.4 --edge 0.28 \
    --max-tets 320000 --refine-edges --out results/ring_contact_fine.json
S=($(cat results/yaw_contact_states.txt)); for k in 0 1 2; do L=""; for ((i=k;i<${#S[@]};i+=3)); do L="$L ${S[$i]}"; done
  OMP_NUM_THREADS=1 python3.13 contact_loads.py --steps $L --out results/yaw_contact_loads_shard${k}of3.jsonl & done; wait   # ~30 min
OPENBLAS_NUM_THREADS=4 python3.13 ring_contact_fe.py --contact results/contact_loads_s*.jsonl results/yaw_contact_loads_shard*of3.jsonl \
    --lattice $NC --revision $R --patch 0.5 --edge-site-steps 1843 --no-element-peaks --out results/ring_contact_envelope_q7.json
python3.13 summarize.py
```
