/* Immersive VR for the building preview: Quest Browser, WebXR and Touch controllers drive the shared walker.
   Plan metres as in building-walk.js: world x is plan x, world z is -plan y, and yaw 0 faces plan +y.
   The headset owns the camera pose inside a player rig. Virtual travel, step height and snap turns move the rig. */

// Radial dead zone. Returns the stick rescaled to 0..1 beyond the dead zone and clamped to the unit circle.
function xrStick(x,y,deadZone){
  "use strict";
  deadZone=deadZone??.18;
  x=Number.isFinite(x)?x:0;y=Number.isFinite(y)?y:0;
  const length=Math.hypot(x,y);
  if(length<=deadZone)return {x:0,y:0,length:0};
  const scaled=Math.min(1,(length-deadZone)/(1-deadZone));
  return {x:x/length*scaled,y:y/length*scaled,length:scaled};
}

// One snap per deflection: the stick must return near the centre before the next turn.
// update(x) returns +1 for a left turn, -1 for a right turn, or 0.
function createSnapTurn(options){
  "use strict";
  options=options||{};
  const trigger=options.trigger??.65,rearm=options.rearm??.35;
  let armed=true;
  return {
    update(x){
      x=Number.isFinite(x)?x:0;
      if(!armed){if(Math.abs(x)<rearm)armed=true;return 0;}
      if(Math.abs(x)<trigger)return 0;
      armed=false;return x>0?-1:1;
    },
    // After lost focus or a new controller, wait for a centred stick.
    reset(){armed=false;},
    get armed(){return armed;}
  };
}

// A deliberate hold: fires once after `seconds`, then waits for release.
function createHold(seconds){
  "use strict";
  seconds=seconds??1;
  let held=0,spent=false;
  return {
    update(pressed,dt){
      if(!pressed){held=0;spent=false;return false;}
      if(spent)return false;
      held+=dt;
      if(held>=seconds){spent=true;return true;}
      return false;
    },
    reset(){held=0;spent=true;},
    get progress(){return spent?0:Math.min(1,held/seconds);}
  };
}

// Plan yaw of a head orientation {x,y,z,w}. Pitch and roll are removed. Looking straight up or down uses the head's up vector.
function xrHeadYaw(q){
  "use strict";
  const {x,y,z,w}=q;
  let fx=-2*(x*z+w*y),fz=-(1-2*(x*x+y*y));
  const fy=2*(w*x-y*z);
  if(Math.hypot(fx,fz)<.2){
    // Looking down, the top of the head points forward; looking up, it points back.
    const ux=2*(x*y-w*z),uz=2*(y*z+w*x),sign=fy<0?1:-1;
    fx=ux*sign;fz=uz*sign;
    if(Math.hypot(fx,fz)<1e-6)return 0;
  }
  return Math.atan2(-fx,-fz);
}

/* Locomotion core, free of WebXR and rendering so that tests can drive it.
   head: tracked pose in the rig's frame, {x, y, z, yaw}; y is height above the tracked floor.
   input: {move:[x,y] left stick, turn: right stick x, level: right stick y, recover: Y held}. walk: the shared walker.
   options.changeLevel(direction) moves the walker one level up (+1) or down (-1) and returns true when it did. */
function createXrMotion(options){
  "use strict";
  const {walk}=options;
  const speed=options.speed??1.4,deadZone=options.deadZone??.18,snapStep=options.snapStep??Math.PI/6;
  const seatedEye=options.seatedEye??1.7,eye=options.eye??1.65,maxStep=options.maxStep??.1;
  const followSpeed=options.followSpeed??3;
  const rig={x:0,y:0,z:0,yaw:0};
  const snap=createSnapTurn(options.snap),climb=createSnapTurn(options.climb),hold=createHold(options.holdSeconds??1);
  const blinkSeconds=options.blinkSeconds??.3;
  let pending=null,calibrate=true,seat=0,posture='standing',floor=true,spawn=null,blink=0;
  const resetInputs=()=>{snap.reset();climb.reset();hold.reset();};
  const W=walk.state;
  // Plan point of a rig-frame position.
  function toPlan(h){
    const c=Math.cos(rig.yaw),s=Math.sin(rig.yaw);
    return [rig.x+h.x*c+h.z*s,-(rig.z-h.x*s+h.z*c)];
  }
  // Turn and move the rig so that the head stands over plan (x, y) and faces `yaw`.
  function place(h,x,y,yaw){
    rig.yaw=yaw-h.yaw;
    const c=Math.cos(rig.yaw),s=Math.sin(rig.yaw);
    rig.x=x-(h.x*c+h.z*s);rig.z=-y-(-h.x*s+h.z*c);
  }
  // choice: {posture:'standing'|'seated', floor: floor-relative tracking, spawn:{key,x,y,offset,yaw}}.
  function begin(choice){
    posture=choice.posture==='seated'?'seated':'standing';floor=choice.floor!==false;spawn=choice.spawn||null;
    calibrate=true;seat=0;blink=0;pending={x:W.x,y:W.y,yaw:spawn?.yaw??W.yaw};
    resetInputs();
  }
  // Keep the body and the view where they are when the tracking origin jumps.
  function realign(yaw){pending={x:W.x,y:W.y,yaw};}
  function recover(){
    if(!spawn||!walk.moveTo(spawn.key,spawn.x,spawn.y,spawn.offset))return false;
    pending={x:W.x,y:W.y,yaw:spawn.yaw};return true;
  }
  function update(dt,head,input={},focused=true){
    dt=Math.min(maxStep,Math.max(0,Number.isFinite(dt)?dt:0));
    const result={moved:false,turned:0,level:0,recovered:false,fade:0,gap:0,lost:!head,height:false};
    blink=Math.max(0,blink-dt);
    if(!head){
      // No tracking: no travel, and nothing queued for when tracking returns.
      resetInputs();
      result.height=walk.settle(dt);rig.y=W.shown+seat;return result;
    }
    if(calibrate){
      // A seated user stands up virtually once; later leaning stays physical. Floor tracking needs no offset when standing.
      seat=posture==='seated'?seatedEye-head.y:floor?0:eye-head.y;calibrate=false;
    }
    if(pending){place(head,pending.x,pending.y,pending.yaw);pending=null;result.moved=true;}
    // Physical movement: the body follows the head where walls and floors allow, no faster than a brisk step,
    // so that a tracking jump cannot carry the body through the house.
    let [hx,hy]=toPlan(head);
    const lag=Math.hypot(hx-W.x,hy-W.y),reach=Math.min(lag,followSpeed*dt+.02);
    if(lag>.002&&walk.travel((hx-W.x)/lag*reach,(hy-W.y)/lag*reach))result.moved=true;
    if(focused){
      if(hold.update(Boolean(input.recover),dt)&&recover()){
        place(head,pending.x,pending.y,pending.yaw);pending=null;result.recovered=result.moved=true;
      }
      const turn=snap.update(input.turn);
      if(turn){
        // Pivot about the head: the view turns, the body stays.
        [hx,hy]=toPlan(head);place(head,hx,hy,rig.yaw+head.yaw+turn*snapStep);result.turned=turn;
      }
      // Up or down one level, like Page Up and Page Down on the desktop: the head goes over the new body point,
      // facing the same way, behind a short fade.
      const level=climb.update(input.level);
      if(level&&options.changeLevel?.(level)){
        place(head,W.x,W.y,rig.yaw+head.yaw);result.level=level;result.moved=true;blink=blinkSeconds;
      }
      const move=input.move||[0,0],stick=xrStick(move[0],move[1],deadZone);
      if(stick.length){
        // Head-relative: forward is where the face points, with pitch removed. Pushing the stick forward gives negative y.
        const yaw=rig.yaw+head.yaw,fx=-Math.sin(yaw),fy=Math.cos(yaw),ahead=-stick.y,across=stick.x,reach=speed*dt;
        const x0=W.x,y0=W.y;
        walk.travel((fx*ahead+fy*across)*reach,(fy*ahead-fx*across)*reach);
        const dx=W.x-x0,dy=W.y-y0;
        if(dx||dy){rig.x+=dx;rig.z-=dy;result.moved=true;}
      }
    }else resetInputs();
    result.height=walk.settle(dt);
    rig.y=W.shown+seat;W.yaw=rig.yaw+head.yaw;
    [hx,hy]=toPlan(head);
    // A lean into a wall leaves the head ahead of the body: fade gently instead of pushing the view.
    result.gap=Math.hypot(hx-W.x,hy-W.y);result.fade=Math.min(.92,Math.max(0,(result.gap-.12)/.3));
    if(blink>0)result.fade=Math.max(result.fade,Math.min(1,blink/blinkSeconds*1.5));
    return result;
  }
  return {begin,update,realign,recover,rig,toPlan,
    get seat(){return seat;},get posture(){return posture;},get holdProgress(){return hold.progress;},snap,climb,resetInputs};
}

/* WebXR session for the building preview.
   options: renderer, scene, camera, walk, prepare() -> {ok, spawn, reason} (sets up the scene for VR),
   restore() (puts the desktop view back), onMessage(text) for diagnostics. */
function createBuildingXR(THREE,options){
  "use strict";
  const {renderer,scene,camera,walk,prepare,restore,onMessage=()=>{}}=options;
  const motion=createXrMotion({walk,changeLevel:options.changeLevel,...(options.motion||{})});
  const rig=new THREE.Group();rig.name='VR player rig';
  // A dark shell around the head for leans into walls. Its shape ignores head rotation.
  const veil=new THREE.Mesh(new THREE.SphereGeometry(.35,16,12),new THREE.MeshBasicMaterial({color:0x000000,side:THREE.BackSide,transparent:true,opacity:0,depthTest:false,depthWrite:false}));
  veil.name='VR lean fade';veil.renderOrder=1000;veil.visible=false;veil.frustumCulled=false;rig.add(veil);
  let session=null,space=null,spaceType=null,last=null,visibility='visible',starting=false,lastResult=null;
  const saved={camera:null};
  // Frame statistics for the current or last session. Nothing is claimed without a measurement.
  let stats=null;
  const newStats=()=>({frames:0,total:0,worst:0,slow:0,samples:[],calls:0,triangles:0,rate:null});
  function measure(dt){
    if(!stats||dt<=0||dt>1)return;
    const ms=dt*1000;stats.frames++;stats.total+=ms;stats.worst=Math.max(stats.worst,ms);
    if(stats.samples.length<4000)stats.samples.push(ms);
    const budget=1000/(stats.rate||72);if(ms>budget*1.5)stats.slow++;
    stats.calls=renderer.info.render.calls;stats.triangles=renderer.info.render.triangles;
  }
  function summary(){
    if(!stats||!stats.frames)return null;
    const sorted=[...stats.samples].sort((a,b)=>a-b),p95=sorted[Math.min(sorted.length-1,Math.floor(sorted.length*.95))];
    return {frames:stats.frames,mean_ms:+(stats.total/stats.frames).toFixed(2),p95_ms:+p95.toFixed(2),worst_ms:+stats.worst.toFixed(2),
      over_budget_frames:stats.slow,nominal_hz:stats.rate,draw_calls:stats.calls,triangles:stats.triangles};
  }
  async function availability(){
    if(typeof window==='undefined')return {ok:false,reason:'No browser window.'};
    if(!window.isSecureContext)return {ok:false,reason:'VR needs a secure page. Open http://localhost (USB with adb reverse) or https.'};
    if(!navigator.xr)return {ok:false,reason:'This browser has no WebXR. Open the page in Quest Browser.'};
    try{
      if(!await navigator.xr.isSessionSupported('immersive-vr'))return {ok:false,reason:'No immersive VR headset is available to this browser.'};
    }catch(e){return {ok:false,reason:'WebXR refused the support check: '+(e.message||e)};}
    return {ok:true,reason:''};
  }
  // Controller state from the session's input sources. Missing controllers read as centred sticks.
  function readInput(sources){
    const input={move:[0,0],turn:0,level:0,recover:false,controllers:0};
    for(const source of sources||[]){
      const pad=source.gamepad;if(!pad)continue;
      input.controllers++;
      // xr-standard puts the thumbstick on axes 2 and 3; some runtimes report only axes 0 and 1.
      const axes=pad.axes||[],sx=axes.length>=4?axes[2]:axes[0]||0,sy=axes.length>=4?axes[3]:axes[1]||0;
      if(source.handedness==='left'){input.move=[sx,sy];input.recover=Boolean(pad.buttons?.[5]?.pressed);}
      // The right stick's stronger axis wins, so that a turn never also changes level.
      else if(source.handedness==='right'){if(Math.abs(sx)>=Math.abs(sy))input.turn=sx;else input.level=sy;}
    }
    return input;
  }
  function onInputChange(){motion.resetInputs();}
  function onVisibility(){visibility=session?.visibilityState||'visible';if(visibility!=='visible')motion.resetInputs();}
  function onReset(){
    // The runtime moved the tracking origin (a recentre). Keep the body and current heading.
    motion.realign(walk.state.yaw);last=null;
  }
  async function start(posture='standing'){
    if(session||starting)return false;
    // Call from a click. Nothing is awaited before requestSession, so the click still counts as the user's request.
    if(!window.isSecureContext||!navigator.xr){onMessage((await availability()).reason);return false;}
    starting=true;
    const prepared=prepare();
    if(!prepared.ok){starting=false;onMessage(prepared.reason);return false;}
    let s=null;
    try{
      s=await navigator.xr.requestSession('immersive-vr',{optionalFeatures:['local-floor','bounded-floor']});
      try{space=await s.requestReferenceSpace('local-floor');spaceType='local-floor';}
      catch{space=await s.requestReferenceSpace('local');spaceType='local';}
      renderer.xr.setReferenceSpaceType(spaceType);
      saved.camera={position:camera.position.clone(),quaternion:camera.quaternion.clone(),scale:camera.scale.clone(),parent:camera.parent};
      camera.position.set(0,0,0);camera.quaternion.identity();camera.scale.set(1,1,1);
      scene.add(rig);rig.add(camera);walk.hold(true);
      motion.begin({posture,floor:spaceType==='local-floor',spawn:prepared.spawn});
      session=s;visibility=s.visibilityState||'visible';last=null;stats=newStats();lastResult=null;
      s.addEventListener('inputsourceschange',onInputChange);s.addEventListener('visibilitychange',onVisibility);
      space.addEventListener?.('reset',onReset);
      await renderer.xr.setSession(s);
      // Quest Browser exposes fixed foveation on the layer; it lowers peripheral resolution.
      const layer=s.renderState?.baseLayer;if(layer&&'fixedFoveation' in layer)layer.fixedFoveation=1;
      if(s.supportedFrameRates?.length)stats.rate=s.frameRate||null;
      starting=false;
      onMessage('');
      return true;
    }catch(e){
      starting=false;
      if(s&&!session){try{await s.end();}catch{}}
      cleanup();
      onMessage('VR could not start: '+(e.message||e));
      return false;
    }
  }
  function cleanup(){
    if(session){
      session.removeEventListener('inputsourceschange',onInputChange);session.removeEventListener('visibilitychange',onVisibility);
    }
    space?.removeEventListener?.('reset',onReset);
    session=null;space=null;last=null;visibility='visible';
    walk.hold(false);
    if(camera.parent===rig)rig.remove(camera);
    if(saved.camera){
      camera.position.copy(saved.camera.position);camera.quaternion.copy(saved.camera.quaternion);camera.scale.copy(saved.camera.scale);
      saved.camera.parent?.add(camera);saved.camera=null;
    }
    if(rig.parent)rig.parent.remove(rig);
    veil.visible=false;
    restore();
  }
  // three.js restores its framebuffer and the window animation loop before this event.
  renderer.xr.addEventListener('sessionend',()=>{
    const report=summary();
    if(session)cleanup();
    if(report){console.info('VR frame times',report);onMessage(`Last VR session: ${report.frames} frames, mean ${report.mean_ms} ms, 95th percentile ${report.p95_ms} ms.`);}
  });
  function end(){if(session)return session.end().catch(()=>{});return Promise.resolve();}
  // Call once for each XR frame before rendering.
  function frame(time,xrFrame){
    if(!session||!xrFrame)return;
    const dt=last===null?0:(time-last)/1000;last=time;measure(dt);
    const pose=space?xrFrame.getViewerPose(space):null;
    // A pose with an emulated position has lost positional tracking: look around, but do not travel.
    let head=null;
    if(pose&&!pose.emulatedPosition){
      const p=pose.transform.position,o=pose.transform.orientation;
      head={x:p.x,y:p.y,z:p.z,yaw:xrHeadYaw(o)};
    }
    const input=readInput(session.inputSources);
    const result=motion.update(dt,head,input,visibility==='visible');lastResult={...result,input};
    rig.position.set(motion.rig.x,motion.rig.y,motion.rig.z);rig.rotation.set(0,motion.rig.yaw,0);
    if(head){veil.position.set(head.x,head.y,head.z);veil.material.opacity=result.fade;veil.visible=result.fade>.01;}
    else veil.visible=false;
    if(result.moved||result.turned||result.height)walk.refresh();
  }
  return {availability,start,end,frame,motion,rig,stats:summary,
    get presenting(){return Boolean(session);},get starting(){return starting;},get referenceSpace(){return spaceType;},
    get last(){return lastResult;},get visibility(){return visibility;}};
}
if(typeof module!=='undefined')module.exports={xrStick,createSnapTurn,createHold,xrHeadYaw,createXrMotion,createBuildingXR};
