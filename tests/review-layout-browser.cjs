// Native Chromium input and a disposable database: never write owner annotations.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const {spawn} = require('node:child_process');

(async () => {
  const root = path.resolve(__dirname, '..'), temp = await fs.mkdtemp(path.join(os.tmpdir(), '9e71-editor-'));
  const database = path.join(temp, 'annotations.sqlite3');
  let server, browser, ws, origin, closeBrowser;
  async function startServer() {
    server = spawn(path.join(root, '.venv/Scripts/python.exe'), ['tools/rooms.py', 'review', '--port', '0', '--annotations-db', database, '--test-shutdown'], {cwd: root, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe']});
    origin = await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(Error('Review server startup timeout')), 60000); let output = '';
      server.stdout.on('data', chunk => { output += chunk; const m = output.match(/http:\/\/127\.0\.0\.1:\d+/); if (m) { clearTimeout(timer); resolve(m[0]); } });
      server.stderr.on('data', chunk => { output += chunk; });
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
      if(selector.startsWith('#gallery '))await evaluate("document.querySelector('#reference-thumbnails').click()");
      const point = await evaluate(`(()=>{const el=document.querySelector(${JSON.stringify(selector)});if(!el)throw Error('Missing ${selector}');for(let p=el.parentElement;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true;el.scrollIntoView({block:'center'});const r=el.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()`);
      await clickAt(point);
    };
    const planPoint = async (x, y) => evaluate(`(()=>{document.querySelector('#viewport').scrollIntoView({block:'center'});const p=new DOMPoint(${x},${y}).matrixTransform(document.querySelector('#plan').getScreenCTM());return {x:p.x,y:p.y};})()`);
    const key = async (name, shift = false, text, modifiers = 0) => { for (const type of ['keyDown', 'keyUp']) await cdp('Input.dispatchKeyEvent', {type, key: name, modifiers: modifiers | (shift ? 8 : 0), ...({Enter:13,Escape:27}[name] ? {windowsVirtualKeyCode: {Enter:13,Escape:27}[name]} : modifiers && /^[a-z]$/i.test(name) ? {windowsVirtualKeyCode:name.toUpperCase().charCodeAt(0)} : {}), ...(type === 'keyDown' && text ? {text} : {})}); };
    const selectValue = (selector, value) => evaluate(`document.querySelector(${JSON.stringify(selector)}).value=${JSON.stringify(value)};document.querySelector(${JSON.stringify(selector)}).dispatchEvent(new Event('change'))`);
    const snapshot = async () => (await fetch(origin + '/api/editor')).json();
    const apiPost = async (route, body) => { const state = await (await fetch(origin + '/api/state')).json(); const response = await fetch(origin + route, {method: 'POST', headers: {'Content-Type': 'application/json', 'Origin': origin, 'X-Review-Token': state.token}, body: JSON.stringify(body)}); const value = await response.json(); assert.equal(response.status, 200, JSON.stringify(value)); return value; };
    await cdp('Runtime.enable'); await cdp('Page.enable');
    await cdp('Emulation.setDeviceMetricsOverride', {width: 1540, height: 1150, deviceScaleFactor: 1, mobile: false});
    await navigate( {url: origin});
    await until('typeof annotationEditor!=="undefined"&&annotationEditor.initialized&&document.querySelectorAll("#gallery .annotate-photo").length===56', 'A photos selectable');
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor1"', 'reference image loaded');

    const previews=path.join(root,'.asset-work/browser-previews');await fs.mkdir(previews,{recursive:true});
    const bounds=()=>evaluate(`(()=>{
      const rect=id=>{const r=document.getElementById(id).getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,bottom:r.bottom};};
      return {plan:rect('plan-panel'),pane:rect('reference-panel'),canvas:rect('viewport'),
        pageHeight:document.documentElement.scrollHeight,pageWidth:document.documentElement.scrollWidth,
        height:innerHeight,width:innerWidth,galleryScroll:document.querySelector('#gallery').scrollHeight>document.querySelector('#gallery').clientHeight};
    })()`);
    for(const [width,height] of [[1540,1150],[1216,944],[1024,768]]){
      await cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
      const b=await bounds();
      assert.ok(b.pageHeight<=height+1,'desktop page has no vertical scrolling '+JSON.stringify(b));
      assert.ok(b.pageWidth<=width+1,'desktop page has no horizontal scrolling');
      assert.ok(Math.abs(b.plan.y-b.pane.y)<2&&Math.abs(b.plan.height-b.pane.height)<2,'panes share top and bottom');
      assert.ok(b.canvas.height>height*.55,'plan occupies most of window');
      await fs.writeFile(path.join(previews,'review-layout-debug.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
      assert.ok(b.galleryScroll,'gallery scrolls within its pane '+JSON.stringify(b));
    }
    await cdp('Emulation.setDeviceMetricsOverride',{width:1216,height:944,deviceScaleFactor:1,mobile:false});
    await evaluate("document.querySelector('#room').value='F1-B';document.querySelector('#room').dispatchEvent(new Event('change'))");
    await until('[...document.querySelectorAll("#gallery img")].slice(0,10).every(i=>i.complete&&i.naturalWidth>0)','visible thumbnails loaded');
    await fs.writeFile(path.join(previews,'review-thumbnails.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await click('#gallery .annotate-photo');
    await until('document.querySelector("#selected-photo").complete&&document.querySelector("#selected-photo").naturalWidth>0','selected photo loads');
    assert.equal(await evaluate('annotationEditor.referenceView'),'photo','thumbnail opens the large photo');
    assert.equal(await evaluate('document.querySelector("#gallery-panel").hidden'),true);
    await evaluate(`const draft=annotationDraft('camera',annotationEditor.photoId);rememberAnnotation(draft);draft.data={...annotationFrame(),image_id:annotationEditor.photoId,x_px:400,y_px:700,heading_deg:30,fov_deg:60,cone_length_px:240,camera_space_id:null,confidence:'possible',notes:'Unsaved pane-switch test',annotator:''};syncAnnotationUI();document.querySelector('#photo-zoom').value=200;fitSelectedPhoto();`);
    const retained=()=>evaluate('JSON.stringify({photo:annotationEditor.photoId,object:annotationEditor.objectId,mode:annotationEditor.mode,draft:activeAnnotation(),zoom:$("photo-zoom").value,queue:annotationEditor.photoQueue,box})');
    const before=await retained();
    await evaluate("document.querySelector('.photo-view').scrollTop=60;document.querySelector('.photo-view').scrollLeft=20");
    const photoScroll=await evaluate("[document.querySelector('.photo-view').scrollTop,document.querySelector('.photo-view').scrollLeft]");
    await click('#reference-thumbnails');
    await evaluate("document.querySelector('#gallery').scrollTop=150;syncAnnotationUI()");
    assert.equal(await retained(),before,'thumbnails preserve active draft, queue, plan and photo zoom');
    assert.equal(await evaluate('annotationEditor.referenceView'),'thumbnails');
    await click('#reference-photo');
    assert.equal(await retained(),before,'photo view restores the same selection and draft');
    assert.deepEqual(await evaluate("[document.querySelector('.photo-view').scrollTop,document.querySelector('.photo-view').scrollLeft]"),photoScroll,'photo pan survives switching views');
    await click('#reference-thumbnails');
    assert.equal(await evaluate("document.querySelector('#gallery').scrollTop"),150,'gallery scroll survives switching views');
    await click('#reference-photo');
    await evaluate("document.querySelector('#photo-zoom').value=100;fitSelectedPhoto()");
    await fs.writeFile(path.join(previews,'review-photo.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await evaluate('selectEditorPhoto("EFTA00000090-000",false)');
    await until('document.querySelector("#selected-photo").complete&&document.querySelector("#selected-photo").naturalWidth>0','portrait reference loads');
    await fs.writeFile(path.join(previews,'review-photo-portrait.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    for(const [width,height] of [[1216,944],[1024,768],[430,1000]]){
      await cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width===430});
      assert.ok(await evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'controls fit '+width);
      if(width>900)assert.ok((await bounds()).pageHeight<=height+1,'photo view fits desktop height');
    }
    await click('#reference-thumbnails');
    await evaluate("document.querySelector('#folder-filter').append(new Option('Empty source folder','empty'));document.querySelector('#folder-filter').value='empty';const photos=state.photographs;state.photographs=[];renderGallery();state.photographs=photos");
    assert.equal(await evaluate('document.querySelector("#gallery-empty").hidden'),false,'empty filter results have a clear message');
    await evaluate("newEditorObject([[500,700],[700,700],[700,850],[500,850]],'rectangle');selectEditorObject(annotationEditor.objectId)");
    assert.equal(await evaluate('annotationEditor.referenceView'),'photo','selecting an object opens annotation controls');
    const object=await retained();await click('#reference-thumbnails');await click('#reference-photo');
    assert.equal(await retained(),object,'object drafts survive switching too');
    await click('#reference-objects');
    assert.equal(await retained(),object,'index preserves selection, drafts, queue and zoom');
    assert.equal(await evaluate('document.querySelector("#object-index-panel").hidden'),false);
    assert.equal(await evaluate('document.querySelector("#gallery-panel").hidden'),true);
    assert.equal(await evaluate('document.querySelector("#annotation-editor").hidden'),true);
    await evaluate(`globalThis.indexFixture=(()=>{
      const f=state.floors.find(f=>f.key==='floor2'),r=f.entities.find(r=>r.entity_type==='physical_space');
      const rings=r.geometry_px.type==='Polygon'?r.geometry_px.coordinates:r.geometry_px.coordinates[0],p=roomLabelPosition(rings);
      const photo=state.photographs.find(p=>p.candidate_floor===f.floor_id)?.image_id;
      for(const [id,floorKey,label,photoIds] of [['OBJ-INDEX-F1','floor1','Blue_checkered_chair',[]],['OBJ-INDEX-F2','floor2','Blue_checkered_chair',photo?[photo]:[]],['OBJ-INDEX-10','floor2','Chair_10',[]],['OBJ-INDEX-2','floor2','Chair_2',[]]]){
        const d=annotationDraft('furnishing',id);d.data={floor_key:floorKey,frame_sha256:state.floors.find(f=>f.key===floorKey).trace_sha256,
          label,shape_type:'rectangle',points_px:[[p.x-2,p.y-2],[p.x+2,p.y-2],[p.x+2,p.y+2],[p.x-2,p.y+2]],photo_ids:photoIds,notes:'Index test draft',confidence:'possible'};
      }
      annotationDraft('furnishing','OBJ-INDEX-F2').data.notes='Restored upholstery with blue checkered fabric and carved wooden legs. The finish needs closer inspection against the supporting photograph.'+String.fromCharCode(10)+'Second line: '+ 'LongUnbrokenReference'.repeat(8);
      syncAnnotationUI();return {room:r.entity_id,photo};
    })()`);
    const searchIndex=async value=>evaluate(`document.querySelector('#object-index-search').value=${JSON.stringify(value)};document.querySelector('#object-index-search').dispatchEvent(new Event('input'))`);
    const indexNames=()=>evaluate(`Array.from(document.querySelectorAll('#object-index-body tr'),r=>r.cells[1].textContent)`);
    await searchIndex('bLuE_CHECKERED');
    assert.deepEqual(await indexNames(),['Blue_checkered_chair','Blue_checkered_chair']);
    await click('#object-index-sort-floor');
    assert.deepEqual(await evaluate(`Array.from(document.querySelectorAll('#object-index-body tr'),r=>r.cells[0].textContent)`),['F1','F2']);
    await click('#object-index-sort-floor');
    assert.equal(await evaluate(`document.querySelector('#object-index-sort-floor').parentElement.getAttribute('aria-sort')`),'descending');
    assert.deepEqual(await evaluate(`Array.from(document.querySelectorAll('#object-index-body tr'),r=>r.cells[0].textContent)`),['F2','F1']);
    await searchIndex('Chair_'); await click('#object-index-sort-name');
    assert.deepEqual(await indexNames(),['Chair_2','Chair_10']);
    await click('#object-index-sort-name'); assert.deepEqual(await indexNames(),['Chair_10','Chair_2']);
    await click('#object-index-sort-room');
    assert.equal(await evaluate(`document.querySelector('#object-index-sort-room').parentElement.getAttribute('aria-sort')`),'ascending');
    await searchIndex('no such object'); assert.equal(await evaluate(`document.querySelector('#object-index-empty').hidden`),false);
    await searchIndex('Blue_checkered');
    assert.equal(await evaluate(`document.querySelector('#object-index-body tr[data-object-id="OBJ-INDEX-F2"]').cells[3].textContent`),await evaluate(`annotationDraft('furnishing','OBJ-INDEX-F2').data.notes`),'notes display verbatim including line breaks');
    await click('#object-index-sort-notes');
    assert.deepEqual(await evaluate(`Array.from(document.querySelectorAll('#object-index-body tr'),r=>r.dataset.objectId)`),['OBJ-INDEX-F1','OBJ-INDEX-F2']);
    await click('#object-index-sort-notes');
    assert.deepEqual(await evaluate(`Array.from(document.querySelectorAll('#object-index-body tr'),r=>r.dataset.objectId)`),['OBJ-INDEX-F2','OBJ-INDEX-F1']);
    await searchIndex('RESTORED UPHOLSTERY');
    assert.deepEqual(await indexNames(),['Blue_checkered_chair'],'notes are searchable');
    await searchIndex('Blue_checkered');
    await cdp('Emulation.setDeviceMetricsOverride',{width:1024,height:768,deviceScaleFactor:1,mobile:false});
    assert.ok((await bounds()).pageHeight<=769,'index fits desktop height');
    assert.ok(await evaluate(`(()=>{const cell=document.querySelector('#object-index-body tr[data-object-id="OBJ-INDEX-F2"]').cells[3],r=document.createRange();r.selectNodeContents(cell);return r.getClientRects().length>2&&cell.scrollWidth<=cell.clientWidth+1;})()`),'long notes and unbroken references wrap within their column');
    await fs.writeFile(path.join(previews,'review-object-index.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await cdp('Emulation.setDeviceMetricsOverride',{width:430,height:1000,deviceScaleFactor:1,mobile:true});
    assert.ok(await evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'index fits narrow screen');
    await click('#object-index-body tr[data-object-id="OBJ-INDEX-F2"] button');
    assert.equal(await evaluate('floor.key'),'floor2');
    assert.equal(await evaluate('entity.entity_id'),await evaluate('indexFixture.room'));
    assert.equal(await evaluate('annotationEditor.objectId'),'OBJ-INDEX-F2');
    assert.equal(await evaluate('annotationEditor.activeKind'),'furnishing');
    assert.equal(await evaluate('annotationEditor.referenceView'),'photo');
    assert.equal(await evaluate('annotationEditor.photoId'),await evaluate('indexFixture.photo||null'));
    assert.equal(await evaluate('annotationDraft("furnishing","OBJ-INDEX-F1").data.notes'),'Index test draft','other-floor draft survives navigation');
    await click('#reference-objects'); await click('#object-index-body tr[data-object-id="OBJ-INDEX-F1"] button');
    assert.equal(await evaluate('annotationEditor.photoId'),null,'unlinked object clears unrelated photo');
    assert.ok(await evaluate(`Array.from(document.querySelectorAll('button.icon-button')).every(b=>b.getAttribute('aria-label')&&b.title&&b.querySelector('svg[aria-hidden="true"]'))`),'icons retain accessible names and hover labels');
    assert.deepEqual(errors,[]);
    console.log('Compact review layout and Object Index passed: bounded panes, responsive table, search/sort, duplicate names, cross-floor navigation, linked photos, draft/queue/zoom/pan preservation and accessible controls.');
  } finally {
    if(closeBrowser)await closeBrowser().catch(()=>{});ws?.close();browser?.unref();await stopServer();
    const resolved = path.resolve(temp), tempRoot = path.resolve(os.tmpdir()) + path.sep;
    assert.ok(resolved.startsWith(tempRoot) && path.basename(resolved).startsWith('9e71-editor-'), 'cleanup restricted to this test directory');
    await fs.rm(resolved, {recursive: true, force: true, maxRetries: 10, retryDelay: 250});
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
