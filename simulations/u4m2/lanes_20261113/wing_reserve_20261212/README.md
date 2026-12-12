# ASRC | Selected continuous inspection route

**12 December 2026 · U4 + M2 · 500 g head · Numerical preview**

[Watch the 48× overview](results/ASRC-168-Route-Preview.mp4) · [Open the offline 3D player](results/ASRC-168-Route-Replay.html) · [Route map](results/ASRC-168-Route.pdf) · [Ordered fastener list](results/ASRC-168-Route.csv)

The selected route reaches all **168 distinct fasteners** in **12 multi-target insertions**. All 11 transfers below the tank now have simulated loaded paths. Total nominal time is **45 min 34 s**. This is the fastest choice under the screening clock for a finite catalogue of 163 pass variants. Only the selected order received the full exterior trajectory check. Global optimality and hardware readiness remain open.

## How to review

Download the HTML and open it in a browser with WebGL and gzip DecompressionStream. **Play all · 60×** starts below the tank. The upper slider seeks anywhere in the mission. The lower slider seeks within one pass. Choose a fastener to view the simulated exposure and its five camera and five heating rays. Each marker turns green at the end of heating. Use **Full system** to see the rear support.

| Point of interest | What to look for |
| --- | --- |
| Run 04 · 11:05 elapsed | The A-left rope reaches 25.98019 N during steering, before the first capture of the pass. |
| Run 04 · A1-048 | The nine-point front grid reaches 27.999692 mm. Only 0.000308 mm remains to the upper bound. This gives no practical alignment allowance. |
| Run 08 · first heating window around 24:01 | All 25 end-panel fasteners share a single insertion. The two circular openings stay blocked. |
| Run 11 · 38:23 elapsed | The largest M5 and M6 turns are 97.960° and 23.962°. |
| Run 12 · 45:34 elapsed | The instrument has returned below the tank after the last capture. |

## Why this route was selected

The [14-pass comparator](../wing_limits_20261212/README.md) has a 29.883 N peak, 104.871° M5 and 26.983° M6. A whole-pass filter on those stored inputs leaves 61 views at 28 N / 100° / 25° and only 38 views on three passes at 26 N / 98° / 24°. Reusing the old paths under tighter limits would lose most views.

The search refit loaded shapes, support inclination, translation and yaw while limiting individual rope forces and both bend angles. It joined neighboring view groups through active shape changes and adjusted the direction and depth of withdrawal. An open-path dynamic program picked a whole alternative for each of 12 disjoint target sets, including predicted travel to the next entry. Reversing the resulting open order gives the same screening cost.

| Schedule | Coverage | In passes | Between passes | Total |
| --- | ---: | ---: | ---: | ---: |
| Previous 14 visits | 168 at previous limits | 42:43 | 4:28 estimated | 47:11 estimated |
| Selected 12, screening cost | 168 | 42:19 | 3:08 estimated | 45:27 estimated |
| Selected 12, loaded transitions | 168 | 42:19 | 3:15 modeled | **45:34** |

The selected route saves 23.31 s within passes. Its full modeled clock is 96.67 s below the earlier estimate. The previous exterior legs were estimated from endpoints, so the combined comparison is indicative. Re-solving the selected transfers adds 6.59 s to their endpoint estimate. No dwell time was removed. The 168 heating holds take 28:00, settling takes 4:12, and movement within passes takes 10:07. The clock allows simultaneous root and rear support motion at 30 mm/s, support rotation at 10°/s and winch payout at 12 mm/s. It excludes approach to the initial setup, acceleration, cooling and operator delays.

## Verification and limits

- Only the large downward-facing oval admits entry from below. All three registered source CAD panels are present. Missing walls and the two round ports use 5 mm simulation closures. The model uses a 63 mm diameter arm envelope, a 40 mm diameter rear shaft, a 24 × 32 × 66 mm probe and a 500 g load with a 28 mm centre offset.
- The 80 lower-skin, 63 upper-skin and 25 end-panel exposures each retain the original first-hit, incidence, focus, field-of-view and nine-point standoff checks. Each acquisition uses 1.5 s settling and a 10 s heating and imaging hold. This verifies geometric acquisition opportunities. No thermal signals, defect recognition or tank surface percentage were measured.
- The [pass ledger](results/passes.csv) reports 4–25 exposures per pass and 46 in-bay shape-changing segments. [All records](results/commands.csv) include loads and payouts for 12 ropes. Each transfer is charged to the preceding pass. The [168 capture records](results/captures.csv) use the continuous clock in `elapsed_capture_s`.
- All 773 moving stages meet the 5 mm modeled clearance floor with the original 0.5 mm CAD allowance. The original checker could not certify the full Run 02 straight feed in one call. Subdivision of the same 344.36 mm translation down to 43.05 mm locally verified both directions without changing positions, loads, clock or clearance. The [split log](results/in_pass/splits.json) records the unresolved parent calls.
- At 25%, 50% and 75% of each distinct actuator transition, the solver recomputed the loaded equilibrium with prescribed winch lengths. All [327 in-pass samples](results/in_pass_checks.csv) and [183 exterior samples](results/transfer_checks.csv) passed. The largest deviations of a node from its endpoint chord were 3.141 mm in a pass and 15.662 mm below the tank. The replay interpolates geometry between saved poses and interpolates load and bend through these additional samples.
- The sampled tension range is 2.520–25.9802 N against 2.5–26 N. Minimum scaled tangent is 0.5738 and maximum residual is 1.990 × 10⁻⁷ N·m. Positive tangent stiffness does not certify dynamic stability. Sampling does not bound all possible intermediate load excursions. Remaining allowances of 0.0198 N, 0.040° M5 and 0.038° M6 are small.
- The model assumes a moving and tilting support with axial feed and free workspace below the tank. The real actuator envelope, supports, obstacles, cable routing, friction, backlash, guide contact and structural endurance remain unverified. Treat all outputs as simulation data only. Before physical testing, prioritize the working distance at A1-048 and the load and bend margins in Runs 04 and 11.

## Reproduction

The local source base is `17bffd992778b813bc5512098c68aeeea28f11ea` plus the local single-oval, tension and limits studies. Keep sibling directories in place. Use Python 3.12, C++17 and the [existing model dependencies](../wing_oval_20261212/requirements.txt). For presentation export, this run used ReportLab 4.4.9, PyMuPDF 1.26.6, Chromium, FFmpeg and DejaVu Sans. The saved profile inputs reproduce the selection and the final route without rerunning exploratory fits.

```sh
python recheck_route.py
python recheck_route.py --full
python timeline.py results/in_pass results
python make_replay.py
python test_replay.py results
python overview.py results/in_pass results
python film.py
```

The first command checks the [candidate bank](results/selection/bank.json) and [ranking](results/selection/rank.csv). The second reconstructs the loaded path and tests the original CAD in temporary storage. The other commands regenerate the continuous tables and presentation. The [offline browser test](results/browser.txt) covers desktop, phone and tablet layouts, fastener links, all 11 transfers and the finish counter.
