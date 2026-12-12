"""Compare static CAD bounds at the 103 saved A2-003 withdrawal placements.

The viewer keeps this sample series outside the audited route table, time axis,
counted coverage, accepted schedule and simulated imaging events.
"""

from restore import R, read_gz, np, scene
from retrieval import local, InspectionPlant, HEAD_COM_MM
from native_clearance import NativeClearance
from refined import refined_body
from unittest.mock import patch
import native_clearance
import csv, json


def samples():
    w, gates, t = scene()
    g = gates["rib-2"]
    plant = InspectionPlant(HEAD_COM_MM)
    d = read_gz(R / "circular_candidate.json.gz")
    b = np.array(d["base"])
    plant.orient(b)
    guard = NativeClearance(g, b[:, 0], np.array(d["support"]))
    with (R / "circular_candidate.csv").open() as f:
        rows = {int(r["index"]): r for r in csv.DictReader(f)}
    result = []
    with patch.object(native_clearance, "body_margin", refined_body):
        for k, z in enumerate(d["z"]):
            n, m, F = local(plant, np.array(z), g)
            nodes = n[:50] @ b.T + d["root"][k]
            frame = b @ F
            row = rows[k]
            gaps = guard.static(w, nodes, frame)
            assert min(gaps) >= 5.0 and abs(m - float(row["M6_deg"])) < 1e-8
            result.append(
                dict(
                    nodes_mm=nodes.round(7).tolist(),
                    head_frame=frame.tolist(),
                    entry="rib-2",
                    support_mm=d["support"],
                    turn_deg=float(np.rad2deg(np.arccos(np.clip(F[0, 0], -1.0, 1.0)))),
                    tensions_N=np.array(d["tension"][k]).ravel().tolist(),
                    gaps_mm=list(gaps),
                    m=m,
                    mm=-d["depth"][k],
                    coarse=float(row["original_body_mm"]),
                    dense=float(row["refined_body_mm"]),
                    coarsePass=row["original"] == "pass",
                )
            )
    assert len(result) == 103 and sum(r["coarsePass"] for r in result) == 49
    return result


def add(text):
    raw = samples()
    markup = """<details id="bore-review"><summary>A2-003 · circular entry study · 103 poses</summary>
    <p>Compare clearance bounds at the same withdrawal positions, starting at the imaging pose. Use the normal Play button outside this study for timed motion. The sample index adds no exposure.</p>
    <div class="bore-tools"><button id="bore-play" type="button">Play withdrawal samples</button>
    <button id="bore-break" type="button">First coarse rejection</button>
    <button id="bore-end" type="button">Leave study</button></div>
    <input id="bore-index" type="range" min="0" max="102" step="1" value="0" aria-label="A2-003 candidate pose index">
    <div id="bore-strip" aria-hidden="true"></div>
    <output id="bore-read">49 of 103 poses pass the coarse check. All 103 pass the refined static check.</output>
    <p>Strip shows the 4-subdivision static check. Teal passes and orange falls below the required bound. Both evaluations use a 5 mm threshold.</p></details>"""
    style = """<style>
    #bore-review{margin:.6rem 0;padding:.72rem 1rem;border-radius:12px;border:1px solid #dbb881;background:#fffbf1;color:#4f3b24}
    #bore-review summary{font-size:14px;font-weight:700;cursor:pointer}
    #bore-review p{font-size:13px;line-height:1.45;margin:.5em 0}
    #bore-index{width:100%;margin:7px 0 0;accent-color:#12625e;display:block}
    #bore-strip{display:flex;height:7px;margin:0 7px 10px}
    #bore-strip i{flex:1;min-width:0;background:#13736b}
    #bore-strip .low{background:#da762a}
    #bore-read{white-space:normal;font-weight:650;font-size:13px;line-height:1.5;font-variant-numeric:tabular-nums}
    .bore-tools{display:flex;flex-wrap:wrap;gap:6px}.bore-tools button{font-size:13px;padding:6px 9px}
    #bore-play{background:#205752;color:white;border-color:#205752}
    </style>"""
    js = """  const bore=DATASET;
  let trialIndex=-1, trialClock=0;
  const probeStudy=()=>trialIndex>=0&&!pair&&data.targets[idx].id==="A2-003"&&section.section_mm.join("x")==="24x32";
  const clearTrial=()=>{clearInterval(trialClock);trialClock=0;$("bore-play").textContent="Play withdrawal samples";};
  const stopTrial=()=>{clearTrial();trialIndex=-1;$("bore-index").value=0;
    for(const id of ["time","capture","play"])$(id).disabled=!state()||!!staticHold();
    $("bore-read").textContent="49 of 103 poses pass the coarse check. All 103 pass the refined static check.";};
  for(const p of bore){const s=document.createElement("i");s.className=p.coarsePass?"":"low";$("bore-strip").append(s);}
  function showTrial(k){
    if(!probeStudy()){
      if(section.section_mm.join("x")!=="24x32"){
        $("section").value=String(data.sections.findIndex(e=>e.section_mm.join("x")==="24x32"));
        $("section").onchange();
      }
      $("area").value="0";options();select(data.targets.findIndex(a=>a.id==="A2-003"));
    }
    for(const id of ["time","capture","play"])$(id).disabled=true;
    trialIndex=k;
    const p=bore[k];
    $("bore-index").value=k;
    $("bore-read").textContent="Pose "+(k+1)+" / "+bore.length+" · "+fixed(p.mm,1)+" mm retracted · M6 "+fixed(p.m,2)+"° · Body bounds "+fixed(p.coarse,3)+" mm (4) / "+fixed(p.dense,3)+" mm (32)";
    draw();
  }
  $("bore-index").oninput=e=>{clearTrial();showTrial(Number(e.target.value));};
  $("bore-break").onclick=()=>{clearTrial();showTrial(bore.findIndex(p=>!p.coarsePass));};
  $("bore-play").onclick=()=>{
    if(trialClock){clearTrial();return;}
    showTrial(!probeStudy()||trialIndex===bore.length-1?0:trialIndex);
    $("bore-play").textContent="Pause samples";
    trialClock=setInterval(()=>{if(!probeStudy()||trialIndex>=bore.length-1){clearTrial();return;}showTrial(trialIndex+1);},125);
  };
  $("bore-end").onclick=()=>{stopTrial();$("bore-review").open=false;draw();};
  $("bore-review").ontoggle=()=>{if(!$("bore-review").open&&trialIndex>=0){stopTrial();draw();}};
""".replace("DATASET", json.dumps(raw, separators=(",", ":"), allow_nan=False))

    def edit(src, old, new):
        assert src.count(old) == 1, old
        return src.replace(old, new, 1)

    text = edit(text, "</head>", style + "</head>")
    text = edit(text, '<canvas id="view"', markup + '<canvas id="view"')
    text = edit(text, "  const staticHold=", js + "  const staticHold=")
    text = edit(text, "  function select(n){", "  function select(n){\n    stopTrial();")
    text = edit(text, "  function openScheduled(i){", "  function openScheduled(i){\n    stopTrial();")
    text = edit(
        text,
        "    const loaded=staticHold();\n    const pose=route?",
        "    const loaded=probeStudy()?bore[trialIndex]:staticHold();\n    const pose=route?",
    )
    text = edit(
        text,
        'pose?.phase==="Heating and imaging"||!!loaded,',
        'pose?.phase==="Heating and imaging"||(!!loaded&&!probeStudy()),',
    )
    text = edit(
        text,
        "    status(pose,route,hold);",
        """    status(pose,route,hold);
    if(probeStudy()){
      $("gap-label").textContent="Refined static gap";
      $("phase").textContent="A2-003 · withdrawal sample "+(trialIndex+1);
      $("time-readout").textContent="Sample "+(trialIndex+1)+" / "+bore.length;
      $("receipt").textContent="Uncredited trial";
      $("status").textContent="Diagnostic sample only. Orange marks indicate an insufficient coarse clearance bound.";
      $("coil").textContent="–";
      $("turn").textContent=fixed(bore[trialIndex].turn_deg,1)+"°";
    }""",
    )
    text = edit(
        text,
        "const route=selectedRoute(),hold=section.local[idx];",
        "const route=probeStudy()?null:selectedRoute(),hold=section.local[idx];",
    )
    text = edit(
        text,
        '$("gap-label").textContent="Refined static gap";',
        '$("gap-label").textContent="Refined static gap";$("cutout").textContent="Area 3 upper round";',
    )
    if (R / "refined_check.json").is_file():
        text = edit(
            text,
            '<details id="bore-review">',
            '<p style="margin:.55rem 0;font-size:14px;line-height:1.45;color:#15575b">135 routes use the original clearance check. The upper circular entry uses finer body and rear support checks. Both methods require 5 mm.</p><details id="bore-review">',
        )
        text = edit(
            text,
            "    if(probeStudy()){",
            '    if(route?.entry==="rib-2")$("status").textContent="Complete route · refined body and swept support bounds · 5 mm required.";\n    if(probeStudy()){',
        )
    if (R / "circular_pass.json").exists():
        route = json.loads((R / "circular_pass.json").read_text())
        keys = [q["id"] for q in route["events"]]
        text = edit(
            text,
            '<details id="bore-review">',
            f'<button id="circle-run" style="height:auto;white-space:normal;background:#0a605d;color:white">Play circular entry · {len(keys)} fasteners in {route["duration_s"]:.1f} s</button><details id="bore-review">',
        )
        text = edit(
            text,
            '  $("last-turn").onclick=()=>{',
            """
  $("circle-run").onclick=()=>{
    stop();autoRun=-1;openingRun=false;
    $("area").value="0";options();
    const j=plan.runs.findIndex(r=>r.targets.includes("A2-003"));
    openScheduled(j);
    $("rate").value="1";$("play").click();
    $("view").scrollIntoView({block:"center",behavior:"smooth"});
  };
  $("last-turn").onclick=()=>{""",
        )
    return text
