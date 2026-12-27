// Real Chromium checks for the loopback review UI. Sources/corrections are never written.
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const path=require('node:path');
const os=require('node:os');
const {spawn}=require('node:child_process');

(async()=>{
  const root=path.resolve(__dirname,'..'),work=path.join(root,'.asset-work');
  await fs.mkdir(work,{recursive:true});
  const temp=await fs.mkdtemp(path.join(os.tmpdir(),'house-rooms-browser-'));
  let server,browser,ws,origin,closeBrowser;
  try{
    server=spawn(path.join(root,'.venv','Scripts','python.exe'),['tools/rooms.py','review','--port','0','--annotations-db',path.join(temp,'annotations.sqlite3'),'--room-names-file',path.join(temp,'room-names.json'),'--floor-coverings-dir',path.join(temp,'coverings'),'--test-shutdown'],{cwd:root,windowsHide:true,stdio:['ignore','pipe','pipe']});
    // Drain errors from requests cancelled during navigation, avoiding a full pipe.
    server.stderr.resume();
    origin=await new Promise((resolve,reject)=>{
      // Cold native-library imports can be slow on a Windows/network workspace.
      const timer=setTimeout(()=>reject(Error('Review server did not start')),60000);let output='';
      server.stdout.on('data',chunk=>{output+=chunk;const m=output.match(/http:\/\/127\.0\.0\.1:\d+/);if(m){clearTimeout(timer);resolve(m[0]);}});
      server.on('error',reject);server.on('exit',code=>{if(code)reject(Error('Review server exited '+code));});
    });
    const candidates=[process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean);
    let executable;for(const name of candidates){try{await fs.access(name);executable=name;break;}catch{}}
    if(!executable)throw Error('Chrome/Edge not found; set CHROME_PATH');
    const profile=path.join(temp,'profile');
    browser=spawn(executable,['--headless=new','--no-sandbox','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-extensions','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore',windowsHide:true});
    let port;for(let i=0;i<300;i++){try{port=+(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];break;}catch{await new Promise(r=>setTimeout(r,100));}}
    assert.ok(port,'Chromium starts');
    const pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
    await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
    let next=1;const pending=new Map(),exceptions=[],resourceErrors=[];
    ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.method==='Log.entryAdded'&&m.params.entry.level==='error')resourceErrors.push(m.params.entry.text+' '+(m.params.entry.url||''));if(m.method==='Runtime.exceptionThrown')exceptions.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);if(pending.has(m.id)){const p=pending.get(m.id);clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result);}};
    const cdp=(method,params={})=>new Promise((resolve,reject)=>{const id=next++;const timer=setTimeout(()=>{pending.delete(id);reject(Error('CDP timeout '+method));},20000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});
    closeBrowser=()=>cdp('Browser.close');
    const evaluate=async expression=>{const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value;};
    const optionLabel=id=>evaluate(`document.querySelector('#room option[value="${id}"]').text`);
    const until=async(expression,label)=>{for(let i=0;i<100;i++){if(await evaluate(expression))return;await new Promise(r=>setTimeout(r,100));}const state=await evaluate('JSON.stringify({url:location.href,status:document.querySelector("#status")?.textContent,floor:document.querySelector("#floor")?.value,rooms:document.querySelector("#room")?.options.length})');throw Error('Timed out: '+label+' '+state+' browser errors: '+exceptions.join('; ')+' resource errors: '+resourceErrors.slice(-8).join('; '));};
    const navigate = async params => { await until('Array.from(document.images).filter(image=>image.loading!=="lazy").every(image=>image.complete)', 'images settled before navigation'); const previous = await evaluate('performance.timeOrigin'); await cdp(params ? 'Page.navigate' : 'Page.reload', params || {}); await until(`performance.timeOrigin!==${previous}&&document.readyState==="complete"`, 'new document loaded'); };
    const spacePoint=async id=>{await evaluate('document.querySelector("#viewport").scrollIntoView({block:"center"})');return evaluate(`(()=>{
      const path=document.querySelector('#overlays path[data-id="${id}"]'),b=path.getBBox();
      for(const fx of [.5,.25,.75,.1,.9])for(const fy of [.5,.25,.75,.1,.9]){
        const local=new DOMPoint(b.x+b.width*fx,b.y+b.height*fy);
        if(!path.isPointInFill(local))continue;
        const p=local.matrixTransform(path.getScreenCTM());
        if(document.elementFromPoint(p.x,p.y)?.closest('.boundary')===path)return {x:p.x,y:p.y};
      }
      throw Error('No visible interior point for ${id}');
    })()`);};
    const mouse=async(type,p,extra={})=>cdp('Input.dispatchMouseEvent',{type,...p,...extra});
    const clickSpace=async id=>{
      const p=await spacePoint(id);
      await mouse('mouseMoved',p);await mouse('mousePressed',p,{button:'left',buttons:1,clickCount:1});
      await mouse('mouseReleased',p,{button:'left',buttons:0,clickCount:1});
      assert.equal(await evaluate('document.querySelector("#room").value'),id,'native click synchronizes dropdown');
      assert.ok(await evaluate(`document.querySelector('#overlays path[data-id="${id}"]').classList.contains('selected')`));
      await until(`document.querySelector('#preview').src.includes('/${id}/')&&document.querySelector('#preview').complete&&document.querySelector('#preview').naturalWidth>0`,'clicked space preview '+id);
    };
    await cdp('Runtime.enable');await cdp('Page.enable');await cdp('Log.enable');
    await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:1050,deviceScaleFactor:1,mobile:false});
    await navigate({url:origin});
    const firstFloor=(await (await fetch(origin+'/api/state')).json()).floors.find(f=>f.key==='floor1');
    await until(`document.querySelector("#room")?.options.length===${firstFloor.entities.length}`,'first-floor entities');
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor1"','first-floor reference image');
    assert.equal(await evaluate('document.querySelector("header h1").textContent'),'9E71 · Room evidence review v'+(await (await fetch(origin+'/api/state')).json()).app_version);
    await evaluate("document.querySelector('#room-name').value='Master Bedroom';document.querySelector('#room-name').dispatchEvent(new Event('input'));document.querySelector('#room-name-save').click()");
    await until('document.querySelector("#room-name-status").textContent.startsWith("Saved")','room name saved');
    assert.equal(await optionLabel('F1-A'),'Master Bedroom · group');
    assert.equal(await optionLabel('F1-A-01'),'Master Bedroom · space → F1-A','group save updates member options');
    await navigate();
    await until('document.querySelector("#room-name")?.value==="Master Bedroom"','room name persists after reload');
    assert.equal(await optionLabel('F1-A'),'Master Bedroom · group','dropdown loads saved names');
    await evaluate("document.querySelector('#show-room-labels').click()");
    assert.equal(await evaluate(`document.querySelector('#room-labels-layer text[data-space-id="F1-A-01"] .room-name-label').textContent`),'Master Bedroom');
    assert.ok(await evaluate(`(()=>{const t=document.querySelector('#room-labels-layer text[data-space-id="F1-A-01"]'),s=t.querySelector('tspan');return +s.getAttribute('font-size')<+t.getAttribute('font-size')&&+s.getAttribute('dy')>0;})()`),'name is smaller and below letter');
    await evaluate("document.querySelector('#room').value='F1-A-01';document.querySelector('#room').dispatchEvent(new Event('change'));document.querySelector('#room-name').value='Shower <test>';document.querySelector('#room-name').dispatchEvent(new Event('input'));document.querySelector('#room-name-save').click()");
    await until('document.querySelector("#room-name-status").textContent.startsWith("Saved")','individual room name saved');
    assert.equal(await optionLabel('F1-A-01'),'Shower <test> · space → F1-A','space name overrides group in dropdown');
    assert.equal(await evaluate('$("room").value'),'F1-A-01','saving the name preserves selection');
    assert.equal(await evaluate(`document.querySelector('#room-labels-layer text[data-space-id="F1-A-01"] .room-name-label').textContent`),'Shower <test>','space name overrides group and renders as text');
    await evaluate("document.querySelector('#viewport').scrollIntoView({block:'center'})");
    await fs.writeFile(path.join(work,'room-names-preview.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await evaluate("document.querySelector('#show-room-labels').click()");
    assert.equal(await evaluate('document.querySelectorAll("#room-labels-layer text").length'),0,'toggle hides letters and names together');
    await evaluate("document.querySelector('#room-name').value='Draft name';document.querySelector('#room-name').dispatchEvent(new Event('input'));document.querySelector('#room').value='F1-B';document.querySelector('#room').dispatchEvent(new Event('change'));document.querySelector('#room').value='F1-A-01';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelector("#room-name").value'),'Draft name','name drafts survive room switching');
    assert.equal(await optionLabel('F1-A-01'),'Shower <test> · space → F1-A','draft names stay out of the dropdown');
    await evaluate("document.querySelector('#room-name-reload').click()");
    await until('document.querySelector("#room-name").value==="Shower <test>"','reload restores saved name');
    await evaluate(`(async()=>{
      await post('/api/room-names/save',{floor:'floor1',entity_id:'F1-A-01',name:'Saved in another tab',expected_revision:1});
      $('room-name').value='My retained draft';$('room-name').dispatchEvent(new Event('input'));await saveRoomName();
    })()`);
    assert.equal(await evaluate('document.querySelector("#room-name").value'),'My retained draft','stale save retains typed name');
    assert.ok(await evaluate('document.querySelector("#room-name-status").textContent.includes("another session")'));
    await evaluate("document.querySelector('#room-name-reload').click()");
    await until('document.querySelector("#room-name").value==="Saved in another tab"','reload resolves name revision conflict');
    assert.equal(await optionLabel('F1-A-01'),'Saved in another tab · space → F1-A','reloading updates the option');
    assert.equal(JSON.parse(await fs.readFile(path.join(temp,'room-names.json'),'utf8')).names['F1-A'].name,'Master Bedroom');
    await evaluate("document.querySelector('#room').value='F1-UNLABELLED-001';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('entity.logical_room_id'),null,'test area has no room designation');
    assert.equal(await optionLabel('F1-UNLABELLED-001'),'F1-UNLABELLED-001 · space','unnamed spaces show the ID');
    await evaluate("document.querySelector('#show-room-labels').click()");
    assert.equal(await evaluate(`document.querySelector('#room-labels-layer text[data-space-id="F1-UNLABELLED-001"]')`),null,'unnamed unlettered areas have no label');
    await evaluate("document.querySelector('#room-name').value='Service hall';document.querySelector('#room-name').dispatchEvent(new Event('input'));document.querySelector('#room-name-save').click()");
    await until('document.querySelector("#room-name-status").textContent.startsWith("Saved")','unlettered area name saved');
    assert.equal(await optionLabel('F1-UNLABELLED-001'),'Service hall · space','saved names replace unlettered space IDs');
    assert.equal(await evaluate(`document.querySelector('#room-labels-layer text[data-space-id="F1-UNLABELLED-001"]').textContent`),'Service hall','unlettered area shows only its name');
    assert.equal(await evaluate(`document.querySelector('#room-labels-layer text[data-space-id="F1-UNLABELLED-001"] tspan').getAttribute('dy')`),'0','standalone name has no empty letter line');
    await evaluate("document.querySelector('#show-room-labels').click()");
    assert.equal(await evaluate('document.querySelectorAll("#room-labels-layer text").length'),0,'Room Labels hides standalone area names');
    assert.equal(JSON.parse(await fs.readFile(path.join(temp,'room-names.json'),'utf8')).names['F1-UNLABELLED-001'].name,'Service hall','unlettered area name persists');
    await evaluate(`(async()=>{
      await post('/api/room-names/save',{floor:'floor1',entity_id:'F1-UNLABELLED-002',name:'Service hall',expected_revision:0});
      await reloadRoomName();
    })()`);
    assert.equal(await optionLabel('F1-UNLABELLED-001'),'Service hall · space · F1-UNLABELLED-001');
    assert.equal(await optionLabel('F1-UNLABELLED-002'),'Service hall · space · F1-UNLABELLED-002','duplicate labels remain distinguishable');
    await evaluate("$('room-name').value='';$('room-name').dispatchEvent(new Event('input'));saveRoomName()");
    assert.equal(await optionLabel('F1-UNLABELLED-001'),'F1-UNLABELLED-001 · space','clearing a name restores the ID');
    assert.equal(await optionLabel('F1-UNLABELLED-002'),'Service hall · space','only duplicate labels need an ID');
    await evaluate("document.querySelector('#room').value='F1-A';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelector("#floor").options.length'),10,'Subcellar is a separate editable level');
    assert.equal(await evaluate('document.querySelectorAll("#overlays path").length'),firstFloor.entities.filter(e=>e.entity_type==='physical_space').length);
    assert.ok(await evaluate('document.querySelector("#orientation").textContent.includes("~30.0")'),'registered first-floor bearing retained');
    await until('document.querySelector("#preview").naturalWidth>0','trace preview');
    assert.ok(await evaluate('document.querySelectorAll("#gallery figure").length>0'),'current room photographs are displayed');
    await clickSpace('F1-A-01');
    for(const [id,key,code,number] of [['F1-C-01','Enter','Enter',13],['F1-A-01',' ','Space',32]]){
      await evaluate(`document.querySelector('#overlays path[data-id="${id}"]').focus()`);
      for(const type of ['keyDown','keyUp'])await cdp('Input.dispatchKeyEvent',{type,key,code,windowsVirtualKeyCode:number});
      assert.equal(await evaluate('document.querySelector("#room").value'),id,'keyboard selects physical space');
    }
    const panStart=await spacePoint('F1-F-01'),panBox=await evaluate('document.querySelector("#plan").getAttribute("viewBox")');
    await mouse('mouseMoved',panStart);await mouse('mousePressed',panStart,{button:'left',buttons:1,clickCount:1});
    const panEnd={x:panStart.x+35,y:panStart.y+20};
    await mouse('mouseMoved',panEnd,{button:'left',buttons:1});await mouse('mouseReleased',panEnd,{button:'left',buttons:0,clickCount:1});
    assert.notEqual(await evaluate('document.querySelector("#plan").getAttribute("viewBox")'),panBox,'drag pans');
    assert.equal(await evaluate('document.querySelector("#room").value'),'F1-A-01','pan does not select the dragged space');
    await evaluate('document.querySelector("#fit").click()');
    for(const mode of ['geometry','mask','context','trace']){
      await evaluate(`document.querySelector('#mode').value='${mode}';document.querySelector('#mode').dispatchEvent(new Event('change'))`);
      await until(`document.querySelector('#preview').src.includes('_${mode}.')&&document.querySelector('#preview').complete&&document.querySelector('#preview').naturalWidth>0`,mode+' preview');
    }
    await evaluate("document.querySelector('#room').value='F1-F-01';document.querySelector('#room').dispatchEvent(new Event('change'));document.querySelector('#edit-panel').open=true;document.querySelector('#edit').checked=true;document.querySelector('#edit').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelectorAll("#vertices circle").length'),await evaluate('geometry.coordinates.reduce((count,ring)=>count+ring.length-1,0)'));
    const vertex=await evaluate('(()=>{const c=document.querySelector("#vertices circle"),p=new DOMPoint(+c.getAttribute("cx"),+c.getAttribute("cy")).matrixTransform(c.getScreenCTM());return {x:p.x,y:p.y};})()');
    const geometryBefore=await evaluate('document.querySelector("#geometry").value');
    await mouse('mouseMoved',vertex);await mouse('mousePressed',vertex,{button:'left',buttons:1,clickCount:1});
    const movedVertex={x:vertex.x+8,y:vertex.y+5};
    await mouse('mouseMoved',movedVertex,{button:'left',buttons:1});await mouse('mouseReleased',movedVertex,{button:'left',buttons:0,clickCount:1});
    assert.notEqual(await evaluate('document.querySelector("#geometry").value'),geometryBefore,'vertex drag still edits');
    assert.equal(await evaluate('document.querySelector("#room").value'),'F1-F-01','vertex drag preserves selection');
    // Exercise native modifier clicks against a disposable draft, including holes
    // and the closing segment of a disconnected component. Never save it.
    const originalGeometry=await evaluate('structuredClone(entity.geometry_px)');
    const fixture={type:'MultiPolygon',coordinates:[
      [[[200,400],[900,400],[900,1200],[200,1200],[200,400]],
       [[350,600],[350,850],[550,850],[550,600],[350,600]]],
      [[[1000,400],[1200,400],[1200,1200],[1000,1200],[1000,400]]]
    ]};
    await evaluate(`geometry=${JSON.stringify(fixture)};updateEdited();rotatePlan(30);box=planDisplayBounds([100,300,1200,1100]);setBox();vertices();$('viewport').scrollIntoView({block:'center'});`);
    const screenPoint=point=>evaluate(`(()=>{const p=new DOMPoint(${point.join(',')}).matrixTransform(planContent.getScreenCTM());return {x:p.x,y:p.y};})()`);
    const modifierClick=async(point,modifiers=2,offset=0)=>{
      const p=await screenPoint(point);p.y+=offset;
      await mouse('mouseMoved',p,{modifiers});
      await mouse('mousePressed',p,{button:'left',buttons:1,clickCount:1,modifiers});
      await mouse('mouseReleased',p,{button:'left',buttons:0,clickCount:1,modifiers});
    };
    for(const [polygon,ring,index,point,modifiers] of [
      [0,0,1,[550,400],2], [0,1,1,[350,725],4], [1,0,4,[1000,800],2]
    ]){
      const before=await evaluate('structuredClone(geometry)'),view=await evaluate('box.slice()');
      await modifierClick(point,modifiers,2); // A little off the line snaps onto it.
      const after=await evaluate('structuredClone(geometry)');
      const inserted=after.coordinates[polygon][ring][index];
      const expected=structuredClone(before);expected.coordinates[polygon][ring].splice(index,0,inserted);
      assert.deepEqual(after,expected,'only the selected ring gains one vertex in perimeter order');
      assert.ok(Math.hypot(inserted[0]-point[0],inserted[1]-point[1])<20,'click projects near the requested segment point');
      assert.equal(inserted[polygon===0&&ring===0?1:0],point[polygon===0&&ring===0?1:0],'inserted vertex lies on the line');
      for(const polygon of after.coordinates)for(const ring of polygon)assert.deepEqual(ring[0],ring.at(-1),'rings remain closed');
      assert.deepEqual(await evaluate('JSON.parse($("geometry").value)'),after,'GeoJSON field updates immediately');
      assert.equal(await evaluate('document.querySelectorAll("#vertices circle").length'),after.coordinates.flat().reduce((n,r)=>n+r.length-1,0),'new handle appears');
      assert.deepEqual(await evaluate('box.slice()'),view,'insertion does not pan');
      assert.equal(await evaluate('$("room").value'),'F1-F-01','insertion retains the selected space');
    }
    // Zoom in and insert on the same rotated geometry.
    await evaluate('(()=>{const p=planDisplayPoint(725,400);zoom(.7,[p.x,p.y]);vertices();})()');
    await modifierClick([725,400]);
    assert.equal(await evaluate('geometry.coordinates[0][0].length'),7,'insertion works after zooming');
    const stable=await evaluate('JSON.stringify(geometry)');
    await modifierClick([200,400]);
    assert.equal(await evaluate('JSON.stringify(geometry)'),stable,'clicking an existing handle adds no duplicate');
    await evaluate(`(()=>{
      const test=(point,extra={})=>{const p=new DOMPoint(...point).matrixTransform(planContent.getScreenCTM());return insertBoundaryVertex({clientX:p.x,clientY:p.y,ctrlKey:true,...extra});};
      if(test([650,400],{ctrlKey:false}))throw Error('plain click inserted a vertex');
      if(test([650,1000]))throw Error('distant click inserted a vertex');
      $('edit').checked=false;if(test([650,400]))throw Error('disabled editor inserted a vertex');$('edit').checked=true;
      const physical=entity;entity={entity_type:'logical_room'};
      if(test([650,400]))throw Error('logical group was edited');entity=physical;
    })()`);
    assert.equal(await evaluate('JSON.stringify(geometry)'),stable,'guarded clicks leave the draft unchanged');
    // The new point is an ordinary draggable handle, with source-frame coordinates.
    const added=await screenPoint(await evaluate('geometry.coordinates[0][0][2]'));
    assert.ok(await evaluate(`document.elementFromPoint(${added.x},${added.y})?.matches('#vertices circle')`),'inserted handle is visible and receives pointer events');
    await mouse('mousePressed',added,{button:'left',buttons:1,clickCount:1});
    const addedMoved={x:added.x+12,y:added.y+8};
    await mouse('mouseMoved',addedMoved,{button:'left',buttons:1});await mouse('mouseReleased',addedMoved,{button:'left',buttons:0,clickCount:1});
    assert.notEqual(await evaluate('JSON.stringify(geometry)'),stable,'inserted vertex can be dragged');
    await evaluate(`geometry={type:'Polygon',coordinates:${JSON.stringify(fixture.coordinates[0])}};updateEdited();`);
    await modifierClick([725,400]);
    assert.deepEqual(await evaluate('geometry.coordinates[0][1]'),[725,400],'ordinary Polygon paths support insertion');
    // Capture the existing save request without writing authored project data.
    const savedCorrection=await evaluate(`(async()=>{
      const originalPost=post;let saved;
      try{
        post=async(route,body)=>{saved={route,body};return {saved:{review_status:'manually_corrected'}};};
        $('reviewer').value='Browser test';$('notes').value='Inserted vertex';$('review').value='manually_corrected';
        await $('save').onclick();return saved;
      }finally{post=originalPost;$('reviewer').value='';$('notes').value='';}
    })()`);
    assert.equal(savedCorrection.route,'/api/correction','insertion uses the existing correction endpoint');
    assert.deepEqual(savedCorrection.body.geometry_px,await evaluate('structuredClone(geometry)'),'save includes the new vertex');
    await evaluate(`geometry=${JSON.stringify(originalGeometry)};updateEdited();rotatePlan(0);fit();`);
    await evaluate('document.querySelector("#room").dispatchEvent(new Event("change"))'); // Discard unsaved test edit.
    const before=await evaluate('document.querySelector("#plan").getAttribute("viewBox")');
    await evaluate('document.querySelector("#zoom-in").click()');
    assert.notEqual(await evaluate('document.querySelector("#plan").getAttribute("viewBox")'),before);
    await evaluate("document.querySelector('#fit').click();document.querySelector('#enhancement').value='grayscale(1)';document.querySelector('#enhancement').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelector("#floor-image").style.filter'),'grayscale(1)');
    await evaluate("document.querySelector('#enhancement').value='none';document.querySelector('#enhancement').dispatchEvent(new Event('change'));document.querySelector('#edit-panel').open=false;document.querySelector('#edit').checked=false;document.querySelector('#edit').dispatchEvent(new Event('change'))");
    const previews=path.join(work,'browser-previews');await fs.mkdir(previews,{recursive:true});
    const catalogues={};
    for(const key of ['floor2','floor4','floor5','floor6','cellar']){
      const entities=await evaluate(`state.floors.find(f=>f.key===${JSON.stringify(key)}).entities`);
      catalogues[key]={entities:entities.length,spaces:entities.filter(e=>e.entity_type==='physical_space').length,
        components:Object.fromEntries(entities.map(e=>[e.entity_id,e.geometry_px.coordinates.length]))};
    }
    await fs.writeFile(path.join(previews,'rooms-review-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await evaluate("document.querySelector('#floor').value='floor2';document.querySelector('#floor').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='sign';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor2"','matching second-floor reference image');
    assert.equal(await evaluate('document.querySelector("#room").options.length'),catalogues.floor2.entities,'second-floor groups and physical spaces include authored additions');
    await clickSpace('F2-J-01');
    assert.equal(await evaluate('document.querySelectorAll("#overlays path").length'),catalogues.floor2.spaces,'second-floor physical overlays include authored additions');
    assert.equal(await evaluate('document.querySelector("#regenerate").textContent'),'Regenerate F2');
    assert.ok(await evaluate('document.querySelector("#preview").src.includes("/floor2/F2-J-01/")'));
    assert.equal(await evaluate('document.querySelectorAll("#gallery figure.sign").length'),1);
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("F2-J")'));
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("Camera room: unresolved")'));
    await evaluate("document.querySelector('#photo-filter').value='all';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#preview").naturalWidth>0','second-floor trace preview');
    await fs.writeFile(path.join(previews,'rooms-floor2-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await evaluate("document.querySelector('#room').value='F2-O';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.ok(await evaluate('document.querySelector("#warnings").textContent.includes("uncertain reading")'));
    await navigate({url:origin+'/?floor=floor2'});
    await until(`document.querySelector("#room")?.options.length===${catalogues.floor2.entities}`,'floor-2 deep link');
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor2"','deep-linked second-floor reference');
    assert.equal(await evaluate('document.querySelector("#floor").value'),'floor2');
    await evaluate("document.querySelector('#floor').value='floor3';document.querySelector('#floor').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='all';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor3"','matching third-floor reference image');
    const floor3Entities=await evaluate('floor.entities');
    const floor3Spaces=floor3Entities.filter(r=>r.entity_type==='physical_space');
    const floor3LabelCount=floor3Spaces.filter(r=>r.logical_room_id).reduce((count,r)=>count+(r.geometry_px.type==='Polygon'?1:r.geometry_px.coordinates.length),0);
    assert.equal(await evaluate('document.querySelector("#room").options.length'),floor3Entities.length,'third-floor entities include owner-authored additions');
    await clickSpace('F3-P-02');
    assert.equal(await evaluate('document.querySelectorAll("#overlays path").length'),floor3Spaces.length);
    assert.equal(await evaluate('Array.from(document.querySelector("#room").options).filter(o=>o.value.includes("UNLABELLED")).length'),16);
    await evaluate("document.querySelector('#show-room-labels').click()");
    assert.equal(await evaluate('document.querySelectorAll("#room-labels-layer text").length'),floor3LabelCount,'each labelled physical component gets a letter');
    assert.equal(await evaluate('Array.from(document.querySelectorAll("#room-labels-layer text")).filter(t=>t.textContent==="P").length'),2,'disconnected P rooms each have a label');
    assert.ok(await evaluate(`Array.from(document.querySelectorAll('#room-labels-layer text')).every(text=>{
      const b=text.getBBox(),centre=new DOMPoint(b.x+b.width/2,b.y+b.height/2).matrixTransform(text.getScreenCTM());
      const area=document.querySelector('#overlays path[data-id="'+text.dataset.spaceId+'"]');
      return area.isPointInFill(centre.matrixTransform(area.getScreenCTM().inverse()));
    })`),'labels are centred inside their own physical room');
    await evaluate("document.querySelector('#boundaries').click()");
    assert.equal(await evaluate('document.querySelectorAll("#room-labels-layer text").length'),floor3LabelCount,'labels remain independent of boundary visibility');
    await evaluate("document.querySelector('#boundaries').click();document.querySelector('#show-room-labels').click()");
    assert.equal(await evaluate('document.querySelectorAll("#room-labels-layer text").length'),0,'room labels toggle off');
    await evaluate("document.querySelector('#show-room-labels').click()");
    // Boundary authoring UI: only drafts are changed in this read-only real-project smoke.
    await clickSpace('F3-UNLABELLED-010');
    await evaluate("document.querySelector('#boundary-controls').open=true");
    assert.equal(await evaluate('document.querySelector("#boundary-assign").disabled'),false);
    assert.ok(await evaluate('document.querySelector("#boundary-target").textContent.includes("F3-UNLABELLED-010")'));
    assert.ok(await evaluate('Array.from(document.querySelector("#boundary-room").options).some(o=>o.value==="U")'));
    await evaluate("document.querySelector('#boundary-start').click()");
    assert.equal(await evaluate('document.querySelector("#boundary-assign").disabled'),true,'assignment disabled while drawing');
    const planPoint=async(x,y)=>evaluate(`(()=>{document.querySelector('#viewport').scrollIntoView({block:'center'});const p=new DOMPoint(${x},${y}).matrixTransform(document.querySelector('#plan').getScreenCTM());return {x:p.x,y:p.y};})()`);
    for(const [x,y] of [[440,1510],[500,1510],[500,1580],[440,1580]]){
      const point=await planPoint(x,y);await mouse('mousePressed',point,{button:'left',clickCount:1});await mouse('mouseReleased',point,{button:'left',clickCount:1});
    }
    assert.equal(await evaluate('boundaryDraft().points.length'),4,'real pointer clicks add boundary vertices without panning');
    await evaluate("document.querySelector('#boundary-finish').click()");
    assert.equal(await evaluate('document.querySelector("#boundary-save").disabled'),false);
    await evaluate("document.querySelector('#floor').value='floor2';document.querySelector('#floor').dispatchEvent(new Event('change'));document.querySelector('#floor').value='floor3';document.querySelector('#floor').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('boundaryDraft().points.length'),4,'boundary draft survives floor switching');
    await evaluate("document.querySelector('#boundary-cancel').click();document.querySelector('#boundary-controls').open=false");
    assert.equal(await evaluate('boundaryDraft()===undefined'),true,'cancel removes only the unsaved draft');
    await evaluate("document.querySelector('#room').value='F3-P';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('JSON.parse(document.querySelector("#geometry").value).type'),'MultiPolygon');
    assert.equal(await evaluate('JSON.parse(document.querySelector("#geometry").value).coordinates.length'),2);
    assert.ok(await evaluate('document.querySelector("#gallery-scope").textContent.includes("logical group F3-P")'));
    await evaluate("document.querySelector('#room').value='F3-P-02';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelector("#save").disabled'),false,'physical components are editable');
    assert.ok(await evaluate('document.querySelector("#gallery-scope").textContent.includes("physical component and camera location remain unresolved")'));
    await evaluate("document.querySelector('#room').value='F3-R';document.querySelector('#room').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='sign';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('JSON.parse(document.querySelector("#geometry").value).coordinates.length'),2);
    assert.equal(await evaluate('document.querySelectorAll("#gallery figure.sign").length'),1);
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("EFTA00000179-000")'));
    await until('document.querySelector("#preview").complete&&document.querySelector("#preview").naturalWidth>0','third-floor group preview');
    await fs.writeFile(path.join(previews,'rooms-floor3-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await navigate({url:origin+'/?floor=floor3'});
    await until(`document.querySelector("#room")?.options.length===${floor3Entities.length}`,'floor-3 deep link');
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor3"','deep-linked third-floor reference');
    assert.equal(await evaluate('document.querySelector("#show-room-labels").checked'),true,'room-label preference survives reload');
    await evaluate("document.querySelector('#floor').value='floor4';document.querySelector('#floor').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor4"','matching fourth-floor reference image');
    assert.equal(await evaluate('document.querySelector("#room").options.length'),catalogues.floor4.entities);
    await clickSpace('F4-X-02');
    assert.equal(await evaluate('document.querySelectorAll("#overlays path").length'),catalogues.floor4.spaces);
    assert.equal(await evaluate('Array.from(document.querySelector("#room").options).filter(o=>o.value.includes("UNLABELLED")).length'),6);
    assert.equal(await evaluate('document.querySelector("#regenerate").textContent'),'Regenerate F4');
    for(const label of ['X','Z']){
      await evaluate(`document.querySelector('#room').value='F4-${label}';document.querySelector('#room').dispatchEvent(new Event('change'))`);
      assert.equal(await evaluate('JSON.parse(document.querySelector("#geometry").value).type'),'MultiPolygon');
      assert.equal(await evaluate('JSON.parse(document.querySelector("#geometry").value).coordinates.length'),2);
    }
    await evaluate("document.querySelector('#room').value='F4-W';document.querySelector('#room').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='all';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    assert.ok(await evaluate('document.querySelector("#warnings").textContent.includes("partly covered")'));
    assert.ok(await evaluate('document.querySelector("#warnings").textContent.includes("setback")'));
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("EFTA00001114-000-W-to-X.png")'));
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("Camera room: unresolved")'));
    await evaluate("document.querySelector('#room').value='F4-X-02';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelector("#save").disabled'),false);
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("EFTA00001114-000-W-to-X.png")'));
    await evaluate("document.querySelector('#room').value='F4-UNLABELLED-002';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.ok(await evaluate('document.querySelector("#warnings").textContent.includes("OPEN TO BELOW")'));
    assert.ok(await evaluate('document.querySelector("#review-summary").textContent.includes("unknown")'));
    await until('document.querySelector("#preview").complete&&document.querySelector("#preview").naturalWidth>0','fourth-floor hall preview');
    await fs.writeFile(path.join(previews,'rooms-floor4-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await navigate({url:origin+'/?floor=floor4'});
    await until(`document.querySelector("#room")?.options.length===${catalogues.floor4.entities}`,'floor-4 deep link');
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor4"','deep-linked fourth-floor reference');
    await evaluate("document.querySelector('#floor').value='floor5';document.querySelector('#floor').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor5"','matching fifth-floor reference image');
    assert.equal(await evaluate('document.querySelector("#room").options.length'),catalogues.floor5.entities);
    await clickSpace('F5-FF-03');
    assert.equal(await evaluate('document.querySelectorAll("#overlays path").length'),catalogues.floor5.spaces);
    assert.equal(await evaluate('Array.from(document.querySelector("#room").options).filter(o=>o.value.includes("UNLABELLED")).length'),5);
    assert.equal(await evaluate('document.querySelector("#regenerate").textContent'),'Regenerate F5');
    await evaluate("document.querySelector('#room').value='F5-FF';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('JSON.parse(document.querySelector("#geometry").value).type'),'MultiPolygon');
    assert.equal(await evaluate('JSON.parse(document.querySelector("#geometry").value).coordinates.length'),catalogues.floor5.components['F5-FF']);
    assert.ok(await evaluate('document.querySelector("#gallery-scope").textContent.includes("logical group F5-FF")'));
    await evaluate("document.querySelector('#room').value='F5-FF-03';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelector("#save").disabled'),false);
    await evaluate("document.querySelector('#room').value='F5-BB';document.querySelector('#room').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='sign';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelectorAll("#gallery figure.sign").length'),1);
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("EFTA00000291-000")'));
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("Camera room: unresolved")'));
    await evaluate("document.querySelector('#room').value='F5-UNLABELLED-004';document.querySelector('#room').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='all';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    assert.ok(await evaluate('/stair.+skylight/i.test(document.querySelector("#warnings").textContent)'));
    assert.ok(await evaluate('document.querySelector("#review-summary").textContent.includes("unknown")'));
    assert.ok(await evaluate('document.querySelector("#warnings").textContent.includes("6 ft")'));
    await until('document.querySelector("#preview").complete&&document.querySelector("#preview").naturalWidth>0','fifth-floor central preview');
    await fs.writeFile(path.join(previews,'rooms-floor5-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await navigate({url:origin+'/?floor=floor5'});
    await until(`document.querySelector("#room")?.options.length===${catalogues.floor5.entities}`,'floor-5 deep link');
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor5"','deep-linked fifth-floor reference');
    await evaluate("document.querySelector('#floor').value='floor6';document.querySelector('#floor').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor6"','matching sixth-floor reference');
    assert.ok(await evaluate('document.querySelector("#orientation").textContent.includes("~30.0")'),'registered sixth-floor bearing retained');
    assert.equal(await evaluate('document.querySelector("#room").options.length'),catalogues.floor6.entities);
    await clickSpace('F6-UNLABELLED-004');
    assert.equal(await evaluate('document.querySelectorAll("#overlays path").length'),catalogues.floor6.spaces);
    await evaluate("document.querySelector('#room').value='F6-II';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('JSON.parse(document.querySelector("#geometry").value).coordinates.length'),catalogues.floor6.components['F6-II']);
    await evaluate("document.querySelector('#room').value='F6-HH';document.querySelector('#room').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='sign';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelectorAll("#gallery figure.sign").length'),1);
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("EFTA00000348-000")'));
    await evaluate("document.querySelector('#room').value='F6-UNLABELLED-004';document.querySelector('#room').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='all';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    assert.ok(await evaluate('document.querySelector("#review-summary").textContent.includes("open_to_below")'));
    await evaluate("document.querySelector('#room').value='F6-UNLABELLED-005';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.ok(await evaluate('document.querySelector("#review-summary").textContent.includes("exterior")'));
    await until('document.querySelector("#preview").complete&&document.querySelector("#preview").naturalWidth>0','sixth-floor terrace preview');
    await fs.writeFile(path.join(previews,'rooms-floor6-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await navigate({url:origin+'/?floor=floor6'});
    await until('document.querySelector("#floor-image")?.dataset.loadedFloor==="floor6"','sixth-floor deep link');
    await evaluate("document.querySelector('#floor').value='cellar';document.querySelector('#floor').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="cellar"','matching cellar reference');
    const cellar2019Count=await evaluate('state.floors.find(f=>f.key==="cellar").room_layouts["reconstructed-2019"].entities.length');
    assert.equal(await evaluate('$("room").options.length'),cellar2019Count,'default cellar dropdown uses the 2019 spaces');
    await evaluate("$('plan-layer').value='historic-labelled';$('plan-layer').dispatchEvent(new Event('change'))");
    await until('$("floor-image").getAttribute("href")?.endsWith("cellar_historic_aligned_v2.png")&&$("floor-image").dataset.loadedFloor==="cellar"','historic cellar reference');
    assert.equal(await evaluate('document.querySelector("#room").options.length'),catalogues.cellar.entities);
    await clickSpace('CELLAR-UNLABELLED-001');
    assert.equal(await evaluate('document.querySelectorAll("#overlays path").length'),catalogues.cellar.spaces);
    assert.equal(await evaluate('document.querySelector("#regenerate").disabled'),false,'pixel-registered unscaled cellar can be reviewed');
    assert.ok(await evaluate('document.querySelector("#orientation").textContent.includes("bearings unresolved")'));
    for(const label of ['JJ','NN']){
      await evaluate(`document.querySelector('#room').value='CELLAR-${label}';document.querySelector('#room').dispatchEvent(new Event('change'))`);
      assert.equal(await evaluate('JSON.parse(document.querySelector("#geometry").value).coordinates.length'),catalogues.cellar.components['CELLAR-'+label]);
    }
    assert.ok(await evaluate('state.floors.find(f=>f.key==="cellar").entities.every(e=>e.transforms.source_to_floor===null&&e.transforms.floor_to_building===null&&e.floor_elevation_m===null&&e.orientation===null)'));
    assert.ok(await evaluate('document.querySelector("#warnings").textContent.includes("EFTA00000771")'));
    assert.ok(await evaluate('document.querySelector("#original-link").href.includes("EFTA00001491-000.png")'));
    assert.ok(await evaluate('state.photographs.some(p=>p.associations.some(a=>a.room_id==="CELLAR-PP"&&a.floorplan_link_status==="unresolved"))'));
    assert.equal(await evaluate('Array.from(document.querySelector("#room").options).some(o=>o.value==="CELLAR-PP")'),false);
    await evaluate("document.querySelector('#room').value='CELLAR-UNLABELLED-001';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.ok(await evaluate('document.querySelector("#warnings").textContent.includes("not transcribed")'));
    await until('document.querySelector("#preview").complete&&document.querySelector("#preview").naturalWidth>0','cellar unlabelled preview');
    await fs.writeFile(path.join(previews,'rooms-cellar-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await navigate({url:origin+'/?floor=cellar'});
    await until('document.querySelector("#floor-image")?.dataset.loadedFloor==="cellar"','cellar deep link');
    await evaluate("for(const key of ['floor1','floor6','cellar','floor5','floor4','floor3','floor2']){document.querySelector('#floor').value=key;document.querySelector('#floor').dispatchEvent(new Event('change'));}");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor2"','rapid-switch image generation guard');
    assert.ok(await evaluate('document.querySelector("#floor-image").getAttribute("href").includes("9E71-2nd-fbimarkup-noguides.png")'));
    await evaluate("document.querySelector('#floor').value='floor1';document.querySelector('#floor').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='all';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor1"','restored first-floor reference');
    const chooseCollection=async id=>{
      await evaluate(`document.querySelector('#collection').value=${JSON.stringify(id)};document.querySelector('#collection').dispatchEvent(new Event('change'))`);
      assert.equal(await evaluate('document.querySelector("#collection").value'),id);
    };
    assert.equal(await evaluate('state.photo_collections.collections.length'),27);
    assert.ok(await evaluate('state.photo_collections.collections.every(c=>c.geometry_px===null)'));
    assert.ok(await evaluate('state.photo_collections.levels.every(l=>l.floorplan===null&&l.elevation_m===null)'));
    for(const id of ['F1-OTHER','OUTSIDE','ENTRYWAY','GRAND-STAIR','GRAND-MEZZANINE','SERVICE-STAIRS','SPIRAL-STAIR','SUBCELLAR-REFERENCES','ROOF-REFERENCES']){
      const count=await evaluate(`state.photo_collections.collections.find(c=>c.collection_id===${JSON.stringify(id)}).photograph_ids.length`);
      await chooseCollection(id);
      assert.equal(await evaluate('document.querySelectorAll("#gallery figure").length'),count,id+' gallery');
      assert.equal(await evaluate('document.querySelector("#entity-panel").hidden'),true,'collection does not expose unrelated geometry editing');
      assert.ok(await evaluate('document.querySelector("#collection-panel").hidden===false'));
    }
    assert.ok(await evaluate('document.querySelector("#collection-links").textContent.includes("F6 ↔ ROOF")'),'roof retains its service-stair connection');
    const roofEntities=JSON.parse(await fs.readFile(path.join(root,'house-plan/_room-extracts/roof/rooms.json'),'utf8')).entities;
    assert.deepEqual(await evaluate('state.floors.find(f=>f.key==="roof"&&f.floor_id==="ROOF").entities.map(e=>e.entity_id)'),roofEntities.map(e=>e.entity_id),'roof retains its supplied reference plan and authored regions');
    assert.ok(await evaluate('!state.photo_collections.levels.some(l=>l.level_id==="ROOF")'),'roof is no longer duplicated as an unplanned level');
    await chooseCollection('SERVICE-F1-F2');
    assert.equal(await evaluate('document.querySelectorAll("#gallery figure").length'),15);
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("F1 → F2 (up; owner folder context)")'));
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("F2 → F1 (down; owner folder context)")'));
    for(const [folder,count] of [['house-plan/Stairs-1st-up-2nd',11],['house-plan/Stairs-2nd-down-1st',4]]){
      await evaluate(`document.querySelector('#folder-filter').value=${JSON.stringify(folder)};document.querySelector('#folder-filter').dispatchEvent(new Event('change'))`);
      assert.equal(await evaluate('document.querySelectorAll("#gallery figure").length'),count,'directional folder filter');
    }
    await evaluate('document.querySelector("#folder-filter").value="";document.querySelector("#folder-filter").dispatchEvent(new Event("change"))');
    await chooseCollection('SERVICE-STAIRS');
    await evaluate('document.querySelector("#reference-details").open=true');
    await until('document.querySelector("#owner-annotation-image").naturalWidth===362','unregistered owner cellar annotation');
    assert.ok(await evaluate('document.querySelector("#owner-annotation").textContent.includes("unregistered")'));
    await fs.writeFile(path.join(previews,'rooms-service-stairs-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await evaluate("document.querySelector('#floor').value='floor2';document.querySelector('#floor').dispatchEvent(new Event('change'));document.querySelector('#room').value='F2-UNLABELLED-001';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelectorAll("#gallery figure").length'),13,'mezzanine has its own mapped folder');
    assert.equal(await evaluate('document.querySelector("#entity-panel").hidden'),false);
    await evaluate("document.querySelector('#room').value='F2-UNLABELLED-004';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelectorAll("#gallery figure").length'),24,'landing shows the two adjacent service connections');
    assert.ok(await evaluate('document.querySelector("#gallery-scope").textContent.includes("do not assign each photograph")'));
    await navigate({url:origin+'/?floor=floor3&collection=SPIRAL-STAIR'});
    await until('document.querySelector("#collection")?.value==="SPIRAL-STAIR"','shared collection deep link');
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor3"','spiral source plan');
    assert.equal(await evaluate('document.querySelectorAll("#gallery figure").length'),await evaluate('state.photo_collections.collections.find(c=>c.collection_id==="SPIRAL-STAIR").photograph_ids.length'));
    assert.equal(await evaluate('document.querySelectorAll("#overlays .selected").length'),1,'only existing linked region on current floor is highlighted');
    assert.equal(await evaluate('document.querySelector("#overlays .selected").dataset.id'),'F3-UNLABELLED-014');
    await fs.writeFile(path.join(previews,'rooms-spiral-stairs-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await clickSpace('F3-UNLABELLED-014');
    assert.equal(await evaluate('document.querySelector("#entity-panel").hidden'),false,'clicking a linked shape returns to room editing');
    assert.equal(await evaluate('new URLSearchParams(location.search).has("collection")'),false,'physical selection clears stale collection deep link');
    await evaluate("document.querySelector('#floor').value='floor1';document.querySelector('#floor').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor1"','restored plan after shared collections');
    await cdp('Emulation.setDeviceMetricsOverride',{width:430,height:950,deviceScaleFactor:1,mobile:true});
    await evaluate('window.scrollTo(0,0)');
    assert.ok(await evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),'compact layout fits viewport');
    await fs.writeFile(path.join(previews,'rooms-review-compact.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await evaluate("document.querySelector('#floor').value='cellar';document.querySelector('#floor').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="cellar"','compact cellar reference');
    assert.ok(await evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),'compact cellar fits viewport');
    await fs.writeFile(path.join(previews,'rooms-cellar-compact.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await chooseCollection('SERVICE-STAIRS');
    assert.ok(await evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),'compact shared-space controls fit viewport');
    await fs.writeFile(path.join(previews,'rooms-shared-compact.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    assert.deepEqual(exceptions,[],'no browser exceptions');
    console.log('Room review browser smoke passed: ten plans, 27 collections, mapped mezzanine, service/spiral references, directional folder filters, Subcellar references, supplied Roof plan, owner annotation, deep links, editing and compact layout.');
  }finally{
    if(closeBrowser)await closeBrowser().catch(()=>{});ws?.close();browser?.unref();
    if(server&&origin){
      const state=await(await fetch(origin+'/api/state')).json();
      const stopped=await fetch(origin+'/api/test/shutdown',{method:'POST',headers:{'Content-Type':'application/json','Origin':origin,'X-Review-Token':state.token},body:'{}'});
      assert.equal(stopped.status,200,'isolated server accepted graceful shutdown');
      server.stdout.destroy();server.stderr.destroy();server.unref();
    }
    const resolved=path.resolve(temp),tempRoot=path.resolve(os.tmpdir())+path.sep;
    assert.ok(resolved.startsWith(tempRoot)&&path.basename(resolved).startsWith('house-rooms-browser-'),'cleanup restricted to this test directory');
    await fs.rm(resolved,{recursive:true,force:true,maxRetries:10,retryDelay:250});
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
