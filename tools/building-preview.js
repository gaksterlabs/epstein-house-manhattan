/* Local, read-only building preview. Source annotations are never edited. */
(() => {
  'use strict';
  const data = BUILDING_STUDY, $ = s => document.querySelector(s), host = $('#viewport');
  const buildingTitle = () => `${data.floors.filter(f=>f.metric).length} levels · three stair systems`;
  let chosen = 'all', mode = '3d', dirty = true, selectedMesh = null, lastTop = false, canvasOnly = false, preserveCanvasView = false;
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#e8ece6');
  const camera = new THREE.PerspectiveCamera(42, 1, .05, 1500);
  let renderer, controls;
  const building = new THREE.Group(), routes = new THREE.Group(); scene.add(building, routes);
  const groups = new Map(), pickable = [], textures = [], raycaster = new THREE.Raycaster();
  const roomColors = ['#e3ddca','#d6dfd1','#dfd2c2','#d0dedc','#e6d9c9','#dad6e2'];
  const mat = (color, opacity=1) => new THREE.MeshLambertMaterial({color, side:THREE.DoubleSide, transparent:opacity<1, opacity});
  const wallMat=mat('#cec8b8'), slabMat=mat('#b7c0b7');
  function shapes(polygons) {
    return polygons.map(p => { const s=new THREE.Shape(p.e.map(v=>new THREE.Vector2(...v)));p.h.forEach(h=>s.holes.push(new THREE.Path(h.map(v=>new THREE.Vector2(...v)))));return s; });
  }
  function mesh(polygons, bottom, top, material) {
    const m=new THREE.Mesh(new THREE.ExtrudeGeometry(shapes(polygons),{depth:Math.max(.002,top-bottom),bevelEnabled:false}),material);
    m.rotation.x=-Math.PI/2;m.position.y=bottom;return m;
  }
  function line(points, y, color, closed=false) {
    const p=points.map(v=>new THREE.Vector3(v[0],y,-v[1]));if(closed&&p.length)p.push(p[0].clone());
    return new THREE.Line(new THREE.BufferGeometry().setFromPoints(p),new THREE.LineBasicMaterial({color}));
  }
  function identify(object, floor, feature) {
    object.traverse(m=>{m.userData.floorKey=floor.key;m.userData.feature=feature;if(m.isMesh)pickable.push(m);});
  }
  function label(text,x,y,z,size=1.4) {
    const canvas=document.createElement('canvas');canvas.width=512;canvas.height=80;
    const ctx=canvas.getContext('2d');ctx.font='27px system-ui';ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.fillStyle='#ffffffd9';ctx.fillRect(0,0,512,80);ctx.fillStyle='#304d4b';ctx.fillText(text.slice(0,43),256,40);
    const texture=new THREE.CanvasTexture(canvas);textures.push(texture);
    const sprite=new THREE.Sprite(new THREE.SpriteMaterial({map:texture,depthTest:false,transparent:true}));sprite.position.set(x,y,z);sprite.scale.set(size*4,size*.625,1);return sprite;
  }
  function buildFloor(f,index) {
    const group=new THREE.Group(), walls=new THREE.Group(), closets=new THREE.Group(), objects=new THREE.Group(), cameras=new THREE.Group(), names=new THREE.Group();
    groups.set(f.key,{group,walls,closets,objects,cameras,names});building.add(group);group.add(walls,closets,objects,cameras,names);
    (f.slabs||[{polygons:f.floor,bottom_m:-f.slab_thickness_m,top_m:0}]).forEach(s=>group.add(mesh(s.polygons,s.bottom_m,s.top_m,slabMat)));
    f.spaces.forEach((s,i)=>{
      // Clip visual room surfaces to the generated slab so labels/selection cannot conceal a stair void.
      const z=s.surface_elevation_m||0;
      const surface=mesh(s.surface_polygons||s.polygons,z+.001,z+.009,mat(roomColors[(i+index)%roomColors.length],.84));
      identify(surface,f,{...s,type:'room'});group.add(surface);
      const ring=s.polygons[0]?.e||[];if(ring.length){const x=ring.reduce((t,p)=>t+p[0],0)/ring.length,y=ring.reduce((t,p)=>t+p[1],0)/ring.length;names.add(label(s.label,x,z+.22,-y,.90));}
    });
    f.openings.forEach(o=>{
      const feature=f.objects.find(a=>a.id===o.id), color=o.status.startsWith('unresolved')?'#ba7045':'#2d8c79';
      if(o.type==='open_space') group.add(line(o.points,.08,color,true));
      else{
        group.add(line(o.points,.08,color));
        const [a,b]=o.points, span=Math.hypot(b[0]-a[0],b[1]-a[1]);
        const marker=new THREE.Mesh(new THREE.BoxGeometry(Math.max(.08,span),.07,.14),mat(color));
        marker.position.set((a[0]+b[0])/2,.055,-(a[1]+b[1])/2);marker.rotation.y=Math.atan2(b[1]-a[1],b[0]-a[0]);
        identify(marker,f,{...feature,status:o.status,host_ids:o.host_ids});group.add(marker);
      }
    });
    f.stairs.forEach(s=>{
      const z=s.elevation_offset_m||0;
      s.polygons.forEach(p=>group.add(line(p.e,z+.055,s.color,true)));
      const marker=label(s.label,s.point[0],z+.36,-s.point[1],.48);names.add(marker);
    });
    f.objects.filter(a=>!['wall','door','window','open_space','closet'].includes(a.type)).forEach(a=>{
      const shape=mesh([{e:a.points,h:[]}],.025,.045,mat('#6e8580',.48));identify(shape,f,a);objects.add(shape);
    });
    f.cameras.forEach(c=>{
      const m=new THREE.Mesh(new THREE.ConeGeometry(.07,.22,5),mat('#597c93'));m.rotation.x=Math.PI/2;m.position.set(c.point[0],.10,-c.point[1]);
      identify(m,f,{id:c.id,label:c.id,type:'camera',photo_ids:[c.id],notes:'Saved plan position; camera height and pitch are not calibrated.'});cameras.add(m);
    });
    rebuildWalls(f);
  }
  function rebuildWalls(f) {
    const group=groups.get(f.key).walls;
    group.children.slice().forEach(m=>{m.geometry.dispose();group.remove(m);});
    const cap=$('#cutaway').checked?1.1:f.wall_height_m;
    f.walls.forEach(w=>{const top=w.kind==='estimated parapet'?w.top_m:Math.min(cap,w.top_m);if(top>w.bottom_m+.001)group.add(mesh(w.polygons,w.bottom_m,top,wallMat));});
    const closets=groups.get(f.key).closets;
    closets.children.slice().forEach(m=>{
      const index=pickable.indexOf(m);if(index>=0)pickable.splice(index,1);
      if(selectedMesh===m)selectedMesh=null;
      m.geometry.dispose();m.material.dispose();closets.remove(m);
    });
    (f.closets||[]).forEach(c=>{
      const feature=f.objects.find(a=>a.id===c.id), status='Estimated hollow closet · '+c.height_m.toFixed(2)+' m high · doors posed at '+c.door_pose_deg+'°';
      const part=(p,detail)=>{const top=Math.min(cap,p.top_m);if(top<=p.bottom_m+.001)return;
        const shape=mesh(p.polygons,p.bottom_m,top,wallMat.clone());shape.userData.closetPart=true;
        identify(shape,f,{...detail,status});closets.add(shape);};
      c.walls.forEach(p=>part(p,feature));part(c.roof,feature);
      c.doors.forEach(p=>part(p,f.objects.find(a=>a.id===p.id)));
    });
    dirty=true;
  }
  function visibleFloors() { return data.floors.filter(f=>f.metric&&(chosen==='all'||f.key===chosen)); }
  function rebuildRoutes() {
    routes.children.slice().forEach(o=>{if(o.geometry)o.geometry.dispose();routes.remove(o);});
    if(chosen!=='all')return;
    for(const system of ['grand','spiral','service']){
      const points=[];let color;
      visibleFloors().forEach(f=>{const s=f.stairs.find(s=>s.system===system);if(s){points.push(new THREE.Vector3(s.point[0],groups.get(f.key).group.position.y+(s.elevation_offset_m||0)+.04,-s.point[1]));color=s.color;}});
      if(points.length>1){const g=new THREE.BufferGeometry().setFromPoints(points);const l=new THREE.Line(g,new THREE.LineDashedMaterial({color,dashSize:.18,gapSize:.16,transparent:true,opacity:.65}));l.computeLineDistances();routes.add(l);}
    }
  }
  function updateVisibility() {
    data.floors.filter(f=>f.metric).forEach((f,i)=>{
      const g=groups.get(f.key);g.group.visible=chosen==='all'||chosen===f.key;
      g.group.position.y=chosen==='all'?f.elevation_m+($('#exploded').checked?i*4.5:0):0;
      g.objects.visible=$('#objects').checked;g.cameras.visible=$('#cameras').checked;g.names.visible=$('#labels').checked;
    });rebuildRoutes();dirty=true;
  }
  function fit(top=false) {
    lastTop=top;
    const floors=visibleFloors();if(!floors.length)return;
    const bounds=new THREE.Box3();floors.forEach(f=>{const [x,y,xx,yy]=f.bounds,z=groups.get(f.key).group.position.y,[low,high]=f.vertical_bounds_m||[0,f.wall_height_m];bounds.expandByPoint(new THREE.Vector3(x,z+low,-yy));bounds.expandByPoint(new THREE.Vector3(xx,z+high,-y));});
    const center=bounds.getCenter(new THREE.Vector3()), size=bounds.getSize(new THREE.Vector3());
    const direction=top?new THREE.Vector3(0,1,.0001).normalize():new THREE.Vector3(.95,.75,1.15).normalize();
    const right=new THREE.Vector3().crossVectors(camera.up,direction).normalize(),up=new THREE.Vector3().crossVectors(direction,right);
    const tanY=Math.tan(camera.fov*Math.PI/360),tanX=tanY*camera.aspect;
    let distance=5;
    for(const x of [bounds.min.x,bounds.max.x])for(const y of [bounds.min.y,bounds.max.y])for(const z of [bounds.min.z,bounds.max.z]){
      const p=new THREE.Vector3(x,y,z).sub(center),near=p.dot(direction);
      distance=Math.max(distance,Math.abs(p.dot(right))/tanX+near,Math.abs(p.dot(up))/tanY+near);
    }
    controls.target.copy(center);camera.position.copy(center).addScaledVector(direction,distance*1.12);
    camera.far=Math.max(1000,size.length()*12);camera.updateProjectionMatrix();controls.update();dirty=true;
  }
  function selectFeature(f,feature) {
    $('#feature-title').textContent=feature.label||feature.id;
    $('#feature-status').textContent=[feature.object_id||feature.id,feature.type,feature.status||feature.confidence].filter(Boolean).join(' · ');
    $('#feature-note').textContent=feature.notes|| (feature.type==='room'?(feature.authored?'Owner-added area. ':'')+(feature.corrected?'Includes saved boundary corrections. ':'')+'Outline-derived partitions and heights are estimated.':'Saved plan evidence. Geometry and vertical placement remain estimated.');
    const evidence=$('#evidence');evidence.replaceChildren();
    const ids=(feature.photo_ids||[]).filter(i=>data.photos[i]);
    if(ids.length){
      const select=document.createElement('select');select.setAttribute('aria-label','Reference photograph');ids.forEach(id=>{const o=document.createElement('option');o.value=id;o.textContent=id;select.append(o);});
      const img=document.createElement('img'),a=document.createElement('a');a.target='_blank';img.alt='Original evidence photograph';
      const change=()=>{img.src=data.photos[select.value];a.href=img.src;a.textContent='Open '+select.value+' ↗';};select.onchange=change;evidence.append(select,img,a);change();
    }
    // Selection remains a client-side highlight; it has no annotation write path.
    if(selectedMesh){selectedMesh.material.emissive?.set('#000000');selectedMesh=null;}
    const target=pickable.find(m=>m.userData.floorKey===f.key&&m.userData.feature?.id===feature.id);
    if(target&&target.material.emissive){target.material.emissive.set('#355c4b');selectedMesh=target;}dirty=true;
  }
  const ns='http://www.w3.org/2000/svg';
  function svgElement(name,attrs){const e=document.createElementNS(ns,name);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,v));return e;}
  function drawPlan(f) {
    const container=$('#plan-view');container.replaceChildren();const [w,h]=f.dimensions_px;
    const angle=f.display_rotation_clockwise_deg||0,radians=angle*Math.PI/180,c=Math.cos(radians),s=Math.sin(radians);
    const corners=[[0,0],[w,0],[w,h],[0,h]].map(([x,y])=>[c*x-s*y,s*x+c*y]);
    const xs=corners.map(p=>p[0]),ys=corners.map(p=>p[1]),left=Math.min(...xs),top=Math.min(...ys);
    const svg=svgElement('svg',{viewBox:`${left} ${top} ${Math.max(...xs)-left} ${Math.max(...ys)-top}`,role:'img','aria-label':f.label+' saved plan and boundaries'});
    const content=svgElement('g',{transform:`rotate(${angle})`});svg.append(content);
    content.append(svgElement('image',{href:f.trace_url,width:w,height:h}));
    f.spaces.forEach((s,i)=>{
      const polys=s.source_polygons||s.polygons;
      const d=polys.map(p=>[p.e,...p.h].map(r=>'M'+r.map(v=>v.join(',')).join('L')+'Z').join('')).join('');
      const p=svgElement('path',{d,fill:roomColors[i%roomColors.length],'fill-opacity':'.18',stroke:'#327a71','stroke-width':3,'stroke-dasharray':s.preview_only?'12 8':'none','fill-rule':'evenodd',tabindex:0});
      const title=svgElement('title',{});title.textContent=s.label;p.append(title);p.onclick=()=>selectFeature(f,{...s,type:'room'});p.onkeydown=e=>{if(e.key==='Enter')p.onclick();};content.append(p);
    });
    f.objects.forEach(a=>{
      if(!$('#objects').checked&&!['wall','door','window','open_space','closet'].includes(a.type))return;
      const lineShape=['door','window'].includes(a.type), points=a.points_px||a.points;
      const el=svgElement(lineShape?'polyline':'polygon',{points:points.map(p=>p.join(',')).join(' '),fill:lineShape?'none':a.type==='wall'?'#335e5e':'#c19a55','fill-opacity':'.25',stroke:a.type==='door'?'#2d8c79':'#8a633a','stroke-width':lineShape?6:2,tabindex:0});
      el.onclick=e=>{e.stopPropagation();selectFeature(f,a);};el.onkeydown=e=>{if(e.key==='Enter')el.onclick(e);};content.append(el);
    });container.append(svg);
  }
  function setFloor(key) {
    chosen=key;const f=data.floors.find(f=>f.key===key);
    if(selectedMesh){selectedMesh.material.emissive?.set('#000000');selectedMesh=null;}
    $('#feature-title').textContent=f?f.label+(f.metric?' · structural study':' · independent plan'):'A connected building';
    $('#feature-status').textContent=f&&f.metric?`${f.elevation_m.toFixed(3)} m relative to F1 finish`:'Choose a floor, room or opening';
    $('#feature-note').textContent='Select an area or saved object to inspect its evidence. Stair guides show estimated continuity; flights and roof access remain unresolved.';
    $('#evidence').replaceChildren();
    document.querySelectorAll('.floor-button').forEach(b=>b.classList.toggle('active',b.dataset.floor===key));
    $('#room-list').replaceChildren();const spaces=f?f.spaces:[];
    spaces.forEach(s=>{const b=document.createElement('button');b.textContent=s.label;b.onclick=()=>selectFeature(f,{...s,type:'room'});$('#room-list').append(b);});
    const metric=key==='all'||f.metric;if(!metric)mode='plan';
    $('#view-3d').disabled=!metric;
    $('#canvas-only').disabled=!metric||!renderer;
    $('#view-title').textContent=key==='all'?buildingTitle():f.label+(metric?' · structural study':' · independent plan');
    $('#view-subtitle').textContent=metric?'Drag to orbit · scroll to zoom · select a room or opening':'Building alignment pending · native saved plan coordinates';
    const fs=key==='all'?visibleFloors():[f];const count=k=>fs.reduce((n,f)=>n+(f.counts?.[k]||0),0);
    $('#counts').textContent=metric?`${count('spaces')} areas · ${count('openings')} opening markers · ${count('stair_cavities')} stair cavities · ${count('unresolved')} unresolved`:`${f.spaces.length} areas · ${f.objects.length} saved objects`;
    $('#units').textContent=metric?'Metres · estimated geometry':'Native pixels · plan only';
    const note=$('#level-note');
    const issues=f?.warnings||[];
    const pending=data.floors.filter(level=>!level.metric).length;
    note.textContent=f?[(f.registration?'Provisional alignment. ':''),...issues].join(' '):
      (pending?`${data.floors.length-pending} levels in 3D; ${pending} remain independent plans. `:
        'All levels included. Added-level alignment is provisional; select a level to inspect landmark discrepancies. ')+
      'Stair guides do not represent measured flights or roof access.';
    note.hidden=!note.textContent;
    updateVisibility();setMode(mode);if(renderer&&metric)fit();
  }
  function setMode(value) {
    if(value!=='3d'&&canvasOnly)setCanvasOnly(false);
    mode=value;$('#viewport').hidden=value!=='3d';$('#plan-view').hidden=value!=='plan';$('#view-3d').classList.toggle('active',value==='3d');$('#view-plan').classList.toggle('active',value==='plan');
    $('#canvas-only').disabled=value!=='3d'||!renderer;
    $('#webgl-error').hidden=Boolean(renderer)||value==='plan';
    if(value==='plan'){const f=data.floors.find(f=>f.key===(chosen==='all'?'floor1':chosen));drawPlan(f);$('#view-title').textContent=f.label+' · source plan';}
    else $('#view-title').textContent=chosen==='all'?buildingTitle():data.floors.find(f=>f.key===chosen).label+' · structural study';
    resize();dirty=true;
  }
  function resize(preserveView=false){if(!renderer||host.clientWidth===0)return;const previous=camera.aspect;camera.aspect=host.clientWidth/host.clientHeight;camera.updateProjectionMatrix();renderer.setSize(host.clientWidth,host.clientHeight);if(controls&&!preserveView&&!canvasOnly&&!preserveCanvasView&&Math.abs(camera.aspect-previous)>.05)fit(lastTop);dirty=true;}
  function setCanvasOnly(value) {
    if(value&&(mode!=='3d'||!renderer))return;
    preserveCanvasView=true;
    canvasOnly=value;document.body.classList.toggle('canvas-only',value);$('#canvas-only').setAttribute('aria-pressed',String(value));
    // Keep the current camera and orbit target while the canvas changes size.
    resize(true);
    let transition;
    if(value&&!document.fullscreenElement&&document.documentElement.requestFullscreen){
      transition=document.documentElement.requestFullscreen();
    }else if(!value&&document.fullscreenElement){transition=document.exitFullscreen();}
    // Browser fullscreen is asynchronous; prevent its second resize from refitting the model.
    const finished=()=>{resize(true);requestAnimationFrame(()=>{preserveCanvasView=false;});};
    Promise.resolve(transition).then(finished,finished); // Keep canvas-only layout if fullscreen is unavailable.
  }
  document.addEventListener('fullscreenchange',()=>{
    if(!document.fullscreenElement&&canvasOnly)setCanvasOnly(false);
    resize(true);
  });
  document.addEventListener('keydown',event=>{
    if(event.defaultPrevented||event.repeat||event.ctrlKey||event.altKey||event.metaKey||event.target.closest('input,textarea,select,[contenteditable]:not([contenteditable="false"])'))return;
    if(event.key==='Escape'&&canvasOnly){event.preventDefault();setCanvasOnly(false);}
    else if(event.key.toLowerCase()==='f'&&mode==='3d'&&renderer){event.preventDefault();setCanvasOnly(!canvasOnly);}
  });
  const allButton=document.createElement('button');allButton.className='floor-button';allButton.dataset.floor='all';allButton.textContent='Whole building';allButton.onclick=()=>setFloor('all');$('#floor-list').append(allButton);
  [...data.floors].reverse().forEach(f=>{const b=document.createElement('button');b.className='floor-button';b.dataset.floor=f.key;b.textContent=f.label;if(!f.metric){const small=document.createElement('small');small.textContent='Plan only';b.append(small);}b.onclick=()=>setFloor(f.key);$('#floor-list').append(b);});
  const pending=data.floors.filter(f=>!f.metric).length;
  $('.nav-note').textContent=pending?`${data.floors.length-pending} levels in 3D; ${pending} independent plans.`:
    `${data.floors.length} levels, Subcellar to Roof. Added-level alignment remains provisional. Source plans retain your saved coordinates.`;
  data.notes.forEach(n=>{const li=document.createElement('li');li.textContent=n;$('#notes').append(li);});$('#snapshot').textContent='Snapshot '+data.snapshot_sha256.slice(0,16);
  scene.add(new THREE.HemisphereLight('#ffffff','#9da995',.75));const sun=new THREE.DirectionalLight('#ffffff',.35);sun.position.set(30,70,25);scene.add(sun);
  data.floors.filter(f=>f.metric).forEach(buildFloor);
  try {
    renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));host.append(renderer.domElement);
    controls=new THREE.OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.dampingFactor=.12;controls.addEventListener('change',()=>{dirty=true;});
    let down;
    renderer.domElement.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY];});
    renderer.domElement.addEventListener('pointerup',e=>{
      if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>5)return;
      const r=renderer.domElement.getBoundingClientRect();raycaster.setFromCamera(new THREE.Vector2((e.clientX-r.x)/r.width*2-1,-(e.clientY-r.y)/r.height*2+1),camera);
      const visible=m=>{let p=m;while(p){if(!p.visible)return false;p=p.parent;}return true;};
      const hit=raycaster.intersectObjects(pickable.filter(visible))[0];if(hit){const key=hit.object.userData.floorKey;selectFeature(data.floors.find(f=>f.key===key),hit.object.userData.feature);}
    });
    new ResizeObserver(()=>resize()).observe(host);
    function animate(){requestAnimationFrame(animate);controls.update();if(dirty&&mode==='3d'){renderer.render(scene,camera);dirty=false;}}animate();
  } catch(e){$('#webgl-error').hidden=false;console.error(e);}
  $('#view-3d').onclick=()=>setMode('3d');$('#view-plan').onclick=()=>setMode('plan');$('#overview').onclick=()=>fit();$('#top').onclick=()=>fit(true);
  $('#canvas-only').onclick=()=>setCanvasOnly(!canvasOnly);
  $('#cutaway').onchange=()=>data.floors.filter(f=>f.metric).forEach(rebuildWalls);
  $('#exploded').onchange=()=>{updateVisibility();if(renderer)fit();};
  ['labels','objects','cameras'].forEach(id=>{$('#'+id).onchange=()=>{updateVisibility();if(mode==='plan')drawPlan(data.floors.find(f=>f.key===(chosen==='all'?'floor1':chosen)));};});
  setFloor('all');resize();
  // BUILDING_PREVIEW_READY
})();
