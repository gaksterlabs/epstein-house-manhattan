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
    const source=path.resolve(process.env.BUILDING_PREVIEW_DIR||path.join(work,'spiral-stair-reconstruction'),'index.html');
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

    assert.equal(await evaluate('__buildingTest.groups.size'),3);
    assert.equal(await evaluate('document.querySelector("#street-level").parentElement.hidden'),true,'Focused stairs omit the F1 street reference');
    assert.equal(await evaluate('document.querySelector("#exploded").checked'),false,'Stair starts continuously stacked');
    assert.equal(await evaluate('[...__buildingTest.groups.values()].every(g=>g.spiral.children.length>0)'),true);
    assert.equal(await evaluate('__buildingTest.groups.get("floor3").group.position.y'),10.96645);
    assert.equal(await evaluate('__buildingTest.routes.children.length'),1);
    const settle=()=>evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    const screenshot=async name=>{await settle();const shot=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.mkdir(output,{recursive:true});await fs.writeFile(path.join(output,name),Buffer.from(shot.data,'base64'));};
    await screenshot('spiral-stair-stacked.png');
    await evaluate('document.querySelector("#cutaway").click()');
    await screenshot('spiral-stair-full-walls.png');
    await evaluate('document.querySelector("#cutaway").click();document.querySelector("#exploded").click()');
    assert.equal(await evaluate('__buildingTest.groups.get("floor3").group.position.y'),15.46645);
    await screenshot('spiral-stair-exploded.png');
    for(const floor of ['floor2','floor3','floor4']){
      await evaluate(`__buildingTest.setFloor(${JSON.stringify(floor)})`);
      await screenshot(`spiral-stair-${floor}.png`);
      const children=await evaluate(`__buildingTest.groups.get(${JSON.stringify(floor)}).spiral.children.length`);
      await evaluate('document.querySelector("#objects").click()');
      assert.equal(await evaluate(`__buildingTest.groups.get(${JSON.stringify(floor)}).spiral.visible`),true,'Stairs remain architecture');
      assert.equal(await evaluate(`__buildingTest.groups.get(${JSON.stringify(floor)}).spiral.children.length`),children);
    }
    await evaluate('__buildingTest.setFloor("all");__buildingTest.setMode("plan")');
    assert.ok(await evaluate('document.querySelector("#plan-view image").getAttribute("href").includes("floor2")'),'Complete-stair source plan defaults to F2');
    await evaluate('document.querySelector("#labels").click()');
    await evaluate('__buildingTest.setMode("3d");__buildingTest.setFloor("floor3");__buildingTest.fit(true)');
    await screenshot('spiral-stair-floor3-top.png');
    assert.deepEqual(exceptions,[]);
    console.log('PASS: spiral WebGL, three floors, stacked/exploded alignment, architecture visibility, source plans and cutaway/full/top views.');
  }finally{
    if(cdp&&ws?.readyState===WebSocket.OPEN){try{await cdp('Browser.close');}catch{}}
    ws?.close();if(child&&child.exitCode===null){await Promise.race([new Promise(r=>child.once('exit',r)),new Promise(r=>setTimeout(r,3000))]);if(child.exitCode===null)child.kill();}
    for(const p of [pageDir,profile]){assert.ok(path.resolve(p).startsWith(path.resolve(work)+path.sep));await fs.rm(p,{recursive:true,force:true,maxRetries:8,retryDelay:250});}
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
