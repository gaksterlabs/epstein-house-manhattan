// Generated, frozen local preview only; never connects to the writable editor.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {spawn} = require('node:child_process');
const {pathToFileURL} = require('node:url');

(async()=>{
  const root=path.resolve(__dirname,'..'),work=path.join(root,'.asset-work');
  const pageDir=await fs.mkdtemp(path.join(work,'building-browser-'));
  const profile=await fs.mkdtemp(path.join(work,'building-chrome-'));
  const output=path.join(work,'browser-previews');
  let child,ws,cdp;
  try{
    const source=path.resolve(process.env.BUILDING_PREVIEW_DIR||path.join(work,'service-stair-reconstruction'),'index.html');
    let html=await fs.readFile(source,'utf8');
    html=html.replace('<head>',`<head><base href="${new URL('./',pathToFileURL(source)).href}">`);
    assert.ok(html.includes('// BUILDING_PREVIEW_READY'));
    html=html.replace('// BUILDING_PREVIEW_READY','window.__buildingTest={data,scene,camera,controls,renderer,groups,routes,setFloor,setMode,fit,selectFeature};');
    const page=path.join(pageDir,'index.html');await fs.writeFile(page,html);
    let executable;
    for(const p of [process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean)){try{await fs.access(p);executable=p;break;}catch{}}
    assert.ok(executable,'Chrome or Edge installed');
    child=spawn(executable,['--headless=new','--no-sandbox','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader','--use-angle=swiftshader','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore',windowsHide:true});
    let port;for(let i=0;i<150;i++){try{port=+(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];break;}catch{await new Promise(r=>setTimeout(r,100));}}
    assert.ok(port,'Chromium started');
    const pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
    await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
    const pending=new Map(),exceptions=[];let seq=0;
    ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.method==='Runtime.exceptionThrown')exceptions.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result);}};
    cdp=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq,timer=setTimeout(()=>{pending.delete(id);reject(Error(method+' timeout'));},30000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});
    const evaluate=async expression=>{const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value;};
    await cdp('Runtime.enable');await cdp('Page.enable');
    await cdp('Emulation.setDeviceMetricsOverride',{width:1560,height:1000,deviceScaleFactor:1,mobile:false});
    await cdp('Page.navigate',{url:pathToFileURL(page).href});
    for(let i=0;i<150;i++){if(await evaluate('!!window.__buildingTest'))break;await new Promise(r=>setTimeout(r,100));}
    assert.equal(await evaluate('!!window.__buildingTest?.renderer'),true,'WebGL renderer created');
    assert.equal(await evaluate('document.querySelector("#webgl-error").hidden'),true);

    assert.equal(await evaluate('__buildingTest.groups.size'),9);
    assert.equal(await evaluate('document.querySelector("#exploded").checked'),false,'Starts continuously stacked');
    assert.equal(await evaluate('document.querySelector("#service-outlines").checked'),true);
    assert.equal(await evaluate('[...__buildingTest.groups.values()].every(g=>g.service.children.length>0)'),true);
    assert.equal(await evaluate('__buildingTest.groups.get("floor3").group.position.y'),10.96645);
    assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor2").service_staircase.flights.length'),4);
    assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor5").service_staircase.flights.length'),2);
    assert.equal(await evaluate('__buildingTest.routes.children.length'),1);
    const settle=()=>evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    const screenshot=async name=>{await settle();const shot=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.mkdir(output,{recursive:true});await fs.writeFile(path.join(output,name),Buffer.from(shot.data,'base64'));};
    await screenshot('service-stair-stacked.png');
    for(const floor of ['subcellar','floor1','floor2','floor4','floor5','floor6','floor7']){
      await evaluate(`__buildingTest.setFloor(${JSON.stringify(floor)})`);
      await screenshot(`service-stair-${floor}.png`);
      await evaluate('document.querySelector("#objects").click()');
      assert.equal(await evaluate(`__buildingTest.groups.get(${JSON.stringify(floor)}).service.visible`),true,'Stairs remain architecture');
      assert.ok(await evaluate('document.querySelector("#level-note").textContent.includes("estimated")'));
    }
    await evaluate('__buildingTest.setFloor("floor5");__buildingTest.fit(true)');
    await screenshot('service-stair-floor5-top.png');
    await evaluate('document.querySelector("#service-outlines").click()');
    assert.equal(await evaluate('__buildingTest.groups.get("floor5").serviceOutlines.visible'),false);
    await evaluate('document.querySelector("#cutaway").click();__buildingTest.fit()');
    await screenshot('service-stair-floor5-full-walls.png');
    await evaluate('__buildingTest.setFloor("all");document.querySelector("#exploded").click()');
    assert.ok(await evaluate('Math.abs(__buildingTest.groups.get("floor3").group.position.y-28.96645)<1e-9'));
    await screenshot('service-stair-exploded.png');
    await evaluate('__buildingTest.setFloor("floor2");__buildingTest.setMode("plan")');
    assert.ok(await evaluate('document.querySelector("#plan-view image").getAttribute("href").includes("floor2")'));
    assert.ok(await evaluate('document.querySelector("[data-preview-id=service]").getAttribute("aria-current")==="page"'));
    assert.ok(await evaluate('document.querySelector("#feature-note").textContent.includes("four flights")'));
    const buildingSource=path.join(work,'building-reconstruction','index.html');
    let buildingHtml=await fs.readFile(buildingSource,'utf8');
    buildingHtml=buildingHtml.replace('<head>',`<head><base href="${new URL('./',pathToFileURL(buildingSource)).href}">`)
      .replace('// BUILDING_PREVIEW_READY','window.__buildingTest={data,scene,camera,controls,renderer,groups,routes,setFloor,setMode,fit,selectFeature};');
    const buildingPage=path.join(pageDir,'building.html');await fs.writeFile(buildingPage,buildingHtml);
    await cdp('Page.navigate',{url:pathToFileURL(buildingPage).href});
    for(let i=0;i<150;i++){if(await evaluate('!!window.__buildingTest?.renderer'))break;await new Promise(r=>setTimeout(r,100));}
    assert.equal(await evaluate('__buildingTest.groups.size'),10);
    assert.equal(await evaluate('[...__buildingTest.groups.values()].filter(g=>g.service).length'),9);
    for(const floor of ['floor1','floor5','floor6']){
      await evaluate(`__buildingTest.setFloor(${JSON.stringify(floor)});document.querySelector('#objects').checked=false;document.querySelector('#objects').onchange();`);
      await evaluate(`(()=>{const t=__buildingTest,f=t.data.floors.find(f=>f.key===${JSON.stringify(floor)}),mid=(f.service_staircase.top_m+f.service_staircase.rail_height_m)/2;t.controls.target.set(13.73,mid,-17.95);t.camera.position.set(19.33,mid+5.2,-10.55);t.controls.update();})()`);
      await screenshot(`service-stair-building-${floor}.png`);
      assert.equal(await evaluate(`__buildingTest.groups.get(${JSON.stringify(floor)}).service.visible`),true);
    }
    assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor6").service_fit.rotation_deg'),180);
    assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor6").service_fit.access.space_id'),'F6-ADDED-04');
    assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor6").spaces.find(s=>s.id==="F6-UNLABELLED-002").model_role'),'roof_reference');
    await evaluate('__buildingTest.setFloor("floor6");__buildingTest.fit(true)');
    await screenshot('service-stair-building-floor6-top.png');
    await evaluate('(()=>{const t=__buildingTest;t.controls.target.set(12.7,0,-17.5);t.camera.position.set(12.7,13,-17.4999);t.controls.update();})()');
    await screenshot('service-stair-building-floor6-plan-detail.png');
    assert.deepEqual(exceptions,[]);
    console.log('PASS: service WebGL, nine levels, mixed flight counts, stacked/exploded alignment, source outlines, architecture visibility and plan/full/top views.');
  }finally{
    if(cdp&&ws?.readyState===WebSocket.OPEN){try{await cdp('Browser.close');}catch{}}
    ws?.close();if(child&&child.exitCode===null){await Promise.race([new Promise(r=>child.once('exit',r)),new Promise(r=>setTimeout(r,3000))]);if(child.exitCode===null)child.kill();}
    for(const p of [pageDir,profile]){assert.ok(path.resolve(p).startsWith(path.resolve(work)+path.sep));await fs.rm(p,{recursive:true,force:true,maxRetries:8,retryDelay:250});}
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
