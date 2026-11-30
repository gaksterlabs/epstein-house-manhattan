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
  let server,browser,ws;
  try{
    server=spawn(path.join(root,'.venv','Scripts','python.exe'),['tools/rooms.py','review','--port','0'],{cwd:root,windowsHide:true,stdio:['ignore','pipe','pipe']});
    const origin=await new Promise((resolve,reject)=>{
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
    let next=1;const pending=new Map(),exceptions=[];
    ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.method==='Runtime.exceptionThrown')exceptions.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);if(pending.has(m.id)){const p=pending.get(m.id);clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result);}};
    const cdp=(method,params={})=>new Promise((resolve,reject)=>{const id=next++;const timer=setTimeout(()=>{pending.delete(id);reject(Error('CDP timeout '+method));},20000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});
    const evaluate=async expression=>{const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value;};
    const until=async(expression,label)=>{for(let i=0;i<100;i++){if(await evaluate(expression))return;await new Promise(r=>setTimeout(r,100));}throw Error('Timed out: '+label);};
    await cdp('Runtime.enable');await cdp('Page.enable');
    await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:1050,deviceScaleFactor:1,mobile:false});
    await cdp('Page.navigate',{url:origin});
    await until('document.querySelector("#room")?.options.length===24','first-floor entities');
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor1"','first-floor reference image');
    assert.equal(await evaluate('document.querySelector("#floor").options.length'),7);
    assert.equal(await evaluate('document.querySelectorAll("#overlays path").length'),15);
    await until('document.querySelector("#preview").naturalWidth>0','trace preview');
    assert.equal(await evaluate('document.querySelectorAll("#gallery figure").length'),56);
    for(const mode of ['geometry','mask','context','trace']){
      await evaluate(`document.querySelector('#mode').value='${mode}';document.querySelector('#mode').dispatchEvent(new Event('change'))`);
      await until(`document.querySelector('#preview').src.includes('_${mode}.')&&document.querySelector('#preview').complete&&document.querySelector('#preview').naturalWidth>0`,mode+' preview');
    }
    await evaluate("document.querySelector('#room').value='F1-F-01';document.querySelector('#room').dispatchEvent(new Event('change'));document.querySelector('#edit-panel').open=true;document.querySelector('#edit').checked=true;document.querySelector('#edit').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelectorAll("#vertices circle").length'),16);
    const before=await evaluate('document.querySelector("#plan").getAttribute("viewBox")');
    await evaluate('document.querySelector("#zoom-in").click()');
    assert.notEqual(await evaluate('document.querySelector("#plan").getAttribute("viewBox")'),before);
    await evaluate("document.querySelector('#fit').click();document.querySelector('#enhancement').value='grayscale(1)';document.querySelector('#enhancement').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelector("#floor-image").style.filter'),'grayscale(1)');
    await evaluate("document.querySelector('#enhancement').value='none';document.querySelector('#enhancement').dispatchEvent(new Event('change'));document.querySelector('#edit-panel').open=false;document.querySelector('#edit').checked=false;document.querySelector('#edit').dispatchEvent(new Event('change'))");
    const previews=path.join(work,'browser-previews');await fs.mkdir(previews,{recursive:true});
    await fs.writeFile(path.join(previews,'rooms-review-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await evaluate("document.querySelector('#floor').value='floor2';document.querySelector('#floor').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='sign';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor2"','matching second-floor reference image');
    assert.equal(await evaluate('document.querySelector("#room").options.length'),16,'second-floor groups and physical spaces');
    assert.equal(await evaluate('document.querySelectorAll("#overlays path").length'),10,'second-floor physical overlays');
    assert.equal(await evaluate('document.querySelector("#regenerate").textContent'),'Regenerate F2');
    assert.ok(await evaluate('document.querySelector("#preview").src.includes("/floor2/F2-J/")'));
    assert.equal(await evaluate('document.querySelectorAll("#gallery figure.sign").length'),1);
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("F2-J")'));
    assert.ok(await evaluate('document.querySelector("#gallery").textContent.includes("Camera room: unresolved")'));
    await evaluate("document.querySelector('#photo-filter').value='all';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#preview").naturalWidth>0','second-floor trace preview');
    await fs.writeFile(path.join(previews,'rooms-floor2-desktop.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    await evaluate("document.querySelector('#room').value='F2-O';document.querySelector('#room').dispatchEvent(new Event('change'))");
    assert.ok(await evaluate('document.querySelector("#warnings").textContent.includes("uncertain reading")'));
    await cdp('Page.navigate',{url:origin+'/?floor=floor2'});
    await until('document.querySelector("#room")?.options.length===16','floor-2 deep link');
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor2"','deep-linked second-floor reference');
    assert.equal(await evaluate('document.querySelector("#floor").value'),'floor2');
    await evaluate("document.querySelector('#floor').value='floor3';document.querySelector('#floor').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='all';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor3"','matching third-floor reference image');
    assert.equal(await evaluate('document.querySelector("#room").options.length'),32,'third-floor logical and physical entities');
    assert.equal(await evaluate('document.querySelectorAll("#overlays path").length'),25);
    assert.equal(await evaluate('Array.from(document.querySelector("#room").options).filter(o=>o.value.includes("UNLABELLED")).length'),16);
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
    await cdp('Page.navigate',{url:origin+'/?floor=floor3'});
    await until('document.querySelector("#room")?.options.length===32','floor-3 deep link');
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor3"','deep-linked third-floor reference');
    await evaluate("document.querySelector('#floor').value='floor4';document.querySelector('#floor').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor4"','matching fourth-floor reference image');
    assert.equal(await evaluate('document.querySelector("#room").options.length'),16);
    assert.equal(await evaluate('document.querySelectorAll("#overlays path").length'),12);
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
    await cdp('Page.navigate',{url:origin+'/?floor=floor4'});
    await until('document.querySelector("#room")?.options.length===16','floor-4 deep link');
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor4"','deep-linked fourth-floor reference');
    await evaluate("document.querySelector('#floor').value='floor5';document.querySelector('#floor').dispatchEvent(new Event('change'))");
    assert.equal(await evaluate('document.querySelector("#regenerate").disabled'),true,'unregistered floors remain gated');
    await evaluate("for(const key of ['floor1','floor4','floor5','floor3','floor2']){document.querySelector('#floor').value=key;document.querySelector('#floor').dispatchEvent(new Event('change'));}");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor2"','rapid-switch image generation guard');
    assert.ok(await evaluate('document.querySelector("#floor-image").getAttribute("href").includes("floor2_trace_check.jpg")'));
    await evaluate("document.querySelector('#floor').value='floor1';document.querySelector('#floor').dispatchEvent(new Event('change'));document.querySelector('#photo-filter').value='all';document.querySelector('#photo-filter').dispatchEvent(new Event('change'))");
    await until('document.querySelector("#floor-image").dataset.loadedFloor==="floor1"','restored first-floor reference');
    await cdp('Emulation.setDeviceMetricsOverride',{width:430,height:950,deviceScaleFactor:1,mobile:true});
    await evaluate('window.scrollTo(0,0)');
    assert.ok(await evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),'compact layout fits viewport');
    await fs.writeFile(path.join(previews,'rooms-review-compact.png'),Buffer.from((await cdp('Page.captureScreenshot',{format:'png'})).data,'base64'));
    assert.deepEqual(exceptions,[],'no browser exceptions');
    console.log('Room review browser smoke passed: F1/F2/F3/F4 entities, repeated groups, component editing, logical photo scope, sign/filename evidence, void warnings, matching images, floor gates and compact layout.');
  }finally{ws?.close();browser?.kill();server?.kill();}
})().catch(e=>{console.error(e);process.exitCode=1;});
