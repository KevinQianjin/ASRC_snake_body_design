"""Compile the numerical report from the evidence tables in this directory."""
from collections import Counter
from pathlib import Path
from importlib.metadata import version
import csv,json,platform,sys
R=Path(__file__).resolve().parent/"results"
D=R/"upward"
def read(f):return json.loads(f.read_text())
def rows(f):
    with f.open(newline="") as h:return list(csv.DictReader(h))
def display(x,n=2):
    return f"{float(x):.{n}f}"
def report():
    routes=read(D/"continuous.json")
    c=read(D/"coverage.json")
    trials=rows(D/"bend_comparison.csv")
    status=rows(D/"fasteners.csv")
    shots=rows(D/"exposures.csv")
    stops=rows(D/"stops.csv")
    settings=read(R/"orientation.json")
    assert c["paired_trials"]==len(trials)==168
    runs=routes["runs"]
    n=routes["unique_targets"]
    groups=c["unique_by_deepest_level"]
    assert n==groups["verified"]==len(stops)
    prior=[r for r in trials if r["prior_result"]=="M6_above_limit"]
    win=[r for r in prior if r["free_result"]=="loaded"]
    n1=c["free_results"].get("loaded",0)
    both=c["both"]
    old=sum(x["prior_result"]=="loaded" for x in trials)
    fresh=[x for x in trials if x["free_result"]=="loaded"]
    first=max(runs,key=lambda q:len(q["ids"]))
    hot=max(runs,key=lambda q:q["max_M6_deg"])
    tight=max(runs,key=lambda q:q["tension_max_N"])
    gap=min(x["sweep_min_mm"] for x in runs)
    above=len(c["motion_above_reference"])
    port=lambda name:"Port "+name.split("-")[1]
    out=[f"""# Continuous underside inspection | 12 December 2026

**{n} of 168 fasteners ({100*n/168:.1f}%) have verified simulated round trips on the supplied panels.** The other {168-n} remain unverified. The longest run captures {len(first['ids'])} fasteners with one insertion and one withdrawal. {above} individual round trips exceed the former M6 reference of 27° during approach, capture or return.

[Offline 3D replay](results/upward/ASRC-Underside-Inspection-2026-12-12.html) · [All 168 outcomes](results/upward/fasteners.csv) · [Exposure sequence](results/upward/stops.csv) · [Twelve rope channels](results/upward/continuous_tensions.csv) · [Angle comparison](results/upward/bend_comparison.csv)

**Exploratory simulation only.** The two new search settings remove the upper tension and M6 bend cutoffs successively. The historical 30 N and 27° markers remain visible. Values outside them require separate material, joint and actuator evidence. No motion command in this study is suitable for direct hardware use. The model has zero verified installed-wing routes. There are no measured thermograms or defect diagnoses.

## Continuous visits

The same targets take **{routes['combined_s']:.2f} s in {routes['entries']} entries** compared with {routes['separate_s']:.2f} s in {n} separate round trips. Sharing the entry and exit saves {routes['saved_s']:.2f} s ({routes['saved_percent']:.2f}%) and {n-routes['entries']} insertions. Both totals include {1.5*n:.1f} s of settling and {10*n:.1f} s of imaging. They exclude external setup, alignment between runs, cable friction, waiting for thermal recovery and processing. The comparison only covers the verified subset.

| Run | Port | Tilt from up | Stops | Separate (s) | Shared (s) | Time saved | Peak rope (N) | Peak M6 | Sweep bound (mm) |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|"""]
    for r in runs:
        out.append(f"""| {r['run']} | {port(r['access'])} | {r['tilt_from_vertical_deg']:.2f}° | {len(r['ids'])} | {r['separate_s']:.2f} | {r['return_s']:.2f} | {r['saved_percent']:.1f}% | {r['tension_max_N']:.2f} | {r['max_M6_deg']:.2f}° | {r['sweep_min_mm']:.3f} |""")
    out.append("")
    for r in runs:out.append(f"- **Run {r['run']}**  "+" → ".join(r["ids"]))
    out.append(f"""
Each visit holds its own support position and tilt. All motion begins outside, feeds from below, steers within the port, settles for 1.5 s and images for 10 s at each stop. The path can collect images during the return portion. A shared prefix is traversed once in each direction. The planner only shares identical certified edges with collinear supports. It checks continuity of carriage position, nodes, head frame, bend, commands and tensions at each join. Separate runs may require an external setup change. There is no claim of globally optimal scheduling.

The highest rope force is **{tight['tension_max_N']:.3f} N** on {tight['peak_rope']} in run {tight['run']} at {tight['first_peak_s']:.3f} s. The largest M6 rotation is **{hot['max_M6_deg']:.3f}°** in run {hot['run']} at {hot['first_M6_peak_s']:.3f} s. Peak motion loads may occur far from the exposure. The minimum reported sweep bound is {gap:.3f} mm. A 5.000 mm feed certificate quantifies no additional safety margin.

Open the downloaded HTML in a recent WebGL browser. Choose a run and press Play, or select a fastener in the inspection sequence to seek to the middle of its exposure. Green points indicate exposures completed within the selected run. The ledger below the player shows the overall evidence status. The curve shows the largest of twelve tensions at each step. Peak load and Peak bend locate separate events. The display interpolates between recorded states.

## Effect of removing the M6 screen

Both ranked searches used identical starting placements, a 500 g head, free initial tilt, no upper tension limit and the same CAD and optical checks. The second search also removes the angle penalty in the fitting and withdrawal objectives and the M6 cutoff at equilibrium and motion verification. The 2.5 N floor and internal geometry tests remain active. The recorded angle is the relative orientation change across module M6. It is distinct from global pitch, yaw and insertion tilt.

| Matched first-choice attempts | Count |
|---|---:|
| Loaded poses with M6 at most 27° | {old} |
| Loaded poses without the angle screen | {n1} |
| Loaded in both | {both} |
| Found only by the unrestricted fit | {c['gain']} |
| Found only by the earlier fit | {c['lost_in_new_search']} |
| Distinct targets with a loaded pose in either fit | {old+n1-both} |
| Unrestricted loaded poses above 27° | {c['free_loaded_above_27']} |
| Previous final rejection at the M6 gate | {len(prior)} |
| Recovered from that category as loaded poses | {len(win)} |

The optimizer can settle on a different local solution when its penalties change. Earlier accepted poses remain available even when the second fit fails. These matched counts exclude targeted starts, shared-path extensions and alternates. A loaded pose alone earns no inspection credit.

The [identical-command control](results/upward/gate_controls.json) re-evaluates three recorded poses with the same 12 locked lengths under the three policies. A2-045 reaches {next(x['free_M6_deg'] for x in trials if x['id']=='A2-045')[:5]}° at imaging. It first fails the former force screen, then the former M6 screen, and passes the unrestricted equilibrium check. This control measures the effect of changing the acceptance tests independently of how the optimizer chose the pose.

### Highest evidence level per fastener

| Region | Verified | Motion only | Pose only | Open | Total |
|---|---:|---:|---:|---:|---:|""")
    for area in ("A1","A2","A3","All"):
        counts=Counter(s["status"] for s in status if area=="All" or s["id"].startswith(area))
        out.append("| "+area+" | "+" | ".join(str(counts[k]) for k in ("verified","candidate","hold","open"))+f" | {sum(counts.values())} |")
    out.append("""
Motion only includes unverified proposals and failed verifications. Pose only indicates a separate loaded start. Open means no such start or qualifying motion has been recorded. Results are search outcomes, never impossibility proofs. The [per-target ledger](results/upward/fasteners.csv) includes the assigned run and capture time, earlier search outcome, both ranked trials and recorded unsuccessful motion attempts.

### Unrestricted first-choice outcomes

| Last solver result | Fasteners |
|---|---:|""")
    for k,v in sorted(c["free_results"].items(),key=lambda p:(-p[1],p[0])):out.append(f"| {k.replace('_',' ')} | {v} |")
    out.append(f"""
### Model and acceptance

- The original source assembly has {settings['source_faces']:,} triangles and {settings['owner_samples']} ownership samples. [Registration](results/orientation.json) applies a single proper rotation to the CAD, gate bases, all 168 targets, surface normals and optical windows. Both circular outer normals point down along world −Y. Gravity remains −9.81 m/s² in Y. A positive vertical component is required on the insertion axis. A side oval is excluded.
- The [placement screen](results/angle_screen.csv) evaluates {c['rigid_pose_tests']:,} rigid seed transforms over the two circular openings. These are search starts. Full-load equilibrium uses the repository U4+M2 actuator and rod model, a 28 mm head centre-of-mass offset and twelve locked lengths. The 63 mm body, 40 mm rear support, 1,084 mm travel bound, 24 × 32 × 66 mm probe, 0.5 mm CAD allowance and 5 mm swept clearance are retained.
- Each verified path has an exterior start, a complete return through the same opening, three rim sections checked, adaptive sweep checks, a positive boundary tangent and a bounded equilibrium residual. Each exposure checks five camera rays, five heating rays against the marked fastener owner and nine standoffs within 3–28 mm. Observed standoffs span {min(float(x['standoff_min_mm']) for x in shots):.3f}–{max(float(x['standoff_max_mm']) for x in shots):.3f} mm. The largest recorded residual is {max(float(x['residual_Nm']) for x in shots):.3g} N m. The lowest scaled boundary tangent is {min(float(x['min_tangent']) for x in shots):.3g}. This is a quasi-static calculation. It does not establish dynamic stability, temperature response or thermal contrast.
- The solver uses 32 subdivisions on limiting body segments. Selected tight approaches refine probe inflation with 16 bisections. Near a port, a second rear-shaft certificate samples the full fixed axis at 0.1 mm spacing and subtracts half the spacing, the shaft radius and mesh allowance. The minimum of CAD and rim lower bounds is valid for every subsegment. A failed full-axis certificate falls back to the actual exposed segment. [Carriage checks](results/upward/carriage.json) give the bounds for qualifying runs. Shortening a support before entry is only accepted along the same axis, with the retained support a subset of the original and an independent recheck of the remaining geometry.
- A2-030 was first obtained under a 40 N pilot ceiling. Its verified motion also satisfies the unrestricted case. The original 144/168 result used a different gravity registration and included oval entry. The [fixed-fixture controls](results/matched_fixtures.csv) and [two earlier oval routes](results/bench/exposures.csv) remain separate. None of those earlier round trips counts towards the new totals.

## Files and reproduction

- [Run metrics and support coordinates](results/upward/continuous.json), [ordered stops](results/upward/stops.csv), [edge directions](results/upward/segments.csv) and [motion samples](results/upward/continuous_tensions.csv) use a clock reset at the start of each run. Each sample includes head position and direction, M6 bend, clearance bounds, commands and twelve tensions.
- [Individual round trips](results/upward/exposures.csv), [independent checks](results/upward/verified.json), [individual tension histories](results/upward/tensions.csv) and [route records](results/upward/receipts.json.gz) also cover independent entry-to-return replays. Their timing is different from the combined schedule. Common edges are stored once by SHA-256. Run `python motion_store.py results/upward/receipts.json.gz` to reconstruct and check each original route hash.
- [Loaded starts](results/upward/holds.csv), [ranking seeds](results/ranked_starts.json.gz), [fit histories](results/starts.json.gz) and [motion attempts](results/motions.json.gz) preserve intermediate and failed solutions. The [coverage summary](results/upward/coverage.json) counts unique IDs.
- The source revision was `{c['source_revision']}`. For offline numerical checks run `python check_series.py` with NumPy. A full solver checkout requires the sibling studies and input archives. [Runtime versions](results/runtime.json) and [commands](reproduce.sh) describe the environment. Use `bash reproduce.sh --check` to audit the stored evidence and player, `--resolve` for the slower independent equilibrium and motion checks and `--search` for the search in a disposable copy. Keep archival results in place in the original checkout. Only the current study's generated results should be moved aside in that disposable copy.
- [Browser checks](results/upward/viewer_test.json) exercise all stops and both desktop and mobile layouts with the network offline. The HTML itself embeds the simulation data and the rendering code.

## Remaining work

1. Recover unverified IDs by searching additional ranked placements at both openings, then checking the entire exterior-to-exterior motion. Start from loaded holds and neighboring proved runs. Retain failed endpoints and full-sweep rejections separately.
2. Recheck the highest-angle and highest-tension segments against detailed guide, tendon, NiTi, end-disk, joint and drive models. Set physical operating limits from instrumented tests before running hardware. This model does not validate high-curvature contact, cable slip, fatigue, heat recovery or actuator ratings.
3. Add the installed obstructions and verified rig geometry. Confirm visibility, heating and image quality with a representative fastener coupon. The fastener count cannot establish a percentage of total tank surface coverage.
""")
    return "\n".join(out)
if __name__=="__main__":
    raw=read(R.parent.parent/"wing_corridors_20261212/results/runtime.json")
    raw.update(base=read(D/"coverage.json")["source_revision"],python=platform.python_version(),force_N=[2.5,None],M6_limit_deg=None,prior_M6_deg=27)
    raw["packages"]={k:version(k) for k in raw["packages"]}
    (R/"runtime.json").write_text(json.dumps(raw,indent=2)+"\n")
    (R.parent/"README.md").write_text(report())
