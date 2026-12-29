// House VR, first milestone, on the generated building preview. Frozen local page; never connects to the writable editor.
// 1. The acceptance route, driven by the VR left stick through the shared walker: East 71st Street footpath, threshold,
//    lower landing, eight steps, ground-floor hall, an adjoining room, then back out to the footpath.
// 2. A simulated WebXR session (no headset): enter, controllers, recovery, focus and tracking loss, exit, re-entry.
// Headset comfort, stereo alignment and frame rate need the Quest itself. See docs/house-vr.md.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {spawn} = require('node:child_process');
const {pathToFileURL} = require('node:url');

// Installed before the page scripts: a WebXR device with two Touch controllers that the test steps frame by frame.
const MOCK_XR = `(()=>{
  const T=window.__xrMock={time:0,sessions:[],head:{x:.12,y:1.62,z:-.05,yaw:.2,pitch:0},lost:false,emulated:false,reject:false,noFloor:false,supported:true};
  const pad=()=>({mapping:'xr-standard',axes:[0,0,0,0],buttons:Array.from({length:7},()=>({pressed:false,touched:false,value:0}))});
  T.controllers=()=>[{handedness:'left',targetRayMode:'tracked-pointer',profiles:['oculus-touch-v3'],gamepad:pad()},
                     {handedness:'right',targetRayMode:'tracked-pointer',profiles:['oculus-touch-v3'],gamepad:pad()}];
  class Space extends EventTarget{constructor(type){super();this.type=type;}}
  class Session extends EventTarget{
    constructor(){super();this.inputSources=T.controllers();this.visibilityState='visible';this.renderState={baseLayer:null};
      this.queue=new Map();this.next=0;this.ended=false;this.frameRate=72;this.supportedFrameRates=new Float32Array([72,90]);}
    updateRenderState(state){Object.assign(this.renderState,state);}
    requestReferenceSpace(type){
      if(type==='local-floor'&&T.noFloor)return Promise.reject(new DOMException('Not supported','NotSupportedError'));
      const space=new Space(type);T.space=space;return Promise.resolve(space);
    }
    requestAnimationFrame(callback){const id=++this.next;this.queue.set(id,callback);return id;}
    cancelAnimationFrame(id){this.queue.delete(id);}
    end(){if(this.ended)return Promise.resolve();this.ended=true;this.queue.clear();this.dispatchEvent(new Event('end'));return Promise.resolve();}
    setInputs(list){const removed=this.inputSources,event=new Event('inputsourceschange');this.inputSources=list;event.added=list;event.removed=removed;this.dispatchEvent(event);}
    setVisibility(state){this.visibilityState=state;this.dispatchEvent(new Event('visibilitychange'));}
  }
  const transform=()=>{
    const h=T.head,q=new THREE.Quaternion().setFromEuler(new THREE.Euler(h.pitch,h.yaw,0,'YXZ'));
    const m=new THREE.Matrix4().compose(new THREE.Vector3(h.x,h.y,h.z),q,new THREE.Vector3(1,1,1));
    return {position:{x:h.x,y:h.y,z:h.z,w:1},orientation:{x:q.x,y:q.y,z:q.z,w:q.w},matrix:new Float32Array(m.elements)};
  };
  const projection=()=>new Float32Array(new THREE.PerspectiveCamera(96,1,.05,1500).projectionMatrix.elements);
  T.frame=session=>({session,getViewerPose(){
    if(T.lost)return null;const t=transform(),p=projection();
    return {transform:t,emulatedPosition:T.emulated,views:[{eye:'left',transform:t,projectionMatrix:p},{eye:'right',transform:t,projectionMatrix:p}]};
  }});
  // Run one XR animation frame of dt seconds.
  T.tick=(dt=1/72)=>{const s=T.session;if(!s||s.ended)return false;T.time+=dt*1000;const callbacks=[...s.queue.values()];s.queue.clear();
    const frame=T.frame(s);callbacks.forEach(c=>c(T.time,frame));return callbacks.length>0;};
  window.XRWebGLLayer=class{constructor(){this.framebuffer=null;this.framebufferWidth=640;this.framebufferHeight=320;this.fixedFoveation=0;}
    getViewport(view){return {x:view.eye==='left'?0:320,y:0,width:320,height:320};}};
  for(const C of [window.WebGLRenderingContext,window.WebGL2RenderingContext])if(C)C.prototype.makeXRCompatible=function(){return Promise.resolve();};
  const xr=new EventTarget();
  xr.isSessionSupported=mode=>Promise.resolve(T.supported&&mode==='immersive-vr');
  xr.requestSession=mode=>{
    if(T.reject||mode!=='immersive-vr')return Promise.reject(new DOMException('The user declined','NotAllowedError'));
    const s=new Session();T.sessions.push(s);T.session=s;return Promise.resolve(s);
  };
  Object.defineProperty(Navigator.prototype,'xr',{configurable:true,get(){return xr;}});
})();`;

(async()=>{
  const root=path.resolve(__dirname,'..'),work=path.join(root,'.asset-work');
  const pageDir=await fs.mkdtemp(path.join(work,'vr-browser-'));
  const profile=await fs.mkdtemp(path.join(work,'vr-chrome-'));
  const output=path.join(work,'browser-previews');
  let child,ws,cdp;
  try{
    const source=path.resolve(process.env.BUILDING_PREVIEW_DIR||path.join(work,'building-reconstruction'),'index.html');
    let html=await fs.readFile(source,'utf8');
    html=html.replace('<head>',`<head><base href="${new URL('./',pathToFileURL(source)).href}">`);
    assert.ok(html.includes('// BUILDING_PREVIEW_READY'));
    assert.ok(html.includes('function createBuildingXR'),'The generated preview bundles the VR adapter; rebuild with tools/reconstruct_building.py');
    html=html.replace('// BUILDING_PREVIEW_READY','window.__buildingTest={data,scene,camera,controls,renderer,groups,surroundings,exterior,walk,setWalk,walkLevels,hiddenLevels,routes,'+
      'get xr(){return xr;},get entrance(){return entrance;},entranceLeaves,get vrActive(){return vrActive;}};');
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
    cdp=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq,timer=setTimeout(()=>{pending.delete(id);reject(Error(method+' timeout'));},180000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});
    const evaluate=async expression=>{const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value;};
    await cdp('Runtime.enable');await cdp('Page.enable');
    await cdp('Page.addScriptToEvaluateOnNewDocument',{source:MOCK_XR});
    await cdp('Emulation.setDeviceMetricsOverride',{width:1400,height:900,deviceScaleFactor:1,mobile:false});
    await cdp('Page.navigate',{url:pathToFileURL(page).href});
    for(let i=0;i<300;i++){if(await evaluate('!!window.__buildingTest'))break;await new Promise(r=>setTimeout(r,100));}
    const settle=()=>evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    const screenshot=async name=>{const shot=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.mkdir(output,{recursive:true});await fs.writeFile(path.join(output,name),Buffer.from(shot.data,'base64'));};

    // Baseline: the VR control exists, the street entrance spawn is derived, and the study view is the default one.
    assert.equal(await evaluate('!!__buildingTest.xr&&!document.querySelector("#enter-vr").hidden&&!document.querySelector("#vr-posture").hidden'),true,'Enter VR control shown');
    assert.equal(await evaluate('window.isSecureContext'),true,'The offline page is a secure context');
    const entrance=await evaluate('(({key,x,y,offset,yaw,face,door,stair})=>({key,x,y,offset,yaw,face,door,stair}))(__buildingTest.entrance)');
    assert.ok(entrance&&entrance.key==='floor1'&&entrance.yaw===0,'Main entrance spawn derived from the entry stair');
    const street=await evaluate('__buildingTest.data.street_elevation_m');
    const s=entrance.stair,rise=s.drop_m/s.risers,going=(s.head_m-s.foot_m)/(s.risers-1),cx=entrance.x;
    assert.equal(s.risers,8,'Eight risers from the landing to the hall');
    assert.ok(Math.abs(entrance.face-entrance.y-3)<1e-9,'Spawn three metres out from the facade line');
    // The visible street opening contains the collision opening.
    const opening=await evaluate('__buildingTest.data.exterior_facade.windows.find(w=>w.plane==="front"&&w.door&&!w.service)');
    assert.ok(opening.center_m-opening.width_m/2<=entrance.door[0]&&opening.center_m+opening.width_m/2>=entrance.door[1]&&Math.abs(opening.bottom_m+s.drop_m)<1e-6,
      `Facade opening and collision opening agree: ${JSON.stringify({opening,door:entrance.door})}`);
    const study=await evaluate('({view:[...__buildingTest.camera.position.toArray(),...__buildingTest.controls.target.toArray()],fov:__buildingTest.camera.fov,'+
      'boxes:Object.fromEntries(["exterior","surroundings","exploded","cutaway","labels","cameras","heights","objects","street-level"].map(id=>[id,document.getElementById(id).checked]))})');
    assert.equal(study.boxes.exploded&&study.boxes.cutaway&&!study.boxes.exterior,true,'Study starts separated with cutaway walls');
    await evaluate('__buildingTest.hiddenLevels.add("floor6")');

    // Page helpers.
    await evaluate(`(()=>{const t=__buildingTest,M=()=>t.xr.motion,W=t.walk,dt=1/72;
      const within=(r,x,y)=>{let hit=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[i],b=r[j];if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])hit=!hit;}return hit;};
      const inWall=()=>{const s=W.state;return t.walkLevels().some(l=>[...l.floor.walls,...(l.floor.stacked_wall_infill||[])].some(w=>l.base+w.top_m>s.feet+.34&&l.base+w.bottom_m<s.feet+1.7&&w.polygons.some(p=>within(p.e,s.x,s.y)&&!p.h.some(h=>within(h,s.x,s.y)))));};
      const R=window.R={head:{x:.12,y:1.62,z:-.05,yaw:.2},frames:0,maxStep:0,maxRise:0,wallFrames:0,
        plan:()=>M().toPlan(R.head),
        // Steer with the left stick until the head is over the target. Fails when progress stops.
        drive(target,tolerance=.06){
          let best=Infinity,still=0;
          for(let i=0;i<4000;i++){
            const [hx,hy]=R.plan(),dx=target[0]-hx,dy=target[1]-hy,d=Math.hypot(dx,dy);
            // The session refreshes the caption after each moving frame; so does this driver at each checkpoint.
            if(d<tolerance||still>=48)W.refresh();
            if(d<tolerance)return {ok:true,x:W.state.x,y:W.state.y,feet:W.state.feet,status:W.status};
            if(d<best-.002){best=d;still=0;}else if(++still>48){
              const step=[dx/d*.08,dy/d*.08];
              return {ok:false,target,x:W.state.x,y:W.state.y,feet:W.state.feet,shown:W.state.shown,status:W.status,blocked:W.obstacle(...step),distance:d};
            }
            const yaw=M().rig.yaw+R.head.yaw,fx=-Math.sin(yaw),fy=Math.cos(yaw),ahead=(dx*fx+dy*fy)/d,across=(dx*fy-dy*fx)/d;
            const amount=.18+.82*Math.min(1,d/.35),x0=W.state.x,y0=W.state.y,f0=W.state.feet;
            M().update(dt,R.head,{move:[across*amount,-ahead*amount]},true);R.frames++;
            R.maxStep=Math.max(R.maxStep,Math.hypot(W.state.x-x0,W.state.y-y0));R.maxRise=Math.max(R.maxRise,Math.abs(W.state.feet-f0));
            if(R.frames%6===0&&inWall())R.wallFrames++;
          }
          return {ok:false,target,reason:'frame limit'};
        },
        idle(frames,input={}){let r;for(let i=0;i<frames;i++)r=M().update(dt,R.head,input,true);return r;},
        // Snap round by whole steps of 30 degrees with the right stick, releasing between snaps.
        turn(steps){for(let i=0;i<Math.abs(steps);i++){R.idle(2,{turn:steps>0?-1:1});R.idle(2,{turn:0});}},
        state:()=>(W.refresh(),{x:W.state.x,y:W.state.y,feet:W.state.feet,shown:W.state.shown,status:W.status,inWall:inWall()})};
    })()`);

    // Enter a simulated session so that the route runs in the VR scene setup.
    await evaluate('document.querySelector("#enter-vr").click()');
    for(let i=0;i<50&&!await evaluate('__buildingTest.xr.presenting&&__buildingTest.renderer.xr.isPresenting');i++)await new Promise(r=>setTimeout(r,50));
    assert.equal(await evaluate('__buildingTest.xr.presenting&&__buildingTest.renderer.xr.isPresenting'),true,'Enter VR starts an immersive session');
    assert.equal(await evaluate('__buildingTest.xr.referenceSpace'),'local-floor','Floor-relative tracking');
    assert.equal(await evaluate('__xrMock.session.renderState.baseLayer.fixedFoveation'),1,'Fixed foveation requested where offered');
    const vrScene=await evaluate(`(()=>{const t=__buildingTest,box=id=>document.getElementById(id).checked;
      return {exterior:box('exterior'),surroundings:t.surroundings.visible,exploded:box('exploded'),cutaway:box('cutaway'),labels:box('labels'),cameras:box('cameras'),heights:box('heights'),
        orbit:t.controls.enabled,routes:t.routes.visible,hidden:t.hiddenLevels.size,overlays:[...t.groups.values()].some(g=>g.overlays.visible),
        leaves:t.entranceLeaves.length,leavesShown:t.entranceLeaves.some(m=>m.visible),rig:t.camera.parent===t.xr.rig,walking:t.walk.active,
        f1:t.groups.get('floor1').group.position.y,f2:t.groups.get('floor2').group.position.y,f2elev:t.data.floors.find(f=>f.key==='floor2').elevation_m};})()`);
    assert.deepEqual(vrScene,{exterior:true,surroundings:true,exploded:false,cutaway:false,labels:false,cameras:false,heights:false,orbit:false,routes:false,hidden:0,
      overlays:false,leaves:vrScene.leaves,leavesShown:false,rig:true,walking:true,f1:0,f2:vrScene.f2elev,f2elev:vrScene.f2elev},'VR scene: joined floors at their elevations, full walls, exterior and street; aids hidden');
    assert.ok(vrScene.leaves>=2,'The main opening has a closed panel and glazing bars to open');

    // 1. The acceptance route, outward and back, with the left stick only.
    await evaluate('__buildingTest.xr.motion.update(1/72,R.head,{},true)');
    const footpath=await evaluate('R.state()');
    assert.ok(Math.abs(footpath.feet-street)<.005&&Math.hypot(footpath.x-cx,footpath.y-entrance.y)<.01&&!footpath.inWall,`Starts on the footpath: ${JSON.stringify(footpath)}`);
    const route=[
      {name:'Footpath',at:[cx,entrance.y],height:0},
      {name:'Threshold',at:[cx,(entrance.face+s.low_m)/2],height:-s.drop_m-street},
      {name:'Lower landing',at:[cx,(s.low_m+1.25+s.foot_m)/2],height:-s.drop_m-street},
      ...Array.from({length:s.risers-1},(_,i)=>({name:`Step ${i+1}`,at:[cx,s.foot_m+(i+.5)*going],height:-s.drop_m+(i+1)*rise-street})),
      {name:'Ground-floor hall',at:[cx,s.head_m+.9],height:-street}];
    const log=[],fail=(leg,r)=>`${leg}: stopped at ${JSON.stringify(r)}`;
    const check=async(point,leg)=>{
      const r=await evaluate(`R.drive(${JSON.stringify(point.at)})`);
      assert.ok(r.ok,fail(`${leg} → ${point.name}`,r));
      const above=r.feet-street;log.push([leg,point.name,+above.toFixed(3),r.status]);
      // Support is checked at the feet, independently of the eased view height. Floor coverings add up to 12 mm.
      assert.ok(above>=point.height-.002&&above<=point.height+.015,`${point.name}: ${above.toFixed(3)} m above the pavement, expected ${point.height.toFixed(3)}`);
      return r;
    };
    for(const point of route.slice(1))await check(point,'in');
    assert.match(log.at(-1)[3],/^F1 · Entry Hallway/,'The hall is the F1 Entry Hallway');
    // An adjoining room: a cut door in the hall walls, crossed on foot into the named room beyond.
    const rooms=await evaluate(`(()=>{const f=__buildingTest.data.floors.find(f=>f.key==='floor1'),hall=f.spaces.find(s=>s.id===__buildingTest.entrance.stair.space_id);
      const within=(r,x,y)=>{let hit=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[i],b=r[j];if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])hit=!hit;}return hit;};
      const where=(x,y)=>f.spaces.find(s=>s.polygons.some(p=>within(p.e,x,y)&&!p.h.some(h=>within(h,x,y))));
      return f.openings.filter(o=>o.type==='door'&&!(o.bottom_m<0)&&o.status==='detailed room opening').map(o=>{
        const [a,b]=o.points,m=[(a[0]+b[0])/2,(a[1]+b[1])/2],d=Math.hypot(b[0]-a[0],b[1]-a[1]),n=[-(b[1]-a[1])/d,(b[0]-a[0])/d];
        let near=[m[0]+n[0]*.7,m[1]+n[1]*.7],far=[m[0]-n[0]*.7,m[1]-n[1]*.7];
        if(where(...far)===hall)[near,far]=[far,near];
        const beyond=[m[0]+(far[0]-m[0])*2.2,m[1]+(far[1]-m[1])*2.2];
        return {id:o.id,label:o.label,near,far,beyond,inside:where(...near)===hall,room:where(...beyond)?.room_label?where(...beyond).label:null};
      }).filter(o=>o.inside&&o.room&&o.room!==hall.label);})()`);
    assert.ok(rooms.length,'The hall has a door to a named room');
    let room=null;const attempts=[];
    for(const candidate of rooms){
      // Cross the door to a point 0.7 m inside the room; the caption must name the room.
      const legs=[{name:candidate.label+' (hall side)',at:candidate.near},{name:candidate.label+' (room side)',at:candidate.far}];
      const done=[];
      for(const leg of legs){const r=await evaluate(`R.drive(${JSON.stringify(leg.at)})`);done.push(r);if(!r.ok)break;}
      attempts.push({door:candidate.label,room:candidate.room,legs:done});
      if(done.length===2&&done[1].ok&&done[1].status.includes(candidate.room)){room={...candidate,status:done[1].status,feet:done[1].feet};break;}
      // Return to the hall before trying the next door.
      await evaluate(`R.drive(${JSON.stringify(candidate.near)})`);await evaluate(`R.drive(${JSON.stringify(route.at(-1).at)})`);
    }
    assert.ok(room,`Walk reaches an adjoining room from the hall: ${JSON.stringify(attempts)}`);
    assert.ok(Math.abs(room.feet)<.015,'The room is on the ground-floor level');
    log.push(['in',room.room+' via '+room.label,+(room.feet-street).toFixed(3),room.status]);
    const skipped=attempts.filter(a=>a.door!==room.label).map(a=>({door:a.door,room:a.room,stop:a.legs.at(-1)}));
    // Turn around with snap turns, then walk out facing forward.
    const yawBefore=await evaluate('__buildingTest.walk.state.yaw');
    await evaluate('R.turn(6)');
    const turned=await evaluate('__buildingTest.walk.state.yaw');
    assert.ok(Math.abs(Math.abs(turned-yawBefore)-Math.PI)<1e-6,`Six snaps turn round: ${turned-yawBefore}`);
    for(const leg of [{name:room.label+' (room side)',at:room.far},{name:room.label+' (hall side)',at:room.near}]){
      const r=await evaluate(`R.drive(${JSON.stringify(leg.at)})`);assert.ok(r.ok,fail('out → '+leg.name,r));
    }
    for(const point of [...route].reverse())await check(point,'out');
    const home=await evaluate('R.state()');
    assert.ok(Math.hypot(home.x-cx,home.y-entrance.y)<.07&&Math.abs(home.feet-street)<.002,`Back on the footpath: ${JSON.stringify(home)}`);
    const continuity=await evaluate('({frames:R.frames,maxStep:R.maxStep,maxRise:R.maxRise,wallFrames:R.wallFrames})');
    assert.ok(continuity.maxStep<=1.4/72+1e-6,`No jump beyond walking pace: ${JSON.stringify(continuity)}`);
    assert.ok(continuity.maxRise<=-s.drop_m-street+.002,`No vertical change beyond the largest modelled step, pavement to landing: ${JSON.stringify(continuity)}`);
    assert.equal(continuity.wallFrames,0,'The body never stands inside a wall');

    // Adjacent masonry blocks: beside the opening the front wall stops the body before the visible facade.
    const masonry=await evaluate(`(()=>{const out=[];for(const dx of [-2.6,2.6]){
      __buildingTest.xr.motion.recover();__buildingTest.xr.motion.update(1/72,R.head,{},true);
      const start=R.plan(),r=R.drive([start[0]+dx,${entrance.face}+1.2]);out.push(r);}return out;})()`);
    assert.ok(masonry.every(r=>!r.ok&&r.blocked==='wall'&&r.y<entrance.face-.1&&Math.abs(r.feet-street)<.002),`Masonry beside the doors blocks: ${JSON.stringify(masonry)}`);
    // Each door edge leaves a body-width passage.
    for(const x of [entrance.door[0]+.3,entrance.door[1]-.3]){
      await evaluate('__buildingTest.xr.motion.recover();__buildingTest.xr.motion.update(1/72,R.head,{},true)');
      const a=await evaluate(`R.drive([${x},${entrance.y}])`),b=await evaluate(`R.drive([${x},${s.low_m+.5}])`);
      assert.ok(a.ok&&b.ok,`Clear passage near the door edge at x=${x.toFixed(2)}: ${JSON.stringify(b)}`);
    }

    // Hold Y in the hall: back on the footpath, facing the doors.
    await evaluate('__buildingTest.xr.motion.recover();__buildingTest.xr.motion.update(1/72,R.head,{},true)');
    for(const point of route.slice(1))assert.ok((await evaluate(`R.drive(${JSON.stringify(point.at)})`)).ok);
    const short=await evaluate('R.idle(50,{recover:true})');
    assert.equal(short.recovered,false,'A short Y press does nothing');
    await evaluate('R.idle(1)');
    const recovered=await evaluate('(()=>{let n=0;for(let i=0;i<90;i++)if(R.idle(1,{recover:true}).recovered)n++;return {n,...R.state(),yaw:__buildingTest.walk.state.yaw,head:R.plan()};})()');
    assert.ok(recovered.n===1&&Math.hypot(recovered.head[0]-cx,recovered.head[1]-entrance.y)<1e-6&&Math.abs(recovered.feet-street)<.002&&Math.abs(recovered.yaw)<1e-9,
      `Holding Y returns to the footpath: ${JSON.stringify(recovered)}`);
    await evaluate('R.idle(2)');

    // 2. The session through three.js: head pose, stereo views and controllers from the simulated device.
    const tick=(n=1,dt=1/72)=>evaluate(`(()=>{let ran=0;for(let i=0;i<${n};i++)if(__xrMock.tick(${dt}))ran++;return ran;})()`);
    const pose=()=>evaluate(`(()=>{const t=__buildingTest,p=new THREE.Vector3().setFromMatrixPosition(t.camera.matrixWorld);
      return {eye:[p.x,p.y,p.z],yaw:t.xr.motion.rig.yaw,body:[t.walk.state.x,t.walk.state.y,t.walk.state.feet],fade:t.xr.last?.fade,frames:t.renderer.info.render.frame,stats:t.xr.stats()};})()`);
    const axes=(hand,values)=>evaluate(`__xrMock.session.inputSources.find(s=>s.handedness==='${hand}').gamepad.axes=${JSON.stringify(values)}`);
    assert.ok(await tick(3)===3,'XR frames run from the session');
    let p=await pose();
    assert.ok(Math.hypot(p.eye[0]-cx,-p.eye[2]-entrance.y)<1e-3&&Math.abs(p.eye[1]-(street+1.62))<1e-3,`Eye over the footpath spawn at tracked height: ${JSON.stringify(p)}`);
    await screenshot('building-vr-footpath.png');
    await axes('left',[0,0,0,-1]);await tick(18,1/36);await axes('left',[0,0,0,0]);
    p=await pose();
    assert.ok(p.body[1]-entrance.y>.6&&p.body[1]-entrance.y<.75&&Math.abs(p.eye[0]-p.body[0])<1e-6&&Math.abs(-p.eye[2]-p.body[1])<1e-6,`Left stick walks toward the doors: ${JSON.stringify(p)}`);
    const before=p;
    await axes('right',[0,0,.9,0]);await tick(4);await axes('right',[0,0,0,0]);await tick(1);
    p=await pose();
    assert.ok(Math.abs(p.yaw-(before.yaw-Math.PI/6))<1e-9&&Math.hypot(p.eye[0]-before.eye[0],p.eye[2]-before.eye[2])<1e-6,`Right stick snaps 30° about the head: ${JSON.stringify([before,p])}`);
    // Focus and tracking loss.
    await evaluate('__xrMock.session.setVisibility("visible-blurred")');await axes('left',[0,0,0,-1]);await tick(10);
    let q=await pose();assert.ok(Math.hypot(q.body[0]-p.body[0],q.body[1]-p.body[1])<1e-9,'No travel while the session is blurred');
    await evaluate('__xrMock.session.setVisibility("visible")');await evaluate('__xrMock.lost=true');await tick(10);
    q=await pose();assert.ok(Math.hypot(q.body[0]-p.body[0],q.body[1]-p.body[1])<1e-9,'No travel without a pose');
    await evaluate('__xrMock.lost=false;__xrMock.emulated=true');await tick(10);
    q=await pose();assert.ok(Math.hypot(q.body[0]-p.body[0],q.body[1]-p.body[1])<1e-9,'No travel with an emulated position');
    await evaluate('__xrMock.emulated=false');
    // Controllers disconnect while the stick is held, then reconnect centred.
    await evaluate('__xrMock.session.setInputs([])');await tick(5);
    q=await pose();assert.ok(Math.hypot(q.body[0]-p.body[0],q.body[1]-p.body[1])<1e-9,'Missing controllers read as centred sticks');
    await evaluate('__xrMock.session.setInputs(__xrMock.controllers())');await tick(2);
    // A physical lean beyond the facade fades the view without moving the rig.
    await evaluate('__xrMock.head.z=-.05-3.2');await tick(2);q=await pose();
    assert.ok(q.fade>.5,`Head beyond reach of the body fades: ${q.fade}`);
    await evaluate('__xrMock.head.z=-.05');await tick(2);q=await pose();
    assert.ok(q.fade===0,'Fade clears when the head returns');
    // Right stick up and down change level, like Page Up and Page Down; a diagonal push only turns.
    const low=await pose();
    await axes('right',[0,0,0,-.9]);await tick(3);await axes('right',[0,0,0,0]);await tick(30);
    const up=await pose();
    assert.ok(up.body[2]>low.body[2]+1&&Math.abs(up.eye[0]-up.body[0])<1e-6&&Math.abs(-up.eye[2]-up.body[1])<1e-6&&up.fade<.01,
      `Right stick up goes one level up, eye over the body: ${JSON.stringify([low.body,up.body])}`);
    await axes('right',[0,0,0,.9]);await tick(3);await axes('right',[0,0,0,0]);await tick(30);
    const down=await pose();
    assert.ok(down.body[2]<up.body[2]-1,`Right stick down goes one level down: ${JSON.stringify([up.body,down.body])}`);
    await axes('right',[0,0,.9,-.6]);await tick(3);await axes('right',[0,0,0,0]);await tick(2);
    const diagonal=await pose();
    assert.ok(Math.abs(diagonal.body[2]-down.body[2])<1e-9&&Math.abs(diagonal.yaw-(down.yaw-Math.PI/6))<1e-9,
      `A diagonal push turns and keeps the level: ${JSON.stringify([down,diagonal])}`);
    // Hold Y through the device.
    await evaluate('__xrMock.session.inputSources.find(s=>s.handedness==="left").gamepad.buttons[5].pressed=true');await tick(24,1/20);
    await evaluate('__xrMock.session.inputSources.find(s=>s.handedness==="left").gamepad.buttons[5].pressed=false');await tick(1);
    q=await pose();
    assert.ok(Math.hypot(q.eye[0]-cx,-q.eye[2]-entrance.y)<1e-3,`Y held returns to the footpath: ${JSON.stringify(q)}`);
    assert.ok(q.frames>p.frames,'Every XR frame renders, whatever the desktop dirty flag says');
    assert.ok(q.stats&&q.stats.frames>50&&q.stats.draw_calls>0,'Frame statistics collected in the session');

    // Exit restores the desktop study exactly.
    const restored=async label=>{
      for(let i=0;i<40&&await evaluate('__buildingTest.renderer.xr.isPresenting');i++)await new Promise(r=>setTimeout(r,50));
      await settle();
      const r=await evaluate(`(()=>{const t=__buildingTest;return {presenting:t.renderer.xr.isPresenting||t.xr.presenting,walking:t.walk.active,orbit:t.controls.enabled,
        parent:t.camera.parent===null,vr:t.vrActive,view:[...t.camera.position.toArray(),...t.controls.target.toArray()],fov:t.camera.fov,scale:t.camera.scale.toArray(),
        boxes:Object.fromEntries(${JSON.stringify(Object.keys(study.boxes))}.map(id=>[id,document.getElementById(id).checked])),
        hidden:[...t.hiddenLevels],overlays:[...t.groups.values()].every(g=>g.overlays.visible),leaves:t.entranceLeaves.every(m=>m.visible)};})()`);
      assert.deepEqual({...r,view:undefined},{presenting:false,walking:false,orbit:true,parent:true,vr:false,view:undefined,fov:study.fov,scale:[1,1,1],boxes:study.boxes,hidden:['floor6'],overlays:true,leaves:true},`${label}: desktop settings restored`);
      assert.ok(r.view.every((v,i)=>Math.abs(v-study.view[i])<1e-6),`${label}: camera restored ${JSON.stringify([r.view,study.view])}`);
      const frame=await evaluate('__buildingTest.renderer.info.render.frame');
      await evaluate('document.querySelector("#cutaway").click()');await settle();await evaluate('document.querySelector("#cutaway").click()');await settle();
      assert.ok(await evaluate('__buildingTest.renderer.info.render.frame')>frame,`${label}: the desktop render loop runs`);
    };
    await evaluate('__xrMock.session.end()');
    await restored('First exit');
    assert.match(await evaluate('document.querySelector("#vr-note").textContent'),/^Last VR session: \d+ frames/,'Frame statistics reported after exit');

    // Second session, seated, without floor tracking support for the second half.
    await evaluate('document.querySelector("#vr-posture").value="seated";__xrMock.head={x:0,y:1.12,z:0,yaw:-.4,pitch:-.3};document.querySelector("#enter-vr").click()');
    for(let i=0;i<50&&!await evaluate('__buildingTest.renderer.xr.isPresenting');i++)await new Promise(r=>setTimeout(r,50));
    assert.equal(await evaluate('__xrMock.sessions.length===2&&__buildingTest.xr.presenting'),true,'A second session starts');
    await tick(2);p=await pose();
    assert.ok(Math.abs(p.eye[1]-(street+1.70))<1e-3&&Math.hypot(p.eye[0]-cx,-p.eye[2]-entrance.y)<1e-3,`Seated: one-time lift to 1.70 m eye height: ${JSON.stringify(p)}`);
    await evaluate('__xrMock.head.y=1.32');await tick(1);p=await pose();
    assert.ok(Math.abs(p.eye[1]-(street+1.90))<1e-3,'Seated: later head movement stays physical');
    await axes('left',[0,0,0,-1]);await tick(10,1/36);await axes('left',[0,0,0,0]);
    p=await pose();assert.ok(p.body[1]-entrance.y>.3,'Left stick works in the second session');
    await screenshot('building-vr-second-session.png');
    // Escape on the desktop keyboard ends the session.
    await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
    await cdp('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
    await restored('Escape exit');
    // Floor tracking unavailable: standing eye height is set once.
    await evaluate('document.querySelector("#vr-posture").value="standing";__xrMock.noFloor=true;__xrMock.head={x:0,y:0,z:0,yaw:0,pitch:0};document.querySelector("#enter-vr").click()');
    for(let i=0;i<50&&!await evaluate('__buildingTest.renderer.xr.isPresenting');i++)await new Promise(r=>setTimeout(r,50));
    assert.equal(await evaluate('__buildingTest.xr.referenceSpace'),'local','Falls back to local tracking');
    await tick(2);p=await pose();
    assert.ok(Math.abs(p.eye[1]-(street+1.65))<1e-3,`Local tracking stands at 1.65 m: ${JSON.stringify(p)}`);
    await evaluate('document.querySelector("#enter-vr").click()');
    await restored('Third exit');
    // A declined session leaves the desktop as it was and says why.
    await evaluate('__xrMock.noFloor=false;__xrMock.reject=true;document.querySelector("#enter-vr").click()');
    for(let i=0;i<40&&!(await evaluate('document.querySelector("#vr-note").textContent')).startsWith('VR could not start');i++)await new Promise(r=>setTimeout(r,50));
    assert.match(await evaluate('document.querySelector("#vr-note").textContent'),/^VR could not start: The user declined/,'Declined session explained');
    await restored('Declined session');
    // Without a headset the control explains what to do.
    await evaluate('__xrMock.reject=false;__xrMock.supported=false;navigator.xr.dispatchEvent(new Event("devicechange"))');await settle();
    await evaluate('document.querySelector("#enter-vr").click()');
    assert.match(await evaluate('document.querySelector("#vr-note").textContent'),/No immersive VR headset/,'Unavailable VR explained on click');
    assert.equal(await evaluate('__xrMock.sessions.length'),3,'No session requested without a device');
    // A lost WebGL context ends the session and offers a reload.
    assert.equal(await evaluate('document.querySelector("#webgl-lost").hidden'),true,'No context-lost message before a loss');
    await evaluate('__xrMock.supported=true;navigator.xr.dispatchEvent(new Event("devicechange"))');await settle();
    await evaluate('document.querySelector("#enter-vr").click()');
    for(let i=0;i<50&&!await evaluate('__buildingTest.renderer.xr.isPresenting');i++)await new Promise(r=>setTimeout(r,50));
    assert.equal(await evaluate('__buildingTest.xr.presenting'),true,'A session runs before the context loss');
    await evaluate('__buildingTest.renderer.getContext().getExtension("WEBGL_lose_context").loseContext()');
    for(let i=0;i<50&&await evaluate('__buildingTest.xr.presenting||document.querySelector("#webgl-lost").hidden');i++)await new Promise(r=>setTimeout(r,50));
    assert.deepEqual(await evaluate('({presenting:__buildingTest.xr.presenting,message:!document.querySelector("#webgl-lost").hidden,reload:!!document.querySelector("#webgl-reload")})'),{presenting:false,message:true,reload:true},'Context loss ends VR and shows the reload message');
    assert.deepEqual(exceptions,[],'No browser runtime exceptions');
    const width=Math.max(...log.map(r=>r[1].length));
    console.log('Route checkpoints (metres above the pavement):');
    for(const [leg,name,above,status] of log)console.log(`  ${leg.padEnd(3)} ${name.padEnd(width)} ${above.toFixed(3).padStart(6)}  ${status}`);
    console.log(JSON.stringify({continuity,room:{door:room.label,room:room.room},doors_not_passable:skipped}));
    console.log('PASS: VR route footpath to hall and adjoining room and back, masonry and door edges, Y recovery, simulated sessions: enter, controllers, level up and down, focus and tracking loss, exit, re-entry, seated, local tracking, declined, unavailable, context loss.');
  }finally{
    if(cdp&&ws?.readyState===WebSocket.OPEN){try{await cdp('Browser.close');}catch{}}
    ws?.close();if(child&&child.exitCode===null){await Promise.race([new Promise(r=>child.once('exit',r)),new Promise(r=>setTimeout(r,3000))]);if(child.exitCode===null)child.kill();}
    for(const p of [pageDir,profile]){assert.ok(path.resolve(p).startsWith(path.resolve(work)+path.sep));await fs.rm(p,{recursive:true,force:true,maxRetries:8,retryDelay:250});}
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
