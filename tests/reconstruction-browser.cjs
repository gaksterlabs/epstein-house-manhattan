// Local WebGL/photo/alignment workflow. Never opens the owner's writable review server.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const os = require('node:os');
const {spawn} = require('node:child_process');
const {pathToFileURL} = require('node:url');

(async () => {
  const root = path.resolve(__dirname, '..');
  const work = path.join(root, '.asset-work');
  const previewRoot = path.resolve(process.env.RECONSTRUCTION_PREVIEW_ROOT || work);
  const study = process.argv[2] || 'room-a';
  assert.ok(/^(room-[a-z]+|floor1)$/.test(study), 'Study is a room or first-floor slug');
  const expectedScene = JSON.parse(await fs.readFile(path.join(previewRoot, `${study}-reconstruction/scene.json`), 'utf8'));
  await fs.mkdir(work, {recursive:true});
  const pageDir = await fs.mkdtemp(path.join(work, `${study}-browser-`));
  const profileDir = await fs.mkdtemp(path.join(os.tmpdir(), `${study}-chrome-`));
  const output = path.join(work, 'browser-previews');
  let child, ws, cdp;
  try {
    const source = path.join(previewRoot, `${study}-reconstruction`, 'index.html');
    let html = await fs.readFile(source, 'utf8');
    assert.ok(html.includes('// PREVIEW_READY'));
    // Resolve links against the actual review, including deeper versioned bundles.
    html = html.replace('<head>', `<head><base href="${new URL('./',pathToFileURL(source)).href}">`);
    html = html.replace('// PREVIEW_READY', 'window.__studyTest = {data,camera,controls,scene,root,renderer,wallGroup,objectGroup,openingGroup,cameraGroup,stairGroup,upperGroup,labelGroup,selectFeature,selectPhoto,viewPhoto,overview};');
    const page = path.join(pageDir, 'index.html');
    await fs.writeFile(page, html);
    const candidates = [process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean);
    let executable;
    for(const p of candidates){try{await fs.access(p);executable=p;break;}catch{}}
    assert.ok(executable,'Chrome or Edge is installed');
    child = spawn(executable,['--headless=new','--no-sandbox','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader','--use-angle=swiftshader','--remote-debugging-port=0',`--user-data-dir=${profileDir}`,'about:blank'],{stdio:'ignore',windowsHide:true});
    let port;
    for(let n=0;n<150;n++){try{port=+(await fs.readFile(path.join(profileDir,'DevToolsActivePort'),'utf8')).split('\n')[0];break;}catch{await new Promise(r=>setTimeout(r,100));}}
    assert.ok(port,'Chromium starts');
    const pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
    await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
    const pending=new Map(),exceptions=[];let next=1;
    ws.onmessage=event=>{const m=JSON.parse(event.data);if(m.method==='Runtime.exceptionThrown')exceptions.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result);}};
    cdp=(method,params={})=>new Promise((resolve,reject)=>{const id=next++,timer=setTimeout(()=>{pending.delete(id);reject(Error(`CDP timeout: ${method}`));},20000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});
    const evaluate=async expression=>{const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value;};
    await cdp('Runtime.enable');await cdp('Page.enable');
    await cdp('Emulation.setDeviceMetricsOverride',{width:1460,height:1000,deviceScaleFactor:1,mobile:false});
    await cdp('Page.navigate',{url:pathToFileURL(page).href});
    for(let n=0;n<100;n++){if(await evaluate('!!window.__studyTest'))break;await new Promise(r=>setTimeout(r,100));}
    assert.equal(await evaluate('!!window.__studyTest?.renderer'),true,`${expectedScene.title} renders in WebGL`);
    assert.equal(await evaluate('document.querySelector("#webgl-error").hidden'),true);
    assert.equal(await evaluate('document.querySelector("h1").textContent'),expectedScene.title);
    if(expectedScene.floor_navigation)assert.equal(await evaluate('document.querySelectorAll("#room-navigation a").length'),10,'All floor and room links are present');
    assert.equal(await evaluate('document.querySelector("canvas").getAttribute("aria-label")'),`${expectedScene.title} 3D reconstruction. Drag to orbit and scroll to zoom.`);
    assert.ok(await evaluate('__studyTest.wallGroup.children.length>0'));
    assert.equal(await evaluate('__studyTest.objectGroup.children.length'),expectedScene.objects.filter(o=>o.major).length);
    assert.equal(await evaluate('document.querySelector("#photo-select").options.length'),expectedScene.photo_ids.length);
    assert.equal(await evaluate('document.querySelector("#count-openings").textContent'),String(expectedScene.openings.filter(o=>!o.unresolved&&!o.plan_only).length));
    await evaluate('new Promise(resolve=>{const i=document.querySelector("#reference-photo");if(i.complete)resolve();else{i.onload=resolve;i.onerror=resolve;}})');
    assert.ok(await evaluate('document.querySelector("#reference-photo").naturalWidth>0'),'Original photograph loads from its preserved path');
    const click=async selector=>{const p=await evaluate(`(()=>{const r=document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2};})()`);await cdp('Input.dispatchMouseEvent',{type:'mousePressed',...p,button:'left',clickCount:1});await cdp('Input.dispatchMouseEvent',{type:'mouseReleased',...p,button:'left',clickCount:1});};
    const before=await evaluate('__studyTest.camera.position.toArray()');
    const canvas=await evaluate('(()=>{const r=document.querySelector("canvas").getBoundingClientRect();return{x:r.x+r.width*.5,y:r.y+r.height*.5};})()');
    await cdp('Input.dispatchMouseEvent',{type:'mousePressed',...canvas,button:'left',clickCount:1});
    await cdp('Input.dispatchMouseEvent',{type:'mouseMoved',x:canvas.x+60,y:canvas.y+20,button:'left',buttons:1});
    await cdp('Input.dispatchMouseEvent',{type:'mouseReleased',x:canvas.x+60,y:canvas.y+20,button:'left',clickCount:1});
    assert.notDeepEqual(await evaluate('__studyTest.camera.position.toArray()'),before,'Native pointer drag orbits the room');
    await click('#tab-alignment');
    assert.equal(await evaluate('getComputedStyle(document.querySelector("#alignment")).display'), 'block');
    assert.ok((await evaluate('document.querySelectorAll("#alignment [data-feature-id]").length'))>=expectedScene.annotation_objects.length);
    await click('#show-cameras');
    assert.equal(await evaluate('document.querySelectorAll("#alignment [data-photo-id]").length'),expectedScene.annotation_cameras.length);
    const objectId=await evaluate('__studyTest.data.objects.find(o=>o.photo_ids.length).id');
    await evaluate(`document.querySelector('[data-feature-id="${objectId}"]').focus()`);
    await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
    await cdp('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
    assert.ok(await evaluate('document.querySelector("#evidence-links button")!==null'),'Keyboard selection exposes photographic evidence');
    const wallId=await evaluate('__studyTest.data.annotation_objects.find(o=>o.type==="wall"||o.type==="open_space")?.id');
    if(wallId){
      await evaluate(`document.querySelector('[data-feature-id="${wallId}"]').focus()`);
      await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
      await cdp('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
      assert.ok(await evaluate('document.querySelector("#selection-description").textContent.includes("footprint")'),'Wall selection exposes its saved annotation without requiring a furnishing role');
    }
    const valid=await evaluate('__studyTest.data.cameras.find(c=>!c.warnings.length).id');
    await evaluate(`__studyTest.selectPhoto(${JSON.stringify(valid)})`);
    assert.equal(await evaluate('document.querySelector("#view-estimate").disabled'),false);
    await click('#view-estimate');
    const actual=await evaluate('__studyTest.camera.position.toArray()'),expected=await evaluate(`__studyTest.data.cameras.find(c=>c.id===${JSON.stringify(valid)}).world_position`);
    actual.forEach((v,i)=>assert.ok(Math.abs(v-expected[i])<1e-6,'Viewpoint preserves the saved XY position and explicit camera height'));
    assert.ok(await evaluate(`Math.abs(2*Math.atan(Math.tan(__studyTest.camera.fov*Math.PI/360)*__studyTest.camera.aspect)*180/Math.PI-__studyTest.data.cameras.find(c=>c.id===${JSON.stringify(valid)}).fov_deg)<1e-6`),'Illustrative horizontal cone is converted to the viewport vertical field of view');
    assert.equal(await evaluate('document.querySelector("#cutaway").checked'),false);
    await fs.mkdir(output,{recursive:true});
    await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    let viewpointShot=await cdp('Page.captureScreenshot',{format:'png'});await fs.writeFile(path.join(output,`${study}-photo-view.png`),Buffer.from(viewpointShot.data,'base64'));
    const invalid=await evaluate('__studyTest.data.cameras.find(c=>c.warnings.length)?.id');
    if(invalid){await evaluate(`__studyTest.selectPhoto(${JSON.stringify(invalid)})`);assert.equal(await evaluate('document.querySelector("#view-estimate").disabled'),true);assert.equal(await evaluate('document.querySelector("#photo-warning").hidden'),false);}
    const unplaced=expectedScene.photo_ids.find(id=>!expectedScene.cameras.some(c=>c.id===id));
    if(unplaced){await evaluate(`__studyTest.selectPhoto(${JSON.stringify(unplaced)})`);assert.equal(await evaluate('document.querySelector("#view-estimate").disabled'),true,'Unplaced photo remains available');}
    const detailCount=await evaluate('__studyTest.objectGroup.children.length');
    await click('#show-details');assert.equal(await evaluate('__studyTest.objectGroup.children.length'),expectedScene.objects.length);
    await click('#overview');
    if(expectedScene.spaces){
      assert.equal(await evaluate('__studyTest.labelGroup.children.length'),9,'All nine labelled rooms appear in 3D');
      await click('#show-room-labels');assert.equal(await evaluate('__studyTest.labelGroup.visible'),false);
      await click('#show-room-labels');
      await evaluate('__studyTest.selectFeature("F1-F-01")');
      assert.ok(await evaluate('document.querySelector("#evidence-links a").getAttribute("href").includes("room-f-reconstruction")'),'Room selection links to its larger preview');
    }
    await evaluate(`__studyTest.selectPhoto(${JSON.stringify(expectedScene.initial_photo_id||expectedScene.photo_ids[0])});document.querySelector("#cutaway").click();document.querySelector("#show-cameras").click();document.querySelector("#show-details").click()`);
    await fs.mkdir(output,{recursive:true});
    await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    let screenshot=await cdp('Page.captureScreenshot',{format:'png'});await fs.writeFile(path.join(output,`${study}-reconstruction.png`),Buffer.from(screenshot.data,'base64'));
    if(expectedScene.staircase){
      assert.ok(await evaluate('__studyTest.stairGroup.children.length>100'),'Detailed flights and scroll rails render');
      await evaluate('__studyTest.selectFeature("GRAND-STAIR")');
      assert.ok(await evaluate('document.querySelector("#selection-description").textContent.includes("34 estimated risers")'));
      assert.ok(await evaluate('document.querySelectorAll("#evidence-links button").length>=8'),'Stairs expose their photographic evidence');
      await click('#show-upper-floor');assert.equal(await evaluate('__studyTest.upperGroup.visible'),false);
      await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
      screenshot=await cdp('Page.captureScreenshot',{format:'png'});await fs.writeFile(path.join(output,`${study}-hall-cutaway.png`),Buffer.from(screenshot.data,'base64'));
      await click('#show-upper-floor');assert.equal(await evaluate('__studyTest.upperGroup.visible'),true);
      for(const [button,name] of [['#entry-view','entry'],['#landing-view','floor2']]){
        await click(button);
        await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
        screenshot=await cdp('Page.captureScreenshot',{format:'png'});await fs.writeFile(path.join(output,`${study}-${name}.png`),Buffer.from(screenshot.data,'base64'));
        assert.equal(await evaluate('document.querySelector("#cutaway").checked'),false);
      }
      await click('#overview');await click('#cutaway');
    }
    await click('#cutaway');await click('#overview');
    await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    screenshot=await cdp('Page.captureScreenshot',{format:'png'});await fs.writeFile(path.join(output,`${study}-full-walls.png`),Buffer.from(screenshot.data,'base64'));
    await click('#cutaway');await click('#overview');
    await click('#tab-alignment');
    screenshot=await cdp('Page.captureScreenshot',{format:'png'});await fs.writeFile(path.join(output,`${study}-alignment.png`),Buffer.from(screenshot.data,'base64'));
    await click('#tab-room');
    await cdp('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
    await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    assert.ok(await evaluate('document.documentElement.scrollWidth<=390'),'Compact layout has no horizontal overflow');
    screenshot=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile(path.join(output,`${study}-compact.png`),Buffer.from(screenshot.data,'base64'));
    assert.deepEqual(exceptions,[],'No browser runtime exceptions');
    console.log('PASS: '+expectedScene.title+' WebGL, native orbit, alignment, keyboard evidence links, exact estimated viewpoints, warnings, photo navigation and compact layout.');
  } finally {
    if(cdp&&ws?.readyState===WebSocket.OPEN){try{await cdp('Browser.close');}catch{}}
    if(ws)ws.close();
    if(child&&child.exitCode===null){await Promise.race([new Promise(r=>child.once('exit',r)),new Promise(r=>setTimeout(r,3000))]);if(child.exitCode===null)child.kill();}
    assert.ok(path.resolve(pageDir).startsWith(path.resolve(work)+path.sep));
    assert.ok(path.resolve(profileDir).startsWith(path.resolve(os.tmpdir())+path.sep));
    await fs.rm(pageDir,{recursive:true,force:true,maxRetries:8,retryDelay:250});
    await fs.rm(profileDir,{recursive:true,force:true,maxRetries:8,retryDelay:250});
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
