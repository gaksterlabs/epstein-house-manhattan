// Smoke test against a disposable review database and a real WebGL preview.
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const fs = require('node:fs/promises');
const path = require('node:path');
const {randomUUID} = require('node:crypto');

(async () => {
  const root = path.resolve(__dirname,'..'), work = path.join(root,'.asset-work');
  const temp = path.join(work,`issues-test-${randomUUID()}-reconstruction`);
  const profile = path.join(temp,'profile'), database = path.join(temp,'annotations.sqlite3');
  const photo = path.join(temp,'reference.png');
  const sleep = ms => new Promise(resolve => setTimeout(resolve,ms));
  let browser, server, origin, ws, command;
  const children = [];
  const launch = (...args) => { const child = spawn(...args); children.push(child); return child; };
  async function until(check, label) {
    for (let i=0;i<240;i++) { const result=await check(); if(result)return result; await sleep(125); }
    throw Error(label);
  }
  try {
    await fs.mkdir(temp);
    await fs.writeFile(photo, Buffer.from('iVBORw0KGgoAAAANSUhEUgAAABAAAAAMCAIAAADkharWAAAAGklEQVR4nGMsmbqWgRTARJJqhlENxIHhEKwACHsBzuuRRn0AAAAASUVORK5CYII=','base64'));
    const source = path.resolve(process.env.BUILDING_PREVIEW_DIR || path.join(work,'building-reconstruction'),'index.html');
    const html = await fs.readFile(source,'utf8');
    assert.ok(html.includes('// BUILDING_PREVIEW_READY'), 'Rebuild the working preview first');
    await fs.writeFile(path.join(temp,'index.html'), html.replace('// BUILDING_PREVIEW_READY',
      'window.issueTest={camera,walk,setWalk,renderer,groups};'));
    server = launch(path.join(root,'.venv/Scripts/python.exe'),['tools/rooms.py','review','--port','0','--annotations-db',database,'--test-shutdown'],
      {cwd:root,windowsHide:true,stdio:['ignore','pipe','pipe']});
    let logs = '';
    server.stdout.on('data',chunk=>{logs+=chunk;});server.stderr.on('data',chunk=>{logs+=chunk;});
    origin = await until(()=>{
      if(server.exitCode!==null)throw Error(logs);
      return logs.match(/http:\/\/127\.0\.0\.1:\d+/)?.[0];
    },'Review server did not start');
    const options = [process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe',
      'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean);
    const chrome = (await Promise.all(options.map(async p => {try{await fs.access(p);return p;}catch{return null;}}))).find(Boolean);
    assert.ok(chrome,'Install Chrome or Edge');
    browser = launch(chrome,['--headless=new','--no-sandbox','--disable-background-networking','--disable-extensions',
      '--enable-unsafe-swiftshader','--use-angle=swiftshader','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],
      {windowsHide:true,stdio:'ignore'});
    const port = await until(async()=>{try{return +(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];}catch{return null;}},'Chromium did not start');
    const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    ws = new WebSocket(pages.find(page=>page.type==='page').webSocketDebuggerUrl);
    await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
    const pending = new Map(), exceptions = [];
    let seq=0;
    ws.onmessage = event => {
      const message=JSON.parse(event.data), callback=pending.get(message.id);
      if(message.method==='Runtime.exceptionThrown')exceptions.push(message.params.exceptionDetails);
      if(callback){pending.delete(message.id);callback(message);}
    };
    command = (method,params={}) => new Promise((resolve,reject) => {
      const id=++seq, timeout=setTimeout(()=>{pending.delete(id);reject(Error(`${method} timed out`));},60000);
      pending.set(id,message=>{clearTimeout(timeout);message.error?reject(Error(message.error.message)):resolve(message.result);});
      ws.send(JSON.stringify({id,method,params}));
    });
    const evaluate = async expression => {
      const answer=await command('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
      if(answer.exceptionDetails)throw Error(answer.exceptionDetails.exception?.description||expression);
      return answer.result.value;
    };
    await command('Runtime.enable');
    await command('Emulation.setDeviceMetricsOverride',{width:1440,height:900,deviceScaleFactor:1,mobile:false});
    const page = `${origin}/.asset-work/${path.basename(temp)}/index.html`;
    const served = await fetch(page);
    assert.equal(served.status,200,'Review server serves the instrumented building preview');
    await served.body.cancel();
    const click = selector => evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`);
    const ready = () => until(()=>evaluate('!!window.issueTest && !document.querySelector("#issues-toggle").hidden'),'3D issue controls unavailable');
    await command('Page.navigate',{url:page});await ready();
    // Aim at the landing floor so the pin is independent of walls across the well.
    assert.equal(await evaluate(`issueTest.setWalk(true,{key:'floor2',x:6.8,y:12.3,offset:0,facing:{yaw:.12,pitch:-.75}})`),true);
    await click('#issues-toggle');
    await until(()=>evaluate('!document.querySelector("#issue-flag").disabled'),'Issue list failed to load');
    await click('#issue-flag');
    await command('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape'});
    await command('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape'});
    assert.equal(await evaluate('issueTest.walk.active && document.querySelector("#issue-placement").hidden'),true);
    await click('#issue-flag');
    const coords = await evaluate(`(()=>{const r=issueTest.renderer.domElement.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2};})()`);
    await command('Input.dispatchMouseEvent',{...coords,type:'mousePressed',button:'left',clickCount:1});
    await command('Input.dispatchMouseEvent',{...coords,type:'mouseReleased',button:'left',clickCount:1});
    assert.equal(await evaluate('!document.querySelector("#issue-form").hidden && document.activeElement.id==="issue-note"'),true);
    await command('Input.insertText',{text:'Check the gallery floor from this landing.'});
    const {root:doc} = await command('DOM.getDocument');
    const {nodeId} = await command('DOM.querySelector',{nodeId:doc.nodeId,selector:'#issue-photos'});
    await command('DOM.setFileInputFiles',{nodeId,files:[photo]});
    const saved = await evaluate('issueTest.camera.position.toArray()');
    await click('#issue-fields button[type=submit]');
    await until(()=>evaluate('!!document.querySelector("#issue-list button")'),'Issue failed to save');
    const state = await (await fetch(`${origin}/api/building-issues`)).json();
    assert.equal(state.issues.length,1);
    assert.equal(state.issues[0].floor,'floor2');
    assert.equal(state.issues[0].photos.length,1);
    await command('Page.navigate',{url:page});await ready();await click('#issues-toggle');
    await until(()=>evaluate('document.querySelector("#issue-detail img")?.naturalWidth>0'),'Reference photo did not reload');
    await click('#issue-jump');
    assert.equal(await evaluate('issueTest.walk.active && issueTest.walk.level.key==="floor2"'),true);
    assert.deepEqual(await evaluate('issueTest.camera.position.toArray()'),saved);
    assert.equal(await evaluate('issueTest.walk.state.yaw'),.12);
    assert.deepEqual(exceptions,[]);
    console.log('PASS: Walk pin, Escape, note and photo save, reload and camera restoration.');
  } finally {
    if(command&&ws?.readyState===WebSocket.OPEN){try{await command('Browser.close');}catch{}}
    ws?.close();
    if(origin&&server.exitCode===null){
      try{
        const {token}=await (await fetch(`${origin}/api/building-issues`,{signal:AbortSignal.timeout(5000)})).json();
        await fetch(`${origin}/api/test/shutdown`,{method:'POST',body:'{}',signal:AbortSignal.timeout(5000),
          headers:{Origin:origin,'Content-Type':'application/json','X-Review-Token':token}});
      }catch{}
    }
    await Promise.race([Promise.all(children.map(child=>child.exitCode===null ? new Promise(resolve=>child.once('exit',resolve)) : null)),sleep(3000)]);
    for (const child of children) if(child.exitCode===null)child.kill();
    assert.ok(path.resolve(temp).startsWith(path.resolve(work)+path.sep));
    await fs.rm(temp,{recursive:true,force:true,maxRetries:12,retryDelay:250});
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
