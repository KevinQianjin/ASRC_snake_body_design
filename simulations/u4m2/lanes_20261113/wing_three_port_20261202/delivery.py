"""Build the target register, reproducible evidence bundle, engineering report, tensions and offline playback."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version,PackageNotFoundError
import json
from pathlib import Path
import platform
import re
import shutil
from types import SimpleNamespace
from zipfile import ZipFile,ZIP_DEFLATED
from zoneinfo import ZoneInfo

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from port_study import BASELINE,HERE,Wing,gates,get_baseline,read_gz,save
from collect import collect
from build_replay import build,pack_stages
from publish_replay import ROPE_NAMES,timeline

NAME="ASRC-Wing-Three-Port-2026-12-02"
RELEASE="simulations/u4m2/lanes_20261113/wing_three_port_20261202"
PRIOR="171d0aad0618e8c85c6a69f98e0bbeb01bc0ca52"
LIVE="https://asrc-500g-design-handover.kevinqjchen.chatgpt.site"
DRIVE="https://drive.google.com/file/d/1avAsoQNA1D6xCdpB4t6QA8dA_Vamoz4F/view#page=9"


def checkfile(path):
    with path.open("rb") as stream:
        h=sha256()
        for block in iter(lambda:stream.read(1024*1024),b""):h.update(block)
    return h.hexdigest()


def when(instant):
    t=datetime.fromisoformat(instant.replace("Z","+00:00"))
    return t.astimezone(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M:%S %Z")+" ("+t.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")+")"


def plot(path,cov):
    plt.rcParams.update({"font.family":"DejaVu Sans","svg.fonttype":"none","svg.hashsalt":"asrc-three-port","font.size":11})
    fig,ax=plt.subplots(figsize=(8.6,3.1))
    for area,row in enumerate(cov["areas"]):
        old=[6,32,22][area];total=row["local_holds"];now=row["source_aperture_passes"]
        y=2-area
        ax.barh(y,total,color="#e1e7e9",height=.5)
        ax.barh(y,old,color="#244b58",height=.5)
        ax.barh(y,now-old,left=old,color="#20846f",height=.5)
        ax.text(total+1,y,f"{now} / {total}",va="center",color="#183943",weight="bold")
    ax.set_yticks([2,1,0],["Area 1","Area 2","Area 3"]);ax.set_xlim(0,94);ax.set_ylim(-.5,2.9)
    ax.set_xlabel("Native fasteners");ax.set_axisbelow(True);ax.xaxis.grid(True,color="#e8eded")
    ax.spines[["top","right","left"]].set_visible(False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c,label=t) for c,t in (("#244b58","Prior verified"),("#20846f","New verified"),("#e1e7e9","Route open"))],
              ncols=3,loc="upper left",bbox_to_anchor=(0,1.14),frameon=False)
    fig.tight_layout();fig.savefig(path,metadata={"Date":None});plt.close(fig)
    path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")


def tensions(out,scene,ports,receipts):
    folder=out/"tensions";folder.mkdir(exist_ok=True)
    for item in receipts:
        r=item["trace"];v=timeline(scene,ports[r["entry_label"]].probe,r,ports[r["entry_label"]])
        with (folder/(r["target_id"]+".csv")).open("w",newline="") as stream:
            w=csv.writer(stream,lineterminator="\n")
            w.writerow(["start_s","end_s","phase","head_x_mm","head_y_mm","head_z_mm","root_x_mm","root_y_mm","root_z_mm",
                        "body_lower_gap_mm","probe_lower_gap_mm","rear_lower_gap_mm",*[n.replace(" ","_")+"_N" for n in ROPE_NAMES]])
            for frame in v["stages"]:
                q=frame["a"]
                w.writerow([frame["start_s"],frame["end_s"],frame["phase"],*q["nodes_mm"][-1],*q["root_mm"],*frame["gaps_mm"],*q["tensions_N"]])
            last=v["stages"][-1];end=last["b"]
            w.writerow([last["end_s"],last["end_s"],"Returned to parking",*end["nodes_mm"][-1],*end["root_mm"],*last["gaps_mm"],*end["tensions_N"]])


def update_index(path,cov,checks,cutoff,pairs):
    page=path.read_text()
    count=cov["source_panel_round_trips"]
    page,hits=re.subn(r"168 local acquisitions, [0-9]+ source-panel round trips",f"168 local acquisitions, {count} source-panel round trips",page,count=1)
    if hits!=1:raise ValueError("The handover overview has changed; update its current scope first")
    heading="## 2 December 2026\n";start=page.index(heading)+len(heading)
    end=page.index("## 1 December 2026",start)
    area=", ".join(f"**{d['source_aperture_passes']}/{d['local_holds']}** in Area {d['area']}" for d in cov["areas"])
    table={r["id"]:r for r in checks}
    text=["","### Three-entry search for the 168 wing fasteners","",
          f"**{count}/168** fasteners have individually verified 500 g robot round trips on the original three CAD panels, up from **60**. Coverage is {area}. All 168 have local thermal-probe acquisition records. The remaining **{168-count}** need a complete source-panel path. Installed-wing verification remains **0/168**. Tank-wall surface coverage needs a registered enclosure and a measurable wall area.","",
          f"- Each of the **108** previously open fasteners was screened at the oval and both circular openings. The initial search evaluated **{cov['shape_window_port_trials']:,}** shape and viewing-window combinations. The loaded model includes the smaller inner diameters of **87 mm** and **80 mm**."]
    if "A1-063" in table:
        d=table["A1-063"]
        text.append(f"- At **A1-063**, the head turns **{d['turn_deg']:.2f}°**, changes yaw and pitch by **{d['yaw_pitch_change_deg'][0]:+.2f}° / {d['yaw_pitch_change_deg'][1]:+.2f}°**, and moves **{d['tip_from_steering_mm']:.1f} mm** relative to the carriage. Axial travel during steering totals **{d['feed_assist_mm']:.1f} mm**.")
    if "A2-059" in table:
        d=table["A2-059"]
        text.append(f"- At **A2-059**, the snake moves its head **{d['tip_from_steering_mm']:.1f} mm** relative to the carriage with **{d['feed_assist_mm']:.1f} mm** of axial travel during steering. The full simulated round trip takes **{d['end_after_s']:.2f} s** and reaches **{d['force_max_N']:.3f} N**.")
    if "A3-023" in table:
        d = table["A3-023"]
        text.append(f"- **A3-023** gained a complete route by inserting a fixed-winch waypoint and adjusting axial feed where the continuous clearance check had failed. The head turns **{d['turn_deg']:.2f}°**. It finishes the exposure at **{d['capture_after_s']:.2f} s** and returns fully outside at **{d['end_after_s']:.2f} s**. [Replay A3-023]({LIVE}/wing-fastener-inspection.html?target=A3-023)")
    if pairs:
        ex=next((v for v in pairs if v["id"]=="A2-014_A2-011"),pairs[0])
        a,b=ex["events"][:2]
        text.append(f"- One fixture can inspect **{a['id']} and {b['id']}** in **{ex['duration_s']:.2f} s** with one entry and one withdrawal. Each rivet receives its own ten-second exposure. [Play both inspections]({LIVE}/wing-fastener-inspection.html?pair={ex['id']})")
        longest=max(pairs,key=lambda v:v["exposures"])
        schedule=cov.get("verified_subset_schedule")
        if longest["exposures"]>2 and schedule:
            text.append(f"- The longest sequence acquires **{longest['exposures']} different fasteners in one entry** and returns outside in **{longest['duration_s']:.2f} s**. The verified subset fits into **{schedule['minimum_entries']} entries** using these route options. Its **{schedule['selected_time_s']/60:.2f} min** duration covers robot motion and exposure, with exterior relocation timed separately in future work. [Play the multi-fastener route]({LIVE}/wing-fastener-inspection.html?pair={longest['id']}) · [Full entry schedule]({RELEASE}/results/inspection_schedule.json)")
    text.extend([f"- Each passing replay displays the head trajectory, 12 rope tensions and target status during the 1.5 s settling and 10 s heating and imaging interval. **{len(cov['static_only'])}** additional fasteners have a loaded inspection pose awaiting a complete route.","",
                 f"[Play the 3D routes]({LIVE}/wing-fastener-inspection.html) · [Engineering report]({RELEASE}/README.md) · [168-fastener register]({RELEASE}/results/target_register.csv) · [All 504 fastener–opening results]({RELEASE}/results/target_port_status.csv) · [Offline replay]({LIVE}/downloads/{NAME}.html) · [Evidence download]({LIVE}/downloads/{NAME}-Evidence.zip)","",
                 f"Evidence cutoff **{when(cutoff)}**. Earlier on 2 December the revised oval model increased coverage from 34 to 54. Six large-turn routes then raised it to 60. [Earlier 54-route study](simulations/u4m2/lanes_20261113/wing_path_search_20261202/README.md) · [60-route large-turn report](simulations/u4m2/lanes_20261113/wing_large_turn_20261202/README.md) · [A1-065 video]({LIVE}/assets/wing-large-turn/A1-065.mp4)","",""])
    path.write_text(page[:start]+"\n".join(text)+page[end:])


def report(a,cov,checks,ledger,finder,times,manifest,failures):
    code=set(cov["new"]);remaining=168-cov["source_panel_round_trips"]
    lines=[ "# Three-port wing fastener inspection","",
            f"The 500 g U4+M2 snake has **{cov['source_panel_round_trips']}/168 independently replayed source-panel round trips**, up from 60. **{remaining}** fasteners still need a complete route. All 168 have a local compact-probe acquisition. Installed-wing verification remains **0/168**. [Interactive 3D replay]("+LIVE+"/wing-fastener-inspection.html) · [168-target register](results/target_register.csv) · [Per-opening results](results/target_port_status.csv)","",
            f"Run start **{when(times['start_utc'])}**. Engineering evidence cutoff **{when(a.cutoff)}**. Four-hour delivery deadline **{when(times['deadline_utc'])}**. Results below include completed checks at the cutoff. The earlier morning study remains available in the [large-turn archive](../wing_large_turn_20261202/README.md).","",
            "## Verified round trips","",
            "| Area | Marked fasteners | Earlier verified | New | Verified full returns | Open |","| --- | ---: | ---: | ---: | ---: | ---: |"]
    for d,b in zip(cov["areas"],(6,32,22),strict=True):
        now=d["source_aperture_passes"];num=d["local_holds"]
        lines.append(f"| {d['area']} | {num} | {b} | {now-b} | {now} | {num-now} |")
    lines+=["", "![Previously verified, newly verified and open routes by native inspection area](results/coverage.svg)","",
            "Each pass begins fully outside one measured cutout. It contains the loaded entry, tendon-driven motion, 1.5 s settling, 10 s heating and imaging, and the reverse withdrawal. The replay gives credit at the end of the exposure. Its 12 load channels follow the selected time. Different fixtures have separately parked starting poses. Their repositioning is outside these recorded passes.",""]
    if checks:
        lines+=["| New target | Access | Head turn | Yaw / pitch change | Body-driven head displacement | Feed during steering | Rope range | Round trip |",
                "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for d in sorted(checks,key=lambda x:x["id"]):
            yaw,pitch=d["yaw_pitch_change_deg"];name=d["id"]
            lines.append(f"| [{name}]({LIVE}/wing-fastener-inspection.html?target={name}) | {d['port']} | {d['turn_deg']:.2f}° | {yaw:.1f}° / {pitch:.1f}° | {d['tip_from_steering_mm']:.1f} mm | {d['feed_assist_mm']:.1f} mm | [{d['force_min_N']:.3f}–{d['force_max_N']:.5f} N](results/tensions/{name}.csv) | {d['end_after_s']:.2f} s |")
        worst=min(checks,key=lambda d:d["minimum_recorded_swept_gaps_mm"][0]); peak=max(checks,key=lambda d:d["force_max_N"])
        lines+=["",f"Across the new selected routes the lowest body sweep bound is **{worst['minimum_recorded_swept_gaps_mm'][0]:.3f} mm** at {worst['id']}. The highest individual rope load is **{peak['force_max_N']:.5f} N** at {peak['id']} against a 30 N planning ceiling. The fixed-shape entry verifier can return a 5.000 mm lower bound for a passing head sweep. That value is the certified bound of this geometric test. [Native-rim and force verification](results/route_checks.json)",""]
        with (a.out/"tensions"/(peak["id"]+".csv")).open(newline="") as f:
            records=list(csv.DictReader(f))
        rope,instant,phase,value=max(((k,r["start_s"],r["phase"],float(v)) for r in records for k,v in r.items() if k.endswith("_N")),key=lambda x:x[3])
        m6=max(checks,key=lambda r:r["max_M6_deg"])
        lines+=[f"At {peak['id']} the peak belongs to **{rope.removesuffix('_N').replace('_',' ')}** at **{float(instant):.2f} s** during **{phase.lower()}**. The largest M6 rotation in the selected new routes is **{m6['max_M6_deg']:.2f}°** at {m6['id']} against the **27°** model screen. This identifies where the planning limits are tight; actuator reserve under friction and physical material strength remain unmeasured. [Synchronized rope series](results/tensions/{peak['id']}.csv)",""]
    pairs=json.loads((a.out/"connected_pairs.json").read_text())
    if pairs:
        lines+=["### Multiple fasteners from one exterior setup","",
                "Each sequence starts outside and returns outside once. Some routes join two verified motions at the same inboard position, head orientation, rope commands and twelve tensions. Other routes pause at a verified motion's intermediate equilibrium, independently recheck the extra fastener's ten owner rays, nine coil distances and static clearance, and then resume the same motion. Each fastener receives 1.5 s settling and 10 s heating and imaging. Times are measured from the common start.","",
                "| Rivets in acquisition order | Exposure completion times | Returned outside | Time saved |",
                "| --- | ---: | ---: | ---: |"]
        for pair in pairs:
            ids=" → ".join(v["id"] for v in pair["events"])
            times_text=" / ".join(f"{v['capture_s']:.2f}" for v in pair["events"])
            lines.append(f"| [{ids}]({LIVE}/wing-fastener-inspection.html?pair={pair['id']}) | {times_text} s | {pair['duration_s']:.2f} s | {pair['duplicate_travel_avoided_s']:.2f} s |")
        lines+=["","Time saved uses the sum of those individual fasteners' recorded round trips as its baseline and excludes exterior repositioning. All IDs in this table already appear in the coverage tally. [Source trace hashes, force range and capture times](results/connected_pairs.json)",""]
        plan=json.loads((a.out/"inspection_schedule.json").read_text())
        lines += ["### Inspection schedule for the verified subset","",
                  f"The **{plan['fasteners']}** verified fasteners can be inspected in **{plan['minimum_entries']} exterior entries** using the published routes. The selection uses {plan['shared_entries']} shared entries and {plan['single_entries']} individual entries. It includes {plan['exposures']} exposures, of which {plan['repeated_exposures']} revisit a fastener. Simulated robot motion and exposures take **{plan['selected_time_s']/60:.2f} minutes**, compared with {plan['separate_time_s']/60:.2f} minutes when every fastener uses its individual route.",
                  "", f"The integer programme considers {plan['individual_options']} primary individual replays and {plan['shared_options']} shared-fixture sequences. It first minimises the number of entries, then minimises simulated time among those minimum-entry options. Both optimality gaps are recorded. Exterior fixture relocation, preparation and thermal recovery between entries require separate timing. [Selected runs, fastener order and solver bounds](results/inspection_schedule.json)",""]
        reserve=json.loads((a.out/"tension_reserve.json").read_text())
        lines+=["### Tendon load reserve","",
                "The nominal operating interval is 2.5–30 N on every rope. The following counts answer how many fasteners already have a verified trajectory that stays within a narrower interval for all twelve ropes. These are comparisons against the saved load histories. The physical actuator, friction and measurement uncertainty need bench data.","",
                "| Permitted rope range | Fasteners with a qualifying verified route |","| --- | ---: |"]
        for q in reserve["thresholds"]:lines.append(f"| {q['floor_N']:g}–{q['ceiling_N']:g} N | {q['fasteners']} / {reserve['fasteners']} |")
        lines+=["","[Per-trajectory limiting rope, M6 rotation and swept clearance](results/operating_margins.csv) · [Fasteners passing each reserve](results/tension_reserve.json)",""]
    methods=read_gz(a.out/"search_records.json.gz")
    partials=read_gz(a.out/"partial_search_records.json.gz")
    families=json.loads((a.out/"family_trials.json").read_text())
    post_search = methods.get('validation-waypoints', [])
    for record in post_search:
        if record.get('explicit_segments'):
            ident = record['id']
            status = 'independently verified' if ident in cov['new'] else 'still awaiting a complete passing independent replay'
            lines += [f"At **{ident}**, validation of the frozen path split segment {record['segment']} at its saved interior winch commands. The {record['explicit_segments']} subintervals had a minimum independently calculated sweep bound of **{np.min(record['independent_bounds_mm']):.4f} mm** in that segment. At the evidence cutoff this target was **{status}**. [Per-opening status](results/target_port_status.csv) · [Saved comparisons](results/search_records.json.gz)", ""]
    core=methods.get("matrix",[]); throat=methods.get("throat",[])
    native=json.loads((a.cad/"targets.json").read_text())
    detailed={r["id"]:r for r in finder}
    lines += ["## Where coverage is missing", "",
              "Each open fastener appears once in the following table. The columns show the strongest available evidence across the three openings. A placement offer fits an initial geometric screen; a loaded pose also holds the head in view under gravity. An open fastener still needs an independently replayed path from and back to the exterior.", "",
              "| Inspection area | Loaded acquisition pose | Geometric placement, loaded pose still open | Local probe acquisition only | Total open |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for area_id in (1, 2, 3):
        open_targets = [v for v in finder if v["area"] == area_id and v["status"] != "full"]
        holds = sum(v["status"] == "static" for v in open_targets)
        geometric = sum(v["status"] != "static" and any(p["geometric_offers"] for p in v["ports"]) for v in open_targets)
        lines.append(f"| {area_id} | {holds} | {geometric} | {len(open_targets) - holds - geometric} | {len(open_targets)} |")
    lines += ["", "The [fastener and opening register](results/target_port_status.csv) lists the most frequent recorded rejection at each opening and the longest measured withdrawal where available.", "",
            "Area 1 has two long fastener strips at different native CAD Y coordinates and four fasteners between them. The table uses the original assembly coordinates.","",
            "| Area 1 location | Native Y extent | Verified / marked | Loaded pose with open route |","| --- | ---: | ---: | ---: |"]
    for label,bounds in (("Lower strip",(-1e5,-250.)),("Centre group",(-250.,0.)),("Upper strip",(0.,1e5))):
        band=[r for r in native if r["area"]==1 and bounds[0]<r["center_mm"][1]<=bounds[1]]
        yy=[r["center_mm"][1] for r in band]
        lines.append(f"| {label} | {min(yy):.1f} to {max(yy):.1f} mm | {sum(detailed[r['id']]['status']=='full' for r in band)} / {len(band)} | {sum(detailed[r['id']]['status']=='static' for r in band)} |")
    lower_cases=methods.get("lower-loaded",[])+methods.get("lower-new-windows",[])
    if lower_cases:
        counts=Counter()
        for row in lower_cases:counts.update(row.get("checks",{}))
        lines+=["",f"The targeted lower-strip gravity refit saved **{len(lower_cases)}** case records at **{len(set(r['id'] for r in lower_cases))}** rivets. It found **{counts['all_five_native_owner_passes']}** pose evaluations with all ten rays on the correct fastener; **{counts['body_at_native_rim']}** evaluations then recorded the 63 mm body at a native opening rim. These counts are sampled poses, including repeated fasteners. [Native opening results](results/target_port_status.csv)",""]
    area3=[r["id"] for r in finder if r["area"]==3 and r["status"]!="full"]
    if area3:lines+=["Area 3 still needs complete routes at "+", ".join(f"[{i}]({LIVE}/wing-fastener-inspection.html?target={i})" for i in area3)+". The individual replay shows the evidence at each opening.",""]
    lines+=["## Entries and search coverage","",
            f"The first pass paired each of the **108** previously open fasteners with all three native openings. The **{cov['reviewed_target_port_pairs']}** target–opening combinations contain **{cov['shape_window_port_trials']:,}** shape–optical-window trials across 267 saved loaded shapes. A change in fixture tilt changes gravity in body coordinates. Each new credited route uses its own gravity and exterior support.","",
            "| Opening | Native section sizes | Archived-window geometric offers, target pairs | Direct cap-to-throat offers, target pairs | Verified routes at this opening |",
            "| --- | --- | ---: | ---: | ---: |"]
    for name,dims in (("oval","Outer oval about 515 × 261 mm; two additional native planes"),("rib-1","97 → 96 → 87 mm"),("rib-2","90 → 89 → 80 mm")):
        x=sum(bool(d.get("offers")) for d in core if d["port"]==name)
        y=sum(bool(d.get("offers")) for d in throat if d["port"]==name)
        lines.append(f"| {name} | {dims} | {x} | {y if name!='oval' else 'Outside this side-port study'} | {cov['verified_targets_by_entry'].get(name,0)} |")
    dense={v["id"]:v["checks"]["optical_new_six_parameter_views"] for v in methods.get("dense-matrix",[])}
    if dense:
        lines+=["",f"A second optical search proposed **{sum(dense.values()):,}** new six-parameter probe views across **{len(dense)}** fasteners. The same view set was tested against each opening and is counted once per fastener. These are pose proposals for the route planner. [Detailed geometric and loading attempts](results/search_records.json.gz)"]
    field=json.loads((a.out/"throat_envelope.json").read_text())
    tilt={n:min(r["centered_last_pass_tilt_deg"] for r in field["rows"] if r["port"]==n) for n in ("oval","rib-1","rib-2")}
    lines+=["",f"A separate test passes a straight 63 mm cylinder through the actual contour planes in 24 tilt directions per opening. With its axis centred on the innermost plane, the first limiting inclinations are **{tilt['oval']:.2f}°** at the oval, **{tilt['rib-1']:.2f}°** at the lower circle and **{tilt['rib-2']:.2f}°** at the upper circle, measured from the normal. Each angular and offset boundary was cross-checked with a second rim-distance calculation (**{field['independent_bracket_comparisons']} comparisons**). The rest of the snake and the camera require the separate trajectory tests. [Directional tilt and offset limits](results/throat_envelope.json)"]
    lines+=["","Both rib cutouts have a second section 5.0 mm and a third section 7.5 mm behind the exterior face. The robot body radius is 31.5 mm. At the smallest circular sections, coaxial centreline tolerance is only 6.5 mm and 3.0 mm respectively after the 0.5 mm mesh allowance and 5 mm gap. Oblique approaches use more of that allowance. The side-port planner intersects a sphere centred on the fastener with each candidate body segment or rear shaft to place the throat, then solves the remaining rotation and tests the actual triangles. [Native contours](results/side_ports.json)","",
            "The search included gravity-preserving placement changes, source-normal roll, reflected control sequences, bounded gravity re-equilibration, reverse growth from loaded acquisition holds, and tendon-driven motion from a connected neighbour. Additional trials moved certified trajectories between different native panels, tested intermediate motion prefixes and steered the target directly into the moving probe's imaging window. The case register records the methods that actually reached each target. Straight entry and active-phase feed are reported separately. The return-facing cases use large body turns and may still require considerable feed.","",
            "| Saved study | Completed case records | Geometric offers recorded | Complete candidate routes in the case logs |",
            "| --- | ---: | ---: | ---: |"]
    for name,arr in sorted(methods.items()):
        if name in ("matrix","throat","dense-matrix","roll","mirror","loaded","side-loaded","direct","tilted","placements","mirror-solved","depth","inverted","neighbors") or arr:
            nr=sum(bool(r.get("completed") or r.get("full") or r.get("whole_route") or r.get("route")) for r in arr)
            lines.append(f"| {name} | {len(arr)} | {sum(len(r.get('offers',[])) for r in arr)} | {nr} |")
    lines+=["","Each number in the last column counts a planner receipt. The verified coverage above uses independent replay and one credit per native fastener. Different searches can revisit the same target or produce more than one passing route. At this cutoff there are **"+str(cov["independently_checked_new_trajectories"])+"** newly checked trajectories, including alternatives, and **"+str(cov["pending_replay_receipts"])+"** still awaiting independent replay. [Completed case records](results/search_records.json.gz) · [Unfinished case checkpoints](results/partial_search_records.json.gz) · [Additional verified trajectories](results/alternate_receipts.json.gz) · [Receipts awaiting verification](results/pending_receipts.json.gz)",""]
    side_rows=[v for arr in methods.values() for v in arr if v.get("accepted") and v.get("port") in ("rib-1","rib-2") and "hold" in v]
    if side_rows:
        side_checks=[r for label in ("side-thread","obstacle-side","presteer") for store in (methods,partials) for r in store.get(label,[])]
        lines+=["### Loaded inspection through the circular openings","",
               "The rod solver holds the full 500 g head at the required camera and coil position. Withdrawal grows from that position toward the exterior. The table reports the farthest saved reverse movement for each target and opening. A dash indicates that this study has no recorded withdrawal distance for that pair. The three clearances are body, probe and supported rear shaft.","",
               "| Target | Opening | Base-to-head angle | Loaded gaps, body / head / rear | Longest recorded reverse movement |",
               "| --- | --- | ---: | --- | ---: |"]
        grouped={}
        for v in side_rows:
            key=v["id"],v["port"];hold=v["hold"]
            if key not in grouped or min(hold["gaps_mm"])>min(grouped[key]["gaps_mm"]):grouped[key]=hold
        for (tar,port),h in sorted(grouped.items()):
            travel=[]
            for v in side_checks:
                if (v["id"],v.get("port"))!=(tar,port):continue
                sequences=[v.get("progress",[])]+[x.get("withdrawal",[]) for x in v.get("attempts",[]) if isinstance(x,dict)]
                travel.extend(s["withdrawn_mm"] for seq in sequences for s in seq)
            gap=" / ".join(f"{x:.2f}" for x in h["gaps_mm"])
            progress=f"{max(travel):.1f} mm" if travel else "—"
            lines.append(f"| {tar} | {port} | {h['bend_deg']:.2f}° | {gap} mm | {progress} |")
        lines+=["","For A2-006 the first controller followed the throat axis. The next controller used nearby native solid faces to steer around the limiting body and probe clearances. Another approach changed curvature before the first retraction. Each completed interval retains its three swept clearance bounds. A whole-robot pass requires the complete connection to an exterior parking position and a verified return. [Static states, winch commands and search checkpoints](results/delivery/"+NAME+"-Evidence.zip?raw=true)",""]
    knot_tests=[r for label,rows in methods.items() if label.startswith("enroute") for r in rows if "loaded_knot_target_pairs" in r.get("checks",{})]
    entry_path = a.out / "entry_optics.json"
    if entry_path.exists():
        entry = json.loads(entry_path.read_text())
        lines += ["### Acquisitions during the insertion stroke", "",
                  f"The camera and heater were also tested during {len(entry['strokes'])} distinct fixed-shape entries from {entry['donors']} verified donor trajectories. The count of donor entries excluded because the shape changed was {len(entry['variable_shape_donors_skipped'])}. The largest allowed sample spacing was {entry['spacing_mm']:g} mm. The search compared {entry['samples']:,} sampled head positions with all 168 target fasteners ({entry['checks']['head_pose_target_pairs']:,} comparisons). {len(entry['matching_fasteners'])} distinct fasteners met the inboard optical and coil checks there, including {len(entry['matches_without_prior_route'])} without a previous full route. A successful sample would still need a timed exposure and a replayed full path. [Entry geometries, sample counts and optical matches](results/entry_optics.json)", ""]
    if knot_tests:
        examined=sum(r["checks"]["loaded_knot_target_pairs"] for r in knot_tests)
        recovered=sum(r["recovered_original_endpoints"] for r in knot_tests)
        other=sum(r["checks"].get("other_target_inboard_native_hits",0) for r in knot_tests)
        extras=len({r["id"] for r in knot_tests if r.get("offers")})
        lines+=[f"An additional search tested every saved steering knot in a set of previously verified motions for a possible exposure of another fastener. It tested **{examined:,}** knot–fastener combinations, recovered **{recovered}** original exposure endpoints, and found **{other}** inboard optical matches to a different fastener across **{extras}** target IDs. Each match tests all camera and heating rays and nine coil standoffs. Additional round trips enter the coverage tally only after separate trajectory reconstruction. [Saved-knot search records](results/search_records.json.gz)",""]
    for group,title in (("shifted-control","Partial exterior fixture shifts"),("oval-return","Reverse approaches from Area 3"),("setback","Probe setback before lateral motion"),("native-servo","Steering to the five camera points and nine local surface planes"),("window-repair","Intermediate winch and feed adjustments on unresolved edges"),("window-clearance","Seeking extra probe clearance during native-window control")):
        completed=methods.get(group,[]);in_progress=partials.get(group,[])
        if completed or in_progress:
            trials=completed+in_progress
            hits=sum(bool(r.get("completed")) for r in completed)
            reasons=Counter()
            for r in trials:reasons.update(r.get("checks",{}))
            reason=next((s for s in ("articulation_interval_margin","bounded_midpoint_repair_open","probe_guard","head_at_native_rim","motion_reserve_at_endpoint","body_at_native_rim","stalled_directional_path","withdrawal_frontier_stalled","m6_module_rotation") if reasons[s]),None)
            outcome=f" A recorded limiting check was `{reason}`." if reason else ""
            lines+=[f"**{title}.** The saved search contains {len(completed)} completed cases, {len(in_progress)} partial checkpoints and {hits} complete candidate routes.{outcome} [Case records](results/search_records.json.gz) · [Partial attempts](results/partial_search_records.json.gz)",""]
    holds={}
    for label in ("window-repair","window-clearance"):
        for r in methods.get(label,[]):
            if r["id"]=="A3-023" and r.get("accepted") and "hold" in r:holds[label]=r["hold"]
    if len(holds)==2:
        previous=holds["window-repair"];adjusted=holds["window-clearance"]
        improvement=adjusted["gaps_mm"][1]-previous["gaps_mm"][1]
        low,high=adjusted["coil_mm"]
        lines+=[f"At **A3-023**, using nearby native surfaces in the controller changed the loaded probe clearance bound from **{previous['gaps_mm'][1]:.3f} to {adjusted['gaps_mm'][1]:.3f} mm** ({improvement:+.3f} mm). The adjusted 500 g endpoint had **{adjusted['gaps_mm'][0]:.3f} mm** of body clearance and nine coil distances spanning **{low:.2f}–{high:.2f} mm**. The register records the independently verified status of the entire entry and return. [A3-023 in 3D]("+LIVE+"/wing-fastener-inspection.html?target=A3-023)",""]
        local = [v for v in methods.get('explicit-native', []) if v.get('id') == 'A3-023' and v.get('explicit_segments')]
        if local:
            item = local[0]
            smallest = float(np.min(item['independent_bounds_mm']))
            deviation = float(np.max(np.abs(np.subtract(item['native_bounds_mm'], item['independent_bounds_mm']))))
            lines += [f"The original independent replay flagged one conservative gap comparison in segment {item['segment']}. The parent solver and its independent checker agreed that the reported clearance exceeded 5 mm, but their gap estimates fell outside the required numerical agreement. Both original hashes and any rejected checks are retained. Recording the original interior winch positions as **{item['explicit_segments']} explicit intervals** gave a lowest swept clearance bound of **{smallest:.4f} mm within that segment**, with a maximum difference of {deviation:.3g} mm between the two geometric methods there. Full-path verification uses the original tolerances. [Interval comparisons](results/search_records.json.gz) · [Independent reconstruction records](results/rejected_verification.json)", ""]
        a3_routes = [r for r in [*checks, *json.loads((a.out / 'alternate_checks.json').read_text())] if r['id'] == 'A3-023']
        if a3_routes:
            selected = next(r for r in checks if r['id'] == 'A3-023')
            trace = next(v['trace'] for v in read_gz(a.out / 'route_receipts.json.gz') if v['trace_sha256'] == selected['trace_sha256'])
            corrections = []
            for first, second in zip(trace['steering'], trace['steering'][1:]):
                if first['phase'] != 'neighbor_steer' or second['phase'] != 'neighbor_steer':
                    continue
                start, middle, end = first['knots'][0], first['knots'][-1], second['knots'][-1]
                if np.allclose(middle['commands_mm'], np.add(start['commands_mm'], end['commands_mm']) / 2, atol=1e-6, rtol=0):
                    shift = np.asarray(trace['root_frame'])[:, 0] @ (middle['root_mm'] - np.add(start['root_mm'], end['root_mm']) / 2)
                    if abs(shift) > .01:
                        corrections.append(f"{shift:+.2f} mm")
            adjustment = ' The recorded axial offset at the winch midpoint was **' + ', '.join(corrections) + '** relative to linear feed.' if corrections else ''
            lines += [f"**A3-023 now has a complete route.** Inserting an intermediate winch command and adjusting the axial carriage restored the missing sweep margin.{adjustment} Independent reconstruction confirmed **{len(a3_routes)}** complete A3-023 trajectories. The selected trajectory has **{selected['recorded_knots']} loaded knots**, **{selected['turn_deg']:.2f}°** of head turn, a **{selected['force_min_N']:.4f}–{selected['force_max_N']:.4f} N** rope range and a full duration of **{selected['end_after_s']:.2f} s**. [Selected native-rim checks](results/route_checks.json) · [Other verified traces](results/alternate_checks.json)", ""]
    if families:
        reasons=Counter(v["reason"] for rows in families.values() for v in rows)
        lines+=["The downward-fold family was recalculated after changing gravity in the robot frame. Logged family-level rejections include "+", ".join(f"`{k}` ({v})" for k,v in reasons.most_common())+". The failures are preserved before transferring any of those shapes to a fastener. [Family trial records](results/family_trials.json)",""]
    symmetry=json.loads((a.out/"reflection_check.json").read_text())
    reflection_error=max(v["centerline_error_mm"] for v in symmetry["checks"])
    lines+=["The reflected control sequence interchanges the lateral tendon slots of each four-rope group. At three loaded A1-065 reference states, recalculating the mirrored body gave a maximum centreline difference of "+f"{reflection_error:.2g} mm. The force, stationarity and positive tangent checks were repeated before testing the placed routes against the native panels. [Control symmetry regression](results/reflection_check.json)",""]
    lines+=[
            "## What remains open","",
            f"- **{len(cov['static_only'])} fasteners have a 500 g acquisition pose and an open route.** The loaded pose can be selected in 3D. These positions have no credited round trip. [Static poses and loads](results/selected_static.json)",
            f"- **{remaining} fasteners lack a verified round trip.** The port table records which combinations hit the body, probe, rear shaft, force or numerical sweep criteria and which combinations yielded no sampled placement. Counts of unsuccessful trials do not establish geometric impossibility. [All 504 fastener–port statuses](results/target_port_status.csv)",
            "- **Installed-wing access and wall coverage remain open.** The task source defines digitised inspection Areas 1–3. The supplied assembly contains three solids and distinct marked rivet faces. The search has no registered enclosing wing, permitted in-service port/fixture datum or sweepable wall-area denominator. The 95% tank-surface objective cannot be derived from the fastener fraction. [Native mission scope, page 9]("+DRIVE+")",
            "- **Thermal detection and mechanical margins need physical evidence.** The 24 × 32 × 66 mm probe is a concept envelope. Each capture tests five camera and five heating rays for the same native part plus nine induction-plane standoffs of 3–28 mm. Optical exposure and coil distances do not establish defect probability, temperature rise or hardware dwell performance. The quasi-static rod and positive tangent do not establish dynamic stability, fatigue life or rope-drive friction under these moves. The mission source cites digitisation accuracy of approximately 5 mm.",""]
    if failures:
        lines+=["Independent reconstruction rejected "+str(len(failures))+" distinct candidate trace(s). Their errors are retained alongside the selected checks. [Independent rejects](results/rejected_verification.json) · [Rejected candidate trajectories](results/rejected_receipts.json.gz)",""]
    lines+=["## Reproduce and inspect","",
            "[Offline 3D replay](results/delivery/"+NAME+".html?raw=true) · [Evidence ZIP](results/delivery/"+NAME+"-Evidence.zip?raw=true) · [All selected raw trajectories](results/route_receipts.json.gz) · [Source hashes and versions](results/run_manifest.json) · [Recorded command lines](results/observed_commands.json) · [Independent regression tests](results/regressions.json) · [Cold versus reused gravity states](results/shared_state_regression.json)","",
            f"The study starts from Git revision `{PRIOR}`. The [prior evidence ZIP](../wing_large_turn_20261202/results/delivery/ASRC-Wing-Large-Turn-2026-12-02-Evidence.zip?raw=true) supplies the derived source mesh, optical windows and 267-state exact gravity catalogue. The inputs and exact locations are listed in the manifest. Original STEP files and the mission PDF remain in their existing source locations. Use one BLAS thread per worker and distinct output folders.","",
            "The [release validator](validate_release.py) checks all 168 identities, the 504 target–opening records, receipt hashes, continuous timestamps, 12-channel force extrema, paired exposure intervals and publication checksums. The outgoing filenames, English documents, SVG labels, decoded compressed text, ZIP members and the offline replay's embedded payload are scanned for Chinese text. Relative document links are resolved against the checkout. These checks cover the outgoing study and changed files.","",
            "```bash","unzip -q ASRC-Wing-Large-Turn-2026-12-02-Evidence.zip -d previous","export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1",
            "CAD=previous/inputs/native-rim-cad","BANK=previous/studies/gravity/exact_states.npz","WINDOWS=previous/inputs/optical-windows.json.gz","PORTS=results/side_ports.json",
            "python screen_ports.py \"$CAD\" \"$PORTS\" \"$BANK\" \"$WINDOWS\" work/matrix",
            "python portal_aim.py \"$CAD\" \"$PORTS\" \"$BANK\" work/throat",
            "python roll_screen.py \"$CAD\" \"$PORTS\" work/roll",
            "python refit_roll.py \"$CAD\" \"$PORTS\" work/roll work/tilted",
            "python mirrored_routes.py \"$CAD\" \"$PORTS\" work/mirror",
            "python mirrored_routes.py \"$CAD\" \"$PORTS\" work/mirror-solved --solve work/mirror",
            "python throat_gravity.py \"$CAD\" \"$PORTS\" \"$BANK\" work/throat work/throat-loaded",
            "python thread_side.py \"$CAD\" \"$PORTS\" work/throat-loaded work/side-thread",
            "python prefix_routes.py \"$CAD\" \"$PORTS\" work/prefix --areas 3 2",
            "# With verified candidate receipts and their independent proofs in work/:",
            "python enroute_windows.py \"$CAD\" \"$PORTS\" work work/enroute",
            "python entry_windows.py \"$CAD\" \"$PORTS\" work work/entry-optics.json --spacing 3",
            "python verify_route.py \"$CAD\" \"$PORTS\" results/route_receipts.json.gz verification.json","```","",
            "## Next inspection work","",
            "1. Continue from the open per-port records with the largest independently checked static clearance. When an entry or return fails, preserve its actual axial depth and offending body, head or rear interval. Reuse the validated exterior prefix for nearby targets.",
            "2. At the lower Area 1 fastener strips, solve the downward fold at its actual gravity and check which tendon first saturates. At the small rib ports, preserve the full three-section throat and vary the loaded body pose while constraining the crossing to its centre.",
            "3. Register an enclosing, non-disassembled wing model and authorised opening transform before scoring installed access or wall area. Reproduce the tightest source-panel motions on the bench with the physical head, twelve force channels and thermal calibration.",""]
    return "\n".join(lines)


def run(a):
    times=json.loads((a.work/"run.json").read_text())
    assert times["base"]==PRIOR
    cov,loaded=collect(SimpleNamespace(cad=a.cad,ports=a.ports,work=a.work,out=a.out))
    from check_reflection import check
    save(a.out/"reflection_check.json",check(get_baseline()[1]["A1-065"]))
    runjson=a.out/"coverage.json";cov["default_target"]=("A1-063" if "A1-063" in cov["new"] else cov["new"][0] if cov["new"] else "A1-065");save(runjson,cov)
    scene=Wing(a.cad);ports=gates(scene,a.ports)
    rec=read_gz(a.out/"route_receipts.json.gz");checks=json.loads((a.out/"route_checks.json").read_text())
    positive=json.loads((a.work/"control.json").read_text());save(a.out/"positive_control.json",positive)
    shutil.copyfile(a.work/"regressions.json",a.out/"regressions.json")
    shutil.copyfile(a.work/"cache-regression.json",a.out/"shared_state_regression.json")
    shutil.copyfile(a.work/"throat-envelope.json",a.out/"throat_envelope.json")
    shutil.copyfile(a.work/"commands.json",a.out/"observed_commands.json")
    if (a.work / "entry-optics.json").is_file():
        shutil.copyfile(a.work / "entry-optics.json", a.out / "entry_optics.json")
    from connected_pairs import build as shared_sorties
    joined=shared_sorties(scene,ports,a.out)
    from enroute_sorties import build as enroute_sorties
    for label,item in enroute_sorties(scene,ports,a.out).items():
        if label not in joined or item[0]["duration_s"]<joined[label][0]["duration_s"]:joined[label]=item
    from mission_schedule import build as schedule
    plan=schedule(a.out,joined)
    save(a.out/"inspection_schedule.json",plan)
    cov["verified_subset_schedule"]={k:plan[k] for k in ("fasteners","minimum_entries","single_entries","shared_entries","selected_time_s","separate_time_s")}
    cov["shared_fixture_sorties"]=[{"id":data["id"],"targets":[e["id"] for e in data["events"]],"duration_s":data["duration_s"],
                                  "capture_times_s":[e["capture_s"] for e in data["events"]]} for data,_ in joined.values()]
    save(runjson,cov)
    save(a.out/"connected_pairs.json",[summary for summary,_ in joined.values()])
    visual=[]
    for ident,(summary,view) in sorted(joined.items()):
        if "stages" in view:pack_stages(view)
        visual.append({"summary":summary,"view":view})
    save(a.out/"connected_replays.json.gz",visual)
    if a.ports.resolve()!=(a.out/"side_ports.json").resolve():shutil.copyfile(a.ports,a.out/"side_ports.json")
    rejected=[json.loads(f.read_text()) for f in (a.work/"verification-errors").glob("*.json")];save(a.out/"rejected_verification.json",rejected)
    versions={}
    for name in ("numpy","scipy","trimesh","numba","clarabel","vtk","python-fcl","embreex","cadquery-ocp","matplotlib"):
        try:versions[name]=version(name)
        except PackageNotFoundError:pass
    manifest=dict(base_git_revision=PRIOR,evidence_cutoff=when(a.cutoff),start=when(times["start_utc"]),search_stop=when(times["stop_search_utc"]),deadline=when(times["deadline_utc"]),
                  head_mass_kg=.5,body_diameter_mm=63,probe_mm=[24,32,66],head_com_mm=28,minimum_gap_mm=5.,cad_allowance_mm=.5,
                  force_limits_N=[2.5,30.],m6_limit_deg=27.,settle_s=1.5,exposure_s=10.,target_owners=168,gravity_m_s2=9.81,
                  python_version=platform.python_version(),packages=versions,inputs={})
    for name,f in (("inputs/native-rim-cad/scene.npz",a.cad/"scene.npz"),("inputs/native-rim-cad/targets.json",a.cad/"targets.json"),
                   ("inputs/native-rim-cad/source_evidence.json",a.cad/"source_evidence.json"),("studies/gravity/exact_states.npz",a.bank),
                   ("inputs/optical-windows.json.gz",a.windows),("results/side_ports.json",a.ports)):
        manifest["inputs"][name]=checkfile(f)
    manifest["native_assembly_sha256"]=scene.evidence["inspected_assembly_sha256"];manifest["native_panel_sha256"]=scene.evidence["source_panel_hashes"]
    manifest["thermal_acquisition"]={"native_camera_first_hit_rays":5,"native_heating_first_hit_rays":5,
        "coil_plane_distances":9,"standoff_mm":[3.,28.],"focus_mm":[60.,105.],"incidence_limit_deg":32.}
    manifest["active_worker_commands_at_evidence_cutoff"]=a.active or []
    frozen = a.work / 'freeze.json'
    if frozen.exists():
        cutoffs = json.loads(frozen.read_text())
        if 'search_evidence_cutoff' in cutoffs:
            manifest['actual_search_cutoff'] = when(cutoffs['search_evidence_cutoff'])
            manifest['independent_validation_cutoff'] = when(cutoffs['cutoff'])
            manifest['post_search_waypoint_validation'] = cutoffs.get('post_search_waypoint_validation', [])
    manifest["checks_scope"]="The outgoing study, register, compressed records and English replay; original historical material kept separately."
    save(a.out/"run_manifest.json",manifest)
    tensions(a.out,scene,ports,rec);plot(a.out/"coverage.svg",cov)
    with (a.out/"target_port_status.csv").open(newline="") as f:ledger=list(csv.DictReader(f))
    finder=json.loads((a.out/"finder.json").read_text())
    md=report(a,cov,checks,ledger,finder,times,manifest,rejected)
    a.report.write_text(md)
    if a.update_index:update_index(a.update_index,cov,checks,a.cutoff,json.loads((a.out/"connected_pairs.json").read_text()))
    if a.skip_replay:return
    delivery=a.out/"delivery";delivery.mkdir(exist_ok=True)
    build(SimpleNamespace(cad=a.cad,ports=a.ports,result=a.out,out=delivery/(NAME+".html")))
    with ZipFile(delivery/(NAME+"-Evidence.zip"),"w",compression=ZIP_DEFLATED,compresslevel=5) as z:
        for f in sorted(a.out.rglob("*")):
            if f.is_file() and delivery not in f.parents:z.write(f,"results/"+str(f.relative_to(a.out)))
        for f in sorted(HERE.glob("*.py")):z.write(f,"study/"+f.name)
        for f in sorted(HERE.glob("*.mjs")):z.write(f,"study/"+f.name)
        for name,f in sorted(loaded.items()):z.write(f,"loaded_endpoints/"+name)
        z.write(a.report,"README.md")
    checksums="".join(checkfile(p)+"  "+p.name+"\n" for p in sorted(delivery.iterdir()) if p.suffix in (".html",".zip"))
    (delivery/"SHA256SUMS").write_text(checksums)
    print(cov["source_panel_round_trips"],"source-panel paths; report, detailed evidence and playback written",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","bank","windows","work","out","report"):p.add_argument(k,type=Path)
    p.add_argument("--cutoff",required=True);p.add_argument("--active",nargs="*");p.add_argument("--skip-replay",action="store_true")
    p.add_argument("--update-index",type=Path)
    run(p.parse_args())
