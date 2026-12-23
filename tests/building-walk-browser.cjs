// Walk-through checks on the generated building preview. Frozen local page; never connects to the writable editor.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {spawn} = require('node:child_process');
const {pathToFileURL} = require('node:url');

(async()=>{
  const root=path.resolve(__dirname,'..'),work=path.join(root,'.asset-work');
  const pageDir=await fs.mkdtemp(path.join(work,'walk-browser-'));
  const profile=await fs.mkdtemp(path.join(work,'walk-chrome-'));
  const output=path.join(work,'browser-previews');
  let child,ws,cdp;
  try{
    const source=path.resolve(process.env.BUILDING_PREVIEW_DIR||path.join(work,'building-reconstruction'),'index.html');
    let html=await fs.readFile(source,'utf8');
    html=html.replace('<head>',`<head><base href="${new URL('./',pathToFileURL(source)).href}">`);
    assert.ok(html.includes('// BUILDING_PREVIEW_READY'));
    html=html.replace('// BUILDING_PREVIEW_READY','window.__buildingTest={data,scene,camera,controls,renderer,groups,surroundings,walk,setWalk,setFloor,walkLevels,hiddenLevels};');
    const page=path.join(pageDir,'index.html');await fs.writeFile(page,html);
    let executable;
    for(const p of [process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean)){try{await fs.access(p);executable=p;break;}catch{}}
    assert.ok(executable,'Chrome or Edge installed');
    child=spawn(executable,['--headless=new','--no-sandbox','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader','--use-angle=swiftshader','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore'});
    let port;for(let i=0;i<150;i++){try{port=+(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];break;}catch{await new Promise(r=>setTimeout(r,100));}}
    assert.ok(port,'Chromium started');
    const pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
    await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
    const pending=new Map(),exceptions=[];let seq=0;
    ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.method==='Runtime.exceptionThrown')exceptions.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result);}};
    cdp=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq,timer=setTimeout(()=>{pending.delete(id);reject(Error(method+' timeout'));},120000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});
    const evaluate=async expression=>{const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value;};
    await cdp('Runtime.enable');await cdp('Page.enable');
    await cdp('Emulation.setDeviceMetricsOverride',{width:1560,height:1000,deviceScaleFactor:1,mobile:false});
    await cdp('Page.navigate',{url:pathToFileURL(page).href});
    for(let i=0;i<150;i++){if(await evaluate('!!window.__buildingTest'))break;await new Promise(r=>setTimeout(r,100));}
    assert.equal(await evaluate('!!window.__buildingTest?.walk'),true,'Walk controller created');
    const settle=()=>evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    const screenshot=async name=>{await settle();const shot=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.mkdir(output,{recursive:true});await fs.writeFile(path.join(output,name),Buffer.from(shot.data,'base64'));};
    const key=async(key,code,vk)=>{await cdp('Input.dispatchKeyEvent',{type:'keyDown',key,code,windowsVirtualKeyCode:vk});await cdp('Input.dispatchKeyEvent',{type:'keyUp',key,code,windowsVirtualKeyCode:vk});await settle();};
    // Page helpers. A point is inside a wall when a wall band at body height contains it.
    await evaluate(`(()=>{const t=__buildingTest,W=t.walk,floor=k=>t.data.floors.find(f=>f.key===k),base=k=>t.groups.get(k).group.position.y;
      const within=(r,x,y)=>{let hit=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[i],b=r[j];if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])hit=!hit;}return hit;};
      const centre=r=>[r.reduce((s,p)=>s+p[0],0)/r.length,r.reduce((s,p)=>s+p[1],0)/r.length];
      window.T={floor,base,centre,
        inWall:()=>{const s=W.state;return t.walkLevels().some(l=>l.floor.walls.some(w=>l.base+w.top_m>s.feet+.34&&l.base+w.bottom_m<s.feet+1.7&&w.polygons.some(p=>within(p.e,s.x,s.y)&&!p.h.some(h=>within(h,s.x,s.y)))));},
        // Follow plan points in order. Returns the number reached and the final state.
        follow:points=>{let reached=0;for(const p of points){if(W.walkTo(p[0],p[1]).reached)reached++;else break;}return {reached,count:points.length,x:W.state.x,y:W.state.y,feet:W.state.feet,status:W.status};},
        view:()=>[...t.camera.position.toArray(),...t.controls.target.toArray()]};})()`);

    // Enter from the toolbar: joined floors, full walls and an eye-level camera inside the street doors.
    const before=await evaluate('T.view()');
    assert.equal(await evaluate('document.querySelector("#exploded").checked&&document.querySelector("#cutaway").checked'),true,'Study starts separated with cutaway walls');
    await evaluate('document.querySelector("#walk").click()');await settle();
    assert.equal(await evaluate('__buildingTest.walk.active&&document.querySelector("#walk").getAttribute("aria-pressed")==="true"&&document.body.classList.contains("walking")'),true,'Walk button starts the walk');
    assert.equal(await evaluate('["exploded","cutaway"].every(id=>!document.getElementById(id).checked&&document.getElementById(id).disabled)'),true,'Walk joins the floors and shows full walls');
    assert.equal(await evaluate('__buildingTest.controls.enabled'),false,'Orbit controls rest during a walk');
    assert.match(await evaluate('document.querySelector("#view-title").textContent'),/^Walk · F1/,'Caption names the level');
    assert.ok(await evaluate('(()=>{const {walk,camera}=__buildingTest;return Math.abs(camera.position.y-walk.state.feet-1.65)<1e-6&&Math.abs(walk.state.feet-T.base("floor1"))<.05&&camera.fov===68;})()'),'Eye is 1.65 m above the Floor 1 finish');
    assert.equal(await evaluate('T.inWall()'),false,'Walk starts clear of walls');
    if(await evaluate('!!__buildingTest.surroundings')){
      const walkView=await evaluate('T.view()');
      await evaluate('document.querySelector("#surroundings").click()');
      assert.equal(await evaluate('__buildingTest.walk.active&&__buildingTest.surroundings.visible'),true,'Surroundings can be enabled during Walk');
      assert.deepEqual(await evaluate('T.view()'),walkView,'Surroundings keep the walking viewpoint');
      await evaluate('document.querySelector("#surroundings").click()');
    }
    // The minimap shows the source plan of the level underfoot, with the walker inside it and a view cone.
    await evaluate(`window.T.map=()=>{const box=document.querySelector('#walk-map'),svg=box.querySelector('svg');if(box.hidden||!svg)return {shown:false};
      const dot=svg.querySelector('circle').getBoundingClientRect(),cone=svg.querySelector('path').getBoundingClientRect(),r=box.getBoundingClientRect();
      return {shown:true,image:svg.querySelector('image').getAttribute('href'),width:r.width,height:r.height,cone:[cone.width,cone.height],
        inside:dot.left>=r.left&&dot.right<=r.right&&dot.top>=r.top&&dot.bottom<=r.bottom,dot:[dot.left+dot.width/2,dot.top+dot.height/2]};}`);
    const map=await evaluate('T.map()');
    assert.ok(map.shown&&map.image===await evaluate('T.floor("floor1").trace_url')&&map.inside&&map.width>80&&map.height>150&&Math.max(...map.cone)>12,`Minimap shows the Floor 1 plan, the walker and the view cone: ${JSON.stringify(map)}`);
    await screenshot('building-walk-entry.png');

    // Held keys move the walker in real time.
    const start=await evaluate('[__buildingTest.walk.state.x,__buildingTest.walk.state.y,__buildingTest.walk.state.yaw]');
    await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'w',code:'KeyW',windowsVirtualKeyCode:87});
    await evaluate('new Promise(r=>setTimeout(r,500))');
    await cdp('Input.dispatchKeyEvent',{type:'keyUp',key:'w',code:'KeyW',windowsVirtualKeyCode:87});await settle();
    const moved=await evaluate('[__buildingTest.walk.state.x,__buildingTest.walk.state.y]');
    const ahead=(moved[0]-start[0])*-Math.sin(start[2])+(moved[1]-start[1])*Math.cos(start[2]);
    assert.ok(ahead>.02&&ahead<1.6,`W walks forward, no faster than walking pace: ${ahead}`);
    const mapMoved=await evaluate('T.map()');
    assert.ok(Math.hypot(mapMoved.dot[0]-map.dot[0],mapMoved.dot[1]-map.dot[1])>.1,`The minimap marker follows the walker: ${JSON.stringify([map.dot,mapMoved.dot])}`);
    await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'ArrowLeft',code:'ArrowLeft',windowsVirtualKeyCode:37});
    await evaluate('new Promise(r=>setTimeout(r,900))');
    await cdp('Input.dispatchKeyEvent',{type:'keyUp',key:'ArrowLeft',code:'ArrowLeft',windowsVirtualKeyCode:37});await settle();
    // Software rendering draws few frames, and each frame turns for a tenth of a second at most.
    assert.ok(await evaluate('__buildingTest.walk.state.yaw')>start[2]+.03,'Left arrow turns left');

    // Walls stop the walker in every direction, on every level.
    const blocked=await evaluate(`(()=>{const W=__buildingTest.walk,out=[];
      for(const l of __buildingTest.walkLevels().filter(l=>l.key!=='roof')){
        const spot=l.floor.spaces.filter(s=>s.polygons.length).map(s=>T.centre(s.polygons[0].e)).find(p=>W.moveTo(l.key,p[0],p[1]));
        if(!spot){out.push({key:l.key,placed:false});continue;}
        const home=[W.state.x,W.state.y];let escaped=0,inside=0;const [x0,y0,x1,y1]=l.floor.bounds;
        for(let i=0;i<16;i++){
          W.moveTo(l.key,home[0],home[1]);
          const a=i*Math.PI/8,r=W.walkTo(home[0]+Math.cos(a)*60,home[1]+Math.sin(a)*60);
          if(r.reached||r.x<x0-1.5||r.x>x1+1.5||r.y<y0-1.5||r.y>y1+1.5)escaped++;
          if(T.inWall())inside++;
        }
        out.push({key:l.key,placed:true,escaped,inside});
      }return out;})()`);
    assert.ok(blocked.length>=9&&blocked.every(b=>b.placed&&b.escaped===0&&b.inside===0),`Walls contain the walker on each level: ${JSON.stringify(blocked)}`);

    // Cut door openings let the walker through.
    const doors=await evaluate(`(()=>{const W=__buildingTest.walk,out={};
      for(const l of __buildingTest.walkLevels()){
        let tried=0,passed=0;
        const reviewed=!!l.floor.geometry_review;
        l.floor.openings.filter(o=>o.type==='door'&&o.top_m>=1.9&&!(o.bottom_m<0)&&
            (reviewed?o.status==='A-106 cut':o.removed_wall_area_m2>.1)).forEach(o=>{
          const [a,b]=o.points,m=[(a[0]+b[0])/2,(a[1]+b[1])/2],d=Math.hypot(b[0]-a[0],b[1]-a[1]);
          let attempted=false;
          for(const offset of reviewed?[.5,.65,.75,.9,1.1]:[.75]){
            const n=[-(b[1]-a[1])/d*offset,(b[0]-a[0])/d*offset];
            if(!W.moveTo(l.key,m[0]-n[0],m[1]-n[1]))continue;
            const far=[W.state.x,W.state.y];
            if(!W.moveTo(l.key,m[0]+n[0],m[1]+n[1]))continue;
            attempted=true;
            if(W.walkTo(far[0],far[1]).reached){passed++;break;}
          }
          if(attempted)tried++;
        });
        if(tried)out[l.key]=[passed,tried];
      }return out;})()`);
    const doorTotals=Object.values(doors).reduce((t,[p,n])=>[t[0]+p,t[1]+n],[0,0]);
    assert.ok(doorTotals[1]>=40&&doorTotals[0]/doorTotals[1]>.85,`Door openings are passable: ${JSON.stringify(doors)}`);
    const reviewedDoors=await evaluate(`T.floor('floor5').geometry_review?
      T.floor('floor5').openings.filter(o=>o.status==='A-106 cut'&&o.type==='door').length:0`);
    if(reviewedDoors)assert.deepEqual(doors.floor5,[reviewedDoors,reviewedDoors],
      'Walk crosses every reviewed Floor 5 doorway');

    // The grand staircase: three flights from Floor 1 to the Floor 2 gallery.
    const grand=await evaluate(`(()=>{const W=__buildingTest.walk,s=T.floor('floor1').detail.staircase,ft=.3048;
      const steps=[...s.steps].sort((a,b)=>a.vertices[0][2]-b.vertices[0][2]).map(p=>T.centre(p.vertices.slice(0,4)).map(v=>v*ft));
      const lead=[steps[0][0]*2-steps[1][0],steps[0][1]*2-steps[1][1]];
      const placed=W.moveTo('floor1',lead[0]*1.5-steps[0][0]*.5,lead[1]*1.5-steps[0][1]*.5)||W.moveTo('floor1',lead[0],lead[1]);
      const landing=T.centre(s.upper_landing[0].e||s.upper_landing[0]).map(v=>v*ft);
      return {placed,rise:s.rise_m,...T.follow([...steps,landing])};})()`);
    assert.ok(grand.placed&&grand.reached===grand.count&&Math.abs(grand.feet-grand.rise)<.06,`Grand stairs carry the walker to Floor 2: ${JSON.stringify(grand)}`);
    assert.match(grand.status,/^F2/,'The caption follows the walker to Floor 2');
    await screenshot('building-walk-floor2-gallery.png');
    // The open stairwell is a ledge: rails and the drop stop the walker.
    const ledge=await evaluate(`(()=>{const W=__buildingTest.walk,p=T.floor('floor1').stairs.find(s=>s.system==='grand').point,r=W.walkTo(p[0],p[1]);return {reached:r.reached,feet:r.feet,base:T.base('floor2')};})()`);
    assert.ok(!ledge.reached&&ledge.feet>ledge.base-.7,`The stairwell edge holds the walker: ${JSON.stringify(ledge)}`);

    const gallery=await evaluate(`(()=>{const {walk,groups}=__buildingTest,floor=T.floor('floor2');
      const removed=floor.detail.grand_stair_landing.plan_only_stair_ids;
      const rendered=[];groups.get(floor.key).objects.traverse(o=>{if(removed.includes(o.userData.feature?.id))rendered.push(o.userData.feature.id);});
      const placed=walk.moveTo(floor.key,7.5,14.3);
      const route=T.follow([[6.0,14.3],[7.5,14.3],[7.5,17.65],[7.5,10.8],[7.5,14.3]]);
      return {placed,rendered,removed,base:T.base(floor.key),...route};})()`);
    assert.ok(gallery.placed&&gallery.reached===gallery.count&&Math.abs(gallery.feet-gallery.base)<.06,
      `Both gallery doorways have a clear, supported Walk route: ${JSON.stringify(gallery)}`);
    assert.equal(gallery.removed.length,3);
    assert.deepEqual(gallery.rendered,[],'Duplicate stair footprints are absent from 3D');

    // Start at the two Floor 1 issue viewpoints and cross each repaired threshold on foot.
    const floor1Passages=await evaluate(`(()=>{const W=__buildingTest.walk,f=T.floor('floor1');
      const run=(start,points)=>{const placed=W.moveTo(f.key,...start);return {placed,...T.follow(points)};};
      const samples=f.service_staircase.samples.slice(0,2).map(s=>s.point);
      return {
        dining:run([9.60446,21.51172],[[8.65,21.48],[9.62,21.48]]),
        service:run([10.68479,19.82187],[[10.8,19.36],[12.12,19.36],[12.12,19.79],[13.73,19.79],[13.73,19.12],...samples]),
        stairHeight:T.base(f.key)+f.service_staircase.samples[1].z_m};})()`);
    assert.ok(floor1Passages.dining.placed&&floor1Passages.dining.reached===floor1Passages.dining.count,
      `Walk passes between the kitchen and Room F in both directions: ${JSON.stringify(floor1Passages.dining)}`);
    assert.ok(floor1Passages.service.placed&&floor1Passages.service.reached===floor1Passages.service.count&&
      Math.abs(floor1Passages.service.feet-floor1Passages.stairHeight)<.04,
      `Walk reaches the service stair treads from the corridor: ${JSON.stringify(floor1Passages.service)}`);

    // Service flights join every level from the Subcellar to Floor 7.
    const service=await evaluate(`(()=>{const W=__buildingTest.walk,out=[];
      for(const l of __buildingTest.walkLevels()){
        const s=l.floor.service_staircase;if(!s||!s.samples?.length)continue;
        const points=s.samples.map(p=>p.point),a=points[0],b=points[1],d=Math.hypot(a[0]-b[0],a[1]-b[1]);
        const placed=W.moveTo(l.key,a[0]+(a[0]-b[0])/d*.45,a[1]+(a[1]-b[1])/d*.45)||W.moveTo(l.key,a[0],a[1]);
        const r=T.follow(points);out.push({key:l.key,placed,reached:r.reached,count:r.count,climbed:r.feet-l.base,rise:s.rise_m,status:r.status});
      }return out;})()`);
    assert.ok(service.length>=8&&service.every(s=>s.placed&&s.reached===s.count&&Math.abs(s.climbed-s.rise)<.06),`Service stairs are walkable: ${JSON.stringify(service)}`);
    if(reviewedDoors){
      const descents=await evaluate(`(()=>{const W=__buildingTest.walk,out=[];
        for(const key of ['floor5','floor4']){
          const stair=T.floor(key).service_staircase,points=stair.samples.map(s=>s.point).reverse(),[a,b]=points;
          const d=Math.hypot(a[0]-b[0],a[1]-b[1]),lead=[a[0]+(a[0]-b[0])/d*.45,a[1]+(a[1]-b[1])/d*.45];
          const placed=W.moveTo(stair.target_floor,...lead)||W.moveTo(stair.target_floor,...a);
          const r=T.follow(points);
          out.push({key,placed,reached:r.reached,count:r.count,lowerOffset:r.feet-T.base(key)});
        }return out;})()`);
      assert.ok(descents.every(d=>d.placed&&d.reached===d.count&&d.lowerOffset>=0&&d.lowerOffset<.22),
        `Both Floor 5 service connections support descent: ${JSON.stringify(descents)}`);
    }

    // The bedroom spiral stair: Floor 2 to Floor 4.
    const spiral=await evaluate(`(()=>{const W=__buildingTest.walk,out=[];
      for(const l of __buildingTest.walkLevels()){
        const s=l.floor.spiral_staircase;if(!s||!s.flights.length)continue;
        const points=s.solids.filter(o=>o.style==='wood').sort((a,b)=>a.top_m-b.top_m).map(o=>T.centre(o.polygons[0].e));
        const placed=W.moveTo(l.key,points[0][0],points[0][1]);
        const r=T.follow(points);out.push({key:l.key,placed,reached:r.reached,count:r.count,climbed:r.feet-l.base,rise:s.rise_m});
      }return out;})()`);
    assert.ok(spiral.length>=2&&spiral.every(s=>s.placed&&s.reached===s.count&&Math.abs(s.climbed-s.rise)<.08),`Spiral stairs are walkable: ${JSON.stringify(spiral)}`);
    await screenshot('building-walk-spiral-top.png');

    // Page Up and Page Down change level. Double-click moves to a floor point.
    await evaluate('(()=>{const W=__buildingTest.walk,l=__buildingTest.walkLevels().find(l=>l.key==="floor3"),p=l.floor.spaces.map(s=>T.centre(s.polygons[0].e)).find(p=>W.moveTo("floor3",p[0],p[1]));return !!p;})()');
    await key('PageUp','PageUp',33);
    assert.match(await evaluate('__buildingTest.walk.status'),/^F4/,'Page Up goes to the level above');
    const mapUp=await evaluate('T.map()');
    assert.ok(mapUp.shown&&mapUp.inside&&mapUp.image===await evaluate('T.floor("floor4").trace_url'),`The minimap changes plan with the level: ${JSON.stringify(mapUp)}`);
    await key('PageDown','PageDown',34);await key('PageDown','PageDown',34);
    assert.match(await evaluate('__buildingTest.walk.status'),/^F2/,'Page Down goes to the level below');
    const jump=await evaluate(`(()=>{const {walk:W,camera,renderer}=__buildingTest,s=W.state,r=renderer.domElement.getBoundingClientRect();
      W.state.pitch=-.5;W.moveTo(W.status.startsWith('F2')?'floor2':'floor1',s.x,s.y);camera.updateMatrixWorld();
      const reach=1.6,target=[s.x-Math.sin(s.yaw)*reach,s.y+Math.cos(s.yaw)*reach],v=new THREE.Vector3(target[0],s.feet+.01,-target[1]).project(camera);
      renderer.domElement.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,clientX:r.x+(v.x+1)/2*r.width,clientY:r.y+(1-v.y)/2*r.height}));
      return {target,x:s.x,y:s.y};})()`);
    assert.ok(Math.hypot(jump.x-jump.target[0],jump.y-jump.target[1])<.35,`Double-click moves the walker to the floor point: ${JSON.stringify(jump)}`);
    assert.equal(await evaluate('T.inWall()'),false);
    await screenshot('building-walk-floor2.png');

    // Escape leaves and restores the study view.
    await key('Escape','Escape',27);
    assert.equal(await evaluate('!__buildingTest.walk.active&&__buildingTest.controls.enabled&&document.querySelector("#walk").getAttribute("aria-pressed")==="false"'),true,'Escape leaves the walk');
    assert.equal(await evaluate('["exploded","cutaway"].every(id=>document.getElementById(id).checked&&!document.getElementById(id).disabled)'),true,'Leaving restores separation and cutaway');
    assert.equal(await evaluate('document.querySelector("#walk-map").hidden'),true,'The minimap shows in a walk only');
    const after=await evaluate('T.view()');
    assert.ok(before.every((v,i)=>Math.abs(v-after[i])<1e-6)&&await evaluate('__buildingTest.camera.fov')===42,`Leaving restores the camera: ${JSON.stringify({before,after})}`);
    assert.equal(await evaluate('document.querySelector("#view-title").textContent'),'10 levels · three stair systems','Leaving restores the caption');

    // From a single level, a double-click on its floor starts a walk there; a level button ends it.
    await evaluate('__buildingTest.setFloor("floor3")');await settle();
    await evaluate(`(()=>{const {camera,renderer,groups}=__buildingTest,f=T.floor('floor3'),s=[...f.spaces].sort((a,b)=>b.polygons[0].e.length-a.polygons[0].e.length)[0],r=renderer.domElement.getBoundingClientRect();
      const p=__buildingTest.data.floors.find(l=>l.key==='floor3').detail?T.centre(f.spaces.find(s=>/V/.test(s.room_label||''))?.polygons[0].e||s.polygons[0].e):T.centre(s.polygons[0].e);
      camera.updateMatrixWorld();const v=new THREE.Vector3(p[0],groups.get('floor3').group.position.y+.02,-p[1]).project(camera);
      renderer.domElement.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,clientX:r.x+(v.x+1)/2*r.width,clientY:r.y+(1-v.y)/2*r.height}));})()`);
    await settle();
    assert.match(await evaluate('__buildingTest.walk.active?__buildingTest.walk.status:"inactive"'),/^F3/,'Double-click on a floor starts a walk on that level');
    await screenshot('building-walk-floor3.png');
    await evaluate('document.querySelector(".floor-button[data-floor=floor3]").click()');await settle();
    assert.equal(await evaluate('!__buildingTest.walk.active&&location.hash.includes("floor=floor3")&&document.querySelector("#cutaway").checked'),true,'A level button leaves the walk and shows that level');
    assert.deepEqual(exceptions,[],'No browser runtime exceptions');
    console.log('PASS: Walk controls, wall containment on nine levels, Floor 1 dining room and service stair access, Floor 2 gallery, all three stair systems, minimap, and restored study view.');
    console.log(JSON.stringify({doors,service:service.map(s=>s.key),spiral:spiral.map(s=>s.key)}));
  }finally{
    if(cdp&&ws?.readyState===WebSocket.OPEN){try{await cdp('Browser.close');}catch{}}
    ws?.close();if(child&&child.exitCode===null){await Promise.race([new Promise(r=>child.once('exit',r)),new Promise(r=>setTimeout(r,3000))]);if(child.exitCode===null)child.kill();}
    for(const p of [pageDir,profile]){assert.ok(path.resolve(p).startsWith(path.resolve(work)+path.sep));await fs.rm(p,{recursive:true,force:true,maxRetries:8,retryDelay:250});}
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
