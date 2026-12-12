"""Compile the existing native CAD viewer, adding a timed schedule and a new-route index."""

import json
from common import J, O, R
from types import SimpleNamespace
from build_replay import build, replace

FILE = "ASRC-Wing-Inspection-2026-12-11.html"


def render():
    # Only the staged replay input is merged. The two parent publications stay immutable.
    obj = json.loads((R / "coverage.json").read_text())
    new = obj["new"]
    n = len(new)
    path = R / FILE
    build(
        SimpleNamespace(
            cad=J / "prev/inputs/native-rim-cad",
            ports=O / "side_ports.json",
            result=J / "stage",
            out=path,
        )
    )
    text = path.read_text()
    focus = "A1-006" if "A1-006" in new else new[0]

    text = replace(
        text,
        "<title>ASRC · Wing fastener inspection</title>",
        "<title>ASRC · Full-route replay · 11 December 2026</title>",
    )
    text = replace(
        text,
        "Select a fastener to replay its 500 g snake-body inspection or inspect its latest result at each opening.",
        "500 g U4+M2 · Three source CAD panels · Simulated thermal acquisition. Installed-wing access and defect detection remain unverified.",
    )
    text = replace(
        text,
        '<p id="error"',
        f'''<section class="batch" id="route-batch">
      <div class="batch-top"><button type="button" id="play-plan">Play verified schedule</button>
      <label>Speed <select id="rate"><option value="1">1×</option><option value="4" selected>4×</option><option value="12">12×</option><option value="32">32×</option><option value="100">100×</option></select></label>
      <strong id="batch-state" aria-live="polite">Individual replay</strong>
      <details id="new-passes"><summary>{n} new routes</summary><div id="new-list"></div></details></div>
      <div id="plan-bar"></div><p>Each entry starts and ends outside the panel. A cut between entries represents a separate fixture setup. Green markers indicate completed simulated exposures.</p>
      </section><p id="error"''',
    )
    text = replace(
        text,
        "</style>",
        """  .batch{margin:0 0 15px;padding:13px 16px;background:#112d39;color:white;border-radius:15px}
    .batch-top{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.batch label,.batch p{color:#cee3e9;font-size:13px}
    .batch label{display:flex;align-items:center;gap:8px}.batch select{padding:4px;color:#102c36;min-width:73px}
    .batch #play-plan{color:#103b37;font-weight:750;background:#9ef3d0;border-color:#9ef3d0}
    .batch details{margin-left:auto;min-width:8em;color:white;cursor:pointer}.batch details[open]{flex-basis:100%}
    .batch summary{font-weight:600;font-size:14px}.batch #new-list{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
    .batch #new-list button{color:#d0f1e8;background:#153b46;border:1px solid #36737b;padding:6px 10px}
    .batch #new-list button[aria-current=true]{color:#102c36;background:#a7efd7}
    .batch p{margin-top:7px}.batch #batch-state{font-size:14px}.batch #plan-bar{margin-top:10px;border-radius:3px;height:4px;background:linear-gradient(90deg,#94e3c8 var(--at,0%),#385660 var(--at,0%))}
    .batch[hidden]{display:none}.rope.hot strong{color:#a03a23}.rope.hot{font-weight:750}
    .content>*{min-width:0}.pair-controls label,.controls label,.schedule-controls label{min-width:0;max-width:100%}
    .pair-controls label,.schedule-controls label{grid-template-columns:minmax(0,1fr)}
    select,#schedule-run,#paired-scan{min-width:0;max-width:100%}#paired-scan,#schedule-run{width:100%}
    .bar{flex-wrap:wrap}.bar #time{min-width:70px}.bar output{overflow-wrap:anywhere}
    .stat{min-width:0}.stat span{overflow-wrap:anywhere}
    @media(max-width:850px){.content{grid-template-columns:minmax(0,1fr)}.card{padding:10px}.stats{grid-template-columns:repeat(3,minmax(0,1fr))}}
    @media(max-width:620px){.controls label{display:grid;flex:1 1 42%;gap:3px}.controls label:first-child{flex-basis:100%}
      .bar #capture{flex:1 1 100%}.batch details{margin:0}.batch-top{gap:8px}.batch #batch-state{width:100%}}
    </style>""",
    )
    text = replace(
        text,
        "  const plan=data.inspection_schedule;",
        """  const plan=data.inspection_schedule;
  let autoRun=-1,openingRun=false;
  const batchNew="""
        + json.dumps(new)
        + """;
  for(const id of batchNew){
    const button=elem("button",id);button.type="button";
    button.onclick=()=>{$("area").value="0";options();select(data.targets.findIndex(t=>t.id===id));$("new-passes").open=false;};
    $("new-list").append(button);
  }
  function batchStatus(){
    $("route-batch").hidden=section.section_mm.join("x")!=="24x32";
    const current=pair?currentEvent().id:data.targets[idx].id;
    $("batch-state").textContent=(autoRun<0?"Individual replay":("Entry "+(autoRun+1)+" / "+plan.runs.length))+" · "+current;
    $("play-plan").textContent=autoRun<0?"Play verified schedule":"End sequence";
    const pct=(autoRun<0?0:(autoRun+(end()?time/end():0))/plan.runs.length);
    $("plan-bar").style.setProperty("--at",(100*Math.min(pct,1))+"%");
    for(const b of $("new-list").children)b.setAttribute("aria-current",String(b.textContent===current));
  }
  function runEntry(n){
    openingRun=true;autoRun=n;openScheduled(n);openingRun=false;
    if(n===0)reviewed.clear();
    draw();$("play").click();
  }
  $("play-plan").onclick=()=>{
    if(autoRun>=0){stop();autoRun=-1;batchStatus();return;}
    runEntry(0);
  };""",
    )
    text = replace(
        text,
        "    stop();idx=n;time=0;",
        "    if(!openingRun)autoRun=-1;\\n    stop();idx=n;time=0;".replace("\\n", "\n"),
    )
    text = replace(
        text, "    status(pose,route,hold);", "    status(pose,route,hold);\n    batchStatus();"
    )
    text = replace(text, "(now-stamp)/1000*4", '(now-stamp)/1000*Number($("rate").value)')
    text = replace(
        text,
        "    if(time>=end())stop();else animation=requestAnimationFrame(tick);",
        """    if(time>=end()){
      stop();
      if(autoRun>=0&&autoRun+1<plan.runs.length){runEntry(autoRun+1);return;}
      if(autoRun>=0){
        autoRun=-1;$("batch-state").textContent="Schedule complete · "+plan.fasteners+" unique targets";
        $("play-plan").textContent="Replay schedule";
      }
    }else animation=requestAnimationFrame(tick);""",
    )
    text = replace(
        text,
        "      const reading=pose?.ropes?.[i];",
        '      const reading=pose?.ropes?.[i];\n      line.classList.toggle("hot",reading!==undefined&&(reading>=29.75||reading<=2.75));',
    )
    text = replace(
        text,
        "<h2>Rope tensions (N)</h2>",
        '<h2>Rope tensions (N)</h2><p class="metric-note">Highlighted values are within 0.25 N of the 2.5–30 N planning limits.</p>',
    )
    text = replace(text, "target.id===data.focus_target", "target.id===" + json.dumps(focus))
    path.write_text(text)
    print(path.name, "bytes", path.stat().st_size)


if __name__ == "__main__":
    render()
