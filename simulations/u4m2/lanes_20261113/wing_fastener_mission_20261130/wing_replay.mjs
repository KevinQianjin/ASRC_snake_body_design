const $ = id => document.getElementById(id);
const add = (a,b) => a.map((x,i)=>x+b[i]);
const sub = (a,b) => a.map((x,i)=>x-b[i]);
const mul = (a,s) => a.map(x=>x*s);
const dot = (a,b) => a.reduce((sum,x,i)=>sum+x*b[i],0);
const cross = (x,y) => [x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]];
const norm = a => mul(a,1/Math.max(1e-9,Math.hypot(...a)));
const ax = (f,k) => f.map(r=>r[k]);
const move = (a,b,t) => a.map((x,i)=>x+(b[i]-x)*t);
const clamp = (x,l,h) => Math.max(l,Math.min(h,x));
const fixed = (x,d=2) => Number(x).toFixed(d);
const colors={mesh:[.54,.70,.70],body:[.22,.66,.83],head:[.78,.88,.36],aim:[.97,.64,.26],
  mark:[.90,.37,.29],pass:[.13,.83,.59],port:[.37,.78,.75],rear:[.62,.68,.73]};

function elem(tag,text){
  const e=document.createElement(tag);
  if(text!==undefined)e.textContent=text;
  return e;
}

function option(label,value){
  const e=elem("option",label);e.value=value;return e;
}

function bytes(s){
  return Uint8Array.from(atob(s.trim()),value=>value.charCodeAt(0));
}

const sceneVertex = "attribute vec3 aPoint; attribute vec3 aNormal; uniform mat4 uClip; uniform float uSize; varying vec3 n; void main(){n=aNormal;gl_Position=uClip*vec4(aPoint,1.);gl_PointSize=uSize;}";
const sceneFragment = "precision mediump float; varying vec3 n; uniform vec3 uColor; uniform float uAlpha; uniform bool uRound; void main(){if(uRound && distance(gl_PointCoord,vec2(.5))>.5)discard;float shade=length(n)>.3?.53+.47*abs(dot(normalize(n),normalize(vec3(.4,.73,.55)))):1.;gl_FragColor=vec4(uColor*shade,uAlpha);}";

function makeRenderer(canvas,data){
  const gl=canvas.getContext("webgl",{antialias:true,alpha:false});
  if(!gl)throw Error("WebGL is unavailable on this device.");
  const program=gl.createProgram();
  for(const [source,kind] of [[sceneVertex,gl.VERTEX_SHADER],[sceneFragment,gl.FRAGMENT_SHADER]]){
    const shader=gl.createShader(kind);gl.shaderSource(shader,source);gl.compileShader(shader);
    if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program,shader);
  }
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const attr=["aPoint","aNormal"].map(n=>gl.getAttribLocation(program,n));
  const uni=Object.fromEntries(["uClip","uSize","uAlpha","uColor","uRound"].map(n=>[n,gl.getUniformLocation(program,n)]));
  const cad=gl.createBuffer(), dynamic=gl.createBuffer();
  const vertices=new Float32Array(bytes(data.geometry.vertex_data).buffer);
  gl.bindBuffer(gl.ARRAY_BUFFER,cad);
  gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);
  gl.clearColor(.045,.12,.17,1.);
  gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
  for(const location of attr)gl.enableVertexAttribArray(location);

  function plot(buffer,points,type,count,color,alpha=1.,size=5.){
    if(!count)return;
    gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
    if(points)gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(points),gl.DYNAMIC_DRAW);
    gl.vertexAttribPointer(attr[0],3,gl.FLOAT,false,24,0);
    gl.vertexAttribPointer(attr[1],3,gl.FLOAT,false,24,12);
    gl.uniform3fv(uni.uColor,color);
    gl.uniform1f(uni.uAlpha,alpha);
    gl.uniform1f(uni.uSize,size);
    gl.uniform1i(uni.uRound,type===gl.POINTS);
    gl.drawArrays(type,0,count);
  }

  function lines(paths,color,alpha=1.){
    const vertices=[];
    for(const chain of paths)for(let i=1;i<chain.length;i++)vertices.push(...chain[i-1],0,0,0,...chain[i],0,0,0);
    plot(dynamic,vertices,gl.LINES,vertices.length/6,color,alpha);
  }

  function dots(points,color,size){
    plot(dynamic,points.flatMap(p=>[...p,0,0,0]),gl.POINTS,points.length,color,1.,size);
  }

  return {
    draw(orbit,targets,focus,pose,probe,credited,heating){
      const dpr=Math.min(1.7,window.devicePixelRatio||1);
      const w=Math.max(1,Math.round(canvas.clientWidth*dpr)),h=Math.max(1,Math.round(canvas.clientHeight*dpr));
      if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
      gl.viewport(0,0,w,h);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.uniformMatrix4fv(uni.uClip,false,camera(orbit,w/h));
      gl.disable(gl.DEPTH_TEST);
      plot(cad,null,gl.TRIANGLES,vertices.length/6,colors.mesh,.127);
      lines(Object.values(data.ports).map(p=>p.outline_mm),colors.port,.86);
      if(pose?.nodes){
        if(pose.support)lines([[pose.support,pose.nodes[0]]],colors.rear,.76);
        lines([pose.nodes],colors.body);
        const stations=pose.nodes.map((_,i)=>i).filter(i=>i===1||i%8===1||i===pose.nodes.length-1);
        lines(stations.map(i=>bodySection(pose.nodes,i)),colors.body,.78);
        dots(stations.map(i=>pose.nodes[i]),colors.body,4.5*dpr);
      }
      if(pose){
        const box=guard(pose.head,pose.frame,probe);
        lines(box.map(([a,b])=>[a,b]),heating?colors.aim:colors.head);
        if(heating){
          const direction=ax(pose.frame,0);
          const lens=add(pose.head,mul(direction,12)),heater=add(pose.head,mul(direction,66));
          const points=focus.verification_points_mm;
          lines(points.map(p=>[lens,p]),colors.aim,.75);
          lines(points.map(p=>[sub(p,mul(direction,dot(sub(p,heater),direction))),p]),colors.head,.70);
          dots(points,colors.aim,3*dpr);
        }
      }
      const ordered=targets.filter(t=>t.id!==focus.id);
      dots(ordered.map(t=>t.center_mm),colors.mark,4.5*dpr);
      dots([focus.center_mm],credited?colors.pass:colors.aim,10*dpr);
    }
  };
}

function camera(orbit,aspect){
  const az=orbit.az,el=orbit.el;
  const outward=[Math.cos(el)*Math.cos(az),Math.sin(el),Math.cos(el)*Math.sin(az)];
  const right=norm(cross([0,1,0],outward)), up=cross(outward,right);
  const eye=add(orbit.center,mul(outward,orbit.dist));
  const s=1/Math.tan(.38), near=4,far=9000;
  const rows=[ [...mul(right,s/aspect),-dot(right,eye)*s/aspect],
    [...mul(up,s),-dot(up,eye)*s],
    [...mul(outward,-(far+near)/(far-near)),(far+near)/(far-near)*dot(outward,eye)-2*far*near/(far-near)],
    [...mul(outward,-1),dot(outward,eye)] ];
  return new Float32Array(rows.flatMap((_,col)=>rows.map(row=>row[col])));
}

function guard(head,frame,dims){
  const p=[];
  for(const i of [0,1])for(const j of [0,1])for(const k of [0,1]){
    p.push(add(head,add(mul(ax(frame,0),66*i),add(mul(ax(frame,1),(j-.5)*dims[0]),mul(ax(frame,2),(k-.5)*dims[1])))));
  }
  return p.flatMap((a,i)=>[1,2,4].filter(bit=>(i&bit)===0).map(bit=>[a,p[i+bit]]));
}

function bodySection(nodes,i){
  const center=nodes[i], direction=norm(sub(nodes[Math.min(i+1,nodes.length-1)],nodes[i-1]));
  const transverse=norm(cross(Math.abs(direction[1])<.85?[0,1,0]:[1,0,0],direction));
  const lateral=cross(direction,transverse);
  return Array.from({length:17},(_,k)=>{
    const angle=k*Math.PI/8;
    return add(center,mul(add(mul(transverse,Math.cos(angle)),mul(lateral,Math.sin(angle))),31.5));
  });
}

function activeAt(pass,t){
  const e=pass.stages.find(s=>t<s.end_s)??pass.stages.at(-1);
  const u=clamp((t-e.start_s)/(e.end_s-e.start_s),0,1);
  const nodes=e.a.nodes_mm.map((a,i)=>move(a,e.b.nodes_mm[i],u));
  const x=norm(move(ax(e.a.head_frame,0),ax(e.b.head_frame,0),u));
  const q=move(ax(e.a.head_frame,1),ax(e.b.head_frame,1),u);
  const y=norm(sub(q,mul(x,dot(x,q))));
  const z=cross(x,y);
  return {nodes,support:pass.support_mm,head:nodes.at(-1),frame:x.map((v,i)=>[v,y[i],z[i]]),phase:e.phase,gaps:e.gaps_mm,
          ropes:move(e.a.tensions_N,e.b.tensions_N,u),credited:t>=pass.capture_s};
}

function localAt(hold,t){
  const approach=Math.hypot(...sub(hold.head_mm,hold.start_mm))/30.;
  const capture=approach+11.5;
  const u=clamp(t<approach?t/approach:t>capture?1-(t-capture)/approach:1,0,1);
  return {head:move(hold.start_mm,hold.head_mm,u),frame:hold.frame,
          phase:t<approach?"Local approach":t<approach+1.5?"Settling":t<capture?"Heating and imaging":"Local withdrawal",
          credited:t>=capture, gaps:[hold.lower_gap_mm]};
}

async function main(){
  const input=new Response(bytes($("payload").textContent));
  const data=await new Response(input.body.pipeThrough(new DecompressionStream("gzip"))).json();
  const renderer=makeRenderer($("view"),data);
  let section=data.sections[0],idx=0,time=0,animation=0,stamp=0,playing=false;
  const center=move(data.bounds_mm[0],data.bounds_mm[1],.5);
  const orbit={az:.70,el:.28,center,dist:825};
  const rows=[];
  const loads=data.ropes.map(name=>{
    const line=elem("div");line.className="rope";const value=elem("strong","–");
    line.append(elem("span",name),value);$("ropes").append(line);
    return [line,value];
  });
  for(const [n,s] of data.sections.entries())$("section").append(option(s.section_mm.join(" × ")+" mm",n));
  for(const [i,t] of data.targets.entries()){
    const tr=elem("tr");
    const label=elem("button",t.id);label.type="button";label.onclick=()=>{
      $("area").value=0;options();select(i);$("view").scrollIntoView({block:"nearest"});
    };
    const id=elem("td");id.append(label);
    const fields=[elem("td"),elem("td"),elem("td","Open")];
    tr.append(id,...fields);$("records").append(tr);rows.push([tr,fields]);
  }
  const staticHold=()=>section.paths[idx]?null:section.loaded_holds?.[idx];
  const state=()=>section.paths[idx]??staticHold()??section.local[idx]??null;
  const end=()=>state()?.duration_s??0;
  const reset=()=>Object.assign(orbit,{az:.70,el:.28,center,dist:825});
  const shown=t=>+$("area").value===0||t.area===+$("area").value;
  function options(){
    $("target").replaceChildren(...data.targets.map((t,i)=>shown(t)?option(t.id,i):null).filter(Boolean));
  }
  function setCounts(){
    $("registered").textContent=data.registered_tank_captures+" / 168";
    $("partial").textContent=section.source_aperture_passes+" / 168";
    $("local").textContent=section.local_holds+" / 168";
    rows.forEach(([r,fields],i)=>{
      r.hidden=!shown(data.targets[i]);fields[0].textContent=section.local[i]?"Passed":"Open";
      fields[1].textContent=section.paths[i]?"Complete":section.loaded_holds?.[i]?"Static pose only":"Open";
      fields[0].className=section.local[i]?"passed":"open";fields[1].className=section.paths[i]?"passed":"open";
    });
  }
  function select(n){
    if(!data.targets[n])return;
    stop();idx=n;time=0;$("target").value=idx;$("time").max=String(end());
    for(const id of ["time","capture","play"])$(id).disabled=!state()||!!staticHold();
    rows.forEach(([tr],i)=>tr.setAttribute("aria-current",String(i===idx)));
    draw();
  }
  function status(pose,route,hold){
    const loaded=staticHold();
    $("gap-label").textContent=loaded?"Min. static gap":"Min. swept gap";
    $("turn-label").textContent=loaded?"Base-to-head angle":"View-axis turn";
    $("selected").textContent=data.targets[idx].id+" · Area "+data.targets[idx].area;
    $("phase").textContent=pose?.phase??"Awaiting an acquisition pose";
    $("status").textContent=route?"Complete route through the measured source panels.":
      loaded?"Loaded whole-robot capture pose. Entry and withdrawal are open.":
      hold?"Local probe capture on the placed panels.":"A qualifying camera, coil and probe position is open.";
    $("cutout").textContent=route?({oval:"Area 1 oval","rib-1":"Area 3 lower round","rib-2":"Area 3 upper round"}[route.entry]??route.entry):loaded?"Area 1 oval":"–";
    $("receipt").textContent=loaded?"Route open":pose?.credited?"Exposure recorded":"Pending";
    $("clearance").textContent=pose?fixed(Math.min(...pose.gaps),3)+" mm":"–";
    $("coil").textContent=state()?state().coil_mm.map(x=>fixed(x,2)).join(" – ")+" mm":"–";
    $("turn").textContent=route?fixed(route.pose_turn_deg)+"°":loaded?fixed(loaded.turn_deg)+"°":"–";
    const axis=pose?ax(pose.frame,0):null;
    $("orientation").textContent=axis?[Math.atan2(axis[2],axis[0]),Math.atan2(axis[1],Math.hypot(axis[0],axis[2]))]
      .map(a=>fixed(a*180/Math.PI,1)+"°").join(" / "):"–";
    $("xyz").textContent=pose?pose.head.map(x=>fixed(x,1)).join(", "):"–";
    $("time").value=String(time);$("time-readout").textContent=fixed(time)+" / "+fixed(end())+" s";
    loads.forEach(([line,value],i)=>{
      const reading=pose?.ropes?.[i];
      line.style.setProperty("--load",reading===undefined?"0%":clamp(reading*100/30,0,100)+"%");
      value.textContent=reading===undefined?"–":fixed(reading);
    });
  }
  function draw(){
    const route=section.paths[idx],hold=section.local[idx];
    const loaded=staticHold();
    const pose=route?activeAt(route,time):loaded?{nodes:loaded.nodes_mm,head:loaded.nodes_mm.at(-1),
      frame:loaded.head_frame,support:loaded.support_mm,ropes:loaded.tensions_N,gaps:loaded.gaps_mm,
      phase:"Loaded acquisition pose",credited:false}:hold?localAt(hold,time):null;
    renderer.draw(orbit,data.targets.filter(shown),data.targets[idx],pose,section.section_mm,
                  pose?.credited,pose?.phase==="Heating and imaging"||!!loaded);
    status(pose,route,hold);
  }
  function stop(){
    playing=false;cancelAnimationFrame(animation);$("play").textContent="Play";
  }
  function tick(now){
    if(!playing)return;
    if(stamp)time=Math.min(end(),time+(now-stamp)/1000*4);
    stamp=now;draw();
    if(time>=end())stop();else animation=requestAnimationFrame(tick);
  }
  $("play").onclick=()=>{
    if(!state()||playing){stop();return;}
    if(time>=end())time=0;
    playing=true;stamp=0;$("play").textContent="Pause";animation=requestAnimationFrame(tick);
  };
  $("time").oninput=()=>{stop();time=+$("time").value;draw();};
  $("capture").onclick=()=>{
    const path=section.paths[idx],hold=section.local[idx];stop();
    if(path)time=path.capture_s;else if(hold)time=Math.hypot(...sub(hold.head_mm,hold.start_mm))/30.+11.5;
    draw();
  };
  $("section").onchange=()=>{section=data.sections[+$("section").value];setCounts();select(idx);};
  $("area").onchange=()=>{options();setCounts();select(+$("target").options[0].value);};
  $("target").onchange=()=>select(+$("target").value);
  $("overview").onclick=()=>{reset();draw();};
  $("focus").onclick=()=>{orbit.center=data.targets[idx].center_mm;orbit.dist=255;draw();};
  const canvas=$("view");
  let previous=null;
  canvas.onpointerdown=e=>{previous=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);};
  canvas.onpointermove=e=>{
    if(!previous)return;
    orbit.az=orbit.az-.009*(e.clientX-previous[0]);
    orbit.el=clamp(orbit.el+.010*(e.clientY-previous[1]),-1.48,1.48);
    previous=[e.clientX,e.clientY];draw();
  };
  canvas.onpointerup=canvas.onpointercancel=()=>{previous=null;};
  canvas.addEventListener("wheel",e=>{e.preventDefault();orbit.dist=clamp(orbit.dist*Math.exp(.001*e.deltaY),140,2500);draw();},{passive:false});
  canvas.onkeydown=e=>{
    const keys={ArrowLeft:[.10,0],ArrowRight:[-.10,0],ArrowUp:[0,-.10],ArrowDown:[0,.10]};
    if(!keys[e.key])return;
    e.preventDefault();orbit.az+=keys[e.key][0];orbit.el=clamp(orbit.el+keys[e.key][1],-1.48,1.48);draw();
  };
  for(const id of ["section","area","target"])$(id).disabled=false;
  const demonstrations=Object.keys(section.paths).sort((a,b)=>section.paths[b].pose_turn_deg-section.paths[a].pose_turn_deg);
  const preferred=data.targets.findIndex(target=>target.id===data.focus_target);
  options();setCounts();select(preferred>=0&&section.paths[preferred]?preferred:+(demonstrations[0]??Object.keys(section.local)[0]??0));
  new ResizeObserver(draw).observe(canvas);
}

main().catch(error=>{$("error").hidden=false;$("error").textContent=error.message;$("phase").textContent="Replay unavailable";});
