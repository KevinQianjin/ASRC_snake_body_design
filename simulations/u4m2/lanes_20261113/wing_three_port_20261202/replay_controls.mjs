// Expand shared state references without copying the same loaded body for the return stroke.
function restoreStages(data){
  const groups=[...data.sections.map(section=>Object.values(section.paths)),(data.connected_passes??[]).map(pair=>pair.view)];
  for(const routes of groups){
    for(const route of routes){
      if(!route.packed_stages)continue;
      const {knots,phases,margins,intervals}=route.packed_stages;
      route.stages=intervals.map(([start_s,end_s,phase,a,b,gap])=>({
        start_s,end_s,phase:phases[phase],a:knots[a],b:knots[b],gaps_mm:margins[gap],
      }));
      delete route.packed_stages;
    }
  }
  const compact=data.sections.find(s=>s.section_mm.join("x")==="24x32");
  for(const {view} of data.connected_passes??[]){
    const p=view.source_replay;
    if(!p)continue;
    const source=compact.paths[String(p.owner)];
    const stages=p.intervals.map(([start_s,end_s,phase,index,hold])=>{
      const original=source.stages[index];
      if(hold===null)return {...original,start_s,end_s,phase};
      return {a:original.b,b:original.b,start_s,end_s,phase,gaps_mm:p.hold_margins_mm[hold]};
    });
    Object.assign(view,{...source,...view,stages});
  }
}

const portNames={"oval":"Area 1 oval","rib-1":"Area 3 lower round","rib-2":"Area 3 upper round"};

function bodyEnvelopeGeometry(nodes){
  const points=nodes.filter((p,i)=>i===0||Math.hypot(...sub(p,nodes[i-1]))>.0001);
  if(points.length<2)return [];
  const rings=[];
  let transverse=null;
  for(let i=0;i<points.length;i++){
    const axis=norm(sub(points[Math.min(i+1,points.length-1)],points[Math.max(0,i-1)]));
    const initial=Math.abs(axis[1])<.85?[0,1,0]:[1,0,0];
    let projected=transverse&&sub(transverse,mul(axis,dot(transverse,axis)));
    if(!projected||Math.hypot(...projected)<.05)projected=cross(initial,axis);
    transverse=norm(projected);
    const lateral=cross(axis,transverse),ring=[];
    for(let side=0;side<12;side++){
      const a=side*Math.PI/6;
      const outward=add(mul(transverse,Math.cos(a)),mul(lateral,Math.sin(a)));
      ring.push([...add(points[i],mul(outward,31.5)),...outward]);
    }
    rings.push(ring);
  }
  const vertices=[];
  for(let i=1;i<rings.length;i++)for(let j=0;j<12;j++){
    const k=(j+1)%12,lower=rings[i-1],upper=rings[i];
    vertices.push(...lower[j],...upper[j],...upper[k],...lower[j],...upper[k],...lower[k]);
  }
  return vertices;
}

function showSearch(record,route,staticHold){
  const table=document.getElementById("route-search-body");
  table.replaceChildren();
  for(const p of record.ports){
    const row=document.createElement("tr");
    const name=document.createElement("th");
    name.scope="row";name.textContent=portNames[p.port];
    const evidence=document.createElement("td");
    evidence.textContent=p.status;
    if(p.status==="Verified round trip")evidence.className="passed";
    const reason=document.createElement("td");
    reason.textContent=p.frequent_rejection || (p.receipt_sha256?"Trace "+p.receipt_sha256.slice(0,12):"—");
    if(p.status!=="Verified round trip" && Number.isFinite(p.longest_tested_withdrawal_mm)){
      const distance=document.createElement("div");
      distance.textContent="Withdrawal checked from the capture pose: "+p.longest_tested_withdrawal_mm.toFixed(1)+" mm.";
      reason.append(distance);
    }
    row.append(name,evidence,reason);table.append(row);
  }
  const value=x=>Number.isFinite(x)?x.toFixed(1)+" mm":"—";
  document.getElementById("motion-body").textContent=value(route?.tip_from_steering_mm);
  document.getElementById("motion-feed").textContent=value(route?.feed_assist_mm);
  const scope=document.getElementById("series-scope");
  scope.textContent=route?"The trace begins and ends at the same exterior parking pose.":staticHold?
    "The body and all twelve loads are shown at the acquisition pose. A continuous return route is still open.":
    "The local probe view shows the acquisition geometry at this fastener.";
}

function headTrail(route,time,pose){
  if(!route||!pose||!document.getElementById("show-trail").checked)return [];
  const tail=[route.stages[0].a.nodes_mm.at(-1)];
  for(const interval of route.stages){
    if(interval.end_s>time)break;
    const p=interval.b.nodes_mm.at(-1);
    if(Math.hypot(...sub(p,tail.at(-1)))>.4)tail.push(p);
  }
  tail.push(pose.head);
  return tail;
}
