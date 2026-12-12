# ASRC · Single-oval inspection | 12 December 2026

**168 of 168 fasteners have simulated camera and heating records in a closed single-bay model with an external moving support.** All 17 passes enter from below through the large underside oval and finish below the tank. Only seven fasteners have separate, independently verified fixed-base, actively steered round trips. The other targets have no such independent credit. This study does not establish defect-detection performance, complete surface coverage or safe hardware operation.

[Open the offline replay](results/ASRC-168-Oval-Replay.html) · [Download the STEP assembly](results/ASRC-single-oval-bay.step) · [Read the 168 records](results/balanced/captures.csv) · [Inspect the 12 rope channels](results/balanced/commands.csv) · [Review all passes](results/balanced/passes.csv)

## Mission result

The starting point is a new orientation and enclosure. Earlier route totals that used a different opening or different panel registration were given zero credit. Previous poses supplied numerical seeds only. The system uses four U modules, two M modules, twelve ropes, a 500 g head with its centre of mass 28 mm from the attachment, and gravity along negative Y. The simulated probe envelope is 24 × 32 × 66 mm. The arm radius is 31.5 mm. The rear support is represented by a 20 mm radius shaft.

| Source region | Simulated views | Passes | Key difficulty |
| --- | ---: | ---: | --- |
| A1 · Lower skin with the large oval | 80 / 80 | 8 | The arm must curl back down. Four passes reach 76 fasteners along the long edges. Four near the end wall still need separate insertions. |
| A2 · Upper skin | 63 / 63 | 7 | The far corners need an angled approach. A2-003 and A2-006 share a pass with A2-009 and A2-012. |
| A3 · Panel with two circular holes | 25 / 25 | 2 | Both circles are backed. All imaging is performed from inside the bay. |
| Total | **168 / 168** | **17** | 13 passes inspect multiple targets, with up to 20 targets per entry. |

### Comparing three complete schedules

The default replay uses **Balanced**. It chooses the faster of the tested passes with the same target list and a maximum M6 rotation of 38° or less. This is a comparison rule chosen after the search. It is not a mechanical rating. The original 27° reference remains visible.

| Schedule | Time | Passes with active entry | Views on those passes | Peak tension | Max M6 | Largest single-pass support spans X / Y / Z |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Balanced](results/balanced/metrics.json) | 43 min 48 s | 12 | 135 | 38.36 N | 37.84° | 191 / 297 / 300 mm |
| [More active steering](results/metrics.json) | 43 min 36 s | 15 | 147 | 38.36 N | 63.99° | 170 / 297 / 286 mm |
| [Mixed entry](results/mixed/metrics.json) | 45 min 03 s | 9 | 126 | 35.49 N | 37.84° | 395 / 298 / 712 mm |

Balanced saves about 75 seconds over Mixed and costs about 12 seconds versus More active steering. It avoids the 63.99° M6 excursion at A1-079. The greatest M5 rotation reaches **105.22°** on the lower-skin sweeps in all three schedules. Balanced reaches 38.36 N on the A-right rope in pass 14. Five balanced passes exceed 30 N and eight exceed 27° at M6. The 2.5 N minimum tension was retained, with an observed minimum of 2.56 N. The search had no upper tension or M6 rotation screen. Existing strain, self-clearance, equilibrium and collision checks still applied.

A pass with active entry uses different locked winch lengths to steer through the aperture and reverses them to withdraw. Between imaging stations, a moving external support translates and yaws a loaded arm at constant shape. Gravity is unchanged in the arm frame under these moves. On the other passes the fixture supplies the complete motion. Thus the schedule requires powered fixture motion beyond a fixed-axis insertion drive. The supported span numbers are per-axis maxima over individual passes. They may occur on different passes. Across the balanced schedule, support travel totals approximately 10.04 m within passes. See [continuous support travel](results/balanced/fixture.csv).

The schedule uses a 30 mm/s feed and support translation budget, 10°/s support yaw, a 12 mm/s winch rate, a 1.5 s settling interval and a 10 s heating and imaging hold. Heating totals 1,680 s and settling totals 252 s. Playback switches between separate exterior setups at pass boundaries. Duration excludes these changes, acceleration, cooling, thermal processing and any operator delays. There is no tested continuous trajectory between the 17 exterior setups.

## Geometry and assumptions

* The three source panels come from the original inspection CAD. The lower floor sets the datum. The upper panel was straightened by 0.841° and shifted by approximately −28.63 mm along X and −55.22 mm along Z. The complete two-hole panel was moved by −116.45 mm along X and −8.13 mm along Z, with its centre aligned to the other panels and its end flush with the lower envelope. No target was shifted separately on its panel.
* The reference width, depth and height are 498.25 × 568.60 × 285.00 mm before the added wall thicknesses. The exterior oval is approximately 261.1 × 515.0 mm. The two narrower rim sections are approximately 213.6 × 467.5 mm. The oval faces the ground. Y is up and the exterior lower skin is at Y = 0. Different entry tilts, from 22.96° to 62.04° off vertical, were allowed.
* The supplied source assembly contains three inspection regions. Seven explicit 5 mm simulation-only closure and trim solids complete one bay and back both circular openings. The actual two circles remain in their original panel geometry. This is an enclosed surrogate. Other installed hardware, internal obstructions and complete as-built tank dimensions are unknown.
* The [CAD check](results/cad_check.json) found ten valid exported solids, one solid after union and one open-cavity boundary shell. A temporary cap over the oval gave two shells, consistent with an enclosed cavity of about 75.84 L including the opening. The cap is absent from the released model and all motion tests. The simulation uses 67,778 native triangles plus 100 closure triangles. [Registration and source hashes](results/registration.json) record the transforms.

## What the simulation checked

1. Every target has five original CAD surface samples. A camera ray and a heating ray must first hit the correct fastener for each sample within 0.85 mm of its expected distance. The original focus, field of view, footprint and incidence tests remain. Nine front-plane rays must give standoffs in the 3–28 mm window. The observed range was 6.869–27.885 mm. Camera and heating segments were also screened against the shaft and non-adjacent arm, with a lower bound of 72.94 mm. These are geometric image opportunities. No measured infrared image, thermal contrast or fault classification is implied.
2. The state bank retains the reduced rod states, frames, 12 locked lengths, 12 tensions and loaded equilibrium data. The final checks rebuilt forces, residuals, geometric margins, nonlocal self-clearance and tangent stiffness at the selected checkpoints. Maximum residual across all three schedules was below 2.0 × 10⁻⁷ N·m and minimum scaled tangent was 0.404. A positive quasi-static tangent does not establish dynamic stability.
3. The swept solver uses the registered mesh and a 0.5 mm CAD allowance in addition to the 5 mm clearance requirement. A recursive distance bound encloses each moving centreline segment. A convex envelope encloses the moving probe. The solver adds a rotation allowance for yaw and rotating probe corners. Solved arm nodes follow chords between checkpoints and the camera uses shortest-arc interpolation. Rigid fixture motions use the yaw transform throughout. **5 mm is a certified lower bound for these interpolated envelopes**, not a measured minimum clearance or proof that the real robot follows the interpolation.
4. The balanced replay contains 303 profile checkpoints across distinct input profiles, 1,074 swept moves and 1,427 timeline records. All return paths were screened and all first and last configurations were compared. Within the searched groups, subset enumeration selected 17 entries covering all targets. This does not establish a global minimum over all possible control programs.
5. A stricter, separately reconstructed fixed-base check verified A2-003, A2-005, A2-015, A2-063, A3-010, A3-015 and A3-020 at 534 recorded knots in total. [Receipts](results/independent/receipts/) and [results](results/fixed_base.json) are preserved. The original A1-020 active interpolation failed its probe guard. A resampled and relocated shape family passed the new interpolated-envelope test, which has different assumptions. It receives no independent fixed-base credit. Three constant-shape proposals failed the older requirement for a change of winch command. See [recorded failures](results/independent/failures/).

## Limits and next checks

The principal open question is whether an actual support can provide the required translations, yaw, tilt settings and stiffness while managing the umbilical and the full arm outside the opening. The external drive, base footprint, head leads and setup transitions are not represented as full collision solids. Test support travel, continuous actuator tracking and the lower-skin M5 turn on an inert mock-up first. Retain physical force and bend limits until measured loads, guide contact, friction, flexure fatigue, thermal response and actual imaging quality have been established. None of the exported commands is a hardware release.

## Files and reproduction

* The [offline HTML](results/ASRC-168-Oval-Replay.html) contains the three schedules and downloadable CSVs. Open a local copy in a current browser with WebGL. **Restart mission** begins at the first exterior setup. **Below oval** and **Two-hole panel** show the orientation. The counter advances at the end of each exposure. Use the register to select any target.
* The [balanced plan](results/balanced/sweeps.json) references [saved rod states](results/states/). The [mission trace](results/balanced/mission.json.gz) supplies the full motion, ray results and hold events. The other two plans use the same layout in [results](results/) and [mixed](results/mixed/). The [calculation notes](REPRODUCE.md) list source revision, tools and verification commands.
* The [search archive](results/search/) retains first-pass and alternative fits, successful and partial withdrawal candidates, and the station trees. Its early snapshot is historical. The final CSVs and the schedule metrics supersede those intermediate counts.
