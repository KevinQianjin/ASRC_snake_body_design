import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {mkdtemp,readFile,writeFile,rm} from "node:fs/promises";
import {createServer} from "node:http";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {setTimeout as pause} from "node:timers/promises";
import {gunzipSync} from "node:zlib";

const html=await readFile(process.argv[2],"utf8");
const blob=html.match(/<script id="payload"[^>]*>([A-Za-z0-9+/=]+)<\/script>/)[1];
const data=JSON.parse(gunzipSync(Buffer.from(blob,"base64")));
const nativeDist=process.env.ASRC_WEBSITE_DIST;
const assets=new Map();
let servedPage=html;
if(nativeDist){
  servedPage=await readFile(join(nativeDist,"wing-fastener-inspection.html"),"utf8");
  const directory="/assets/wing-three-port/";
  const manifest=JSON.parse(await readFile(join(nativeDist,directory,"offline-replay.json"),"utf8"));
  for(const name of manifest.parts){
    assert.match(name,/^route-[0-9a-f]{16}\.bin$/);
    assets.set(directory+name,await readFile(join(nativeDist,directory,name)));
  }
  assert.ok(assets.size>0);
  assert.ok(Buffer.concat([...assets.values()]).equals(Buffer.from(blob,"base64")));
}
const root=await mkdtemp(join(tmpdir(),"asrc-wing-replay-"));
const server=createServer((req,res)=>{
  if(req.url==="/"){res.writeHead(200,{"Content-Type":"text/html; charset=utf-8"});res.end(servedPage);}
  else if(assets.has(req.url)){res.writeHead(200,{"Content-Type":"application/octet-stream"});res.end(assets.get(req.url));}
  else{res.writeHead(204);res.end();}
});
await new Promise(ok=>server.listen(0,"127.0.0.1",ok));
const origin="http://127.0.0.1:"+server.address().port;
const chrome=spawn(process.env.ASRC_CHROMIUM||"chromium",["--headless","--no-sandbox",
  "--disable-dev-shm-usage","--disable-background-networking","--disable-extensions","--no-first-run",
  "--enable-unsafe-swiftshader","--use-gl=angle","--use-angle=swiftshader",
  "--remote-debugging-port=0","--window-size=1380,980","--user-data-dir="+root,"about:blank"]);
let logs="";
chrome.stderr.on("data",x=>{logs+=x;});
async function wait(f,message){
  for(let i=0;i<240;i++){const value=await f();if(value)return value;await pause(120);}
  throw Error(message+"\n"+logs.slice(-1200));
}

try{
  const port=await wait(()=>logs.match(/DevTools listening on ws:\/\/127.0.0.1:(\d+)/)?.[1],"Chromium did not boot");
  const target=(await (await fetch("http://127.0.0.1:"+port+"/json/list")).json()).find(t=>t.type==="page");
  const socket=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((ok,fail)=>{socket.addEventListener("open",ok,{once:true});socket.addEventListener("error",fail,{once:true});});
  const pending=new Map(),errors=[],requests=[];
  let seq=0;
  socket.addEventListener("message",e=>{
    const message=JSON.parse(e.data);
    if(message.id){
      const [ok,fail]=pending.get(message.id);pending.delete(message.id);
      if(message.error)fail(Error(JSON.stringify(message.error)));else ok(message.result);
    }
    if(message.method==="Runtime.exceptionThrown")errors.push(message.params.exceptionDetails);
    if(message.method==="Network.requestWillBeSent")requests.push(message.params.request.url);
  });
  function call(method,params={}){
    return new Promise((ok,fail)=>{
      const id=++seq;pending.set(id,[ok,fail]);socket.send(JSON.stringify({id,method,params}));
    });
  }
  async function run(expression){
    const response=await call("Runtime.evaluate",{expression,returnByValue:true});
    if(response.exceptionDetails)throw Error(JSON.stringify(response.exceptionDetails));
    return response.result.value;
  }
  const el=id=>"document.getElementById("+JSON.stringify(id)+")";
  const content=id=>run(el(id)+".textContent");
  const value=(id,v,event="change")=>run("(()=>{const x="+el(id)+";x.value="+JSON.stringify(String(v))+";x.dispatchEvent(new Event("+JSON.stringify(event)+"));return x.value;})()");
  const press=id=>run(el(id)+".click()");
  const screenshot=async suffix=>{
    if(!process.argv[3])return;
    const shot=await call("Page.captureScreenshot",{format:"png"});
    await writeFile(process.argv[3]+suffix+".png",Buffer.from(shot.data,"base64"));
  };
  await Promise.all([call("Page.enable"),call("Runtime.enable"),call("Network.enable")]);
  await call("Page.navigate",{url:origin+"/"});
  await wait(()=>run("!!document.getElementById('target') && (!document.getElementById('target').disabled || !document.getElementById('error').hidden)"),"The replay did not initialize");
  assert.equal(await run(el("error")+".hidden"),true,await content("error"));
  assert.equal(await run("document.querySelectorAll('#records tr').length"),168);
  assert.equal(await run("document.querySelectorAll('#ropes .rope').length"),12);
  assert.equal(await content("registered"),data.registered_tank_captures+" / 168");
  const section=data.sections.find(s=>s.section_mm.join("x")==="24x32");
  assert.equal(await content("local"),section.local_holds+" / 168");
  assert.equal(await content("partial"),section.source_aperture_passes+" / 168");
  const pathKey=Object.keys(section.paths).sort((a,b)=>section.paths[b].pose_turn_deg-section.paths[a].pose_turn_deg)[0];
  const initialKey=String(data.targets.findIndex(t=>t.id===data.focus_target));
  assert.ok(section.paths[initialKey]);
  const targetKey=String(data.targets.findIndex(t=>t.id==="A1-065"));
  assert.ok(section.paths[targetKey]);
  assert.equal(await run("document.querySelectorAll('#route-search-body tr').length"),3);
  assert.equal(await run(el("show-trail")+".checked"),true);
  await press("show-trail");assert.equal(await run(el("show-trail")+".checked"),false);
  await press("show-trail");
  assert.equal(await run(el("target")+".value"),initialKey);
  await value("target",targetKey);
  await press("focus");
  await press("capture");
  assert.equal(await content("receipt"),"Exposure recorded");
  const saved=section.paths[targetKey].packed_stages;
  const exposure=saved.intervals.find(i=>saved.phases[i[2]]==="Heating and imaging");
  assert.ok(exposure);
  const readings=await run("Array.from(document.querySelectorAll('#ropes strong'),e=>e.textContent)");
  assert.deepEqual(readings,saved.knots[exposure[3]].tensions_N.map(v=>v.toFixed(2)));
  assert.equal(await content("pass-count"),"1 / "+section.source_aperture_passes+" verified exposures reviewed");
  await press("next-pass");
  assert.notEqual(await run(el("target")+".value"),targetKey);
  assert.match(await content("pass-count"),/^1 \/ /);
  await press("capture");assert.match(await content("pass-count"),/^2 \/ /);
  const sectionIndex=data.sections.indexOf(section);
  const otherIndex=data.sections.findIndex((s,i)=>i!==sectionIndex);
  if(otherIndex>=0){
    await value("section",otherIndex);assert.match(await content("pass-count"),/^0 \/ /);
    await value("section",sectionIndex);assert.match(await content("pass-count"),/^0 \/ /);
  }
  await value("target",targetKey);await press("capture");
  await press("clear-passes");assert.match(await content("pass-count"),/^0 \/ /);
  await press("capture");
  const eventTime=Number(await run(el("time")+".value"));
  await value("time",eventTime-.12,"input");
  assert.equal(await content("receipt"),"Pending");
  assert.equal(await content("phase"),"Heating and imaging");
  if(pathKey){
    assert.ok(Number(await run("document.querySelector('#ropes strong').textContent"))>0.);
    assert.match(await content("status"),/Complete route/);
    assert.match(await content("orientation"),/[-.\d]+° \/ [-.\d]+°/);
  }
  assert.ok(parseFloat(await content("turn"))>150);
  await screenshot("-capture");
  await value("time",1,"input");await press("play");
  await wait(async()=>Number(await run(el("time")+".value"))>1.,"Playback did not advance");
  await press("play");
  assert.ok(Number(await run(el("time")+".value"))>1.);
  const staticKey=Object.keys(section.loaded_holds??{})[0];
  if(staticKey){
    await value("target",staticKey);
    assert.equal(await content("phase"),"Loaded acquisition pose");
    assert.equal(await content("receipt"),"Route open");
    assert.equal(await run(el("play")+".disabled"),true);
    assert.equal(await content("gap-label"),"Min. static gap");
    assert.ok(Number(await run("document.querySelector('#ropes strong').textContent"))>0);
  }
  await value("area",2);
  assert.equal(await run("document.querySelectorAll('#records tr:not([hidden])').length"),63);
  await call("Emulation.setDeviceMetricsOverride",{width:400,height:830,deviceScaleFactor:1,mobile:true});
  await pause(250);
  assert.equal(await run("document.documentElement.scrollWidth<=innerWidth"),true);
  const newest=data.targets.findIndex(t=>t.id===data.focus_target);
  await value("area",0);
  await value("target",newest);
  assert.ok((await content("motion-body")).includes("mm"));
  assert.ok((await content("route-search-body")).includes("Verified round trip"));
  let checkedPair=null;
  const plan=data.inspection_schedule;
  assert.equal(plan.fasteners,section.source_aperture_passes);
  assert.equal(await run(el("schedule-run")+".options.length"),plan.minimum_entries+1);
  await value("schedule-run",0);assert.equal(await run(el("schedule-run")+".value"),"0");
  await press("schedule-next");assert.equal(await run(el("schedule-run")+".value"),"1");
  const joined=(data.connected_passes??[]).reduce((best,p)=>!best||p.summary.events.length>best.summary.events.length?p:best,null);
  if(joined){
    const detail=joined.summary;
    await value("paired-scan",detail.id);
    const total=detail.events.length;
    const progress=n=>n+" / "+total+" exposures recorded in this pass";
    assert.equal(await content("pair-status"),progress(0));
    for(let i=0;i<total;i++){
      await press("capture");assert.equal(await content("pair-status"),progress(i+1));
      assert.ok((await content("selected")).startsWith(detail.events[i].id));
    }
    const reference=joined.view.source_replay;
    const packed=reference?section.paths[String(reference.owner)].packed_stages:joined.view.packed_stages;
    const holds=reference?reference.intervals.filter(k=>k[2]==="Heating and imaging"):
      packed.intervals.filter(k=>packed.phases[k[2]]==="Heating and imaging");
    assert.equal(holds.length,total);
    const last=holds.at(-1);
    const source=reference?packed.intervals[last[3]]:last;
    const screen=await run("Array.from(document.querySelectorAll('#ropes strong'),e=>e.textContent)");
    assert.deepEqual(screen,packed.knots[source[3]].tensions_N.map(x=>x.toFixed(2)));
    await value("time",detail.duration_s,"input");
    assert.match(await content("phase"),/Withdrawal|Exterior/i);
    await value("time",0,"input");assert.equal(await content("pair-status"),progress(0));
    await value("paired-scan","");assert.equal(await content("pair-status"),"");
    checkedPair=detail.id;
  }
  assert.deepEqual(errors,[]);
  assert.equal(requests.filter(url=>url.startsWith("http")&&!url.startsWith(origin)).length,0);
  for(const path of assets.keys())assert.ok(requests.includes(origin+path));
  console.log(JSON.stringify({checked:true,scope:nativeDist?"Headless Chromium, loopback, website with streamed CAD and data":"Headless Chromium, loopback, inlined CAD and data",streamed_parts:assets.size,
    target_rows:168,rope_channels:12,source_panel_paths:section.source_aperture_passes,
    tested_target:data.targets[targetKey].id,checked_static_hold:staticKey?data.targets[staticKey].id:null,shared_fixture_pair:checkedPair,maximum_single_entry_exposures:joined?.summary.exposures??1,minimum_entries:plan.minimum_entries,playback_advanced:true,capture_sync:true,mobile_width:400,external_requests:0}));
  socket.close();
}finally{
  server.close();chrome.kill("SIGTERM");await pause(200);
  await rm(root,{force:true,recursive:true,maxRetries:4});
}
