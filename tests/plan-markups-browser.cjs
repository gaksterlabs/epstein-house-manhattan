// Native Chromium interactions and isolated persistence; never uses the owner's annotation database.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const os = require('node:os');
const {spawn} = require('node:child_process');

(async()=>{
  const root=path.resolve(__dirname,'..'), temp=await fs.mkdtemp(path.join(os.tmpdir(),'9e71-markups-'));
  let server,browser,ws,origin,cdp;
  const start = async()=>{
    server=spawn(path.join(root,'.venv/Scripts/python.exe'),['tools/rooms.py','review','--port','0','--annotations-db',path.join(temp,'annotations.sqlite3'),'--floor-coverings-dir',path.join(temp,'coverings'),'--room-names-file',path.join(temp,'names.json'),'--test-shutdown'],{cwd:root,windowsHide:true,stdio:['ignore','pipe','pipe']});
    origin=await new Promise((resolve,reject)=>{let out='';const timeout=setTimeout(()=>reject(Error(out)),60000);
      server.stdout.on('data',c=>{out+=c;const m=out.match(/http:\/\/127\.0\.0\.1:\d+/);if(m){clearTimeout(timeout);resolve(m[0]);}});
      server.stderr.on('data',c=>out+=c);server.on('error',reject);server.on('exit',code=>{if(code){clearTimeout(timeout);reject(Error(out));}});
    });
  };
  const stop=async()=>{if(!server)return;const s=server;server=null;
    const state=await(await fetch(origin+'/api/state')).json();await fetch(origin+'/api/test/shutdown',{method:'POST',headers:{'Content-Type':'application/json',Origin:origin,'X-Review-Token':state.token},body:'{}'});
    s.stdout.destroy();s.stderr.destroy();s.unref();
  };
  try {
    await start();
    let executable;
    for(const p of [process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean)){try{await fs.access(p);executable=p;break;}catch{}}
    assert.ok(executable,'Chromium available');const profile=path.join(temp,'profile');
    browser=spawn(executable,['--headless=new','--no-sandbox','--no-first-run','--disable-extensions','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{windowsHide:true,stdio:'ignore'});
    let port;for(let i=0;i<200;i++){try{port=+(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];break;}catch{await new Promise(r=>setTimeout(r,100));}}
    const pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
    await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});let id=0;const pending=new Map(),errors=[];
    ws.onmessage=event=>{const m=JSON.parse(event.data);if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);
      const t=pending.get(m.id);if(t){pending.delete(m.id);clearTimeout(t.timer);m.error?t.reject(Error(JSON.stringify(m.error))):t.resolve(m.result);}};
    cdp=(method,params={})=>new Promise((resolve,reject)=>{const n=++id,timer=setTimeout(()=>{pending.delete(n);reject(Error(method+' timeout'));},20000);pending.set(n,{resolve,reject,timer});ws.send(JSON.stringify({id:n,method,params}));});
    const evaluate=async expression=>{const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value;};
    const until=async expression=>{for(let i=0;i<300;i++){if(await evaluate(expression))return;await new Promise(r=>setTimeout(r,100));}throw Error('Timeout: '+expression+' '+errors.join('; '));};
    const ready=async()=>{await until('typeof markupEditor!=="undefined"&&markupEditor.initialized&&floor?.key==="floor1"&&document.querySelector("#floor-image").dataset.loadedFloor==="floor1"');};
    const click=selector=>evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);
    const change=(selector,value)=>evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});e.type==='checkbox'?e.checked=${JSON.stringify(value)}:e.value=${JSON.stringify(value)};e.dispatchEvent(new Event('change'));})()`);
    const input=(selector,value)=>evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});e.value=${JSON.stringify(value)};e.dispatchEvent(new Event('input'));})()`);
    const data=()=>evaluate('structuredClone(markupDraft().data)');
    const point=async(x,y)=>evaluate(`(()=>{document.querySelector('#viewport').scrollIntoView({block:'center'});const p=new DOMPoint(${x},${y}).matrixTransform(planContent.getScreenCTM());return {x:p.x,y:p.y};})()`);
    const mouse=(type,p,extras={})=>cdp('Input.dispatchMouseEvent',{type,...p,...extras});
    const dragPoints=async(a,b)=>{const p=await point(...a),q=await point(...b);await mouse('mouseMoved',p);await mouse('mousePressed',p,{button:'left',buttons:1,clickCount:1});await mouse('mouseMoved',q,{button:'left',buttons:1});await mouse('mouseReleased',q,{button:'left',buttons:0,clickCount:1});};
    const clickPoint=async(a,count=1)=>{const p=await point(...a);await mouse('mousePressed',p,{button:'left',buttons:1,clickCount:count});await mouse('mouseReleased',p,{button:'left',buttons:0,clickCount:count});};
    const key=async(name,modifiers=0)=>{for(const type of ['keyDown','keyUp'])await cdp('Input.dispatchKeyEvent',{type,key:name,modifiers,windowsVirtualKeyCode:({Escape:27,Delete:46}[name]||name.toUpperCase().charCodeAt(0))});};
    const snapshot=async()=>await(await fetch(origin+'/api/editor/export')).json();
    await cdp('Runtime.enable');await cdp('Page.enable');await cdp('Emulation.setDeviceMetricsOverride',{width:1600,height:1200,deviceScaleFactor:1,mobile:false});
    await cdp('Page.navigate',{url:origin});await ready();
    const research=await evaluate('JSON.stringify({entities:state.floors.map(f=>f.entities),coverings:state.floor_coverings})');
    await evaluate(`(async()=>{
      const camera=await post('/api/editor/save',{kind:'camera',annotation_id:state.photographs[0].image_id,expected_revision:0,data:{...annotationFrame(),x_px:300,y_px:600,heading_deg:0}});
      const object=await post('/api/editor/save',{kind:'furnishing',annotation_id:'OBJ-123456789ABC',expected_revision:0,data:{...annotationFrame(),label:'Protected research object',shape_type:'rectangle',points_px:[[250,350],[550,350],[550,450],[250,450]],photo_ids:[]}});
      for(const r of [camera.saved,object.saved])annotationEditor.records.set(annotationKey(r.kind,r.annotation_id),r);
      document.querySelector('#show-cameras').checked=true;syncAnnotationUI();
    })()`);
    const original=await snapshot();
    await click('#markup-text');await clickPoint([250,350]);
    await input('#markup-content','Observation\nSecond line');const textId=await evaluate('markupEditor.selected');
    await change('#markup-font_size',28);await change('#markup-bold',true);await change('#markup-background-enabled',true);await change('#markup-opacity',.6);
    assert.equal((await data()).text,'Observation\nSecond line');
    assert.equal((await data()).style.font_size,28);assert.equal((await data()).style.bold,true);assert.equal((await data()).style.background,'#ffffff');assert.equal((await data()).style.opacity,.6);
    await click('#markup-arrow');await dragPoints([300,600],[600,750]);const arrowId=await evaluate('markupEditor.selected');
    let arrow=await data();assert.ok(Math.abs(arrow.points_px[1][0]-600)<1);
    // Endpoint edit changes length and angle without moving the start.
    await dragPoints(arrow.points_px[1],[700,850]);arrow=await data();
    assert.ok(Math.abs(arrow.points_px[1][0]-700)<1);assert.ok(Math.abs(arrow.points_px[0][0]-300)<1);
    const beforeMove=arrow.points_px;await dragPoints([500,725],[540,755]);arrow=await data();
    for(let i=0;i<2;i++){assert.ok(Math.abs(arrow.points_px[i][0]-beforeMove[i][0]-40)<1);assert.ok(Math.abs(arrow.points_px[i][1]-beforeMove[i][1]-30)<1);}
    await change('#markup-color','#00aaff');await change('#markup-dash','dashed');await change('#markup-stroke_width',5);await change('#markup-arrowhead','open');
    assert.equal((await data()).style.color,'#00aaff');assert.equal((await data()).style.stroke_width,5);
    await key('z',2);assert.equal((await data()).style.arrowhead,'filled');await key('z',10);assert.equal((await data()).style.arrowhead,'open');
    await click('#markup-callout');await dragPoints([700,350],[1000,600]);const calloutId=await evaluate('markupEditor.selected');
    const callout=await data();assert.equal(callout.style.color,'#00aaff','last style reused');
    await input('#markup-content','Hypothesis');await dragPoints(callout.target_px,[1050,650]);
    assert.deepEqual((await data()).points_px,callout.points_px,'callout target independent of text');
    const target=(await data()).target_px;await dragPoints([760,375],[800,415]);let moved=await data();assert.deepEqual(moved.target_px,target);
    assert.ok(Math.abs(moved.points_px[0][0]-740)<1);
    // Double-click opens text editing; annotations never write source geometry.
    await clickPoint([800,430]);await clickPoint([800,430],2);assert.equal(await evaluate('document.activeElement.id'),'markup-content');
    await input('#markup-content','Edited callout\nResearch detail');await input('#markup-notes','A longer hypothesis');await input('#markup-refs','EFTA00258226\nEFTA00258227, page 1');
    await click('#markup-rectangle');await dragPoints([250,1050],[500,1200]);const rectId=await evaluate('markupEditor.selected');
    await change('#markup-fill-enabled',true);await change('#markup-fill','#aaffcc');await change('#markup-rotation',30);
    const fixed=await evaluate('markupCorners(markupDraft().data)[0]'),corner=await evaluate('markupCorners(markupDraft().data)[2]');
    await dragPoints(corner,[corner[0]+100,corner[1]+100]);const nowFixed=await evaluate('markupCorners(markupDraft().data)[0]');
    assert.ok(Math.hypot(nowFixed[0]-fixed[0],nowFixed[1]-fixed[1])<1,'rotated resize preserves opposite corner');
    const rotateHandle=await evaluate(`(()=>{const e=document.querySelector('#markups-layer [data-markup-handle="rotate"]');return [+e.getAttribute('cx'),+e.getAttribute('cy')]})()`), rectCenter=await evaluate('markupBox(markupDraft().data)');
    await dragPoints(rotateHandle,[rectCenter.cx+180,rectCenter.cy]);assert.ok(Math.abs((await data()).rotation_deg-90)<1,'rotation handle changes shape angle');
    await click('#markup-duplicate');const dupId=await evaluate('markupEditor.selected');assert.notEqual(dupId,rectId);
    await click('#markup-delete');assert.equal(await data(),null);await click('#markup-undo');assert.ok(await data());await click('#markup-redo');assert.equal(await data(),null);
    await click('#markup-ellipse');await dragPoints([800,1100],[1050,1250]);
    await click('#markup-line');await dragPoints([-80,1450],[300,1550]);
    assert.ok((await data()).points_px[0][0]<0,'outside footprint is allowed');
    await evaluate('rotatePlan(45);zoom(.8)');const line=await data();await dragPoints(line.points_px[1],[400,1600]);
    assert.ok(Math.abs((await data()).points_px[1][0]-400)<1,'rotated, zoomed coordinates remain native');
    await evaluate('rotatePlan(0);fit()');
    const beforeLock=await data();await change('#lock-markups',true);await dragPoints(beforeLock.points_px[0],[0,1500]);assert.deepEqual(await data(),beforeLock);
    await change('#lock-markups',false);
    const selectedRoom=await evaluate('entity.entity_id');await clickPoint([1200,1800]);assert.equal(await evaluate('entity.entity_id'),selectedRoom,'empty annotation click cannot select a room');
    const view=await evaluate('[...box]');await dragPoints([1200,1800],[1150,1750]);assert.notDeepEqual(await evaluate('[...box]'),view,'empty space pans');await evaluate('fit()');
    await click('#editor-pan');const under=await point(270,385);
    assert.equal(await evaluate(`!!document.elementFromPoint(${under.x},${under.y}).closest('[data-markup-id]')`),false,'inactive annotation layer passes through pointer hits');
    await click('#markup-arrow');await key('Escape');assert.equal(await evaluate('markupEditor.tool'),'select');assert.equal(await evaluate('annotationEditor.gesture'),null);
    await evaluate('document.querySelector("#markup-properties").open=false;document.querySelector("#plan").focus()');await key('s',2);
    await until('!annotationEditor.savingAll&&[...annotationEditor.drafts.values()].every(d=>!annotationDirty(d))');
    const saved=await snapshot();assert.equal(saved.markups.filter(r=>!r.deleted).length,6);
    assert.deepEqual(saved.cameras,original.cameras);assert.deepEqual(saved.furnishings,original.furnishings);
    assert.equal(await evaluate('JSON.stringify({entities:state.floors.map(f=>f.entities),coverings:state.floor_coverings})'),research);
    await change('#show-markups',false);assert.equal(await evaluate('document.querySelector("#markups-layer").style.display'),'none');
    await change('#show-markups',true);assert.deepEqual((await snapshot()).markups,saved.markups);
    await stop();await start();await cdp('Page.navigate',{url:origin});await ready();
    const restored=await snapshot();assert.deepEqual(restored.markups,saved.markups,'survives server restart');
    await click('#markup-select');await clickPoint([270,385]);await clickPoint([270,385],2);assert.equal(await evaluate('markupEditor.selected'),textId);assert.equal(await evaluate('document.activeElement.id'),'markup-content');
    assert.equal((await data()).text,'Observation\nSecond line');
    await change('#floor','floor2');await until('floor.key==="floor2"');assert.equal(await evaluate('document.querySelectorAll("#markups-layer [data-markup-id]").length'),0);
    await change('#floor','floor1');await ready();await click('#markup-select');
    await evaluate(`markupEditor.selected=${JSON.stringify(arrowId)};syncAnnotationUI()`);assert.equal((await data()).style.color,'#00aaff');
    await click('#markup-delete');await click('#markup-save');await until('!markupBusy()&&!annotationDirty(markupDraft())');assert.ok((await snapshot()).markups.find(r=>r.annotation_id===arrowId).deleted);
    await click('#markup-undo');await click('#markup-save');await until('!markupBusy()&&!annotationDirty(markupDraft())');assert.equal((await snapshot()).markups.find(r=>r.annotation_id===arrowId).deleted,false,'undo saved deletion restores graphic');
    assert.equal((await data()).style.stroke_width,5);
    // Stale saves retain the draft; explicit reload rebases it for a reviewed retry.
    await evaluate(`post('/api/editor/save',{kind:'markup',annotation_id:markupEditor.selected,expected_revision:markupDraft().revision,data:{...markupDraft().data,frame_sha256:floor.trace_sha256,text:'External revision'}})`);
    await change('#markup-color','#00cc00');await click('#markup-save');await until('document.querySelector("#markup-status").textContent.startsWith("Not saved:")');
    assert.equal((await data()).style.color,'#00cc00');await click('#markup-reload');await until('document.querySelector("#markup-status").textContent.startsWith("Saved revision reloaded")');
    assert.equal((await data()).style.color,'#00cc00');await click('#markup-save');await until('!markupBusy()&&!annotationDirty(markupDraft())');
    const previews=path.join(root,'.asset-work/browser-previews');await fs.mkdir(previews,{recursive:true});
    await fs.writeFile(path.join(previews,'plan-markups-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await cdp('Emulation.setDeviceMetricsOverride',{width:430,height:1000,deviceScaleFactor:1,mobile:true});
    assert.ok(await evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'compact layout fits');
    await fs.writeFile(path.join(previews,'plan-markups-compact.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    assert.deepEqual(errors,[]);console.log('Plan markup browser passed: six types, endpoints, body drag, callout text/target, text editing, style reuse, rotated resize, undo/redo, duplication/deletion, isolation, lock, visibility, zoom/rotation, floor scoping, save/export and server restart.');
  } finally {
    if(cdp)await cdp('Browser.close').catch(()=>{});ws?.close();browser?.unref();await stop();
    const resolved=path.resolve(temp);assert.ok(resolved.startsWith(path.resolve(os.tmpdir())+path.sep)&&path.basename(resolved).startsWith('9e71-markups-'));
    await fs.rm(resolved,{recursive:true,force:true,maxRetries:10,retryDelay:250});
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
