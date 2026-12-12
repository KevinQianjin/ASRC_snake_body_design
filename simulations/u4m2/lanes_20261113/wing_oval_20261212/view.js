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
  mark:[.67,.75,.82],pass:[.13,.83,.59],port:[.37,.78,.75],rear:[.62,.68,.73]};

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
  gl.clearColor(.036,.092,.132,1.);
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
    draw(orbit,targets,focus,pose,probe,credited,heating,trail,entry,reviewed){
      const dpr=Math.min(1.7,window.devicePixelRatio||1);
      const w=Math.max(1,Math.round(canvas.clientWidth*dpr)),h=Math.max(1,Math.round(canvas.clientHeight*dpr));
      if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
      gl.viewport(0,0,w,h);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.uniformMatrix4fv(uni.uClip,false,camera(orbit,w/h));
      gl.disable(gl.DEPTH_TEST);
      plot(cad,null,gl.TRIANGLES,vertices.length/6,colors.mesh,Number($("opacity").value)/1000);
      for(const [label,port] of Object.entries(data.ports)){
        const rings=[port,...(port.inner_rims||[])].map(p=>p.outline_mm);
        lines(rings,label===entry?[.97,.76,.27]:colors.port,label===entry?.98:.42);
      }
      if($("outline").checked)for(const row of Object.values(data.circles))lines([row.outline_mm],[.77,.8,.85],.94);
      if(trail.length>1)lines([trail],[.75,.61,1],.95);
      if(pose?.nodes){
        if(pose.support)lines([[pose.support,pose.nodes[0]]],colors.rear,.76);
        const shell=bodyEnvelopeGeometry(pose.nodes);
        plot(dynamic,shell,gl.TRIANGLES,shell.length/6,colors.body,.32);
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
      dots(ordered.filter(t=>!reviewed.has(t.id)).map(t=>t.center_mm),colors.mark,4.5*dpr);
      dots(ordered.filter(t=>reviewed.has(t.id)).map(t=>t.center_mm),colors.pass,5.5*dpr);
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
