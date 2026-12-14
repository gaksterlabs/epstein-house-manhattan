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
    const source=path.resolve(process.env.BUILDING_PREVIEW_DIR||path.join(work,'building-reconstruction'),'index.html');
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
    assert.equal(await evaluate('__buildingTest.groups.size'),10,'All ten levels have 3D groups');
    assert.equal(await evaluate('document.querySelector("#view-title").textContent'),'10 levels · three stair systems');
    assert.ok(await evaluate('__buildingTest.groups.get("subcellar").group.position.y<__buildingTest.groups.get("cellar").group.position.y'));
    assert.ok(await evaluate('__buildingTest.groups.get("floor7").group.position.y<__buildingTest.groups.get("roof").group.position.y'));
    assert.equal(await evaluate('__buildingTest.routes.children.length'),3,'Three continuous stair guides');
    const settle=()=>evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    const key=async(key,code,vk,extra={})=>{await cdp('Input.dispatchKeyEvent',{type:'keyDown',key,code,windowsVirtualKeyCode:vk,...extra});await cdp('Input.dispatchKeyEvent',{type:'keyUp',key,code,windowsVirtualKeyCode:vk,...extra});await settle();};
    const view=()=>evaluate('[...__buildingTest.camera.position.toArray(),...__buildingTest.controls.target.toArray()]');
    const sameView=(a,b)=>assert.ok(a.every((v,i)=>Math.abs(v-b[i])<1e-6),`Canvas-only layout preserves camera position and orbit target: ${JSON.stringify({a,b})}`);
    const screenshot=async name=>{await settle();const shot=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.mkdir(output,{recursive:true});await fs.writeFile(path.join(output,name),Buffer.from(shot.data,'base64'));};
    await screenshot('building-overview.png');
    await evaluate('document.querySelector("#exploded").click()');
    assert.equal(await evaluate('__buildingTest.groups.get("subcellar").group.position.y'),-6.848475);
    assert.equal(await evaluate('__buildingTest.groups.get("roof").group.position.y'),30.565725);
    await screenshot('building-stacked.png');
    await evaluate('document.querySelector("#exploded").click()');
    await evaluate('__buildingTest.setFloor("floor1")');
    assert.equal(await evaluate('[...__buildingTest.groups.values()].filter(g=>g.group.visible).length'),1);
    const framed=await view();await key('f','KeyF',70);
    assert.equal(await evaluate('document.body.classList.contains("canvas-only")'),true,'F enters canvas-only mode');
    assert.equal(await evaluate('["header","nav","aside",".toolbar",".status","#scene-caption",".legend"].every(s=>getComputedStyle(document.querySelector(s)).display==="none")'),true,'All interface panels and overlays are hidden');
    assert.equal(await evaluate('(()=>{const r=document.querySelector("canvas").getBoundingClientRect();return Math.abs(r.x)<1&&Math.abs(r.y)<1&&Math.abs(r.width-innerWidth)<1&&Math.abs(r.height-innerHeight)<1;})()'),true,'Canvas fills the viewport');
    sameView(framed,await view());
    await key('f','KeyF',70,{autoRepeat:true});
    assert.equal(await evaluate('document.body.classList.contains("canvas-only")'),true,'Held-key repeat does not retoggle');
    const before=await evaluate('__buildingTest.camera.position.toArray()');
    const rect=await evaluate('(()=>{const r=document.querySelector("canvas").getBoundingClientRect();return{x:r.x+r.width*.5,y:r.y+r.height*.5};})()');
    await cdp('Input.dispatchMouseEvent',{type:'mousePressed',...rect,button:'left',clickCount:1});
    await cdp('Input.dispatchMouseEvent',{type:'mouseMoved',x:rect.x+75,y:rect.y+25,button:'left',buttons:1});
    await cdp('Input.dispatchMouseEvent',{type:'mouseReleased',x:rect.x+75,y:rect.y+25,button:'left',clickCount:1});
    await settle();assert.notDeepEqual(await evaluate('__buildingTest.camera.position.toArray()'),before,'Native orbit responds');
    await screenshot('building-canvas-only.png');
    // Let orbit damping settle before testing whether a layout change moves the camera.
    await evaluate('new Promise(resolve=>{let n=0;function frame(){if(++n===160)resolve();else requestAnimationFrame(frame);}frame();})');
    const panned=await view();await key('f','KeyF',70);
    assert.equal(await evaluate('document.body.classList.contains("canvas-only")'),false,'F restores panels');
    sameView(panned,await view());
    await key('f','KeyF',70);await key('Escape','Escape',27);
    for(let i=0;i<30&&await evaluate('document.body.classList.contains("canvas-only")');i++)await new Promise(r=>setTimeout(r,50));
    assert.equal(await evaluate('document.body.classList.contains("canvas-only")'),false,'Escape restores panels after fullscreen');
    assert.notEqual(await evaluate('getComputedStyle(document.querySelector("aside")).display'),'none');
    await evaluate('__buildingTest.fit()');await screenshot('building-floor1.png');
    const hasCloset=await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor1").closets?.length>0');
    if(hasCloset){
      assert.ok(await evaluate('__buildingTest.groups.get("floor1").closets.children.length>=3'),'Closet shell and door meshes render');
      const focusCloset='(()=>{const f=__buildingTest.data.floors.find(f=>f.key==="floor1"),c=f.closets[0],o=f.objects.find(o=>o.id===c.id),x=o.points.reduce((s,p)=>s+p[0],0)/4,y=o.points.reduce((s,p)=>s+p[1],0)/4;__buildingTest.controls.target.set(x,.65,-y);__buildingTest.camera.position.set(x+2,4,-y+3);__buildingTest.controls.update();__buildingTest.selectFeature(f,o);})()';
      await evaluate(focusCloset);await screenshot('building-closet-cutaway.png');
      assert.equal(await evaluate('__buildingTest.groups.get("floor1").closets.children.every(m=>m.position.y<=1.1)'),true);
      assert.equal(await evaluate('document.querySelector("#objects").checked'),false);
      assert.equal(await evaluate('__buildingTest.groups.get("floor1").closets.visible'),true,'Built-in shells remain visible with the architecture when furniture footprints are hidden');
      await evaluate('document.querySelector("#cutaway").click()');
      assert.ok(await evaluate('__buildingTest.groups.get("floor1").closets.children.some(m=>m.position.y>2.3)'),'Top panel appears at full height');
      await evaluate(focusCloset);await screenshot('building-closet-full.png');
      await evaluate('document.querySelector("#cutaway").click();__buildingTest.fit()');
    }
    await evaluate('document.querySelector("#cutaway").click()');
    assert.ok(await evaluate('__buildingTest.groups.get("floor1").walls.children.some(m=>m.position.y>=2.1)'),'Door lintels shown at full height');
    await screenshot('building-floor1-full.png');
    await evaluate('document.querySelector("#cutaway").click();__buildingTest.setFloor("floor3");document.querySelector("#labels").click()');
    await screenshot('building-floor3.png');
    await evaluate('(()=>{const f=__buildingTest.data.floors.find(f=>f.key==="floor1");__buildingTest.setFloor(f.key);__buildingTest.selectFeature(f,f.objects.find(o=>o.photo_ids.some(i=>__buildingTest.data.photos[i])));})()');
    await evaluate('new Promise(resolve=>{const i=document.querySelector("#evidence img");if(i.complete)resolve();else{i.onload=resolve;i.onerror=resolve;}})');
    assert.ok(await evaluate('document.querySelector("#evidence img").naturalWidth>0'),'Original linked photograph loads');
    await evaluate('document.querySelector("#evidence select").focus()');await key('f','KeyF',70);
    assert.equal(await evaluate('document.body.classList.contains("canvas-only")'),false,'Photo select retains its typing keys');
    await evaluate('document.activeElement.blur()');
    await evaluate('__buildingTest.setMode("plan")');
    await evaluate('new Promise(resolve=>{const i=new Image();i.onload=resolve;i.onerror=resolve;i.src=__buildingTest.data.floors.find(f=>f.key==="floor1").trace_url;})');
    assert.ok(await evaluate('document.querySelectorAll("#plan-view path").length>10'));
    for(const key of ['subcellar','cellar','floor7','roof']){
      await evaluate(`__buildingTest.setFloor(${JSON.stringify(key)})`);
      assert.equal(await evaluate('document.querySelector("#view-3d").disabled'),false,'Added levels support 3D');
      await evaluate('__buildingTest.setMode("3d")');
      assert.equal(await evaluate('[...__buildingTest.groups.values()].filter(g=>g.group.visible).length'),1);
      assert.ok(await evaluate('document.querySelector("#level-note").textContent.includes("provisional")||document.querySelector("#level-note").textContent.includes("Provisional")'));
      if(key==='cellar')assert.ok(await evaluate('document.querySelector("#level-note").textContent.includes("landmark discrepancy")'),'Historic elevator discrepancy is visible');
      if(key==='roof')assert.ok(await evaluate('__buildingTest.data.floors.find(f=>f.key==="roof").slabs.some(s=>s.top_m < -2)'),'Roof surfaces retain stepped elevations');
      await screenshot(`building-${key}-3d.png`);
      await evaluate('__buildingTest.setMode("plan")');
      assert.ok(await evaluate('document.querySelector("#plan-view image").getAttribute("href").length>0'));
      if(key==='subcellar'){
        assert.equal(await evaluate('document.querySelector("#plan-view image").parentElement.getAttribute("transform")'),'rotate(90)');
        assert.ok(await evaluate('(()=>{const b=document.querySelector("#plan-view svg").viewBox.baseVal;return Math.abs(b.width-810)<.001&&Math.abs(b.height-1490)<.001;})()'),'Subcellar source plan is portrait without changing the native frame');
        await screenshot('building-subcellar-plan.png');
      }
    }
    await screenshot('building-roof-plan.png');
    await evaluate('__buildingTest.setFloor("floor2");__buildingTest.setMode("3d")');
    await cdp('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});await settle();
    assert.ok(await evaluate('document.documentElement.scrollWidth<=390'),'Compact layout fits viewport');
    assert.ok(await evaluate('document.querySelector("nav").clientHeight<100'),'Compact floor navigation remains a short horizontal strip');
    assert.equal(await evaluate('(()=>{const f=__buildingTest.data.floors.find(f=>f.key==="floor2"),[x,y,xx,yy]=f.bounds;__buildingTest.camera.updateMatrixWorld();return [[x,0,-y],[xx,0,-yy],[x,3,-yy],[xx,3,-y]].every(p=>{const v=new THREE.Vector3(...p).project(__buildingTest.camera);return Math.abs(v.x)<=1&&Math.abs(v.y)<=1;});})()'),true,'Individual floor fits a narrow viewport');
    await screenshot('building-compact.png');
    assert.deepEqual(exceptions,[],'No browser runtime exceptions');
    console.log('PASS: ten-level WebGL, stacked/exploded elevations, provisional alignment notes, stepped roof, three stair systems, canvas-only F/Escape, native orbit, cutaway/lintels, evidence photograph, preserved source plans and compact layout.');
  }finally{
    if(cdp&&ws?.readyState===WebSocket.OPEN){try{await cdp('Browser.close');}catch{}}
    ws?.close();if(child&&child.exitCode===null){await Promise.race([new Promise(r=>child.once('exit',r)),new Promise(r=>setTimeout(r,3000))]);if(child.exitCode===null)child.kill();}
    for(const p of [pageDir,profile]){assert.ok(path.resolve(p).startsWith(path.resolve(work)+path.sep));await fs.rm(p,{recursive:true,force:true,maxRetries:8,retryDelay:250});}
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
