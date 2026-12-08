// Native Firefox clipboard input, isolated browser profile, database and floor coverings.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const {spawn} = require('node:child_process');

(async () => {
  const root = path.resolve(__dirname, '..');
  const temp = await fs.mkdtemp(path.join(os.tmpdir(), '9e71-firefox-paste-'));
  let server, browser, ws, origin, bidi;
  const start = (child, pattern) => new Promise((resolve, reject) => {
    let output = '';
    const timer = setTimeout(() => reject(Error('Startup timeout: ' + output)), 30000);
    const read = chunk => { output += chunk; const match = output.match(pattern); if (match) { clearTimeout(timer); resolve(match[0]); } };
    child.stdout.on('data', read); child.stderr.on('data', read);
    child.on('error', error => { clearTimeout(timer); reject(error); });
    child.on('exit', code => { clearTimeout(timer); reject(Error('Process exited ' + code + ': ' + output)); });
  });
  try {
    server = spawn(path.join(root, '.venv/Scripts/python.exe'), ['tools/rooms.py', 'review', '--port', '0',
      '--annotations-db', path.join(temp, 'annotations.sqlite3'), '--floor-coverings-dir', path.join(temp, 'coverings'),
      '--room-names-file',path.join(temp,'room-names.json'),'--test-shutdown'], {cwd: root, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe']});
    origin = await start(server, /http:\/\/127\.0\.0\.1:\d+/);
    const executable = process.env.FIREFOX_PATH || 'C:/Program Files/Mozilla Firefox/firefox.exe';
    await fs.access(executable);
    const profile = path.join(temp, 'profile'); await fs.mkdir(profile);
    await fs.writeFile(path.join(profile, 'user.js'), 'user_pref("browser.aboutwelcome.enabled", false);\nuser_pref("browser.shell.checkDefaultBrowser", false);\nuser_pref("browser.startup.homepage_override.mstone", "ignore");\n');
    browser = spawn(executable, ['--headless', '--no-remote', '--profile', profile, '--remote-debugging-port', '0', 'about:blank'],
      {windowsHide: true, stdio: ['ignore', 'pipe', 'pipe']});
    const address = await start(browser, /ws:\/\/127\.0\.0\.1:\d+/);
    ws = new WebSocket(address + '/session');
    await new Promise((resolve, reject) => { ws.onopen = resolve; ws.onerror = reject; });
    let next = 0; const pending = new Map();
    ws.onmessage = event => {
      const message = JSON.parse(event.data), task = pending.get(message.id);
      if (!task) return;
      pending.delete(message.id); clearTimeout(task.timer);
      message.type === 'error' ? task.reject(Error(task.method + ': ' + message.message)) : task.resolve(message.result);
    };
    bidi = (method, params = {}) => new Promise((resolve, reject) => {
      const id = ++next, timer = setTimeout(() => { pending.delete(id); reject(Error(method + ' timeout')); }, 20000);
      pending.set(id, {method, resolve, reject, timer}); ws.send(JSON.stringify({id, method, params}));
    });
    const session = await bidi('session.new', {capabilities: {alwaysMatch: {}}});
    let context;
    for (let i = 0; i < 100; i++) {
      const {contexts} = await bidi('browsingContext.getTree');
      context = contexts.find(item => typeof item.context === 'string')?.context;
      if (context) break;
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    assert.ok(context, 'Firefox startup context ready: ' + JSON.stringify(await bidi('browsingContext.getTree')) + ' ' + JSON.stringify(session));
    const evaluate = async expression => {
      const result = await bidi('script.evaluate', {expression: `(async()=>JSON.stringify(await (${expression})))()`, target: {context}, awaitPromise: true, userActivation: true});
      if (result.type === 'exception') throw Error(result.exceptionDetails.text);
      return result.result.type === 'undefined' ? undefined : JSON.parse(result.result.value);
    };
    const until = async (expression, label) => {
      for (let i = 0; i < 100; i++) { if (await evaluate(expression)) return; await new Promise(resolve => setTimeout(resolve, 100)); }
      throw Error(label + ': ' + await evaluate(`$('object-reference-status')?.textContent`));
    };
    const click = async selector => {
      const point = await evaluate(`(()=>{const el=document.querySelector(${JSON.stringify(selector)});el.scrollIntoView({block:'center'});const r=el.getBoundingClientRect();return {x:Math.round(r.x+r.width/2),y:Math.round(r.y+r.height/2)};})()`);
      await bidi('input.performActions', {context, actions: [{type: 'pointer', id: 'mouse', parameters: {pointerType: 'mouse'}, actions: [
        {type: 'pointerMove', x: point.x, y: point.y, origin: 'viewport'}, {type: 'pointerDown', button: 0}, {type: 'pointerUp', button: 0}]}]});
    };
    const paste = () => bidi('input.performActions', {context, actions: [{type: 'key', id: 'keyboard', actions: [
      {type: 'keyDown', value: '\uE009'}, {type: 'keyDown', value: 'v'}, {type: 'keyUp', value: 'v'}, {type: 'keyUp', value: '\uE009'}]}]});
    const copyImage = color => evaluate(`(async()=>{const c=document.createElement('canvas');c.width=40;c.height=30;const x=c.getContext('2d');x.fillStyle=${JSON.stringify(color)};x.fillRect(0,0,40,30);await navigator.clipboard.write([new ClipboardItem({'image/png':await new Promise(r=>c.toBlob(r,'image/png'))})]);return true;})()`);
    const savedCoverings = async () => (await fetch(origin + '/api/floor-coverings')).json();
    await bidi('browsingContext.navigate', {context, url: origin, wait: 'complete'});
    await until(`typeof annotationEditor!=='undefined'&&annotationEditor.initialized&&floorCoverings.initialized`, 'editor ready');
    await evaluate(`(()=>{selectSpace('F1-A-01');newEditorObject([[500,700],[700,700],[700,850],[500,850]],'rectangle');globalThis.pasteEvents=[];document.addEventListener('paste',e=>pasteEvents.push({trusted:e.isTrusted,target:e.target.id}),true);globalThis.clipboardReads=0;Object.defineProperty(navigator.clipboard,'read',{value:()=>{clipboardReads++;throw Error('Unexpected async clipboard read');}});return true;})()`);
    const before = await savedCoverings();
    await click('#object-reference-preview');
    assert.equal(await evaluate('document.activeElement.id'), 'object-reference-paste-target');
    await click('#object-reference-paste');
    assert.equal(await evaluate('document.activeElement.id'), 'object-reference-paste-target');
    assert.equal(await evaluate('clipboardReads'), 0, 'Paste never requests clipboard.read or its delayed prompt');
    await copyImage('#cf9e5b'); await paste();
    await until(`!annotationEditor.referenceImports.size&&!!activeAnnotation().data.reference_image_id`, 'native Firefox image paste imports');
    const firstImage = await evaluate('activeAnnotation().data.reference_image_id');
    assert.equal(await evaluate('pasteEvents.at(-1).trusted'), true, 'real browser paste, not a synthetic event');
    assert.equal(await evaluate('pasteEvents.at(-1).target'), 'object-reference-paste-target');
    assert.deepEqual(await savedCoverings(), before, 'object paste leaves floor coverings unchanged');
    await copyImage('#367882');
    await evaluate(`$('object-reference-preview').focus()`); await paste();
    await until(`!annotationEditor.referenceImports.size&&activeAnnotation().data.reference_image_id!==${JSON.stringify(firstImage)}`, 'Ctrl+V on a populated preview replaces the object reference');
    assert.deepEqual(await savedCoverings(), before);
    await evaluate(`$('object-notes').focus()`);
    await evaluate(`navigator.clipboard.writeText('Firefox native text paste')`); await paste();
    assert.equal(await evaluate(`$('object-notes').value`), 'Firefox native text paste');
    await copyImage('#bf2351');
    await evaluate(`$('annotation-save').focus()`); await paste();
    assert.equal(await evaluate('floorCoverings.importing'), false, 'unrelated editor focus cannot import flooring');
    assert.deepEqual(await savedCoverings(), before);
    await evaluate(`$('plan').focus()`); await paste();
    await until(`!floorCoverings.importing&&!!coveringDraft()?.data.asset_id&&![...floorCoverings.drafts.values()].some(d=>d.saving||coveringDirty(d))`, 'explicit plan paste still saves a covering in Firefox');
    assert.ok((await savedCoverings()).assignments['floor1/F1-A-01'].asset_id);
    assert.equal(await evaluate('clipboardReads'), 0);
    console.log(`Firefox ${session.capabilities.browserVersion}: native image/text Ctrl+V, preview focus, replacement, no async clipboard reads, object/floor paste isolation and explicit plan paste passed.`);
  } finally {
    if (bidi) { try { await bidi('browser.close'); } catch {} }
    ws?.close();
    if (browser && browser.exitCode === null) browser.kill();
    if (server && origin) {
      try {
        const state = await (await fetch(origin + '/api/state')).json();
        await fetch(origin + '/api/test/shutdown', {method: 'POST', headers: {'Content-Type': 'application/json', Origin: origin, 'X-Review-Token': state.token}, body: '{}'});
      } finally { server.stdout.destroy(); server.stderr.destroy(); server.unref(); }
    } else if (server) server.kill();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
