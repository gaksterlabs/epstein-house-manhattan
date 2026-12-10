// Native Chromium input and a disposable database: never write owner annotations.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const {spawn} = require('node:child_process');

(async () => {
  const root = path.resolve(__dirname, '..'), temp = await fs.mkdtemp(path.join(os.tmpdir(), '9e71-coverings-'));
  const database = path.join(temp, 'annotations.sqlite3');
  let server, browser, ws, origin, closeBrowser; const serverEvents=[];
  async function startServer() {
    server = spawn(path.join(root, '.venv/Scripts/python.exe'), ['tools/rooms.py', 'review', '--port', '0', '--annotations-db', database, '--floor-coverings-dir', path.join(temp,'coverings'), '--room-names-file',path.join(temp,'room-names.json'),'--test-shutdown'], {cwd: root, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe']});
    origin = await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(Error('Review server startup timeout')), 60000); let output = '';
      server.stdout.on('data', chunk => { output += chunk; serverEvents.push(String(chunk)); const m = output.match(/http:\/\/127\.0\.0\.1:\d+/); if (m) { clearTimeout(timer); resolve(m[0]); } });
      server.stderr.on('data', chunk => { output += chunk; serverEvents.push(String(chunk)); });
      server.on('error', reject); server.on('exit', code => { if (code) { clearTimeout(timer); reject(Error(output)); } });
    });
  }
  async function stopServer() {
    if (!server) return;
    const target = server; server = null;
    const state = await (await fetch(origin + '/api/state')).json();
    const response = await fetch(origin + '/api/test/shutdown', {method:'POST',headers:{'Content-Type':'application/json','Origin':origin,'X-Review-Token':state.token},body:'{}'});
    assert.equal(response.status,200,'isolated server accepted graceful shutdown');
    target.stdout.destroy(); target.stderr.destroy(); target.unref();
  }
  try {
    await startServer();
    const candidates = [process.env.CHROME_PATH, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean);
    let executable;
    for (const p of candidates) { try { await fs.access(p); executable = p; break; } catch {} }
    assert.ok(executable, 'Chrome/Edge available');
    const profile = path.join(temp, 'profile');
    browser = spawn(executable, ['--headless=new', '--no-sandbox', '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--disable-extensions', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], {windowsHide: true, stdio: 'ignore'});
    let port;
    for (let i = 0; i < 300; i++) { try { port = +(await fs.readFile(path.join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; break; } catch { await new Promise(r => setTimeout(r, 100)); } }
    assert.ok(port);
    const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    ws = new WebSocket(pages.find(p => p.type === 'page').webSocketDebuggerUrl);
    await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
    let next = 1; const pending = new Map(), errors = [];
    ws.onmessage = event => { const m = JSON.parse(event.data); if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text); const task = pending.get(m.id); if (task) { pending.delete(m.id); clearTimeout(task.timer); m.error ? task.reject(Error(JSON.stringify(m.error))) : task.resolve(m.result); } };
    const cdp = (method, params = {}) => new Promise((resolve, reject) => { const id = next++, timer = setTimeout(() => { pending.delete(id); reject(Error(method + ' timeout')); }, 20000); pending.set(id, {resolve, reject, timer}); ws.send(JSON.stringify({id, method, params})); });
    closeBrowser = () => cdp('Browser.close');
    const evaluate = async expression => { const r = await cdp('Runtime.evaluate', {expression, returnByValue: true, awaitPromise: true}); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
    const until = async (expression, label) => { for (let i = 0; i < 200; i++) { if (await evaluate(expression)) return; await new Promise(r => setTimeout(r, 100)); } throw Error(label + ': ' + await evaluate('document.querySelector("#annotation-status")?.textContent') + ' ' + errors.join('; ')); };
    const navigate = async params => { const previous = await evaluate('performance.timeOrigin'); await cdp(params ? 'Page.navigate' : 'Page.reload', params || {}); await until(`performance.timeOrigin!==${previous}&&document.readyState==="complete"`, 'new document loaded'); };
    const mouse = (type, point, extra = {}) => cdp('Input.dispatchMouseEvent', {type, ...point, ...extra});
    const clickAt = async point => { await mouse('mouseMoved', point); await mouse('mousePressed', point, {button: 'left', buttons: 1, clickCount: 1}); await mouse('mouseReleased', point, {button: 'left', buttons: 0, clickCount: 1}); };
    const click = async selector => {
      const point = await evaluate(`(()=>{const el=document.querySelector(${JSON.stringify(selector)});if(!el)throw Error('Missing ${selector}');el.scrollIntoView({block:'center'});const r=el.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()`);
      await clickAt(point);
    };
    const planPoint = async (x, y) => evaluate(`(()=>{document.querySelector('#viewport').scrollIntoView({block:'center'});const p=new DOMPoint(${x},${y}).matrixTransform(document.querySelector('#plan').getScreenCTM());return {x:p.x,y:p.y};})()`);
    const key = async (name, shift = false, text, modifiers = 0) => { for (const type of ['keyDown', 'keyUp']) await cdp('Input.dispatchKeyEvent', {type, key: name, modifiers: modifiers | (shift ? 8 : 0), ...({Enter:13,Escape:27}[name] ? {windowsVirtualKeyCode: {Enter:13,Escape:27}[name]} : modifiers && /^[a-z]$/i.test(name) ? {windowsVirtualKeyCode:name.toUpperCase().charCodeAt(0)} : {}), ...(type === 'keyDown' && text ? {text} : {})}); };
    const selectValue = (selector, value) => evaluate(`document.querySelector(${JSON.stringify(selector)}).value=${JSON.stringify(value)};document.querySelector(${JSON.stringify(selector)}).dispatchEvent(new Event('change'))`);
    const snapshot = async () => (await fetch(origin + '/api/editor')).json();
    const apiPost = async (route, body) => { const state = await (await fetch(origin + '/api/state')).json(); const response = await fetch(origin + route, {method: 'POST', headers: {'Content-Type': 'application/json', 'Origin': origin, 'X-Review-Token': state.token}, body: JSON.stringify(body)}); const value = await response.json(); assert.equal(response.status, 200, JSON.stringify(value)); return value; };

    await cdp('Runtime.enable'); await cdp('Page.enable');
    await cdp('Browser.grantPermissions', {origin, permissions: ['clipboardReadWrite', 'clipboardSanitizedWrite']});
    await cdp('Emulation.setDeviceMetricsOverride', {width:1540,height:1150,deviceScaleFactor:1,mobile:false});
    await navigate( {url:origin});
    await cdp('Emulation.setFocusEmulationEnabled', {enabled:true});
    await until('typeof floorCoverings!=="undefined"&&floorCoverings.initialized&&document.querySelector("#floor-image").dataset.loadedFloor==="floor1"', 'floor covering editor ready');
    const saved = async () => (await fetch(origin + '/api/floor-coverings')).json();
    const settled = () => until('!floorCoverings.importing&&[...floorCoverings.drafts.values()].every(d=>!coveringDirty(d)&&!d.saving)', 'coverings committed');
    const input = (id, value) => evaluate(`(()=>{const el=document.getElementById(${JSON.stringify(id)});el.value=${JSON.stringify(String(value))};el.dispatchEvent(new Event('input'));})()`);
    await evaluate('selectSpace("F1-A-01");document.querySelector("#covering-controls").open=true');
    assert.equal(await evaluate('coveringTarget().entity_id'), 'F1-A-01');
    assert.deepEqual((await saved()).assignments, {}, 'old projects load without migration');
    // Generate an artificial two-colour crop, then use the OS clipboard and native Ctrl+V.
    let imageData = await evaluate(`(async()=>{
      const c=document.createElement('canvas');c.width=32;c.height=16;const ctx=c.getContext('2d');
      ctx.fillStyle='#b44c29';ctx.fillRect(0,0,16,16);ctx.fillStyle='#edc276';ctx.fillRect(16,0,16,16);
      const blob=await new Promise(resolve=>c.toBlob(resolve,'image/png'));
      await navigator.clipboard.write([new ClipboardItem({'image/png':blob})]);return c.toDataURL().split(',')[1];
    })()`);
    await evaluate('document.querySelector("#plan").focus()'); await key('v',false,undefined,2);
    await until('document.querySelectorAll("#floor-coverings-layer g image").length===1', 'native clipboard image stretches immediately'); await settled();
    const initial = await saved(), assetId = Object.keys(initial.assets)[0];
    // Windows may encode clipboard PNG bytes differently from canvas.toDataURL().
    imageData = Buffer.from(await (await fetch(origin + '/api/floor-coverings/assets/' + path.basename(initial.assets[assetId].path))).arrayBuffer()).toString('base64');
    assert.equal(initial.assignments['floor1/F1-A-01'].asset_id, assetId);
    assert.equal(initial.assignments['floor1/F1-A-01'].settings.image_fit,'stretch','new rooms default to Stretch');
    await selectValue('#covering-image_fit','tile');await settled();
    assert.equal(await evaluate('document.querySelector("#covering-preview").hidden'),false);
    assert.equal(await evaluate('getComputedStyle(document.querySelector("#floor-coverings-layer")).pointerEvents'),'none');
    assert.equal(await evaluate('document.querySelector("#floor-coverings-layer pattern").getAttribute("patternUnits")'),'userSpaceOnUse');
    assert.equal(await evaluate('document.querySelector("#floor-coverings-layer path").getAttribute("d")===pathData(entity.geometry_px)'),true,'rendered path uses the unchanged room boundary');
    await evaluate('delete floorCoverings.records["floor1/F1-A-01"].settings.image_fit;floorCoverings.drafts.delete("floor1/F1-A-01");syncCoveringControls();renderFloorCoverings()');
    assert.equal(await evaluate('document.querySelector("#covering-image_fit").value'),'tile','legacy settings default to tiling');
    assert.equal(await evaluate('coveringDirty(coveringDraft())'),false,'loading legacy settings does not create a draft change');
    assert.deepEqual(await evaluate('[...document.querySelector("#plan-content").children].map(e=>e.id)'),['floor-image','floor-coverings-layer','plan-orientation-layer','overlays','room-labels-layer','vertices','annotation-layer','remaining-photos-layer','flooring-area-handles','boundary-draft-layer','markups-layer'],'textures stay below all existing overlays in the rotated content layer');
    const stablePattern = await evaluate('document.querySelector("#floor-coverings-layer").innerHTML');
    await evaluate('zoom(.6);box[0]+=75;box[1]-=40;setBox()');
    assert.equal(await evaluate('document.querySelector("#floor-coverings-layer").innerHTML'),stablePattern,'zoom and pan only change the plan viewBox');
    await evaluate('fit()');
    for (const [id,value] of [['covering-tile_scale',.5],['covering-rotation_deg',25],['covering-offset_x_px',-12],['covering-offset_y_px',17],['covering-opacity',.45]]) await input(id,value);
    await input('covering-efta_id','EFTA00000882-000');await input('covering-source_filename','original-floor-photo.png');
    await input('covering-notes','Approximate flooring orientation');await input('covering-confidence','probable'); await settled();
    const configured = (await saved()).assignments['floor1/F1-A-01'];
    assert.deepEqual(configured.settings,{image_fit:'tile',tile_scale:.5,rotation_deg:25,opacity:.45,offset_x_px:-12,offset_y_px:17});
    assert.equal(configured.provenance.confidence,'probable');
    assert.equal(await evaluate('document.querySelector("#floor-coverings-layer pattern").getAttribute("patternTransform")'),'translate(-12 17) rotate(25)');
    await evaluate('document.querySelector("#plan").focus()');await key('t');
    assert.equal(await evaluate('getComputedStyle(document.querySelector("#floor-coverings-layer")).display'),'none');
    assert.equal(await evaluate('document.querySelector("#show-furnishings").checked'),true,'layer toggle keeps objects visible');
    await key('t'); await input('floor-coverings-opacity',0);
    assert.equal(await evaluate('document.querySelector("#floor-coverings-layer").style.opacity'),'0');
    await input('floor-coverings-opacity',.65);
    // An image paste while typing remains native input and leaves the assignment alone.
    await evaluate('document.querySelector("#covering-controls details").open=true');
    const revision = configured.revision;
    await evaluate('document.querySelector("#covering-notes").focus()');await key('v',false,undefined,2);
    await settled();assert.equal((await saved()).assignments['floor1/F1-A-01'].revision,revision,'image clipboard does not overwrite a texture from a text field');
    await evaluate('navigator.clipboard.writeText(" pasted source note")');await key('v',false,undefined,2);
    await until('document.querySelector("#covering-notes").value.includes("pasted source note")','text paste behaves normally');await settled();
    assert.equal(await evaluate('annotationEditor.mode'),'select','typing/paste does not activate tools');
    // Rasterize a single stretched sample across non-square, offset bounds. The same
    // clipping checks apply to rooms and areas, including holes/disconnected parts.
    const stretchPixels = () => evaluate(`(async()=>{
      const entities=floor.entities,draft=coveringDraft(),old=structuredClone(draft.data),target=coveringTarget();
      const base=coveringDraft(target,''),baseAsset=base.data.asset_id;
      const geometry={type:'MultiPolygon',coordinates:[[[[10,20],[110,20],[110,50],[80,50],[80,120],[10,120],[10,20]],[[20,60],[40,60],[40,80],[20,80],[20,60]]],[[[130,20],[160,20],[160,50],[130,50],[130,20]]]]};
      try {
        if(draft.data.area_id){base.data.asset_id=null;draft.data.rect_px={x:0,y:10,width:100,height:100};}
        draft.data.settings={...COVERING_DEFAULTS,image_fit:'stretch'};
        floor.entities=[{...target,geometry_px:geometry}];renderFloorCoverings();
        const svg=document.createElementNS(NS,'svg');svg.setAttribute('xmlns',NS);svg.setAttribute('width','180');svg.setAttribute('height','140');
        const layer=document.querySelector('#floor-coverings-layer').cloneNode(true);layer.style.opacity='1';
        for(const image of layer.querySelectorAll('image')){const blob=await(await fetch(image.getAttribute('href'))).blob();const data=await new Promise(resolve=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.readAsDataURL(blob);});image.setAttribute('href',data);}
        svg.append(layer);const img=new Image();await new Promise((resolve,reject)=>{img.onload=resolve;img.onerror=reject;img.src='data:image/svg+xml;base64,'+btoa(new XMLSerializer().serializeToString(svg));});
        const canvas=document.createElement('canvas');canvas.width=180;canvas.height=140;const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0);const at=(x,y)=>[...ctx.getImageData(x,y,1,1).data];
        return {left:at(16,26),across:at(46,26),right:at(75,26),far:at(105,26),hole:at(30,70),notch:at(100,110),component:at(135,25),outside:at(165,25),bottom:at(16,105),patterns:layer.querySelectorAll('pattern').length};
      } finally {floor.entities=entities;draft.data=old;base.data.asset_id=baseAsset;renderFloorCoverings();}
    })()`);
    await selectValue('#covering-image_fit','stretch');await settled();
    assert.equal((await saved()).assignments['floor1/F1-A-01'].settings.image_fit,'stretch');
    await navigate();await until('typeof floorCoverings!=="undefined"&&floorCoverings.initialized&&document.querySelector("#floor-image").dataset.loadedFloor==="floor1"','stretched room reloads');
    await evaluate('selectSpace("F1-A-01");document.querySelector("#covering-controls").open=true');
    assert.equal(await evaluate('document.querySelector("#covering-image_fit").value'),'stretch','room fit survives page reload');
    assert.equal(await evaluate('document.querySelector("#covering-tile_scale").disabled'),true);
    assert.equal(await evaluate('document.querySelector("#floor-coverings-layer image").getAttribute("preserveAspectRatio")'),'none');
    assert.equal(await evaluate('document.querySelector("#floor-coverings-layer image").getAttribute("transform").startsWith("translate(-12 17) rotate(25 ")'),true,'stretch retains offsets and rotates about its centre');
    const stretchMarkup=await evaluate('document.querySelector("#floor-coverings-layer").innerHTML');
    await evaluate('zoom(.7);box[0]+=30;setBox()');
    assert.equal(await evaluate('document.querySelector("#floor-coverings-layer").innerHTML'),stretchMarkup,'stretch stays anchored through zoom/pan');await evaluate('fit()');
    const stretchedRoom=await stretchPixels();
    assert.deepEqual(stretchedRoom.left,[180,76,41,255]);assert.deepEqual(stretchedRoom.across,stretchedRoom.left,'one image spans the bounds without repetition');
    assert.deepEqual(stretchedRoom.far,[237,194,118,255]);assert.deepEqual(stretchedRoom.component,stretchedRoom.far,'disconnected parts share the room-wide image');
    assert.deepEqual(stretchedRoom.bottom,stretchedRoom.left,'stretch fills the height independently of source aspect ratio');
    for(const name of ['hole','notch','outside'])assert.equal(stretchedRoom[name][3],0,'stretch clips '+name);
    assert.equal(stretchedRoom.patterns,0);
    await selectValue('#covering-image_fit','tile');await settled();
    assert.equal(await evaluate('document.querySelector("#covering-tile_scale").disabled'),false);
    assert.equal((await saved()).assignments['floor1/F1-A-01'].settings.tile_scale,.5,'switching fit retains tile settings');
    // A flooring area is a separate rectangle clipped to its parent room.
    const beforeArea=await saved(), roomGeometry=await evaluate('JSON.stringify(entity.geometry_px)');
    await click('#covering-draw-area');
    const cornerA=await planPoint(830,1720),cornerB=await planPoint(1000,1850);
    await mouse('mousePressed',cornerA,{button:'left',buttons:1,clickCount:1});await mouse('mouseMoved',cornerB,{button:'left',buttons:1});await mouse('mouseReleased',cornerB,{button:'left',buttons:0,clickCount:1});
    const areaId=await evaluate('floorCoverings.selectedArea');assert.match(areaId,/^AREA-[A-F0-9]{32}$/);
    await settled();assert.equal((await saved()).areas[areaId].asset_id,null,'an area can be drawn before its image is supplied');
    await input('covering-area-label','Toilet tiles');
    await selectValue('#covering-reuse',assetId);await settled();
    assert.equal((await saved()).areas[areaId].settings.image_fit,'stretch','new flooring areas default to Stretch');
    await selectValue('#covering-image_fit','tile');await settled();
    assert.equal(await evaluate('document.querySelectorAll("#floor-coverings-layer rect[data-area-id]").length'),1);
    assert.equal(await evaluate('document.querySelector("#floor-coverings-layer rect[data-area-id]").hasAttribute("clip-path")'),true);
    await evaluate(`(async()=>{const blob=await (await fetch(coveringAssetUrl(floorCoverings.assets[coveringDraft().data.asset_id]))).blob();await navigator.clipboard.write([new ClipboardItem({'image/png':blob})]);})()`);
    await evaluate('document.querySelector("#plan").focus()');await key('v',false,undefined,2);await settled();
    assert.equal((await saved()).areas[areaId].asset_id,assetId,'native paste targets the selected area');
    assert.deepEqual((await saved()).assignments,beforeArea.assignments,'creating/assigning a patch preserves the base room coverings');
    const beforeMove=await evaluate('structuredClone(coveringDraft().data.rect_px)');
    const midA=await planPoint(beforeMove.x+60,beforeMove.y+50),midB=await planPoint(beforeMove.x+80,beforeMove.y+60);
    await mouse('mousePressed',midA,{button:'left',buttons:1,clickCount:1});await mouse('mouseMoved',midB,{button:'left',buttons:1});await mouse('mouseReleased',midB,{button:'left',buttons:0,clickCount:1});await settled();
    assert.ok(Math.abs((await saved()).areas[areaId].rect_px.x-beforeMove.x-20)<.1,'native dragging moves the area in plan coordinates');
    const handlePoint=await evaluate(`(()=>{const h=document.querySelector('[data-flooring-corner="2"]');const q=new DOMPoint(+h.getAttribute('x')+(+h.getAttribute('width'))/2,+h.getAttribute('y')+(+h.getAttribute('height'))/2).matrixTransform(h.getScreenCTM());return {x:q.x,y:q.y};})()`);
    await mouse('mousePressed',handlePoint,{button:'left',buttons:1,clickCount:1});await mouse('mouseMoved',{x:handlePoint.x+10,y:handlePoint.y+8},{button:'left',buttons:1});await mouse('mouseReleased',{x:handlePoint.x+10,y:handlePoint.y+8},{button:'left',buttons:0,clickCount:1});await settled();
    assert.ok((await saved()).areas[areaId].rect_px.width>beforeMove.width,'corner handles resize the flooring rectangle');
    await input('covering-rotation_deg',30);await input('covering-opacity',.8);await input('covering-notes','Tiled toilet section');await settled();
    assert.equal((await saved()).areas[areaId].settings.rotation_deg,30);
    assert.equal((await saved()).areas[areaId].provenance.notes,'Tiled toilet section');
    assert.equal(await evaluate('JSON.stringify(entity.geometry_px)'),roomGeometry,'flooring gestures never change room geometry');
    const areaRaster=await evaluate(`(async()=>{
      const entities=floor.entities,draft=coveringDraft(),old=structuredClone(draft.data),target=coveringTarget();
      draft.data.rect_px={x:-10,y:-10,width:90,height:90};draft.data.settings={...COVERING_DEFAULTS,image_fit:'tile'};
      floor.entities=[{...target,geometry_px:{type:'Polygon',coordinates:[[[0,0],[100,0],[100,100],[0,100],[0,0]],[[10,40],[30,40],[30,60],[10,60],[10,40]]]}}];renderFloorCoverings();
      const svg=document.createElementNS(NS,'svg');svg.setAttribute('xmlns',NS);svg.setAttribute('width','120');svg.setAttribute('height','110');
      const layer=document.querySelector('#floor-coverings-layer').cloneNode(true);layer.style.opacity='1';
      for(const img of layer.querySelectorAll('image')){const blob=await(await fetch(img.getAttribute('href'))).blob();const data=await new Promise(resolve=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.readAsDataURL(blob);});img.setAttribute('href',data);}
      svg.append(layer);const img=new Image();await new Promise((resolve,reject)=>{img.onload=resolve;img.onerror=reject;img.src='data:image/svg+xml;base64,'+btoa(new XMLSerializer().serializeToString(svg));});
      const c=document.createElement('canvas');c.width=120;c.height=110;const ctx=c.getContext('2d');ctx.drawImage(img,0,0);const at=(x,y)=>[...ctx.getImageData(x,y,1,1).data];
      const result={patch:at(4,4),base:at(90,5),hole:at(20,50),outside:at(110,5)};
      floor.entities=entities;draft.data=old;renderFloorCoverings();return result;
    })()`);
    assert.deepEqual(areaRaster.patch,[180,76,41,255],'patch repeats its own pattern above the base');
    assert.ok(areaRaster.base[3]>100&&areaRaster.base[3]<130,'base room opacity remains visible beyond the patch');
    assert.equal(areaRaster.hole[3],0,'room holes clip both base and patch');assert.equal(areaRaster.outside[3],0,'patch cannot spill beyond parent geometry');
    await selectValue('#covering-image_fit','stretch');await settled();
    const stretchedArea=await stretchPixels();
    assert.deepEqual(stretchedArea.left,[180,76,41,255]);assert.deepEqual(stretchedArea.across,stretchedArea.left);
    assert.deepEqual(stretchedArea.right,[237,194,118,255],'area stretches across its own rectangle');
    assert.deepEqual(stretchedArea.bottom,stretchedArea.left);
    for(const name of ['far','hole','notch','component','outside'])assert.equal(stretchedArea[name][3],0,'area clips '+name);
    assert.equal(stretchedArea.patterns,0);
    await evaluate('document.querySelector("#plan").focus()');await key('Escape');
    assert.equal(await evaluate('floorCoverings.mode'),'','Escape exits flooring editing');
    assert.equal(await evaluate('document.querySelector("#flooring-area-handles").children.length'),0,'edit handles are absent during normal annotation work');
    await stopServer();await startServer();await navigate({url:origin});
    await until('typeof floorCoverings!=="undefined"&&floorCoverings.initialized&&document.querySelector("#floor-image").dataset.loadedFloor==="floor1"','areas survive restart');
    await evaluate('selectSpace("F1-A-01");document.querySelector("#covering-controls").open=true');
    await selectValue('#covering-area',areaId);
    assert.equal(await evaluate('document.querySelector("#covering-area-label").value'),'Toilet tiles');
    assert.equal(await evaluate('coveringDraft().data.settings.rotation_deg'),30);
    assert.equal(await evaluate('document.querySelector("#covering-image_fit").value'),'stretch','stretch survives server restart');
    assert.equal((await saved()).areas[areaId].settings.image_fit,'stretch');
    await click('#covering-delete-area');await settled();
    assert.equal((await saved()).areas[areaId].deleted,true);
    assert.deepEqual((await saved()).assignments,beforeArea.assignments,'deleting a patch preserves room flooring');
    await click('#covering-draw-area');await evaluate('document.querySelector("#plan").focus()');await key('Escape');
    assert.equal(await evaluate('floorCoverings.gesture'),null,'Escape cancels area drawing');
    // Upload exactly the same original bytes to a second physical room; reuse one managed asset.
    const file = path.join(temp,'floor-sample.png');await fs.writeFile(file,Buffer.from(imageData,'base64'));
    await evaluate('selectSpace("F1-B-01")');
    const {root:dom} = await cdp('DOM.getDocument');
    const {nodeId} = await cdp('DOM.querySelector',{nodeId:dom.nodeId,selector:'#covering-file'});
    await cdp('DOM.setFileInputFiles',{nodeId,files:[file]});await until('coveringDraft().data.asset_id!==null','file upload assigned');await settled();
    assert.equal((await saved()).assignments['floor1/F1-B-01'].settings.image_fit,'stretch');
    await selectValue('#covering-image_fit','tile');await settled();
    assert.equal(Object.keys((await saved()).assets).length,1,'identical uploaded bytes are deduplicated');
    assert.equal((await saved()).assignments['floor1/F1-B-01'].asset_id,assetId);
    // Existing room paths remain selectable through the texture layer.
    await evaluate('annotationEditor.mode="pan";syncAnnotationUI()');
    await evaluate('document.querySelector("#viewport").scrollIntoView({block:"center"})');
    const inside = await evaluate(`(()=>{const p=document.querySelector('#overlays path[data-id="F1-A-01"]'),b=p.getBBox();for(let y=b.y+5;y<b.y+b.height;y+=10)for(let x=b.x+5;x<b.x+b.width;x+=10){if(p.isPointInFill(new DOMPoint(x,y))){const q=new DOMPoint(x,y).matrixTransform(p.getScreenCTM());if(q.y>0&&q.y<innerHeight)return {x:q.x,y:q.y};}}throw Error('No visible room point');})()`);
    await clickAt(inside);assert.equal(await evaluate('entity.entity_id'),'F1-A-01','native click selects the room through its texture');
    await evaluate('document.querySelector("#plan").focus()');await key('8');
    const a=await planPoint(750,900),b=await planPoint(850,960);
    await mouse('mousePressed',a,{button:'left',buttons:1,clickCount:1});await mouse('mouseMoved',b,{button:'left',buttons:1});await mouse('mouseReleased',b,{button:'left',buttons:0,clickCount:1});
    const objectId=await evaluate('annotationEditor.objectId');assert.ok(objectId);
    await click('#annotation-save');await until('!annotationDirty(activeAnnotation())','object above texture saved');
    const points=await evaluate('activeAnnotation().data.points_px');
    await evaluate('document.querySelector("#plan").focus()');await key('ArrowRight');
    assert.notDeepEqual(await evaluate('activeAnnotation().data.points_px'),points,'existing object remains keyboard editable');
    await click('#annotation-save');await until('!annotationDirty(activeAnnotation())','edited object saved');
    // Native SVG rasterization proves repetition and even-odd clipping for irregular rooms,
    // holes and disconnected components without altering any authored geometry.
    const pixels = await evaluate(`(async()=>{
      const previous=floor.entities,target=coveringTarget();
      const draft=coveringDraft();const settings=structuredClone(draft.data.settings);draft.data.settings={...COVERING_DEFAULTS,image_fit:'tile'};
      const geometry={type:'MultiPolygon',coordinates:[[[[0,0],[100,0],[100,30],[70,30],[70,100],[0,100],[0,0]],[[10,40],[30,40],[30,60],[10,60],[10,40]]],[[[120,0],[150,0],[150,30],[120,30],[120,0]]]]};
      floor.entities=[{...target,geometry_px:geometry}];renderFloorCoverings();
      const svg=document.createElementNS(NS,'svg');svg.setAttribute('xmlns',NS);svg.setAttribute('width','160');svg.setAttribute('height','110');
      const layer=document.querySelector('#floor-coverings-layer').cloneNode(true);layer.style.opacity='1';
      for(const image of layer.querySelectorAll('image')){const blob=await (await fetch(image.getAttribute('href'))).blob();const data=await new Promise(resolve=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.readAsDataURL(blob);});image.setAttribute('href',data);}
      svg.append(layer);const img=new Image();await new Promise((resolve,reject)=>{img.onload=resolve;img.onerror=reject;img.src='data:image/svg+xml;base64,'+btoa(new XMLSerializer().serializeToString(svg));});
      const canvas=document.createElement('canvas');canvas.width=160;canvas.height=110;const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0);
      const at=(x,y)=>[...ctx.getImageData(x,y,1,1).data];const result={red:at(4,4),gold:at(20,4),repeat:at(36,4),hole:at(20,50),outside:at(90,90),component:at(125,5)};
      floor.entities=previous;draft.data.settings=settings;renderFloorCoverings();return result;
    })()`);
    assert.deepEqual(pixels.red,[180,76,41,255]);assert.deepEqual(pixels.gold,[237,194,118,255]);assert.deepEqual(pixels.repeat,pixels.red,'pattern repeats rather than stretching');
    assert.equal(pixels.hole[3],0,'hole is not textured');assert.equal(pixels.outside[3],0,'irregular boundary clips the texture');assert.equal(pixels.component[3],255,'disconnected component is textured');
    // Drop into another room and reuse an existing asset on another floor.
    await evaluate(`(()=>{selectSpace('F1-C-01');const bytes=Uint8Array.from(atob(${JSON.stringify(imageData)}),c=>c.charCodeAt(0));const data=new DataTransfer();data.items.add(new File([bytes],'drop.png',{type:'image/png'}));document.querySelector('#covering-drop').dispatchEvent(new DragEvent('drop',{dataTransfer:data,bubbles:true,cancelable:true}));})()`);await settled();
    assert.equal((await saved()).assignments['floor1/F1-C-01'].asset_id,assetId);
    await selectValue('#covering-image_fit','tile');await settled();
    const aRevision=(await saved()).assignments['floor1/F1-A-01'].revision;
    await evaluate(`(()=>{window.originalImportPost=post;post=async(route,body)=>{if(route==='/api/floor-coverings/import')await new Promise(r=>setTimeout(r,400));return originalImportPost(route,body);};const bytes=Uint8Array.from(atob(${JSON.stringify(imageData)}),c=>c.charCodeAt(0));void importFloorCovering(new File([bytes],'replacement.png',{type:'image/png'}));selectSpace('F1-A-01');})()`);
    await settled();await evaluate('post=originalImportPost');
    assert.equal((await saved()).assignments['floor1/F1-A-01'].revision,aRevision,'room changes during import do not redirect replacement');
    assert.equal((await saved()).assignments['floor1/F1-C-01'].asset_id,assetId,'replacement stays with its captured room');
    await selectValue('#floor','floor2');await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor2"','floor 2 loaded');
    await evaluate('selectSpace("F2-J-01")');await selectValue('#covering-reuse',assetId);await settled();
    assert.equal((await saved()).assignments['floor2/F2-J-01'].asset_id,assetId);
    // Failed saves keep visible drafts; edits made in flight are serialized.
    await input('covering-offset_x_px',10);
    await evaluate(`(()=>{window.realCoveringPost=post;post=async(route,body)=>{if(route==='/api/floor-coverings/save')throw Error('Synthetic save failure');return realCoveringPost(route,body);};})()`);
    await until('coveringDraft().error.includes("Synthetic save failure")','failed save reported');
    assert.equal(await evaluate('coveringDirty(coveringDraft())'),true);
    await evaluate('post=realCoveringPost');await click('#covering-save');await settled();
    await evaluate(`(()=>{post=async(route,body)=>{if(route==='/api/floor-coverings/save')await new Promise(r=>setTimeout(r,300));return realCoveringPost(route,body);};})()`);
    await input('covering-offset_x_px',11);await evaluate('void saveFloorCovering()');
    await input('covering-offset_x_px',12);await settled();
    assert.equal((await saved()).assignments['floor2/F2-J-01'].settings.offset_x_px,12,'newer in-flight settings survive and commit');
    await evaluate('post=realCoveringPost');
    const remote = (await saved()).assignments['floor2/F2-J-01'];
    await apiPost('/api/floor-coverings/save',{floor_key:'floor2',space_id:'F2-J-01',frame_sha256:remote.frame.trace_sha256,asset_id:assetId,settings:{...remote.settings,rotation_deg:90},provenance:remote.provenance,expected_revision:remote.revision});
    await input('covering-offset_x_px',25);await until('coveringDraft().error.includes("another tab")','conflicting tab detected');
    assert.equal(await evaluate('coveringDraft().data.settings.offset_x_px'),25,'conflicting draft kept');
    await evaluate(`(()=>{window.originalCoveringFetch=fetch;fetch=async(...args)=>{if(args[0]==='/api/floor-coverings')await new Promise(r=>setTimeout(r,500));return originalCoveringFetch(...args);};})()`);
    await input('covering-offset_x_px',26);await click('#covering-reload');
    assert.equal(await evaluate('document.querySelector("#covering-offset_x_px").disabled'),true,'reload blocks new edits and cancels a pending autosave');
    await until('coveringDraft().data.settings.rotation_deg===90&&!coveringDirty(coveringDraft())','reload deliberately restores saved assignment');
    await evaluate('fetch=originalCoveringFetch');
    await selectValue('#covering-image_fit','tile');await settled();
    await click('#covering-reset');await settled();assert.deepEqual((await saved()).assignments['floor2/F2-J-01'].settings,{image_fit:'stretch',tile_scale:1,rotation_deg:0,opacity:1,offset_x_px:0,offset_y_px:0});
    await click('#covering-remove');await settled();assert.equal((await saved()).assignments['floor2/F2-J-01'].asset_id,null);
    assert.ok((await snapshot()).furnishings.find(r=>r.annotation_id===objectId),'covering operations leave saved objects intact');
    const previews=path.join(root,'.asset-work/browser-previews');await fs.mkdir(previews,{recursive:true});
    await selectValue('#floor','floor1');await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor1"','floor 1 restored');
    await evaluate('selectSpace("F1-A-01");document.querySelector("#covering-controls").open=true;document.querySelector("#covering-controls").scrollIntoView({block:"end"})');
    await fs.writeFile(path.join(previews,'floor-coverings-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await cdp('Emulation.setDeviceMetricsOverride',{width:430,height:1000,deviceScaleFactor:1,mobile:true});
    assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth+1'),true,'floor-covering controls fit narrow screens');
    await fs.writeFile(path.join(previews,'floor-coverings-compact.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    const durable=await saved();await stopServer();await startServer();assert.deepEqual(await saved(),durable,'original assets and room settings survive a server restart');
    await navigate({url:origin});await until('typeof floorCoverings!=="undefined"&&floorCoverings.initialized&&document.querySelector("#floor-image").dataset.loadedFloor==="floor1"','restart loaded');
    await evaluate('selectSpace("F1-A-01")');assert.equal(await evaluate('coveringDraft().data.settings.rotation_deg'),25,'saved controls restored');
    assert.equal(await evaluate('document.querySelectorAll("#floor-coverings-layer path").length'),3);
    await evaluate(`(()=>{const key=coveringKey(floor.key,entity.entity_id);floorCoverings.records[key].frame.trace_sha256='0'.repeat(64);floorCoverings.drafts.delete(key);syncCoveringControls();renderFloorCoverings();})()`);
    assert.equal(await evaluate('document.querySelectorAll("#floor-coverings-layer path").length'),2,'stale source frames stay hidden');
    assert.match(await evaluate('document.querySelector("#covering-status").textContent'),/Reference image changed/);
    await selectValue('#covering-reuse',assetId);await settled();
    assert.equal(await evaluate('coveringDraft().data.frame_sha256===floor.trace_sha256'),true,'explicit replacement/reuse adopts the reviewed current frame');
    assert.equal(await evaluate('document.querySelectorAll("#floor-coverings-layer path").length'),3);
    const asset=durable.assets[assetId];assert.equal((await fs.readFile(path.join(temp,'coverings/images',path.basename(asset.path)))).toString('base64'),imageData,'managed original bytes are preserved');
    await evaluate(`(async()=>{const original=fetch;fetch=async(...args)=>{const response=await original(...args);if(args[0]!=='/api/state')return response;const old=await response.json();delete old.floor_coverings;return new Response(JSON.stringify(old),{status:200});};try{await load().catch(error=>message(error.message));}finally{fetch=original;}})()`);
    assert.match(await evaluate('document.querySelector("#status").textContent'),/server and page versions do not match/,'old server data produces an actionable startup error');
    await evaluate(`(async()=>{const original=initializeFloorCoverings;initializeFloorCoverings=undefined;try{await load().catch(error=>message(error.message));}finally{initializeFloorCoverings=original;}})()`);
    assert.match(await evaluate('document.querySelector("#status").textContent'),/Stop all review servers/,'missing script explains how to recover');
    assert.deepEqual(errors,[]);
    console.log('Floor coverings browser passed: native clipboard and text guards, upload/drop/reuse, tile/stretch rendering and clipping, legacy defaults, stable zoom/pan, independent opacity/visibility, object editing, settings/provenance, save failures/in-flight edits/conflicts, reload/restart and compact layout.');
  } catch (error) {
    console.error('Floor-covering browser assertion failed:', error, serverEvents.join('')); throw error;
  } finally {
    if(closeBrowser)await closeBrowser().catch(()=>{});ws?.close();browser?.unref();await stopServer().catch(error=>console.error('Test server cleanup:',error));
    const resolved = path.resolve(temp), tempRoot = path.resolve(os.tmpdir()) + path.sep;
    assert.ok(resolved.startsWith(tempRoot) && path.basename(resolved).startsWith('9e71-coverings-'), 'cleanup restricted to this test directory');
    await fs.rm(resolved, {recursive: true, force: true, maxRetries: 10, retryDelay: 250});
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
