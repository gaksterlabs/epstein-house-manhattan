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
  assert.ok(/^(room-[a-z]+|floor[1-6])$/.test(study), 'Study is a room or detailed floor slug');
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
    html = html.replace('// PREVIEW_READY', 'window.__studyTest = {data,camera,controls,scene,root,renderer,wallGroup,objectGroup,openingGroup,cameraGroup,stairGroup,upperGroup,labelGroup,roofGroup,featureGroup,selectFeature,selectPhoto,viewPhoto,overview};');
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
    if(expectedScene.floor_label)assert.ok(await evaluate(`document.querySelector(".eyebrow").textContent.includes(${JSON.stringify(expectedScene.floor_label)})`),'Header names the correct floor');
    if(expectedScene.floor_navigation)assert.equal(await evaluate('document.querySelectorAll("#room-navigation a").length'),expectedScene.floor_navigation.length,'All floor and room links are present');
    const floorKey=expectedScene.room_id.split('-')[0].replace('F','floor');
    const buildingLink=await evaluate('document.querySelector("#preview-navigation [data-preview-id=building]")?.href');
    if(buildingLink)assert.equal(new URL(buildingLink).hash,`#floor=${floorKey}`,'Building link retains this floor');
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
    if(floorKey==='floor5'){
      const alignmentUrl=await evaluate('document.querySelector("#alignment image").getAttribute("href")');
      assert.ok(alignmentUrl.endsWith(expectedScene.trace_path),'F5 renders the captured alignment image');
    }
    assert.ok((await evaluate('document.querySelectorAll("#alignment [data-feature-id]").length'))>=expectedScene.annotation_objects.length);
    await click('#show-cameras');
    assert.equal(await evaluate('document.querySelectorAll("#alignment [data-photo-id]").length'),expectedScene.annotation_cameras.length);
    const objectId=await evaluate('__studyTest.data.objects.find(o=>o.photo_ids.length)?.id');
    if(objectId){
    await evaluate(`document.querySelector('[data-feature-id="${objectId}"]').focus()`);
    await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
    await cdp('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
    assert.ok(await evaluate('document.querySelector("#evidence-links button")!==null'),'Keyboard selection exposes photographic evidence');
    }
    const wallId=await evaluate('__studyTest.data.annotation_objects.find(o=>o.type==="wall"||o.type==="open_space")?.id');
    if(wallId){
      await evaluate(`document.querySelector('[data-feature-id="${wallId}"]').focus()`);
      await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
      await cdp('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
      assert.ok(await evaluate('document.querySelector("#selection-description").textContent.includes("footprint")'),'Wall selection exposes its saved annotation without requiring a furnishing role');
    }
    const valid=await evaluate('__studyTest.data.cameras.find(c=>!c.warnings.length)?.id');
    if(valid){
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
    }
    const invalid=await evaluate('__studyTest.data.cameras.find(c=>c.warnings.length)?.id');
    if(invalid){await evaluate(`__studyTest.selectPhoto(${JSON.stringify(invalid)})`);assert.equal(await evaluate('document.querySelector("#view-estimate").disabled'),true);assert.equal(await evaluate('document.querySelector("#photo-warning").hidden'),false);}
    const unplaced=expectedScene.photo_ids.find(id=>!expectedScene.cameras.some(c=>c.id===id));
    if(unplaced){await evaluate(`__studyTest.selectPhoto(${JSON.stringify(unplaced)})`);assert.equal(await evaluate('document.querySelector("#view-estimate").disabled'),true,'Unplaced photo remains available');}
    const detailCount=await evaluate('__studyTest.objectGroup.children.length');
    await click('#show-details');assert.equal(await evaluate('__studyTest.objectGroup.children.length'),expectedScene.objects.length);
    await click('#overview');
    if(expectedScene.spaces){
      assert.equal(await evaluate('__studyTest.labelGroup.children.length'),expectedScene.label_space_ids?.length||expectedScene.spaces.filter(s=>s.room_label).length,'Selected labelled rooms appear in 3D');
      await click('#show-room-labels');assert.equal(await evaluate('__studyTest.labelGroup.visible'),false);
      await click('#show-room-labels');
      const sample=expectedScene.spaces.find(s=>s.room_label&&expectedScene.floor_navigation.some(n=>n.id===`${expectedScene.room_id}-${s.room_label}`));
      await evaluate(`__studyTest.selectFeature(${JSON.stringify(sample.id)})`);
      assert.ok(await evaluate(`document.querySelector("#evidence-links a").getAttribute("href").includes("room-${sample.room_label.toLowerCase()}-reconstruction")`),'Room selection links to its larger preview');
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
      if(study==='room-d'){
        const orientation=await evaluate(`(()=>{
          const t=__studyTest,[x0,y0,x1,y1]=t.data.bounds_ft,ft=1/.3048;
          const [ox,,oz]=t.data.root_offset;
          t.controls.enableDamping=false;
          t.camera.position.set(x0-2*ft+ox,t.data.origin_z_ft+2.8*ft,-(y0+y1)/2+oz);
          t.controls.target.set(x1+ox,t.camera.position.y,t.camera.position.z);
          t.controls.update();t.camera.updateMatrixWorld(true);
          const projected=step=>{
            const p=step.vertices.slice(0,4).reduce((a,v)=>a.map((n,i)=>n+v[i]/4),[0,0,0]);
            return new THREE.Vector3(p[0]+ox,t.data.origin_z_ft+p[2]*ft,-p[1]+oz).project(t.camera).x;
          };
          return {first:projected(t.data.staircase.steps[0]),last:projected(t.data.staircase.steps.at(-1))};
        })()`);
        assert.ok(orientation.first<0&&orientation.last>0,'Facing the fireplace, the ascent starts left and finishes right');
        await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
        screenshot=await cdp('Page.captureScreenshot',{format:'png'});await fs.writeFile(path.join(output,`${study}-facing-fireplace.png`),Buffer.from(screenshot.data,'base64'));
      }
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
    for(const feature of [...(expectedScene.hanging_sculptures||[]),...(expectedScene.entry_stairs||[])]){
      // Sculptures and entry steps show with or without Cutaway.
      assert.equal(await evaluate(`(()=>{let found=false;__studyTest.featureGroup.traverse(o=>{found=found||o.userData.featureId===${JSON.stringify(feature.id)};});return found&&__studyTest.featureGroup.visible;})()`),true,feature.label);
      await evaluate(`__studyTest.selectFeature(${JSON.stringify(feature.id)})`);
      assert.equal(await evaluate('document.querySelector("#selection-name").textContent'),feature.label);
      assert.ok((await evaluate('document.querySelector("#selection-description").textContent')).startsWith(feature.status));
    }
    {
      // Arrow keys travel while the canvas has focus or the pointer is over the view.
      const pose='[...__studyTest.camera.position.toArray(),...__studyTest.controls.target.toArray()]';
      const press=async()=>{
        await evaluate('window.dispatchEvent(new KeyboardEvent("keydown",{key:"ArrowUp",bubbles:true,cancelable:true}))');
        await evaluate('new Promise(r=>{let n=4;const f=()=>--n<0?r():requestAnimationFrame(f);requestAnimationFrame(f);})');
        await evaluate('window.dispatchEvent(new KeyboardEvent("keyup",{key:"ArrowUp",bubbles:true}))');
      };
      await evaluate('document.activeElement.blur()');
      const idle=await evaluate(pose);await press();
      assert.deepEqual(await evaluate(pose),idle,'Arrow keys leave the view alone without focus or hover');
      await evaluate('document.querySelector("canvas").focus()');await press();
      const moved=await evaluate(pose),step=moved.map((v,i)=>v-idle[i]);
      assert.ok(Math.hypot(step[0],step[2])>.5&&Math.abs(step[1])<1e-6&&Math.hypot(step[0]-step[3],step[2]-step[5])<1e-6,'ArrowUp moves the focused view and its orbit point over the ground plane');
      await evaluate('document.activeElement.blur()');await click('#overview');
    }
    if(expectedScene.court_roofs){
      const roof=expectedScene.court_roofs[0];
      // Earlier steps leave Cutaway on in some studies; set it explicitly.
      const cut=await evaluate('document.querySelector("#cutaway").checked');if(cut)await click('#cutaway');
      assert.equal(await evaluate(`(()=>{const g=__studyTest.roofGroup,box=new THREE.Box3().setFromObject(g),ft=1/.3048,z=__studyTest.data.origin_z_ft;return g.visible&&g.children.length===${expectedScene.court_roofs.length}&&Math.abs(box.max.y-z-${roof.cap.apex_m}*ft)<.05&&Math.abs(box.min.y-z-${roof.wall_top_m}*ft)<.05;})()`),true,'Full walls show the court roof from the wall head to the apex');
      await evaluate(`__studyTest.selectFeature(${JSON.stringify(roof.id)})`);
      assert.equal(await evaluate('document.querySelector("#selection-name").textContent'),roof.label);
      assert.ok((await evaluate('document.querySelector("#selection-description").textContent')).startsWith(roof.status));
      await click('#cutaway');
      assert.equal(await evaluate('__studyTest.roofGroup.visible'),false,'Cutaway hides the court roof');
      if(!cut)await click('#cutaway');
    }
    await click('#cutaway');await click('#overview');
    await click('#tab-alignment');
    screenshot=await cdp('Page.captureScreenshot',{format:'png'});await fs.writeFile(path.join(output,`${study}-alignment.png`),Buffer.from(screenshot.data,'base64'));
    await click('#tab-room');
    await cdp('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
    await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    assert.ok(await evaluate('document.documentElement.scrollWidth<=390'),'Compact layout has no horizontal overflow');
    screenshot=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.writeFile(path.join(output,`${study}-compact.png`),Buffer.from(screenshot.data,'base64'));
    if(/^floor[123]$/.test(study)&&buildingLink){
      // Follow real exported anchors, then reload the selected building floor and return.
      await evaluate('document.querySelector("#preview-navigation [data-preview-id=building]").click()');
      const waitFor=async expression=>{for(let i=0;i<200;i++){try{if(await evaluate(expression))return;}catch(error){if(!/context.*destroyed|Cannot find context/i.test(error.message))throw error;}await new Promise(r=>setTimeout(r,100));}assert.fail('Navigation did not reach '+expression);};
      await waitFor(`document.querySelector('#floor-list .active')?.dataset.floor===${JSON.stringify(floorKey)}`);
      assert.equal(new URL(await evaluate('location.href')).hash,`#floor=${floorKey}`);
      await evaluate('window.__reloadPending=true');await cdp('Page.reload');
      await waitFor(`!window.__reloadPending&&document.querySelector('#floor-list .active')?.dataset.floor===${JSON.stringify(floorKey)}`);
      await evaluate('location.hash="floor=missing"');
      await waitFor('document.querySelector("#floor-list .active")?.dataset.floor==="all"');
      assert.equal(await evaluate('document.querySelector("#floor-preview-link").hidden'),true);
      await evaluate(`location.hash=${JSON.stringify('floor='+floorKey)}`);
      await waitFor(`document.querySelector('#floor-list .active')?.dataset.floor===${JSON.stringify(floorKey)}`);
      assert.equal(await evaluate('document.querySelector("#floor-preview-link").hidden'),false);
      await evaluate('document.querySelector("#floor-preview-link").click()');
      await waitFor(`document.querySelector('h1')?.textContent===${JSON.stringify(expectedScene.title)}`);
      assert.equal(await evaluate('document.querySelector("#preview-navigation [aria-current=page]").dataset.previewId'),floorKey);
    }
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
