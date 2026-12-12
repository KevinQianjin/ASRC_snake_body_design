// Offline export. Uses the same loaded states and CAD renderer as the interactive player.
const film=document.createElement("canvas"),filmW=1280,filmH=720;
film.width=filmW;film.height=filmH;
const ctx=film.getContext("2d",{alpha:false});
const filmView=$("viewer");
filmView.style.cssText="width:882px;height:562px;max-width:none";
function movieFrame(t){
  const tTotal=metric.duration_s;
  t=Math.max(0,Math.min(t,tTotal));
  const k=keys.find(run=>groups[run].result.start_s+groups[run].duration_s>t)??keys.at(-1);
  const r=groups[k],s=r.result,ix=keys.indexOf(k);
  const local=t-s.start_s;
  const pose=samplePose(r,local);
  const active=r.events.find(ev=>ev.capture_s>local)??r.events.at(-1);
  const done=new Set(keys.slice(0,ix).flatMap(run=>groups[run].result.ids));
  r.events.forEach(ev=>{if(ev.capture_s<=local)done.add(ev.id)});
  const heating=pose.phase==="Heating and imaging",shifting=pose.phase==="Reposition below tank";
  const inView=local>r.events[0].heat_start_s && local<r.events.at(-1).capture_s;
  const distToWork=Math.max(0,Math.min(1,(r.events[0].heat_start_s-local)/12.0),Math.min(1,(local-r.events.at(-1).capture_s)/12.0));
  const out=distToWork**2*(3.-2.*distToWork);
  const target=targetById[active.id],focus=target.center_mm;
  const orbit={az:-1.04+.47*Math.sin(t/258.0),el:.27-.14*Math.sin(t/160.),center:[0,41-out*193, -11],dist:1060+405*out};
  if(s.panel==="A3")orbit.az=-1.31+.11*Math.sin(t/75.);
  renderer.draw(orbit,d.targets,target,pose,[24,32],done.has(active.id),heating,headTrail(r,local,pose),"oval",done);
  const bg="#081923",light="#f2f7fa",muted="#a7bfcd",soft="#19313e",green="#61e4b0",amber="#ffbd66",blue="#63d0ed";
  const rect=(x,y,w,h,col,rad=0)=>{ctx.fillStyle=col;ctx.beginPath();ctx.roundRect(x,y,w,h,rad);ctx.fill()};
  const tx=(x,y,s,size,col=light,weight=500,align="left")=>{
    ctx.fillStyle=col;ctx.font=weight+" "+size+"px 'DejaVu Sans',sans-serif";ctx.textAlign=align;ctx.fillText(s,x,y)};
  const circ=(x,y,a,col)=>{ctx.beginPath();ctx.fillStyle=col;ctx.arc(x,y,a,0,Math.PI*2);ctx.fill()};
  rect(0,0,1280,720,bg);
  ctx.drawImage(filmView,0,77,882,562);
  rect(0,0,882,76,"#102935");rect(0,76,882,1,"#22404e");
  tx(26,30,"ASRC    /    U4 + M2     •     500 g    /    QUASI-STATIC SIMULATION",13,green,700);
  tx(25,60,"Single-oval inspection",25,light,700);
  tx(852,31,"48×    /    SIMULATION CLOCK",12,muted,700,"right");
  tx(853,61,clock(t)+"  /  "+clock(tTotal),22,light,700,"right");
  rect(21,96,176,34,"#163542",7);tx(34,119,"PASS  "+k.slice(-2)+"   /   12",17,green,700);
  tx(212,120,panel[s.panel],21,light,600);
  const label=t>=tTotal?"Route complete":shifting?"Transfer  "+(ix+1)+" → "+(ix+2):done.has(active.id)?"Withdrawal":active.id;
  tx(850,119,label,22,shifting?blue:done.has(active.id)?green:amber,700,"right");
  const phase=t>=tTotal?"Below tank  •  All records saved":pose.phase;
  tx(850,145,phase,15,muted,600,"right");
  rect(0,602,882,118,"#102632");
  tx(25,628,"Sole entry from below",14,amber,700);
  tx(224,628,"3D body envelope and probe",14,blue,600);
  circ(511,623,5,green);tx(524,628,"Completed",14,light,600);
  circ(656,623,5,"#adbec9");tx(669,628,"Pending",14,light,600);
  tx(854,628,"CAD",12,muted,700,"right");
  for(let i=0;i<keys.length;i++){
    const z=groups[keys[i]].result,xx=26+i*69.6;
    rect(xx,646,64,6,"#345166",2);
    const fill=clamp((t-z.start_s)/z.duration_s,0,1);
    if(fill)rect(xx,646,64*fill,6,green,2);
    tx(xx+32,675,keys[i].slice(-2),15,i===ix?amber:i<ix?green:muted,i===ix?700:500,"center")
  }
  tx(25,702,"Simulated camera and heating access only. Hardware performance and thermal detection are unverified.",13,muted,500);
  rect(882,0,398,720,"#112d39");
  tx(907,35,"SIMULATED VIEWS",14,muted,700);
  tx(907,81,done.size+" / 168",38,green,700);
  const panels=["A1","A2","A3"],names=["Lower","Upper","End"];
  const count=[80,63,25];
  for(let a=0;a<3;a++){
    const x=907+a*117,seq=[...done].filter(id=>id.startsWith(panels[a])).length;
    tx(x,111,names[a]+"  "+seq+"/"+count[a],13,seq===count[a]?green:light,650);
    rect(x,122,103,5,"#355462",2);if(seq>0)rect(x,122,103*seq/count[a],5,green,2);
  }
  tx(907,165,"M5 BEND",13,muted,700);tx(1089,165,"M6 BEND",13,muted,700);
  tx(907,199,fixed(pose.bend[0],2)+"°",26,light,700);
  tx(1089,199,fixed(pose.bend[1],2)+"°",26,light,700);
  rect(906,219,347,1,"#305567");
  tx(907,251,"ROPE TENSION",14,blue,700);tx(1252,251,"N    /    CAP 26",13,muted,700,"right");
  const peak=Math.max(...pose.ropes),maxI=pose.ropes.indexOf(peak);
  for(const [i,v] of pose.ropes.entries()){
    const yy=279+i*27+Math.floor(i/4)*10;
    const co=maxI===i?amber:blue;
    tx(907,yy,d.ropes[i].replace("_"," "),14,maxI===i?amber:light,600);
    rect(988,yy-10,195,8,"#2b4a59",4);
    rect(988,yy-10,195*v/26,8,co,4);
    tx(1252,yy,fixed(v,2),15,maxI===i?amber:light,650,"right");
  }
  rect(903,628,352,68,"#183c4a",9);
  tx(919,654,"PEAK NOW    /    "+d.ropes[maxI].replace("_"," ").toUpperCase(),13,muted,700);
  tx(919,681,fixed(peak,2)+" N",21,amber,700);
  tx(1242,680,"12 ropes",14,light,600,"right");
  return film.toDataURL("image/jpeg",.92).split(',')[1];
}
window.movieFrame=movieFrame;
