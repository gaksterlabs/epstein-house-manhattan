// Generated, frozen local preview only; never connects to the writable editor.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {spawn} = require('node:child_process');
const {pathToFileURL} = require('node:url');

(async()=>{
  const root=path.resolve(__dirname,'..'),work=path.join(root,'.asset-work');
  const pageDir=await fs.mkdtemp(path.join(work,'building-browser-'));
  const profile=await fs.mkdtemp(path.join(work,'building-chrome-'));
  const output=path.join(work,'browser-previews');
  let child,ws,cdp;
  try{
    const source=path.resolve(process.env.BUILDING_PREVIEW_DIR||path.join(work,'building-reconstruction'),'index.html');
    let html=await fs.readFile(source,'utf8');
    html=html.replace('<head>',`<head><base href="${new URL('./',pathToFileURL(source)).href}">`);
    assert.ok(html.includes('// BUILDING_PREVIEW_READY'));
    html=html.replace('// BUILDING_PREVIEW_READY',`const firstFramePixel=new Uint8Array(4);
      if(renderer){const gl=renderer.getContext();gl.readPixels(1,1,1,1,gl.RGBA,gl.UNSIGNED_BYTE,firstFramePixel);}
      window.__buildingTest={data,scene,camera,controls,renderer,groups,routes,streetLevel,exterior,surroundings,hiddenLevels,building,pickable,setFloor,setMode,fit,selectFeature,firstFramePixel:[...firstFramePixel]};`);
    const page=path.join(pageDir,'index.html');await fs.writeFile(page,html);
    let executable;
    for(const p of [process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean)){try{await fs.access(p);executable=p;break;}catch{}}
    assert.ok(executable,'Chrome or Edge installed');
    child=spawn(executable,['--headless=new','--no-sandbox','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader','--use-angle=swiftshader','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore',windowsHide:true});
    let port;for(let i=0;i<150;i++){try{port=+(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];break;}catch{await new Promise(r=>setTimeout(r,100));}}
    assert.ok(port,'Chromium started');
    const pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
    await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
    const pending=new Map(),exceptions=[];let seq=0;
    ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.method==='Runtime.exceptionThrown')exceptions.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result);}};
    cdp=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq,timer=setTimeout(()=>{pending.delete(id);reject(Error(method+' timeout'));},30000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));});
    const evaluate=async expression=>{const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value;};
    await cdp('Runtime.enable');await cdp('Page.enable');
    await cdp('Emulation.setDeviceMetricsOverride',{width:1560,height:1000,deviceScaleFactor:1,mobile:false});
    await cdp('Page.navigate',{url:pathToFileURL(page).href});
    for(let i=0;i<150;i++){if(await evaluate('!!window.__buildingTest'))break;await new Promise(r=>setTimeout(r,100));}
    assert.equal(await evaluate('!!window.__buildingTest?.renderer'),true,'WebGL renderer created');
    assert.deepEqual(await evaluate('__buildingTest.firstFramePixel'),[232,236,230,255],'The canvas is painted at its final size before the first animation frame');
    assert.equal(await evaluate('document.querySelector("#webgl-error").hidden'),true);
    assert.equal(await evaluate('__buildingTest.groups.size'),10,'All ten levels have 3D groups');
    assert.equal(await evaluate('document.querySelector("#view-title").textContent'),'10 levels · three stair systems');
    assert.ok(await evaluate('__buildingTest.groups.get("subcellar").group.position.y<__buildingTest.groups.get("cellar").group.position.y'));
    assert.ok(await evaluate('__buildingTest.groups.get("floor7").group.position.y<__buildingTest.groups.get("roof").group.position.y'));
    assert.equal(await evaluate('__buildingTest.routes.children.length'),3,'Three continuous stair guides');
    const settle=()=>evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');
    const key=async(key,code,vk,extra={})=>{await cdp('Input.dispatchKeyEvent',{type:'keyDown',key,code,windowsVirtualKeyCode:vk,...extra});await cdp('Input.dispatchKeyEvent',{type:'keyUp',key,code,windowsVirtualKeyCode:vk,...extra});await settle();};
    const view=()=>evaluate('[...__buildingTest.camera.position.toArray(),...__buildingTest.controls.target.toArray(),__buildingTest.camera.fov]');
    const sameView=(a,b)=>assert.ok(a.every((v,i)=>Math.abs(v-b[i])<1e-6),`Camera position and orbit target stay fixed: ${JSON.stringify({a,b})}`);
    const screenshot=async name=>{await settle();const shot=await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});await fs.mkdir(output,{recursive:true});await fs.writeFile(path.join(output,name),Buffer.from(shot.data,'base64'));};
    await screenshot('building-overview.png');
    // Plan-view floor materials, lift tubes and level switches are display features of the working build.
    if(await evaluate('!!__buildingTest.data.floor_materials')){
      assert.ok(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor2").floor_coverings.length>3'),'Floor 2 carries floor-covering layers');
      assert.ok(await evaluate('(()=>{const found=[];__buildingTest.groups.get("floor2").group.traverse(o=>{if(o.userData.floorCovering)found.push(o);});return found.length>3&&found.every(m=>m.material.map&&m.geometry.attributes.uv)&&!found.some(m=>__buildingTest.pickable.includes(m));})()'),'Coverings are textured meshes that leave room selection alone');
      assert.ok(await evaluate('__buildingTest.data.floors.find(f=>f.key==="roof").floor_coverings.every(l=>l.material.startsWith("source:"))'),'Roof regions keep their aerial snips');
    }
    assert.ok(await evaluate('["subcellar","cellar","floor1","floor2","floor3","floor4","floor5","floor6","floor7"].every(k=>__buildingTest.groups.get(k).lifts.children.length>=1)'),'Every level below the roof carries an elevator tube');
    assert.equal(await evaluate('__buildingTest.groups.get("roof").lifts'),undefined,'The tube stops beneath the roof');
    await evaluate('document.querySelector("#elevator").click()');
    assert.equal(await evaluate('[...__buildingTest.groups.values()].some(g=>g.lifts?.visible)'),false,'Elevator switch hides the tubes');
    await evaluate('document.querySelector("#elevator").click()');
    const beforeLevels=await view();
    await evaluate('document.querySelector(".level-toggle[data-level=roof]").click();document.querySelector(".level-toggle[data-level=floor7]").click()');
    assert.equal(await evaluate('[...__buildingTest.groups].filter(([k,g])=>!g.group.visible).map(([k])=>k).sort().join()'),'floor7,roof','Level switches hide only their levels');
    assert.equal(await evaluate('document.querySelector(".level-toggle[data-level=all]").indeterminate&&location.hash.includes("hide=roof,floor7")'),true,'Hidden levels show in the master switch and the address');
    sameView(beforeLevels,await view());
    await evaluate('document.querySelector(".level-toggle[data-level=all]").click();document.querySelector(".level-toggle[data-level=all]").click()');
    assert.equal(await evaluate('[...__buildingTest.groups.values()].every(g=>g.group.visible)&&__buildingTest.hiddenLevels.size===0'),true,'Master switch restores every level');
    // Cutaway, Exterior and Separate floors keep the current view.
    await evaluate('(()=>{const {camera,controls}=__buildingTest;controls.enableDamping=false;controls.dispatchEvent({type:"start"});camera.position.x+=3;controls.update();})()');
    const held=await view();
    await evaluate('document.querySelector("#cutaway").click()');sameView(held,await view());
    await evaluate('document.querySelector("#cutaway").click()');sameView(held,await view());
    if(await evaluate('!!__buildingTest.exterior')){
      await evaluate('document.querySelector("#exterior").click()');sameView(held,await view());
      await evaluate('document.querySelector("#exterior").click()');sameView(held,await view());
    }
    await evaluate('document.querySelector("#exploded").click()');
    sameView(held,await view());
    await evaluate('document.querySelector("#exploded").click();__buildingTest.fit()');
    if(await evaluate('!!__buildingTest.exterior')){
      assert.equal(await evaluate('__buildingTest.exterior.visible'),false,'Exterior starts off');
      const before=await evaluate('JSON.stringify(__buildingTest.data.floors)');
      assert.equal(await evaluate('__buildingTest.surroundings.visible'),false,'Surroundings start off in the study');
      const beforeSurroundings=await view();
      await evaluate('document.querySelector("#surroundings").click()');
      assert.equal(await evaluate('__buildingTest.surroundings.visible&&!__buildingTest.exterior.visible'),true,'Surroundings can be enabled with separated floors and no facade');
      assert.equal(await evaluate(`(()=>{
        const {surroundings,pickable}=__buildingTest,paint=surroundings.getObjectByName('71st Street');
        const asphalt=paint.parent,top=asphalt.geometry.parameters.options.depth;
        const normal=new THREE.Vector3(0,0,1).applyQuaternion(paint.getWorldQuaternion(new THREE.Quaternion()));
        return paint.isMesh&&asphalt.parent===surroundings&&Math.abs(paint.position.z-top)<1e-8&&
          normal.y>0.999999&&paint.material.map.isCanvasTexture&&!pickable.includes(paint);
      })()`),true,'The 71st Street marking sits flush on the asphalt and leaves picking alone');
      sameView(beforeSurroundings,await view());
      await evaluate('document.querySelector("#exterior").click()');
      assert.deepEqual(exceptions,[],'Exterior toggle runs without errors');
      assert.equal(await evaluate('__buildingTest.exterior.visible&&__buildingTest.building.visible&&__buildingTest.routes.visible'),true,'Exterior overlays the retained interior assembly');
      assert.equal(await evaluate('["exploded","cutaway","objects","cameras","labels","service-outlines"].every(id=>!document.getElementById(id).disabled)'),true,'Exterior leaves structural controls available');
      assert.equal(await evaluate('document.querySelector("#exploded").checked&&document.querySelector("#cutaway").checked'),true,'Enabling exterior preserves separation and cutaway choices');
      assert.equal(await evaluate('document.querySelector("#exterior-sources").children.length'),await evaluate('__buildingTest.data.exterior_facade.sources.length'),'All supplied references linked');
      assert.match(await evaluate('document.querySelector("#exterior-note").textContent'),/approximate/i);
      assert.ok(await evaluate('__buildingTest.exterior.children.reduce((n,g)=>n+g.children.length,0)>100'),'Architectural shell has facade and roof detail');
      assert.equal(await evaluate('Array.from(__buildingTest.exterior.userData.floorGroups).every(([key,g])=>{const f=__buildingTest.data.floors.find(f=>f.key===key);return Math.abs(g.position.y+f.elevation_m-__buildingTest.groups.get(key).group.position.y)<1e-8})'),true,'Facade sections follow the same separated offsets as their floors');
      assert.equal(await evaluate('Array.from(__buildingTest.exterior.userData.floorGroups).every(([key,g])=>g.children.every(o=>o.material.clippingPlanes.length===1)&&Math.abs(g.userData.clipPlane.constant-(__buildingTest.groups.get(key).group.position.y+1.1))<1e-8)'),true,'Cutaway clips facade meshes and seams at each displayed floor height');
      await screenshot('building-exterior-separated-cutaway.png');
      await evaluate('document.querySelector("#cutaway").click()');
      assert.equal(await evaluate('__buildingTest.exterior.children.every(g=>g.children.every(o=>o.material.clippingPlanes.length===0))'),true,'Full facade returns independently of separation');
      await screenshot('building-exterior-separated.png');
      await evaluate('document.querySelector("#exploded").click();__buildingTest.fit()');
      assert.equal(await evaluate('__buildingTest.exterior.children.every(g=>Math.abs(g.position.y)<1e-8)'),true,'Facade rejoins at drawing elevations');
      assert.equal(await evaluate('__buildingTest.surroundings.visible&&!document.querySelector("#surroundings").disabled'),true,'Joined exterior shows the street and neighbour massing');
      assert.ok(await evaluate('__buildingTest.surroundings.children.length>20&&__buildingTest.surroundings.children.every(o=>!__buildingTest.pickable.includes(o))'),'Surroundings hold ground, street, trees and ghost massing without intercepting selection');
      if(await evaluate('!!__buildingTest.data.exterior_materials'))assert.ok(await evaluate('(()=>{let n=0;__buildingTest.exterior.traverse(o=>{if(o.material?.map)n++;});return n>20;})()'),'Facade parts carry textures');
      await evaluate('document.querySelector("#surroundings").click()');
      assert.equal(await evaluate('__buildingTest.surroundings.visible'),false,'Surroundings switch off independently');
      await evaluate('document.querySelector("#surroundings").click()');
      assert.equal(await evaluate('(()=>{const b=__buildingTest.data.exterior_facade.bounds_m;__buildingTest.camera.updateMatrixWorld();return [0,1].every(i=>[0,1].every(j=>[0,1].every(k=>{const p=new THREE.Vector3(b[i?3:0],b[j?4:1],b[k?5:2]).project(__buildingTest.camera);return Math.abs(p.x)<=1&&Math.abs(p.y)<=1})));})()'),true,'Exterior fits the viewport');
      await screenshot('building-exterior-front.png');
      await evaluate('(()=>{const {camera,controls}=__buildingTest;controls.enableDamping=false;camera.position.z=2*controls.target.z-camera.position.z;controls.update()})()');
      await screenshot('building-exterior-rear.png');
      if(await evaluate('!!__buildingTest.data.exterior_facade.inspection_report')){
        assert.equal(await evaluate('__buildingTest.exterior.userData.floorGroups.has("subcellar")'),true,'Rear basement exterior follows its floor');
        assert.equal(await evaluate('__buildingTest.groups.get("roof").group.visible'),false,'Full exterior replaces the overlapping structural roof surfaces');
        await evaluate('__buildingTest.setFloor("roof")');
        assert.equal(await evaluate('__buildingTest.exterior.userData.floorGroups.get("roof").children.some(m=>m.name==="Recessed east court floor")'),true,'Roof view contains the court');
        await screenshot('building-exterior-roof.png');
      }
      await evaluate('__buildingTest.controls.enableDamping=true;document.querySelector("#cutaway").click();__buildingTest.setFloor("floor1")');
      assert.equal(await evaluate('__buildingTest.exterior.visible&&__buildingTest.exterior.children.filter(g=>g.visible).length===1'),true,'Individual floor shows its own facade section');
      assert.equal(await evaluate('Math.abs(__buildingTest.exterior.userData.floorGroups.get("floor1").userData.clipPlane.constant-1.1)<1e-8'),true,'Individual-floor cutaway uses the local floor datum');
      await screenshot('building-exterior-floor1-cutaway.png');
      await evaluate('__buildingTest.setFloor("floor3")');
      assert.equal(await evaluate('Math.abs(__buildingTest.exterior.userData.floorGroups.get("floor3").position.y+__buildingTest.data.floors.find(f=>f.key==="floor3").elevation_m)<1e-8'),true,'Upper-floor facade is rebased with its interior');
      assert.equal(await evaluate('(()=>{const t=__buildingTest,f=t.data.floors.find(f=>f.key==="floor3");return t.surroundings.visible&&!document.querySelector("#surroundings").disabled&&Math.abs(t.surroundings.position.y-(t.data.street_elevation_m-f.elevation_m))<1e-8;})()'),true,'Single-floor views keep surroundings at the correct height below the floor');
      await evaluate('__buildingTest.setMode("plan")');
      assert.equal(await evaluate('__buildingTest.exterior.visible'),false,'Source plans hide the exterior');
      assert.equal(await evaluate('!__buildingTest.surroundings.visible&&document.querySelector("#surroundings").disabled&&document.querySelector("#surroundings").checked'),true,'Source plans retain the surroundings choice for 3D');
      await evaluate('__buildingTest.setMode("3d");__buildingTest.fit()');
      assert.equal(await evaluate('__buildingTest.exterior.visible'),true,'3D restores the exterior');
      assert.equal(await evaluate('__buildingTest.surroundings.visible'),true,'3D restores surroundings');
      await evaluate('__buildingTest.setFloor("all")');
      await evaluate('document.querySelector("#exterior").click()');
      assert.equal(await evaluate('__buildingTest.exterior.visible'),false);
      assert.equal(await evaluate('__buildingTest.surroundings.visible'),true,'Turning off the facade keeps surroundings visible');
      await evaluate('document.querySelector("#surroundings").click()');
      assert.equal(await evaluate('!document.querySelector("#exploded").checked&&document.querySelector("#cutaway").checked'),true,'Switching off preserves current structural choices');
      await evaluate('document.querySelector("#exploded").click()');
      assert.equal(await evaluate('JSON.stringify(__buildingTest.data.floors)'),before,'Exterior never changes source room/stair geometry');
    }
    assert.equal(await evaluate('document.querySelector("#street-level").checked'),false,'Street reference starts off');
    assert.equal(await evaluate('__buildingTest.streetLevel.visible'),false);
    const beforeStreet=await view();
    await evaluate('document.querySelector("#street-level").click()');
    assert.equal(await evaluate('__buildingTest.streetLevel.visible'),true,'Street reference can be enabled for the whole building');
    sameView(beforeStreet,await view());
    assert.equal(await evaluate('(()=>{const p=__buildingTest.streetLevel,f=__buildingTest.data.floors.find(f=>f.key==="floor1");return Math.abs(p.position.y-(__buildingTest.groups.get(f.key).group.position.y+__buildingTest.data.street_elevation_m))<1e-8&&p.geometry.parameters.width>=f.bounds[2]-f.bounds[0]+16&&p.geometry.parameters.height>=f.bounds[3]-f.bounds[1]+16;})()'),true,'Plane extends beyond F1 and stays at its sidewalk datum with floors separated');
    assert.equal(await evaluate('__buildingTest.streetLevel.material.transparent&&__buildingTest.streetLevel.material.opacity===.28&&!__buildingTest.streetLevel.material.depthWrite'),true,'Street stays translucent without hiding basement geometry');
    assert.equal(await evaluate('__buildingTest.pickable.includes(__buildingTest.streetLevel)'),false,'Street does not intercept room selection');
    await screenshot('building-street-separated.png');
    await evaluate('__buildingTest.setFloor("floor1")');
    assert.equal(await evaluate('__buildingTest.streetLevel.visible'),false,'Street hides in individual-floor views');
    assert.equal(await evaluate('document.querySelector("#street-level").disabled'),true);
    await evaluate('__buildingTest.setFloor("all");__buildingTest.setMode("plan")');
    assert.equal(await evaluate('__buildingTest.streetLevel.visible'),false,'Source plans hide the street reference');
    assert.equal(await evaluate('document.querySelector("#street-level").disabled'),true);
    await evaluate('__buildingTest.setMode("3d")');
    assert.equal(await evaluate('__buildingTest.streetLevel.visible'),true,'Returning to the whole-building 3D view retains the choice');
    await evaluate('document.querySelector("#exploded").click()');
    assert.equal(await evaluate('(()=>{const f=__buildingTest.data.floors.find(f=>f.key==="floor1");return Math.abs(__buildingTest.streetLevel.position.y-(f.elevation_m+__buildingTest.data.street_elevation_m))<1e-8&&__buildingTest.data.street_elevation_m===-1.524;})()'),true,'Stacked street sits at the recorded sidewalk level below F1');
    await screenshot('building-street-stacked.png');
    await evaluate('document.querySelector("#street-level").click()');
    assert.equal(await evaluate('__buildingTest.streetLevel.visible'),false,'Street toggle removes the plane');
    assert.equal(await evaluate('__buildingTest.groups.get("subcellar").group.position.y'),-6.848475);
    assert.equal(await evaluate('__buildingTest.groups.get("roof").group.position.y'),30.565725);
    await evaluate('document.querySelector("#cutaway").click()');
    assert.equal(await evaluate('[...__buildingTest.groups.values()].every(g=>g.infill.visible)'),true,'Both toggles off show the wall infill');
    assert.ok(await evaluate('__buildingTest.groups.get("floor2").infill.children.length>0'),'Upper wall bands join the large F2–F3 gap');
    assert.equal(await evaluate('(()=>{const f=__buildingTest.data.floors.find(f=>f.key==="floor2"),upper=__buildingTest.data.floors.find(f=>f.key==="floor3");return f.stacked_wall_infill.every(w=>Math.abs(f.elevation_m+w.top_m-(upper.elevation_m-upper.slab_thickness_m))<1e-8);})()'),true,'Infill reaches the next slab without moving floors');
    await screenshot('building-joined.png');
    await evaluate('__buildingTest.setFloor("floor2")');
    assert.equal(await evaluate('__buildingTest.groups.get("floor2").infill.visible'),false,'Individual floors retain their original clear heights');
    await evaluate('__buildingTest.setFloor("all");document.querySelector("#cutaway").click()');
    assert.equal(await evaluate('[...__buildingTest.groups.values()].some(g=>g.infill.visible)'),false,'Cutaway hides upper infill');
    await screenshot('building-stacked.png');
    await evaluate('document.querySelector("#exploded").click()');
    await evaluate('document.querySelector("#cutaway").click()');
    assert.equal(await evaluate('[...__buildingTest.groups.values()].some(g=>g.infill.visible)'),false,'Separated floors hide upper infill');
    await evaluate('document.querySelector("#cutaway").click()');
    await evaluate('__buildingTest.setFloor("floor1")');
    assert.equal(await evaluate('[...__buildingTest.groups.values()].filter(g=>g.group.visible).length'),1);
    const detailed=await evaluate('!!__buildingTest.groups.get("floor1").detail');
    if(detailed){
      assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor1").counts.detailed_rooms'),9);
      assert.equal(await evaluate('__buildingTest.groups.get("floor1").detail.furniture.children.length'),await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor1").detail.objects.length'),'All detailed room fittings and furniture render');
      assert.ok(await evaluate('__buildingTest.groups.get("floor1").detail.stairs.children.length>100'),'Grand-stair treads and scroll rails render');
      assert.equal(await evaluate('__buildingTest.groups.get("floor1").detail.stairs.scale.x'),.3048,'Room feet convert to building metres once');
      assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor1").detail.origin_z_ft'),0,'No legacy floor-height offset');
      assert.equal(await evaluate('document.querySelector("#objects").checked'),true,'Detailed furniture is visible initially');
      const upperChildren=await evaluate('__buildingTest.groups.get("floor1").detail.upper.children.length');
      await evaluate('document.querySelector("#objects").click()');
      assert.equal(await evaluate('__buildingTest.groups.get("floor1").objects.visible'),false);
      assert.equal(await evaluate('__buildingTest.groups.get("floor1").detail.stairs.visible'),true,'Stairs remain architecture when furniture is hidden');
      await evaluate('document.querySelector("#objects").click();document.querySelector("#cutaway").click();document.querySelector("#cutaway").click()');
      assert.equal(await evaluate('__buildingTest.groups.get("floor1").detail.upper.children.length'),upperChildren,'Cutaway does not duplicate gallery geometry');
      assert.ok(await evaluate('__buildingTest.groups.get("floor1").detail.openings.children.length>20'),'Detailed open door leaves render');
    }
    if(await evaluate('!!__buildingTest.groups.get("floor2").detail')){
      await evaluate('__buildingTest.setFloor("floor2")');
      assert.equal(await evaluate('location.hash'),'#floor=floor2');
      assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor2").counts.detailed_rooms'),6);
      assert.ok(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor2").spiral_staircase.solids.length>0'));
      assert.ok(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor2").service_staircase.solids.length>0'));
      assert.equal(await evaluate('__buildingTest.groups.get("floor2").detail.furniture.children.length'),await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor2").detail.objects.length'));
      await screenshot('building-floor2.png');
    }
    if(await evaluate('!!__buildingTest.groups.get("floor4").detail')){
      await evaluate('__buildingTest.setFloor("floor4")');
      assert.equal(await evaluate('location.hash'),'#floor=floor4');
      assert.ok(await evaluate('document.querySelector("#floor-preview-link").href.endsWith("/floor4-reconstruction/index.html")'));
      assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor4").counts.detailed_rooms'),4);
      assert.equal(await evaluate('__buildingTest.groups.get("floor4").detail.furniture.children.length'),await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor4").detail.objects.length'));
      assert.ok(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor4").service_staircase.solids.length>0'));
      await screenshot('building-floor4.png');
    }
    if(await evaluate('!!__buildingTest.groups.get("floor5").detail')){
      await evaluate('__buildingTest.setFloor("floor5")');
      assert.equal(await evaluate('location.hash'),'#floor=floor5');
      assert.ok(await evaluate('document.querySelector("#floor-preview-link").href.endsWith("/floor5-reconstruction/index.html")'));
      assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor5").counts.detailed_rooms'),7);
      assert.equal(await evaluate('__buildingTest.groups.get("floor5").detail.furniture.children.length'),await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor5").detail.objects.length'));
      assert.ok(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor5").service_staircase.solids.length>0'));
      assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor5").spaces.find(s=>s.id==="F5-UNLABELLED-004").surface_polygons.length'),0);
      if(await evaluate('__buildingTest.data.floors.some(f=>f.key==="floor5"&&f.geometry_review)')){
        assert.ok(await evaluate(`(()=>{const f=__buildingTest.data.floors.find(f=>f.key==="floor5");
          return f.geometry_review.sheet==="A-106"&&f.slabs[0].bottom_m<-.4&&
            f.openings.some(o=>o.id==="F5-A106-S13-SHOWER-DOOR"&&o.status==="A-106 cut")&&
            f.detail.openings.filter(o=>o.review_status==="passage").length===2;})()`));
      }
      await screenshot('building-floor5.png');
      await evaluate('__buildingTest.setMode("plan")');
      assert.equal(await evaluate('document.querySelector("#plan-view image").getAttribute("href")'),
        await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor5").trace_url'),'F5 renders the captured building plan');
      await evaluate('__buildingTest.setMode("3d")');
    }
    if(await evaluate('__buildingTest.data.schema_version==="1.10.0"')){
      await evaluate('__buildingTest.setFloor("floor6")');
      assert.equal(await evaluate('location.hash'),'#floor=floor6');
      assert.ok(await evaluate('document.querySelector("#floor-preview-link").href.endsWith("/floor6-reconstruction/index.html")'));
      assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor6").counts.detailed_rooms'),2);
      assert.equal(await evaluate('__buildingTest.groups.get("floor6").detail.furniture.children.length'),await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor6").detail.objects.length'));
      assert.ok(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor6").service_staircase.solids.length>0'));
      assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor6").spaces.find(s=>s.id==="F6-UNLABELLED-004").surface_polygons.length'),0);
      assert.ok(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor6").walls.some(w=>w.kind==="estimated parapet")'));
      await screenshot('building-floor6.png');
    }
    if(await evaluate('!!__buildingTest.groups.get("floor3").detail')){
      await evaluate('__buildingTest.setFloor("floor3")');
      assert.equal(await evaluate('location.hash'),'#floor=floor3','Floor changes persist in the URL');
      assert.equal(await evaluate('document.querySelector("#floor-preview-link").hidden'),false);
      assert.ok(await evaluate('document.querySelector("#floor-preview-link").href.endsWith("/floor3-reconstruction/index.html")'));
      assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor3").counts.detailed_rooms'),7);
      assert.equal(await evaluate('__buildingTest.groups.get("floor3").detail.furniture.children.length'),await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor3").detail.objects.length'),'Floor 3 furnishings render from the shared assembly');
      assert.equal(await evaluate('__buildingTest.groups.get("floor3").detail.stairs.children.length'),0,'Unresolved Floor 3 flights are not invented');
      assert.equal(await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor3").elevation_m'),10.96645);
      assert.ok(await evaluate('document.querySelector("#feature-note").textContent.includes("7 detailed room studies")'));
      await screenshot('building-floor3.png');
      await evaluate('document.querySelector("#objects").click()');
      assert.equal(await evaluate('__buildingTest.groups.get("floor3").objects.visible'),false);
      await evaluate('document.querySelector("#objects").click();__buildingTest.setFloor("floor1")');
    }
    const framed=await view();await key('f','KeyF',70);
    assert.equal(await evaluate('document.body.classList.contains("canvas-only")'),true,'F enters canvas-only mode');
    assert.equal(await evaluate('["header","nav","aside",".toolbar",".status","#scene-caption",".legend"].every(s=>getComputedStyle(document.querySelector(s)).display==="none")'),true,'All interface panels and overlays are hidden');
    assert.equal(await evaluate('(()=>{const r=document.querySelector("canvas").getBoundingClientRect();return Math.abs(r.x)<1&&Math.abs(r.y)<1&&Math.abs(r.width-innerWidth)<1&&Math.abs(r.height-innerHeight)<1;})()'),true,'Canvas fills the viewport');
    sameView(framed,await view());
    await key('f','KeyF',70,{autoRepeat:true});
    assert.equal(await evaluate('document.body.classList.contains("canvas-only")'),true,'Held-key repeat does not retoggle');
    const before=await evaluate('__buildingTest.camera.position.toArray()');
    const rect=await evaluate('(()=>{const r=document.querySelector("canvas").getBoundingClientRect();return{x:r.x+r.width*.5,y:r.y+r.height*.5};})()');
    await cdp('Input.dispatchMouseEvent',{type:'mousePressed',...rect,button:'left',clickCount:1});
    await cdp('Input.dispatchMouseEvent',{type:'mouseMoved',x:rect.x+75,y:rect.y+25,button:'left',buttons:1});
    await cdp('Input.dispatchMouseEvent',{type:'mouseReleased',x:rect.x+75,y:rect.y+25,button:'left',clickCount:1});
    await settle();assert.notDeepEqual(await evaluate('__buildingTest.camera.position.toArray()'),before,'Native orbit responds');
    await screenshot('building-canvas-only.png');
    // Let orbit damping settle before testing whether a layout change moves the camera.
    await evaluate('new Promise(resolve=>{let n=0;function frame(){if(++n===160)resolve();else requestAnimationFrame(frame);}frame();})');
    const panned=await view();await key('f','KeyF',70);
    assert.equal(await evaluate('document.body.classList.contains("canvas-only")'),false,'F restores panels');
    sameView(panned,await view());
    await key('f','KeyF',70);await key('Escape','Escape',27);
    for(let i=0;i<30&&await evaluate('document.body.classList.contains("canvas-only")');i++)await new Promise(r=>setTimeout(r,50));
    assert.equal(await evaluate('document.body.classList.contains("canvas-only")'),false,'Escape restores panels after fullscreen');
    assert.notEqual(await evaluate('getComputedStyle(document.querySelector("aside")).display'),'none');
    await evaluate('__buildingTest.fit()');await screenshot('building-floor1.png');
    const hasCloset=await evaluate('__buildingTest.data.floors.find(f=>f.key==="floor1").closets?.length>0');
    if(hasCloset){
      assert.ok(await evaluate('__buildingTest.groups.get("floor1").closets.children.length>=3'),'Closet shell and door meshes render');
      const focusCloset='(()=>{const f=__buildingTest.data.floors.find(f=>f.key==="floor1"),c=f.closets[0],o=f.objects.find(o=>o.id===c.id),x=o.points.reduce((s,p)=>s+p[0],0)/4,y=o.points.reduce((s,p)=>s+p[1],0)/4;__buildingTest.controls.target.set(x,.65,-y);__buildingTest.camera.position.set(x+2,4,-y+3);__buildingTest.controls.update();__buildingTest.selectFeature(f,o);})()';
      await evaluate(focusCloset);await screenshot('building-closet-cutaway.png');
      assert.equal(await evaluate('__buildingTest.groups.get("floor1").closets.children.every(m=>m.position.y<=1.1)'),true);
      assert.equal(await evaluate('document.querySelector("#objects").checked'),false);
      assert.equal(await evaluate('__buildingTest.groups.get("floor1").closets.visible'),true,'Built-in shells remain visible with the architecture when furniture footprints are hidden');
      await evaluate('document.querySelector("#cutaway").click()');
      assert.ok(await evaluate('__buildingTest.groups.get("floor1").closets.children.some(m=>m.position.y>2.3)'),'Top panel appears at full height');
      await evaluate(focusCloset);await screenshot('building-closet-full.png');
      await evaluate('document.querySelector("#cutaway").click();__buildingTest.fit()');
    }
    await evaluate('document.querySelector("#cutaway").click()');
    assert.ok(await evaluate('__buildingTest.groups.get("floor1").walls.children.some(m=>m.position.y>=2.1)'),'Door lintels shown at full height');
    await screenshot('building-floor1-full.png');
    await evaluate('document.querySelector("#cutaway").click();__buildingTest.setFloor("floor3");document.querySelector("#labels").click()');
    await screenshot('building-floor3.png');
    {
      const roofs='__buildingTest.groups.get("floor3").courtRoofs';
      assert.equal(await evaluate(roofs+'.children.length===1&&!'+roofs+'.visible'),true,'Cutaway hides the court roof');
      await evaluate('document.querySelector("#cutaway").click()');
      assert.equal(await evaluate('(()=>{const f=__buildingTest.data.floors.find(f=>f.key==="floor3"),r=f.court_roofs[0],box=new THREE.Box3().setFromObject('+roofs+');return '+roofs+'.visible&&Math.abs(box.max.y-r.cap.apex_m)<.01&&Math.abs(box.min.y-r.wall_top_m)<.01&&__buildingTest.pickable.some(m=>m.userData.feature?.id===r.id);})()'),true,'Full walls show the selectable court roof from the wall head to the apex');
      await screenshot('building-floor3-court-roof.png');
      await evaluate('document.querySelector("#cutaway").click()');
    }
    {
      // Entry steps and the hung sculpture come from the Floor 1 study.
      const parts=type=>`__buildingTest.pickable.filter(m=>m.userData.floorKey==="floor1"&&m.userData.feature?.type===${JSON.stringify(type)})`;
      assert.equal(await evaluate(`(()=>{const t=__buildingTest,f=t.data.floors.find(f=>f.key==="floor1"),s=f.detail.entry_stairs[0],box=new THREE.Box3();${parts('entry stair')}.forEach(m=>box.expandByObject(m));const y=t.groups.get("floor1").group.position.y;return Math.abs(box.min.y-y+s.drop_m+s.slab_m)<.01&&box.max.y-y<s.rail_height_m+.05&&f.openings.filter(o=>o.bottom_m===-s.drop_m).length===2&&!t.pickable.some(m=>m.userData.feature?.id===s.stair_object_id);})()`),true,'Entry steps descend to the street landing; the street doors start there');
      assert.equal(await evaluate(`(()=>{const t=__buildingTest,f=t.data.floors.find(f=>f.key==="floor1"),s=f.detail.hanging_sculptures[0],box=new THREE.Box3(),found=${parts('hanging sculpture')};found.forEach(m=>box.expandByObject(m));const y=t.groups.get("floor1").group.position.y;let p=found[0];while(p&&p!==t.groups.get("floor1").objects)p=p.parent;return found.length>20&&Boolean(p)&&Math.abs(box.max.y-y-s.ceiling_m)<.02&&Math.abs(box.min.y-y-s.feet_m+s.tail_m)<.2;})()`),true,'The hung sculpture spans the rope tail to the ceiling and follows the Objects switch');
      await evaluate('__buildingTest.setFloor("floor1");document.querySelector("#cutaway").click()');
      await screenshot('building-floor1-entry-and-sculpture.png');
      await evaluate('document.querySelector("#cutaway").click();__buildingTest.setFloor("floor3")');
    }
    {
      // Arrow keys move the camera and its orbit point over the ground plane.
      const pose='(()=>{const t=__buildingTest;return [...t.camera.position.toArray(),...t.controls.target.toArray()];})()';
      // Software rendering is slow here, so wait for frames, not for time.
      const frames=n=>evaluate(`new Promise(r=>{let n=${n};const f=()=>--n<0?r():requestAnimationFrame(f);requestAnimationFrame(f);})`);
      const press=async(name,target='window')=>{
        await evaluate(`${target}.dispatchEvent(new KeyboardEvent("keydown",{key:${JSON.stringify(name)},bubbles:true,cancelable:true}))`);
        await frames(4);
        await evaluate(`window.dispatchEvent(new KeyboardEvent("keyup",{key:${JSON.stringify(name)},bubbles:true}))`);
        await frames(1);
      };
      await evaluate('__buildingTest.setFloor("all")');
      const start=await evaluate(pose);await press('ArrowUp');const ahead=await evaluate(pose);
      const step=ahead.map((v,i)=>v-start[i]),view=[start[3]-start[0],start[5]-start[2]],length=Math.hypot(...view);
      assert.ok(Math.hypot(step[0],step[2])>.2,'ArrowUp moves the camera');
      assert.ok(Math.abs(step[1])<1e-6&&Math.abs(step[4])<1e-6,'Arrow travel keeps the height');
      assert.ok(Math.hypot(step[0]-step[3],step[2]-step[5])<1e-6,'The orbit point moves with the camera');
      assert.ok((step[0]*view[0]+step[2]*view[1])/length/Math.hypot(step[0],step[2])>.999,'ArrowUp moves along the horizontal view direction');
      await press('ArrowRight');const aside=await evaluate(pose),slide=[aside[0]-ahead[0],aside[2]-ahead[2]];
      assert.ok(Math.hypot(...slide)>.2&&Math.abs(slide[0]*view[0]+slide[1]*view[1])/length/Math.hypot(...slide)<.001&&slide[0]*-view[1]+slide[1]*view[0]>0,'ArrowRight moves to the right of the view direction');
      await press('ArrowDown');await press('ArrowLeft');
      assert.ok((await evaluate(pose)).every((v,i)=>Math.abs(v-start[i])<3),'ArrowDown and ArrowLeft move back');
      await evaluate('document.querySelector("#top").click()');
      const above=await evaluate(pose);await press('ArrowUp');const north=await evaluate(pose);
      assert.ok(north[2]-above[2]<-.2&&Math.abs(north[0]-above[0])<.05&&Math.abs(north[1]-above[1])<1e-6,'In the top view, ArrowUp moves toward the top of the screen');
      await evaluate('__buildingTest.setMode("plan")');
      const plan=await evaluate(pose);await press('ArrowUp');
      assert.deepEqual(await evaluate(pose),plan,'Arrow keys do not move the hidden 3D view');
      await evaluate('__buildingTest.setMode("3d");__buildingTest.setFloor("floor3")');
    }
    {
      // Heights: a pole beside the street front, shown for the joined building only.
      const shown='(()=>{let o=null;__buildingTest.scene.traverse(n=>{if(n.userData.top!==undefined)o=n;});return o?{visible:o.visible,parts:o.children.length,top:o.userData.top}:null;})()';
      await evaluate('__buildingTest.setFloor("all")');
      assert.equal(await evaluate('document.querySelector("#exploded").checked&&!document.querySelector("#heights").checked'),true);
      assert.equal((await evaluate(shown)).visible,false,'Heights start hidden');
      await evaluate('document.querySelector("#heights").click()');
      const marks=await evaluate(shown);
      assert.equal(await evaluate('document.querySelector("#exploded").checked'),false,'Heights join the floors');
      assert.ok(marks.visible&&marks.parts>40&&Math.abs(marks.top-30.565725)<1e-6,'Heights show a mark and a label for each level, up to the roof');
      await screenshot('building-heights.png');
      await evaluate('document.querySelector("#exploded").click()');
      assert.equal((await evaluate(shown)).visible,false,'Separated floors hide the heights');
      await evaluate('__buildingTest.setFloor("floor3")');
      assert.equal(await evaluate('document.querySelector("#heights").disabled'),true,'Heights are for the whole building');
      await evaluate('document.querySelector("#heights").click()');
    }
    if(await evaluate('Boolean(__buildingTest.exterior)')){
      await evaluate('document.querySelector("#outside-view").click()');
      const outsideView=await view();
      const outsidePositions=()=>evaluate('(()=>{const t=__buildingTest;return [t.surroundings.position.y,t.groups.get("floor1").group.position.y,t.groups.get("roof").group.position.y];})()');
      const [sidewalk,entrance,roof]=await outsidePositions();
      assert.equal(await evaluate('__buildingTest.surroundings.visible&&document.querySelector("#outside-view").getAttribute("aria-pressed")==="true"'),true,'Outside view enables surroundings');
      await evaluate('document.querySelector("#cutaway").click()');
      sameView(outsideView,await view());
      assert.equal(await evaluate('__buildingTest.surroundings.visible&&!document.querySelector("#surroundings").disabled'),true,'Outside cutaway keeps the street and trees');
      await evaluate('document.querySelector("#exploded").click()');
      sameView(outsideView,await view());
      assert.equal(await evaluate('__buildingTest.surroundings.visible&&!document.querySelector("#surroundings").disabled'),true,'Separating floors outside keeps the street and trees');
      const [separatedSidewalk,separatedEntrance,separatedRoof]=await outsidePositions();
      assert.deepEqual([separatedSidewalk,separatedEntrance],[sidewalk,entrance],'Sidewalk and entrance stay in place as floors separate');
      assert.ok(separatedRoof>roof,'Upper floors separate above the street');
      await screenshot('building-outside-separated-cutaway.png');
      await evaluate('document.querySelector("#outside-view").click()');
      assert.equal(await evaluate('!__buildingTest.surroundings.visible'),true,'Leaving Outside view restores the prior surroundings setting');
      await evaluate('document.querySelector("#street-view").click()');
      assert.equal(await evaluate('(()=>{const t=__buildingTest,f=t.data.floors.find(f=>f.key==="floor1"),ground=t.groups.get(f.key).group.position.y+t.data.street_elevation_m,b=t.data.exterior_facade.bounds_m,q=id=>document.getElementById(id).checked;return q("exterior")&&!q("exploded")&&!q("cutaway")&&Math.abs(t.camera.position.y-ground-1.65)<1e-6&&-t.camera.position.z<-b[5]-12&&Math.abs(t.camera.position.x-(b[0]+b[3])/2)<1e-6&&t.controls.target.y>t.camera.position.y&&t.camera.fov>50&&t.surroundings.visible;})()'),true,'Street view stands at eye level across the roadway and faces the front');
      await screenshot('building-street-view.png');
      await evaluate('document.querySelector("#outside-view").click()');
      assert.equal(await evaluate('__buildingTest.camera.fov===42&&document.querySelector("#cutaway").checked&&document.querySelector("#outside-view").getAttribute("aria-pressed")==="false"'),true,'Leaving the outside view restores the study camera and settings');
      await evaluate('__buildingTest.setFloor("floor3")');
    }
    await evaluate('(()=>{const f=__buildingTest.data.floors.find(f=>f.key==="floor1");__buildingTest.setFloor(f.key);__buildingTest.selectFeature(f,f.objects.find(o=>o.photo_ids.some(i=>__buildingTest.data.photos[i])));})()');
    await evaluate('new Promise(resolve=>{const i=document.querySelector("#evidence img");if(i.complete)resolve();else{i.onload=resolve;i.onerror=resolve;}})');
    assert.ok(await evaluate('document.querySelector("#evidence img").naturalWidth>0'),'Original linked photograph loads');
    await evaluate('document.querySelector("#evidence select").focus()');await key('f','KeyF',70);
    assert.equal(await evaluate('document.body.classList.contains("canvas-only")'),false,'Photo select retains its typing keys');
    await evaluate('document.activeElement.blur()');
    await evaluate('__buildingTest.setMode("plan")');
    await evaluate('new Promise(resolve=>{const i=new Image();i.onload=resolve;i.onerror=resolve;i.src=__buildingTest.data.floors.find(f=>f.key==="floor1").trace_url;})');
    assert.ok(await evaluate('document.querySelectorAll("#plan-view path").length>10'));
    for(const key of ['subcellar','cellar','floor7','roof']){
      await evaluate(`__buildingTest.setFloor(${JSON.stringify(key)})`);
      assert.equal(await evaluate('document.querySelector("#view-3d").disabled'),false,'Added levels support 3D');
      await evaluate('__buildingTest.setMode("3d")');
      assert.equal(await evaluate('[...__buildingTest.groups.values()].filter(g=>g.group.visible).length'),1);
      assert.ok(await evaluate('document.querySelector("#level-note").textContent.includes("provisional")||document.querySelector("#level-note").textContent.includes("Provisional")'));
      if(key==='cellar'){
        assert.ok(await evaluate('document.querySelector("#level-note").textContent.includes("F1 service lift")&&!document.querySelector("#level-note").textContent.includes("landmark discrepancy")'),'The Cellar note explains the old Elevator and reports no landmark conflict');
        // The Cellar spans the Floor 1 depth, and the service entrance stands at its street wall.
        assert.equal(await evaluate(`(()=>{const t=__buildingTest,c=t.data.floors.find(f=>f.key==="cellar"),f=t.data.floors.find(f=>f.key==="floor1"),s=c.street_doors.find(d=>d.stair),e=c.street_doors.find(d=>!d.stair);
          const parts=t.pickable.filter(m=>m.userData.floorKey==="cellar"&&m.userData.feature?.id===s.id),box=new THREE.Box3();parts.forEach(m=>box.expandByObject(m));const y=t.groups.get("cellar").group.position.y;
          return Math.abs(c.bounds[1]-f.bounds[1])<.1&&Math.abs(c.bounds[3]-27.92)<.15&&Math.abs(s.sidewalk_m-(t.data.street_elevation_m-c.elevation_m))<1e-9&&Math.abs(s.sidewalk_m-s.sill_m-.5)<1e-9&&e.sill_m===e.sidewalk_m
            &&parts.length>30&&Math.abs(box.min.y-y)<.01&&Math.abs(box.max.y-y-s.sill_m-s.height_m)<.01&&s.sill_m+s.height_m>s.sidewalk_m+.9&&s.door_m[0]<s.stair.head_m&&s.stair.head_m<s.stair.foot_m;})()`),true,'Service door, platform, blue stair and areaway stand between the Cellar floor and the door head');
      }
      if(key==='roof')assert.ok(await evaluate('__buildingTest.data.floors.find(f=>f.key==="roof").slabs.some(s=>s.top_m < -2)'),'Roof surfaces retain stepped elevations');
      await screenshot(`building-${key}-3d.png`);
      await evaluate('__buildingTest.setMode("plan")');
      assert.ok(await evaluate('document.querySelector("#plan-view image").getAttribute("href").length>0'));
      if(key==='subcellar'){
        assert.equal(await evaluate('document.querySelector("#plan-view image").parentElement.getAttribute("transform")'),'rotate(90)');
        assert.ok(await evaluate('(()=>{const b=document.querySelector("#plan-view svg").viewBox.baseVal;return Math.abs(b.width-810)<.001&&Math.abs(b.height-1490)<.001;})()'),'Subcellar source plan is portrait without changing the native frame');
        await screenshot('building-subcellar-plan.png');
      }
    }
    await screenshot('building-roof-plan.png');
    await evaluate('__buildingTest.setFloor("floor2");__buildingTest.setMode("3d")');
    await cdp('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});await settle();
    assert.ok(await evaluate('document.documentElement.scrollWidth<=390'),'Compact layout fits viewport');
    assert.ok(await evaluate('document.querySelector("nav[aria-label=Floors]").clientHeight<100'),'Compact floor navigation remains a short horizontal strip');
    assert.equal(await evaluate('(()=>{const f=__buildingTest.data.floors.find(f=>f.key==="floor2"),[x,y,xx,yy]=f.bounds;__buildingTest.camera.updateMatrixWorld();return [[x,0,-y],[xx,0,-yy],[x,3,-yy],[xx,3,-y]].every(p=>{const v=new THREE.Vector3(...p).project(__buildingTest.camera);return Math.abs(v.x)<=1&&Math.abs(v.y)<=1;});})()'),true,'Individual floor fits a narrow viewport');
    await screenshot('building-compact.png');
    assert.deepEqual(exceptions,[],'No browser runtime exceptions');
    console.log('PASS: ten-level WebGL, stacked/exploded elevations, provisional alignment notes, stepped roof, three stair systems, canvas-only F/Escape, native orbit, cutaway/lintels, evidence photograph, preserved source plans and compact layout.');
  }finally{
    if(cdp&&ws?.readyState===WebSocket.OPEN){try{await cdp('Browser.close');}catch{}}
    ws?.close();if(child&&child.exitCode===null){await Promise.race([new Promise(r=>child.once('exit',r)),new Promise(r=>setTimeout(r,3000))]);if(child.exitCode===null)child.kill();}
    for(const p of [pageDir,profile]){assert.ok(path.resolve(p).startsWith(path.resolve(work)+path.sep));await fs.rm(p,{recursive:true,force:true,maxRetries:8,retryDelay:250});}
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
