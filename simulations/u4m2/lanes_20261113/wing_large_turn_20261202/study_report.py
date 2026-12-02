"""Write the engineering results and per-target status from the verified release files."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import shutil
from zoneinfo import ZoneInfo

import numpy as np

HERE=Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_text())


def run(args):
    data=args.work
    out=HERE/"results";out.mkdir(exist_ok=True)
    release=args.delivery
    for name in ("ASRC-Wing-Large-Turn-Register.csv","new_verified_routes.json","return_facing_holds.json",
                 "coverage.json","A1-065-tension-timeline.csv"):
        shutil.copyfile(release/name,out/name)
    shutil.copyfile(data/"selected-turn.png",out/"large_turn.png")
    shutil.copyfile(data/"rim-kernel-test.json",out/"rim_test.json")
    coverage=load(out/"coverage.json")
    proofs=load(out/"new_verified_routes.json");by_id={r["id"]:r for r in proofs}
    holds=load(out/"return_facing_holds.json")
    review=load(args.selection/"all-checked-alternatives.json")
    checkpoints={}
    for d,f in (("archived-holds","summary.json"),("first-controlled-holds","summary.json"),("dense-edge","summary.json"),
               ("early-refit","refits.json"),("gravity","continuation.json"),("gravity-side","continuation.json"),
               ("gravity-routes","attempts.json"),("threaded","attempts.json"),("neighbor","attempts.json"),
               ("compact-neighbors","attempts.json"),("alternative-entry-055","attempts.json"),("compact","attempts.json")):
        if (data/d/f).is_file():checkpoints[d]=load(data/d/f)
    poses=load(data/"matched/targets.json")
    source=load(data/"neighbor/translations.json")
    checkpoints["spatial_fit_count"]=sum(r["checks"].get("shape_fits_at_unresolved_gravity",0) for r in poses)
    checkpoints["spatial_fit_targets"]=sum(r["checks"].get("shape_fits_at_unresolved_gravity",0)>0 for r in poses)
    checkpoints["reused_passage_candidates"]=[r["id"] for r in source if r["terminal_and_phase_boundary_offers"]]
    checkpoints["other_inward_targets_checked"]=len(source)
    checkpoints["all_checked_alternatives"]=review
    (out/"search_status.json").write_text(json.dumps(checkpoints,indent=2,allow_nan=False)+"\n")
    featured=by_id["A1-065"]
    optimal=[r for r in review if r["id"]=="A1-065" and r["selected"]][0]
    alternate=[r for r in review if r["id"]=="A1-065" and not r["selected"]]
    example=next(r["trace"] for r in json.load(gzip.open(release/"new_receipts.json.gz")) if r["trace"]["target_id"]=="A1-065")
    pre=example["entry"]["knots"]
    straight=np.linalg.norm(np.subtract(pre[-1]["root_mm"],pre[0]["root_mm"]))
    hp=example["steering"][-1]["knots"][-1]
    stats=list(by_id.values())
    example_angle=featured["outer_rim_probe_midpoint_crossings"][0]["estimated_crossing_to_capture_turn_deg"]
    geometry=featured["capture_geometry"]
    area1=coverage["areas"][0]["source_aperture_passes"]
    rows="\n".join(f'| {r["id"]} | {"Side wall" if r["id"] in ("A1-001","A1-002") else "Return-facing"} | {r["turn_deg"]:.2f} | {r["active_feed_mm"]:.1f} | {r["force_min_N"]:.3f}–{r["force_max_N"]:.4f} | {r["minimum_recorded_swept_gaps_mm"][0]:.3f} / {r["minimum_recorded_swept_gaps_mm"][1]:.3f} | {r["recorded_knots"]} |' for r in sorted(stats,key=lambda s:s["id"]))
    labels=", ".join(coverage["static_only"]) or "None"
    utc=datetime.now(timezone.utc)
    local=utc.astimezone(ZoneInfo("America/New_York"))
    note=(
        f'The earlier independently verified route used {alternate[0]["active_feed_mm"]:.0f} mm of active-phase feed. '
        f'Extending the straight approach lowered that distance to {optimal["active_feed_mm"]:.0f} mm '
        f'({100.*(1.-optimal["active_feed_mm"]/alternate[0]["active_feed_mm"]):.1f}% less). '
        'Both versions remain in the evidence archive.'
    ) if alternate else ""
    with np.load(data/"controlled/exact_states.npz") as states:
        n=len(states["seed"]); turns=np.degrees(np.arccos(np.clip(states["frames"][:,-1,0,0],-1,1)))
    geo=checkpoints["spatial_fit_targets"]; pure=checkpoints["reused_passage_candidates"]
    extra=[]
    for target,stage in (("A1-063","threaded"),("A1-055","alternative-entry-055")):
        entry=next((e for e in checkpoints.get(stage,[]) if e["id"]==target),None)
        if entry is None or target in by_id:
            continue
        counts=entry["checks"]
        branches=counts.get("no_certified_feed_and_bend_schedule",0)
        rods=counts.get("edge_body_at_native_rim",0)
        bounds=counts.get("edge_articulation_interval_margin",0)
        if branches:
            reasons=[]
            if rods:
                reasons.append(f"{rods} trial edges failed the body-to-rim clearance gate")
            if bounds:
                reasons.append(f"{bounds} failed adaptive motion interval certification")
            if reasons:
                extra.append(f"For {target}, "+" and ".join(reasons)+".")
    failures=" ".join(extra)
    text=f"""# Large-turn wing fastener inspection

Evidence cutoff **{local:%Y-%m-%d %H:%M:%S %Z} ({utc:%Y-%m-%d %H:%M:%S UTC})**.

The 500 g U4+M2 snake can return its thermal probe toward the access opening and acquire an inward-facing rivet on the supplied panels. For **A1-065**, the head turns **{featured['turn_deg']:.2f}°** from its parked direction, reaches the required five points and withdraws. The independently verified three-panel total rises from **54 to {coverage['source_panel_round_trips']} of 168**. Area 1 rises from zero to **{area1}/80**. Area 2 retains **32/63** and Area 3 retains **22/25**. The mounted wing still has zero registered full paths. [Target register](results/ASRC-Wing-Large-Turn-Register.csv) · [Previous route study](../wing_path_search_20261202/README.md)

## How the snake turns back

A straight advance at the final carriage depth clips the thermal head against the source solids in the tested rear-facing placements. The planner instead selects a loaded winch configuration and a carriage depth at each intermediate step. The exterior fixture holds the same attitude throughout each target's individual pass. All three original STEP panels stay assembled throughout each pass.

At A1-065 the selected route first advances **{straight:.1f} mm** at fixed shape. The eight changing winch phases then use **{featured['active_feed_mm']:.1f} mm** of total axial travel while shape change moves the tip **{featured['steering_tip_mm']:.1f} mm relative to the carriage**. The 3-D direction changes **{featured['turn_deg']:.2f}°** from parking to capture. The signed yaw and pitch changes are **{featured['capture_yaw_pitch_change_deg'][0]:+.2f}°** and **{featured['capture_yaw_pitch_change_deg'][1]:+.2f}°**. The probe midpoint crosses the outer opening during straight insertion. Its estimated direction change from this crossing to the capture is **{example_angle:.2f}°**. At the hold the base-to-head angle is **{featured['source_axis_deg']:.2f}°**. The joint and parking angles use different reference frames.

At capture the centerline reaches **{geometry['deepest_centerline_inward_mm']:.1f} mm** inward from the outer rim. The probe face center looks back from **{geometry['probe_face_center_inward_mm']:.1f} mm** inward at a rivet centered **{geometry['target_center_inward_mm']:.1f} mm** inward. The sampled M5 centerline bend radii range from **{geometry['M5_sampled_centerline_radius_mm'][0]:.1f} to {geometry['M5_sampled_centerline_radius_mm'][1]:.1f} mm**, measured from consecutive triples of rod nodes inside that module. These radii describe the simulated centerline at this hold.

{note} At the capture, the first four U modules have individual relative rotations of **{', '.join(f'{v:.1f}°' for v in hp['bend_deg'][:4])}**. M5 supplies **{hp['bend_deg'][4]:.1f}°** and M6 supplies **{hp['bend_deg'][5]:.1f}°**. Each value comes from its adjacent pair of 3-D module frames. [Shape and rope-tension figure](results/large_turn.png)

## Verified round trips

| Rivet | Target face | Parking-to-capture turn (°) | Active feed (mm) | Twelve-rope range (N) | Swept body / head lower gap (mm) | Checked knots |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
{rows}

For A1-065 the minimum modeled swept gaps are **{featured['minimum_recorded_swept_gaps_mm'][0]:.3f} mm** at the body, **{featured['minimum_recorded_swept_gaps_mm'][1]:.3f} mm** at the head and **{featured['minimum_recorded_swept_gaps_mm'][2]:.3f} mm** at the rear shaft. The CAD guard already includes a 0.5 mm allowance. The 5 mm head value is a certified lower bound. At the acquisition all five camera rays and all five heating rays hit the marked native fastener. The nine coil standoff rays span **{featured['coil_mm'][0]:.2f}–{featured['coil_mm'][1]:.2f} mm**. The simulated sequence includes **1.5 s** of settling and **10 s** of acquisition. At the model's nominal **30 mm/s** axial and **12 mm/s** winch speeds, the logged capture completes at **{featured['capture_after_s']:.2f} s** and the round trip at **{featured['end_after_s']:.2f} s**. [Independent path checks](results/new_verified_routes.json) · [Synchronized A1-065 tensions](results/A1-065-tension-timeline.csv)

## Search and verification

- The initial 256-state catalogue reaches a maximum base-to-head direction angle of **{turns[:256].max():.2f}°**. Steering towards separate U4, M5 and M6 tangent targets using the existing rope actuators produced **{n-256}** additional accepted shapes with angles up to **{turns[256:].max():.2f}°** in free space. This finite search supplies initial poses. Establishing a mechanical limit would require a dedicated boundary study.
- The older sharp poses and the new high-curvature shapes were screened across all 80 Area 1 rivets. Matching those shapes rigidly to known optical windows yielded a geometric placement at **{geo}/80** targets before solving again under the new support inclination. Gravity continuation recovered a loaded whole-robot acquisition pose at **{len(holds)}** return-facing targets. The loaded-pose table records whether the selected complete route uses the same terminal geometry. A transferred route can reach the same rivet in a different configuration. The replay labels targets that have only a static hold. [Loaded return-facing poses](results/return_facing_holds.json)
- The search tested finite body and head clearance to the outer rim and both smaller native rim planes. The complete CAD mesh also constrains the head, body and rear shaft at rest and in motion. Comparison against the earlier independent vector calculation covered **750 segment groups**, including coplanar and zero-length segments. The largest numerical difference was **{load(out/'rim_test.json')['largest_difference_mm']:.2e} mm**. A legacy slab projection rejected A1-002. It projects a full capsule radius across a neighborhood of the thin step. The spatial distance and complete CAD sweep were evaluated independently for the accepted route. [Rim comparison](results/rim_test.json) · [Spatial clearance](native_clearance.py)
- Each new receipt was reconstructed from saved locked lengths and equilibrium states. The separate rim-distance computation was used for both directions of every adaptive motion edge, including nonadjacent self-clearance, rear travel and boundary tangent checks. The source-panel count credits only new IDs with a verified trace hash. Local probe windows remain available on all 168 fasteners. [Independent verifier](validate_turn.py)
- The A1-065 fixture and shape history were translated to the other **{len(source)}** return-facing targets at seven local offsets each. **{len(pure)}** other targets had a placement that cleared the saved phase boundaries and initial feed in this transfer screen. The tested candidates were **{', '.join(pure)}**. Full motion is credited only in the verified table above. The failure ledger includes the fixed-depth attempts, changing-depth checks, gravity refits and fully checked alternatives. [Search ledger](results/search_status.json)

## Physical scope and remaining work

The model uses the unmodified 500 g payload, 28 mm axial center of mass, 24 × 32 × 66 mm probe concept, 63 mm body envelope, gravity, 12 elastic winches and a 27° M6 gate. At A1-065 the A-left rope peaks at **{featured['force_max_N']:.5f} N**, only **{30.-featured['force_max_N']:.5f} N** below the 30 N planning ceiling. A-right falls to **{featured['force_min_N']:.5f} N** against a 2.5 N lower limit. The high M5 rotation and small rope-force reserve warrant a load-margin and material-strain study before a hardware trial. Positive fixed-winch tangent stiffness supports a quasi-static equilibrium. Dynamic response, material life, actual thermal contrast and crack detection still require validation. The separate M5 bore-contact study reported a 1 mm PA12 ring gauge at 1.219% against its 1.2% screen on its own load case. The 127° M5 pose requires a fresh structural load case. [M5 contact screen](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/7957a154910001e37c2319e8af22ace4e86ad030/reports/daily/Evening_Report_2026_12_01.md)

Other loaded terminal poses with an open round trip in the release are **{labels}**. {failures} Explore alternate entry attitudes and intermediate bend shapes at those targets. For the remaining inward-facing strips, solve the bend and exterior placement together. Translations alone failed the phase-boundary screen at most positions. An installed-wing result and the 95% tank-surface objective require a registered enclosing model, a permitted access datum and an area-based coverage check. [Native inspection scope, page 9](https://drive.google.com/file/d/1avAsoQNA1D6xCdpB4t6QA8dA_Vamoz4F/view#page=9)

## Reproduction

The rod and existing engineering data are from revision `4b2ca6b1d8e9361b962a607dcb09d7b048b381e2` and the archived three-panel study. Use its documented environment with one BLAS thread and the native rim CAD cache. The inspection-assembly STEP SHA-256 is `3b0527310f8b2b59a82e15ebe614c2b98c4709e98875aba43884eab9177f6d46`. The evidence package includes a selected receipt for every new ID, checked alternatives, search outputs, input identities and the scripts. The offline HTML contains its own CAD mesh, controls and timelines. The companion 17.2 s MP4 shows the selected A1-065 round trip at three times simulated speed with all twelve synchronized rope channels. Play A1-065 for the return-facing demonstration. Targets marked **Static pose only** display the loaded configuration and tensions with playback disabled.

```bash
python control_turn.py "$LOADED_BANK" "$OUT/controlled"
python thread_turn.py "$NATIVE_CAD" "$REFITTED_BANK" "$REFITTED_HOLDS" "$OUT/threaded" --only A1-065 --layers 8 --starts 2
python compact_entry.py "$NATIVE_CAD" "$FIRST_A1_065_RECEIPT" "$OUT/compact"
python validate_turn.py "$NATIVE_CAD" "$OUT/verification.json" "$SELECTED_RECEIPTS"
python check_rims.py "$NATIVE_CAD" "$OUT/rim_test.json"
```
"""
    (HERE/"README.md").write_text(text,encoding="utf-8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("work","delivery","selection"):
        p.add_argument(k,type=Path)
    run(p.parse_args())
