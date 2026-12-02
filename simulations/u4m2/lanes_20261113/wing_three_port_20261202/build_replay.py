"""Build an offline replay with 12 synchronized loads and three-port evidence for each native cap."""
import argparse
import base64
import gzip
import json
from pathlib import Path
import re

from port_study import BASELINE, HERE, Wing, gates, read_gz, save
from publish_replay import timeline


def pack_stages(route):
    nodes, phases, gaps, intervals=[],[],[],[]
    by_node={};by_gap={}
    def slot(item,registry,known):
        key=json.dumps(item,separators=(",",":"),allow_nan=False,sort_keys=True)
        if key not in known:
            known[key]=len(registry);registry.append(item)
        return known[key]
    for frame in route.pop("stages"):
        phase=frame["phase"]
        if phase not in phases:phases.append(phase)
        intervals.append([frame["start_s"],frame["end_s"],phases.index(phase),slot(frame["a"],nodes,by_node),
                          slot(frame["b"],nodes,by_node),slot(frame["gaps_mm"],gaps,by_gap)])
    route["packed_stages"]=dict(knots=nodes,phases=phases,margins=gaps,intervals=intervals)


def replace(text,a,b):
    if text.count(a)!=1:raise ValueError("Replay template changed: "+a[:85])
    return text.replace(a,b)


def build(a):
    old=next((BASELINE/"delivery").glob("*.html")).read_text()
    payload=re.search(r'<script id="payload"[^>]*>([A-Za-z0-9+/=]+)</script>',old)
    data=json.loads(gzip.decompress(base64.b64decode(payload[1])))
    wing=Wing(a.cad);ports=gates(wing,a.ports)
    data["ports"]={"oval":wing.evidence["aperture"],**json.loads(a.ports.read_text())}
    section=next(s for s in data["sections"] if s["section_mm"]==[24.,32.])
    proof={s["trace_sha256"]:s for s in json.loads((a.result/"route_checks.json").read_text())}
    ids={r["id"]:str(r["owner"]) for r in wing.records}
    for item in read_gz(a.result/"route_receipts.json.gz"):
        h=item["trace_sha256"];route=item["trace"];owner=str(route["capture_owner"])
        assert proof[h]["id"]==route["target_id"] and owner not in section["paths"]
        view=timeline(wing,ports[route["entry_label"]].probe,route,ports[route["entry_label"]])
        view["trace_sha256"]=h; section["paths"][owner]=view
    for id_,s in json.loads((a.result/"selected_static.json").read_text()).items():
        assert ids[id_] not in section["paths"]
        section.setdefault("loaded_holds",{})[ids[id_]]=s
    for key in section["paths"]:section.get("loaded_holds",{}).pop(key,None)
    cov=json.loads((a.result/"coverage.json").read_text())
    assert len(section["paths"])==cov["source_panel_round_trips"]
    for ar in section["areas"]:ar["source_aperture_passes"]=next(r["source_aperture_passes"] for r in cov["areas"] if r["area"]==ar["area"])
    section["source_aperture_passes"]=len(section["paths"])
    data["focus_target"]=("A1-063" if "A1-063" in cov["new"] else cov["new"][0] if cov["new"] else "A1-065")
    search=json.loads((a.result/"finder.json").read_text());assert len(search)==len(data["targets"])==168
    fields=("port","status","frequent_rejection","receipt_sha256","longest_tested_withdrawal_mm")
    data["route_search"]={r["id"]:dict(ports=[{k:p[k] for k in fields} for p in r["ports"]]) for r in search}
    data["connected_passes"]=read_gz(a.result/"connected_replays.json.gz")
    data["inspection_schedule"]=json.loads((a.result/"inspection_schedule.json").read_text())
    for s in data["sections"]:
        for r in s["paths"].values():pack_stages(r)
    section_id=data["sections"].index(section)
    layout=(HERE.parent/"wing_fastener_mission_20261130"/"wing_replay.html").read_text()
    layout=replace(layout,"<h1>Wing fastener inspection</h1>","<h1>Wing inspection routes</h1>")
    layout=replace(layout,"168 annotated rivets on the three original Drive panels. Select an ID to inspect its simulated acquisition and approach.",
                   "Select a fastener to replay its 500 g snake-body inspection or inspect its latest result at each opening.")
    layout=replace(layout,'<div class="bar">','<div class="trail-toggle"><label><input type="checkbox" id="show-trail" checked> Head trajectory</label></div><div class="bar">')
    layout=replace(layout,'<h2>Rope tensions (N)</h2>','<div class="aside-grid"><div><span>Head travel from steering*</span><strong id="motion-body">—</strong></div><div><span>Feed during steering</span><strong id="motion-feed">—</strong></div></div><p class="metric-note">*Net head displacement relative to the carriage.</p><h2>Rope tensions (N)</h2>')
    layout=replace(layout,'  <section class="card" id="ledger">','''  <section class="card search-card" aria-labelledby="ports-title">
    <h2 id="ports-title">Entry options for the selected fastener</h2>
    <p id="series-scope"></p>
    <div class="table-wrap" tabindex="0"><table><thead><tr><th>Native opening</th><th>Evidence</th><th>Recorded outcome</th></tr></thead><tbody id="route-search-body"></tbody></table></div>
    <p class="metric-note">This table uses the 24 × 32 mm probe. An open search result can change with a different loaded motion.</p>
  </section>
  <section class="card" id="ledger">''')
    layout=replace(layout,"</style>",'''.search-card{margin:1rem 0}.search-card p{margin:.45rem 0}.search-card th[scope=row]{position:static;font-weight:600}.trail-toggle{margin:.75rem 0 .35rem;font-size:.95rem}.metric-note{font-size:.89rem}.key{row-gap:.4rem}
  </style>''')
    layout=replace(layout,'<span style="--color:#9eacba">Rear feed</span>','<span style="--color:#9eacba">Rear feed</span><span style="--color:#bf9bff">Head trajectory</span>')
    js=(HERE.parent/"wing_fastener_mission_20261130"/"wing_replay.mjs").read_text()
    js=(HERE/"replay_controls.mjs").read_text()+"\n"+js
    js=replace(js,'  const renderer=makeRenderer','  restoreStages(data);\n  const renderer=makeRenderer')
    js=replace(js,'let section=data.sections[0]',f'let section=data.sections[{section_id}]')
    js=replace(js,'  for(const [i,t] of data.targets.entries())','  $("section").value="'+str(section_id)+'";\n  for(const [i,t] of data.targets.entries())')
    js=replace(js,'draw(orbit,targets,focus,pose,probe,credited,heating){','draw(orbit,targets,focus,pose,probe,credited,heating,trail,entry){')
    js=replace(js,'        lines([pose.nodes],colors.body);','''        const shell=bodyEnvelopeGeometry(pose.nodes);
        plot(dynamic,shell,gl.TRIANGLES,shell.length/6,colors.body,.21);
        lines([pose.nodes],colors.body);''')
    js=replace(js,'      lines(Object.values(data.ports).map(p=>p.outline_mm),colors.port,.86);','''      for(const [label,port] of Object.entries(data.ports)){
        const rings=[port,...(port.inner_rims||[])].map(p=>p.outline_mm);
        lines(rings,label===entry?[.97,.76,.27]:colors.port,label===entry?.98:.42);
      }
      if(trail.length>1)lines([trail],[.75,.61,1],.95);''')
    js=replace(js,'    rows.forEach(([tr],i)=>tr.setAttribute("aria-current",String(i===idx)));','    rows.forEach(([tr],i)=>tr.setAttribute("aria-current",String(i===idx)));\n    showSearch(data.route_search[data.targets[idx].id],section.paths[idx],staticHold());')
    js=replace(js,':loaded?"Area 1 oval":"–";',':loaded?(portNames[loaded.entry??"oval"]):"–";')
    js=replace(js,'loaded?"Route open":pose?.credited?"Exposure recorded":"Pending"','loaded?"Route open":pose?.credited?(route?"Exposure recorded":"Local exposure only"):"Pending"')
    js=replace(js,'pose?.credited,pose?.phase==="Heating and imaging"||!!loaded);','Boolean(route&&pose?.credited),pose?.phase==="Heating and imaging"||!!loaded,headTrail(route,time,pose),route?.entry??loaded?.entry);')
    js=replace(js,'  $("section").onchange=', '  $("show-trail").onchange=draw;\n  $("section").onchange=')
    layout=replace(layout,'<div class="trail-toggle">','<div class="pass-set"><strong id="pass-count">0 verified exposures reviewed</strong><button id="next-pass" type="button">Next verified pass</button><button id="clear-passes" type="button">Reset reviewed</button></div><p class="metric-note">Each pass begins outside its own fixture. The external change of setup is outside the simulation.</p><div class="trail-toggle">')
    layout=replace(layout,"</style>",".pass-set{display:flex;flex-wrap:wrap;align-items:center;gap:.55rem;margin:.8rem 0 .35rem}.pass-set strong{margin-right:auto}</style>")
    js=replace(js,'  const rows=[];','  const reviewed=new Set();\n  const rows=[];')
    js=replace(js,'    stop();idx=n;time=0;',"""    if(section.paths[idx]&&time>=section.paths[idx].capture_s)reviewed.add(data.targets[idx].id);
    stop();idx=n;time=0;""")
    js=replace(js,'heating,trail,entry){','heating,trail,entry,reviewed){')
    js=replace(js,'      dots(ordered.map(t=>t.center_mm),colors.mark,4.5*dpr);','      dots(ordered.filter(t=>!reviewed.has(t.id)).map(t=>t.center_mm),colors.mark,4.5*dpr);\n      dots(ordered.filter(t=>reviewed.has(t.id)).map(t=>t.center_mm),colors.pass,5.5*dpr);')
    js=replace(js,'route?.entry??loaded?.entry);','route?.entry??loaded?.entry,reviewed);')
    js=replace(js,'    status(pose,route,hold);','    const now=new Set(reviewed);if(route&&pose?.credited)now.add(data.targets[idx].id);\n    $("pass-count").textContent=now.size+" / "+Object.keys(section.paths).length+" verified exposures reviewed";\n    status(pose,route,hold);')
    js=replace(js,'  $("show-trail").onchange=draw;',"""  $("next-pass").onclick=()=>{
    const ids=Object.keys(section.paths).map(Number).sort((a,b)=>a-b);
    if(!ids.length)return;
    const at=ids.indexOf(idx);const next=ids[(at+1)%ids.length];
    $("area").value="0";options();select(next);
  };
  $("clear-passes").onclick=()=>{stop();reviewed.clear();time=0;draw();};
  $("show-trail").onchange=draw;""")
    js=replace(js,'$("section").onchange=()=>{section=', '$("section").onchange=()=>{stop();time=0;reviewed.clear();section=')

    js=replace(js,'  const preferred=data.targets.findIndex(target=>target.id===data.focus_target);',
               '  const linked=new URLSearchParams(location.search).get("target")?.trim().toUpperCase();\n  const requested=data.targets.findIndex(t=>t.id===linked);\n  const preferred=data.targets.findIndex(target=>target.id===data.focus_target);')
    js=replace(js,'select(preferred>=0&&section.paths[preferred]?', 'select(requested>=0?requested:preferred>=0&&section.paths[preferred]?')
    layout=replace(layout,'<div class="pass-set">','<div id="pair-controls" class="pair-controls" hidden><label>Shared-fixture inspection<select id="paired-scan"><option value="">Individual fastener</option></select></label><span id="pair-status" aria-live="polite"></span></div><div class="pass-set">')
    layout=replace(layout,'<div id="pair-controls"', '''<details id="schedule-controls" class="schedule-controls"><summary>Inspection schedule for the verified fasteners</summary><p id="schedule-info"></p><div class="pair-controls"><label>Exterior entry<select id="schedule-run"><option value="">Choose an entry</option></select></label><button type="button" id="schedule-next">Next entry</button></div><p class="metric-note">Each entry begins at its own exterior parking pose. Moving the fixture between entries is outside the simulated time.</p></details><div id="pair-controls"''')
    layout=replace(layout,"</style>",".pair-controls{display:flex;align-items:end;gap:.7rem;flex-wrap:wrap;margin:.9rem 0}.pair-controls[hidden]{display:none}.pair-controls label{display:grid;gap:.2rem}.pair-controls span{font-size:.9rem}</style>")
    js=replace(js,'  const reviewed=new Set();','''  const reviewed=new Set();
  let pair=null;
  const pairs=data.connected_passes??[];
  for(const item of pairs)$("paired-scan").append(option(item.summary.events.map(e=>e.id).join(" → "),item.summary.id));
  const currentEvent=()=>pair&&(pair.summary.events.find(e=>time<=e.capture_s)??pair.summary.events.at(-1));
  function selectedRoute(){
    if(!pair)return section.paths[idx];
    const e=currentEvent();
    return {...pair.view,pose_turn_deg:e.turn_deg,tip_from_steering_mm:e.tip_mm,feed_assist_mm:e.feed_mm,coil_mm:e.coil_mm};
  }
  function reviewedAtTime(){
    const result=new Set(reviewed);
    if(pair)for(const e of pair.summary.events)if(time>=e.capture_s)result.add(e.id);
    return result;
  }''')
    js=replace(js,'const state=()=>section.paths[idx]??staticHold()', 'const state=()=>selectedRoute()??staticHold()')
    js=replace(js,'  function setCounts(){','  function setCounts(){\n    $("pair-controls").hidden=!pairs.length||section.section_mm.join("x")!=="24x32";')
    js=replace(js,'    $("pair-controls").hidden=!pairs.length', '    $("schedule-controls").hidden=section.section_mm.join("x")!=="24x32";\n    $("pair-controls").hidden=!pairs.length')
    js=replace(js,'    if(section.paths[idx]&&time>=section.paths[idx].capture_s)reviewed.add(data.targets[idx].id);','''    if(pair){
      for(const e of pair.summary.events)if(time>=e.capture_s)reviewed.add(e.id);
    }else if(section.paths[idx]&&time>=section.paths[idx].capture_s)reviewed.add(data.targets[idx].id);
    pair=null;$("paired-scan").value="";$("schedule-run").value="";$("schedule-next").disabled=false;$("pair-status").textContent="";''')
    js=replace(js,'    const route=section.paths[idx],hold=section.local[idx];','''    if(pair){
      const owner=currentEvent().owner;
      if(idx!==owner){
        idx=owner;$("target").value=idx;
        rows.forEach(([tr],i)=>tr.setAttribute("aria-current",String(i===idx)));
        showSearch(data.route_search[data.targets[idx].id],selectedRoute(),null);
      }
    }
    const route=selectedRoute(),hold=section.local[idx];''')
    js=replace(js,'    renderer.draw(orbit,data.targets.filter(shown)', '    if(pair&&pose)pose.credited=time>=currentEvent().capture_s;\n    renderer.draw(orbit,data.targets.filter(shown)')
    js=replace(js,'route?.entry??loaded?.entry,reviewed);','route?.entry??loaded?.entry,reviewedAtTime());')
    js=replace(js,'const now=new Set(reviewed);if(route&&pose?.credited)', 'const now=reviewedAtTime();if(route&&pose?.credited)')
    js=replace(js,'    status(pose,route,hold);','''    status(pose,route,hold);
    if(pair){
      const hits=pair.summary.events.filter(e=>time>=e.capture_s).length;
      $("pair-status").textContent=hits+" / "+pair.summary.events.length+" exposures recorded in this pass";
      $("status").textContent=pair.summary.events.length+" fasteners share one entry, one exterior fixture and one withdrawal.";
    }''')
    js=replace(js,'    const path=section.paths[idx],hold=section.local[idx];stop();','''    if(pair){
      stop();time=(pair.summary.events.find(e=>time<e.capture_s-.00001)??pair.summary.events.at(-1)).capture_s;draw();return;
    }
    const path=section.paths[idx],hold=section.local[idx];stop();''')
    js=replace(js,'  $("next-pass").onclick=()=>{','''  function choosePair(key){
    const next=pairs.find(p=>p.summary.id===key);
    if(!next){select(idx);return;}
    $("area").value="0";options();select(next.summary.events[0].owner);
    pair=next;$("paired-scan").value=key;$("time").max=String(end());draw();
  }
  $("paired-scan").onchange=()=>choosePair($("paired-scan").value);
  const plan=data.inspection_schedule;
  $("schedule-info").textContent=plan.fasteners+" fasteners in "+plan.minimum_entries+" entries · "+(plan.selected_time_s/60).toFixed(2)+" minutes of simulated motion and exposure.";
  for(const [i,r] of plan.runs.entries())$("schedule-run").append(option((i+1)+". "+r.targets.join(" → "),String(i)));
  function openScheduled(i){
    const run=plan.runs[i];
    if(!run)return;
    if(run.kind==="shared")choosePair(run.id);
    else{$("area").value="0";options();select(data.targets.findIndex(t=>t.id===run.id));}
    $("schedule-run").value=String(i);$("schedule-next").disabled=i+1===plan.runs.length;
  }
  $("schedule-run").onchange=()=>{if($("schedule-run").value!=="")openScheduled(Number($("schedule-run").value));};
  $("schedule-next").onclick=()=>openScheduled($("schedule-run").value===""?0:Number($("schedule-run").value)+1);
  $("next-pass").onclick=()=>{''')
    js=replace(js,'  options();setCounts();select(requested', '  options();setCounts();select(requested')
    js=replace(js,'Object.keys(section.local)[0]??0));','Object.keys(section.local)[0]??0));\n  const linkedPair=new URLSearchParams(location.search).get("pair");\n  if(linkedPair&&pairs.some(p=>p.summary.id===linkedPair))choosePair(linkedPair);')
    packed=gzip.compress(json.dumps(data,separators=(",",":"),allow_nan=False).encode(),compresslevel=6,mtime=0)
    result=layout.replace("__PAYLOAD__",base64.b64encode(packed).decode()).replace("__SCRIPT__",js)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(result)
    print(len(packed),"compressed bytes;",cov["source_panel_round_trips"],"individually replayable source-panel routes",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","result","out"):p.add_argument(k,type=Path)
    build(p.parse_args())
