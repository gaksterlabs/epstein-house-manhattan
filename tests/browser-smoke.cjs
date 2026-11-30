// Real Chrome/WebGL smoke test using only Node's built-in CDP WebSocket client.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const os = require('node:os');
const {spawn} = require('node:child_process');
const {pathToFileURL} = require('node:url');

(async () => {
  const root = path.resolve(__dirname, '..');
  // Keep generated previews separate from preserved source artefacts.
  const previewDir = path.join(root, '.asset-work', 'browser-previews');
  const temp = await fs.mkdtemp(path.join(os.tmpdir(), 'house-viewer-test-'));
  let child, ws;
  try {
    let html = await fs.readFile(path.join(root, '3d-models/9E71_3d_viewer_offline.html'), 'utf8');
    // Instrument a temporary copy; production has no test/debug global.
    html = html.replace('  theme(); buildWalls(); sync(); size(); view("iso");',
      '  window.__viewerTest = {walk,camera,controls,stepWalk,enterWalk,exitWalk,changeFloor,jumpToRoom,updateWalker,L,root,renderer};\n  theme(); buildWalls(); sync(); size(); view("iso");');
    html = html.replace(/<link[^>]*fonts.googleapis.com[^>]*>/, '');
    const pageFile = path.join(temp, 'viewer.html');
    await fs.writeFile(pageFile, html);
    const candidates = [process.env.CHROME_PATH, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean);
    let executable;
    for (const candidate of candidates) { try { await fs.access(candidate); executable = candidate; break; } catch {} }
    if (!executable) throw new Error('Chrome/Edge not found. Set CHROME_PATH to a Chromium browser executable.');
    child = spawn(executable, ['--headless=new', '--no-sandbox', '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--disable-extensions', '--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--remote-debugging-port=0', `--user-data-dir=${path.join(temp,'profile')}`, 'about:blank'], {stdio:'ignore', windowsHide:true});
    let port;
    for (let i = 0; i < 150; i++) {
      try { port = +(await fs.readFile(path.join(temp, 'profile', 'DevToolsActivePort'), 'utf8')).split('\n')[0]; break; } catch { await new Promise(r => setTimeout(r,100)); }
    }
    assert.ok(port, 'Chrome starts its test debugging endpoint');
    const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    ws = new WebSocket(pages.find(p => p.type === 'page').webSocketDebuggerUrl);
    await new Promise((resolve,reject) => { ws.onopen = resolve; ws.onerror = reject; });
    let nextId = 1; const pending = new Map(), exceptions = [];
    ws.onmessage = event => {
      const msg = JSON.parse(event.data);
      if (process.env.DEBUG_BROWSER) console.error('CDP received', msg.id || msg.method);
      if (msg.method === 'Runtime.exceptionThrown') exceptions.push(msg.params.exceptionDetails.text + ': ' + msg.params.exceptionDetails.exception?.description);
      if (msg.id && pending.has(msg.id)) { const {resolve,reject,timer} = pending.get(msg.id); clearTimeout(timer); pending.delete(msg.id); msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result); }
    };
    const cdp = (method, params = {}) => new Promise((resolve,reject) => {
      const id = nextId++, timer = setTimeout(() => { pending.delete(id); reject(new Error(`CDP timeout: ${method}`)); }, 20000);
      pending.set(id, {resolve,reject,timer}); if (process.env.DEBUG_BROWSER) console.error('CDP sending', id, method); ws.send(JSON.stringify({id,method,params}));
    });
    const evaluate = async expression => {
      const r = await cdp('Runtime.evaluate', {expression, returnByValue:true, awaitPromise:true});
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
      return r.result.value;
    };
    if (process.env.DEBUG_BROWSER) console.error('Browser', await cdp('Browser.getVersion'));
    await cdp('Runtime.enable');
    await cdp('Page.enable');
    await cdp('Emulation.setDeviceMetricsOverride', {width:1360,height:900,deviceScaleFactor:1,mobile:false});
    await cdp('Page.navigate', {url:pathToFileURL(pageFile).href});
    for (let i = 0; i < 100; i++) {
      if (await evaluate('!!window.__viewerTest')) break;
      await new Promise(r => setTimeout(r,100));
    }
    assert.equal(await evaluate('!!window.__viewerTest'), true, 'viewer initializes with WebGL');
    const before = await evaluate('({p:__viewerTest.camera.position.toArray(),t:__viewerTest.controls.target.toArray(),fov:__viewerTest.camera.fov})');
    await evaluate('document.querySelector("#walk-toggle").click()');
    assert.equal(await evaluate('__viewerTest.walk.active'), true);
    assert.equal(await evaluate('document.querySelector("#room-code").textContent'), 'A');
    assert.equal(await evaluate('__viewerTest.camera.fov'), 70);
    assert.equal(await evaluate('Object.values(__viewerTest.L).filter(o=>o.g.visible).length'), 1);
    assert.ok(await evaluate('Math.abs(__viewerTest.camera.position.y - (M.levels[1].z + WalkGeometry.EYE_HEIGHT)) < 1e-8'));
    const startY = await evaluate('__viewerTest.walk.y');
    await cdp('Input.dispatchKeyEvent', {type:'keyDown',key:'ArrowUp',code:'ArrowUp',windowsVirtualKeyCode:38});
    assert.equal(await evaluate('__viewerTest.walk.keys.has("ArrowUp")'), true);
    // Step deterministically: headless compositor scheduling varies across hosts.
    await evaluate('__viewerTest.stepWalk(.05)');
    await cdp('Input.dispatchKeyEvent', {type:'keyUp',key:'ArrowUp',code:'ArrowUp',windowsVirtualKeyCode:38});
    assert.ok(await evaluate(`__viewerTest.walk.y > ${startY} + .1`), 'arrow up walks forward');
    await cdp('Input.dispatchMouseEvent', {type:'mousePressed',x:500,y:400,button:'left',clickCount:1});
    await cdp('Input.dispatchMouseEvent', {type:'mouseMoved',x:540,y:420,button:'left',buttons:1});
    await cdp('Input.dispatchMouseEvent', {type:'mouseReleased',x:540,y:420,button:'left',clickCount:1});
    assert.ok(await evaluate('__viewerTest.walk.yaw >= .15 && __viewerTest.walk.pitch < -.15'), 'drag changes heading and pitch');
    await cdp('Input.dispatchKeyEvent', {type:'keyDown',key:'ArrowRight',code:'ArrowRight',windowsVirtualKeyCode:39});
    await evaluate('__viewerTest.stepWalk(.05)');
    await cdp('Input.dispatchKeyEvent', {type:'keyUp',key:'ArrowRight',code:'ArrowRight',windowsVirtualKeyCode:39});
    assert.ok(await evaluate('__viewerTest.walk.yaw > 0'), 'right arrow turns');
    await cdp('Input.dispatchKeyEvent', {type:'keyDown',key:'PageUp',code:'PageUp',windowsVirtualKeyCode:33});
    assert.equal(await evaluate('__viewerTest.walk.index'), 2, 'Page Up changes floor');
    await cdp('Input.dispatchKeyEvent', {type:'keyDown',key:'PageUp',code:'PageUp',windowsVirtualKeyCode:33,autoRepeat:true});
    assert.equal(await evaluate('__viewerTest.walk.index'), 2, 'held floor key does not skip floors');
    await cdp('Input.dispatchKeyEvent', {type:'keyUp',key:'PageUp',code:'PageUp',windowsVirtualKeyCode:33});
    await evaluate('__viewerTest.changeFloor(6); __viewerTest.changeFloor(7)');
    assert.equal(await evaluate('__viewerTest.walk.index'), 6, 'floor range is clamped');
    await evaluate('__viewerTest.changeFloor(0); __viewerTest.changeFloor(-1)');
    assert.equal(await evaluate('__viewerTest.walk.index'), 0);
    // Exercise the real selectors and every coded area, including repeated letters.
    const visits = await evaluate(`(() => { let count=0; for(let i=0;i<M.levels.length;i++) { __viewerTest.changeFloor(i); WALK_DATA[M.levels[i].key].forEach((r,j)=>{ if(!r.code)return; __viewerTest.jumpToRoom(String(j)); if(document.querySelector('#room-code').textContent!==r.code)throw Error(M.levels[i].key+':'+r.code); count++; }); } return count; })()`);
    assert.ok(visits > 50);
    await evaluate('__viewerTest.changeFloor(1); __viewerTest.walk.x=25; __viewerTest.walk.y=5; __viewerTest.updateWalker()');
    assert.ok(await evaluate('Math.abs(__viewerTest.camera.position.y-(4.4+WalkGeometry.EYE_HEIGHT)) < 1e-8'));
    assert.equal(await evaluate('document.querySelector("#room-code").textContent'), '—');
    await evaluate('__viewerTest.walk.x=30.3; __viewerTest.walk.y=15; __viewerTest.updateWalker()');
    assert.equal(await evaluate('document.querySelector("#walk-location").textContent.includes("partition")'), true);
    assert.equal(await evaluate('__viewerTest.L["1"].walls.children[0].material.opacity'), .18);
    await evaluate('document.querySelector("#letters").dispatchEvent(new Event("change"))');
    assert.equal(await evaluate('__viewerTest.L["1"].letters.visible'), false, 'orbit labels stay hidden while walking');
    // Relocate with the actual minimap click handler.
    const mapPoint = await evaluate(`(() => { const r=document.querySelector('#walk-map').getBoundingClientRect(); return {x:r.left+(60+39*4)/320*r.width,y:r.top+(440-15*4)/460*r.height}; })()`);
    await cdp('Input.dispatchMouseEvent', {type:'mousePressed',...mapPoint,button:'left',clickCount:1});
    await cdp('Input.dispatchMouseEvent', {type:'mouseReleased',...mapPoint,button:'left',clickCount:1});
    assert.equal(await evaluate('document.querySelector("#room-code").textContent'), 'A');
    // Form focus and window blur release movement; no stuck keys after tabbing away.
    await evaluate('__viewerTest.walk.keys.add("ArrowUp"); document.querySelector("#walk-floor").focus()');
    assert.equal(await evaluate('__viewerTest.walk.keys.size'), 0);
    await evaluate('__viewerTest.walk.keys.add("ArrowUp"); window.dispatchEvent(new Event("blur"))');
    assert.equal(await evaluate('__viewerTest.walk.keys.size'), 0);
    await cdp('Input.dispatchKeyEvent', {type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
    assert.equal(await evaluate('__viewerTest.walk.active'), false);
    const after = await evaluate('({p:__viewerTest.camera.position.toArray(),t:__viewerTest.controls.target.toArray(),fov:__viewerTest.camera.fov})');
    after.p.forEach((v,i)=>assert.ok(Math.abs(v-before.p[i])<1e-7));
    after.t.forEach((v,i)=>assert.ok(Math.abs(v-before.t[i])<1e-7));
    assert.equal(after.fov,before.fov);
    // Saved spread/visibility and wall-height controls survive entering and leaving.
    await evaluate(`document.querySelector('#spread').value=12; document.querySelector('#spread').dispatchEvent(new Event('input')); document.querySelector('#wallh').value=40; document.querySelector('#wallh').dispatchEvent(new Event('input')); __viewerTest.enterWalk(1)`);
    assert.equal(await evaluate('__viewerTest.L["1"].g.position.y'), 0);
    assert.equal(await evaluate('document.querySelector("#wallh").disabled'), true);
    await evaluate('__viewerTest.exitWalk()');
    assert.equal(await evaluate('__viewerTest.L["1"].g.position.y'), 12);
    assert.equal(await evaluate('document.querySelector("#wallh").value'), '40');
    await evaluate('__viewerTest.enterWalk(1); __viewerTest.jumpToRoom(String(WALK_DATA["1"].findIndex(r=>r.code==="D"))); __viewerTest.walk.yaw=.5; __viewerTest.walk.pitch=-.16; __viewerTest.updateWalker(); new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    const screenshot = await cdp('Page.captureScreenshot', {format:'png'});
    await fs.mkdir(previewDir, {recursive:true});
    await fs.writeFile(path.join(previewDir,'walkthrough-preview.png'), Buffer.from(screenshot.data,'base64'));
    // Check compact layout, then restore the desktop preview.
    await cdp('Emulation.setDeviceMetricsOverride', {width:680,height:900,deviceScaleFactor:1,mobile:false});
    assert.ok(await evaluate('document.querySelector("#stage").clientHeight > 200'));
    assert.equal(await evaluate('document.documentElement.scrollWidth > innerWidth'), false);
    await cdp('Emulation.setDeviceMetricsOverride', {width:390,height:844,deviceScaleFactor:1,mobile:false});
    assert.equal(await evaluate('document.documentElement.scrollWidth > innerWidth'), false);
    const mobileScreenshot = await cdp('Page.captureScreenshot', {format:'png'});
    await fs.writeFile(path.join(previewDir,'walkthrough-mobile-preview.png'), Buffer.from(mobileScreenshot.data,'base64'));
    // Exercise the original entry point and its redirect to the relocated index.
    await cdp('Emulation.setDeviceMetricsOverride', {width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    await cdp('Page.navigate', {url:pathToFileURL(path.join(root,'index.html')).href});
    for (let i=0;i<100;i++) {
      if (await evaluate('!!document.querySelector("#plan-image")?.naturalWidth')) break;
      await new Promise(r=>setTimeout(r,100));
    }
    assert.equal(await evaluate('document.querySelectorAll("[data-floor]").length'), 7);
    assert.ok(await evaluate('location.pathname.endsWith("/house-plan/index.html")'), 'root index redirects');
    assert.ok(await evaluate('document.querySelector("#plan-image").naturalWidth > 0'), 'SVG preview loads from a file URL');
    for (let i=0;i<7;i++) {
      await evaluate(`document.querySelector('[data-floor="${i}"]').click()`);
      assert.equal(await evaluate('document.querySelector("#open-file").getAttribute("href")'), i===0 ? 'Cellar/EFTA00000771-000.png' : `${['Cellar','1st','2nd','3rd','4th','5th','6th'][i]}/9E71_floor${i}_plan.svg`);
      assert.equal(await evaluate('document.querySelector("[data-format=svg]").disabled'), i===0);
    }
    await evaluate('document.querySelector("[data-format=trace]").click()');
    assert.equal(await evaluate('document.querySelector("#open-file").getAttribute("href")'), '6th/9E71_floor6_trace_check.jpg');
    await evaluate('document.querySelector("[data-format=source]").click(); document.querySelector("#zoom-in").click()');
    assert.equal(await evaluate('document.querySelector("#zoom-value").textContent'), '150%');
    await evaluate('document.querySelector("[data-format=pdf]").click()');
    assert.equal(await evaluate('document.querySelector("#pdf-frame").getAttribute("src")'), '6th/EFTA00000777.pdf');
    assert.equal(await evaluate('document.querySelector("#pdf-frame").hidden'), false);
    await evaluate('document.querySelector("[data-format=svg]").click(); document.querySelector("#model-tab").click()');
    assert.equal(await evaluate('document.querySelector("#model-frame").getAttribute("src")'), '../3d-models/9E71_3d_viewer_offline.html');
    await evaluate('window.__keptFrame=document.querySelector("#model-frame"); document.querySelector("#plans-tab").click(); document.querySelector("#model-tab").click()');
    assert.equal(await evaluate('document.querySelector("#model-frame") === window.__keptFrame'), true, 'model iframe is retained between tabs');
    assert.equal(await evaluate('document.querySelector("#model-panel").hidden'), false);
    await evaluate('document.querySelector("#plans-tab").click(); document.querySelector(\'[data-floor="1"]\').click()');
    for (let i=0;i<100;i++) {
      if (await evaluate('!!document.querySelector("#plan-image")?.naturalWidth')) break;
      await new Promise(r=>setTimeout(r,100));
    }
    await evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    const indexScreenshot = await cdp('Page.captureScreenshot', {format:'png'});
    await fs.writeFile(path.join(previewDir,'index-preview.png'), Buffer.from(indexScreenshot.data,'base64'));
    await cdp('Emulation.setDeviceMetricsOverride', {width:390,height:844,deviceScaleFactor:1,mobile:false});
    assert.equal(await evaluate('document.documentElement.scrollWidth > innerWidth'), false, 'index fits a narrow screen');
    const compactIndexScreenshot = await cdp('Page.captureScreenshot', {format:'png'});
    await fs.writeFile(path.join(previewDir,'index-mobile-preview.png'), Buffer.from(compactIndexScreenshot.data,'base64'));
    assert.deepEqual(exceptions, [], 'no browser runtime errors');
    console.log(`Browser smoke passed: real keyboard input, ${visits} coded areas, seven floors, eye height, focus cleanup, orbit restoration and compact layout. Previews: ${previewDir}`);
    console.log('Index smoke passed: file-URL previews, seven floors, format switching, zoom, PDF embedding, retained 3D iframe and compact layout.');
    await cdp('Browser.close').catch(()=>{});
  } finally {
    if (ws) ws.close();
    if (child && child.exitCode === null) child.kill();
    // The resolved cleanup target must be inside the OS temporary directory.
    const resolved = path.resolve(temp), base = path.resolve(os.tmpdir()) + path.sep;
    if (!resolved.toLowerCase().startsWith(base.toLowerCase())) throw new Error('Unsafe temporary cleanup target');
    await fs.rm(resolved, {recursive:true,force:true,maxRetries:8,retryDelay:250}).catch(()=>{});
  }
})().catch(error => { console.error(error); process.exitCode=1; });
