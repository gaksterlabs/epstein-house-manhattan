/* Read-only rendering; all state is local to this generated study. */
(() => {
  'use strict';
  const data = ROOM_STUDY, $ = s => document.querySelector(s), ft = 1 / .3048;
  const cameras = new Map(data.cameras.map(c => [c.id, c]));
  const features = new Map([...data.annotation_objects, ...data.objects, ...data.openings].map(o => [o.id, o]));
  (data.spaces||[]).forEach(s=>features.set(s.id,{id:s.id,label:s.room_label?`Room ${s.room_label}`:s.label,type:'space',room_label:s.room_label,confidence:'possible',revision:null,photo_ids:[],notes:`Saved physical region ${s.id}. Classification: ${s.classification}.`}));
  if(data.staircase)features.set(data.staircase.id,data.staircase);
  [...(data.court_roofs||[]),...(data.hanging_sculptures||[]),...(data.entry_stairs||[])].forEach(r=>features.set(r.id,{...r,revision:null}));
  let selectedPhoto = null, activeViewPhoto = null, mode = 'room', view = 'overview', renderer, camera, controls, scene, root;
  let wallGroup, objectGroup, cameraGroup, openingGroup, stairGroup, upperGroup, hallGroup, labelGroup, roofGroup, featureGroup, dirty = true;
  const [minx, miny, maxx, maxy] = data.bounds_ft;
  const center = new THREE.Vector3((minx + maxx) / 2 + data.root_offset[0], data.origin_z_ft + 3.5, -(miny + maxy) / 2 + data.root_offset[2]);
  const extent = Math.max(maxx - minx, maxy - miny);
  const named = text => text.replaceAll('_', ' ');
  const setText = (selector, text) => { $(selector).textContent = text; };
  setText('#count-objects', data.report.selected_objects);
  setText('#count-openings', data.openings.filter(o => !o.unresolved&&!o.plan_only).length);
  setText('#count-cameras', data.cameras.length);
  setText('#snapshot-id', data.snapshot_hash.slice(0, 12));
  data.notes.forEach(note => { const li = document.createElement('li'); li.textContent = note; $('#estimate-notes').append(li); });
  if(data.floor_navigation){$('#room-navigation').hidden=false;data.floor_navigation.forEach(item=>{const a=document.createElement('a');a.className='button';a.href=item.url;a.textContent=item.label;if(item.id===data.room_id)a.setAttribute('aria-current','page');$('#room-navigation').append(a);});}
  if (data.report.warnings.length) { $('#build-notice').hidden = false; $('#build-notice').textContent = data.report.warnings.join(' · '); }

  const {mesh,material,palette,objectMesh,doorMesh,reviewedFitting,buildStairs,buildHall,furnishings}=createRoomGeometry(THREE,data);
  // Draft room wall finishes; plan units here are feet.
  const wallFinishes=createWallFinishes(THREE,data.wall_materials||{},()=>{dirty=true;},ft);
  if(data.staircase){
    $('#entry-view').hidden=false;$('#landing-view').hidden=false;$('#upper-floor-control').hidden=false;
    setText('.subtitle','Entry hall and grand staircase · F1 to floor 2');
    setText('#stage-label b',data.room_id==='F1'?'Floor 1 · All rooms and shared spaces':`${data.title} · Grand staircase to floor 2`);
  }
  if(data.presentation?.subtitle)setText('.subtitle',data.presentation.subtitle+' · '+(data.floor_label||'First floor'));
  function clear(group) {
    group.children.slice().forEach(child => { child.traverse(o => { if (o.geometry) o.geometry.dispose(); }); group.remove(child); });
  }
  function selectTag(group, id) { group.userData.featureId=id;group.traverse(o => { if (o.isMesh) o.userData.featureId = id; }); }
  function buildGeometry() {
    if (!renderer) return;
    clear(wallGroup); clear(objectGroup); clear(openingGroup);clear(stairGroup);clear(upperGroup);clear(hallGroup);
    const cap = $('#cutaway').checked ? 1.15 : data.display_estimates.wall_height_m;
    data.walls.forEach(w=>{const top=Math.min(w.top_m,cap);if(top>w.bottom_m+.001)wallGroup.add(w.color?mesh(w.polygons,w.bottom_m*ft,top*ft,material(w.color)):wallFinishes.apply(mesh(w.polygons,w.bottom_m*ft,top*ft,palette.wall),data.spaces,palette.wall,w.bottom_m*ft));});
    data.objects.forEach(o=>{if(!o.major&&!$('#show-details').checked)return;const group=objectMesh(o);selectTag(group,o.id);objectGroup.add(group);});
    data.openings.forEach(o=>{
      const group=new THREE.Group();
      if(o.unresolved){
        const pts=o.points_ft.map(p=>new THREE.Vector3(p[0],data.origin_z_ft+.07,-p[1]));
        group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts),new THREE.LineBasicMaterial({color:'#d67b43'})));
      }else if(o.fitting_parts){if(!o.plan_only)group.add(reviewedFitting(o,cap,view!=='photo'));}
      else if(o.type==='door'){if(view!=='photo'&&!o.plan_only)group.add(doorMesh(o,Math.min(o.top_m,cap)));}
      else if(o.type==='window'&&!o.plan_only) {
        const [a,b]=o.points_ft,dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy),t=.025*ft,nx=-dy/length*t,ny=dx/length*t;
        const p={e:[[a[0]+nx,a[1]+ny],[b[0]+nx,b[1]+ny],[b[0]-nx,b[1]-ny],[a[0]-nx,a[1]-ny]],h:[]};
        const top=Math.min(o.top_m,cap);if(top>o.bottom_m)group.add(mesh([p],o.bottom_m*ft,top*ft,palette.glass));
      }
      selectTag(group,o.id);openingGroup.add(group);
    });
    cameraGroup.visible=$('#show-cameras').checked;
    // Court roofs stand above the walls, so they show with full-height walls only.
    roofGroup.visible=!$('#cutaway').checked;
    labelGroup.visible=!!data.spaces&&view!=='photo'&&$('#show-room-labels').checked;
    buildStairs(stairGroup,upperGroup);buildHall(hallGroup,upperGroup,cap,$('#show-upper-floor').checked);
    if(data.staircase){selectTag(stairGroup,data.staircase.id);selectTag(upperGroup,data.staircase.id);}
    furnishings?.details(hallGroup);
    describeView();
    dirty=true;
  }
  function describeView(){
    setText('#view-name',view==='photo'?`View: ${activeViewPhoto}`:view==='top'?'Top view':'Overview');
    setText('#view-caption',view==='photo'?`Estimated viewpoint for ${activeViewPhoto}. Height, pitch and perspective are illustrative; unverified door poses are hidden.`:$('#cutaway').checked?'Cutaway walls reveal the internal layout. Turn Cutaway off to inspect full openings.':'Full estimated wall heights with generated door and window openings.');
  }
  function fitOverview(direction){
    if(!renderer||!wallGroup||view==='photo'||view==='detail')return;
    controls.enableDamping=false;controls.update();scene.updateMatrixWorld(true);
    const bounds=new THREE.Box3(new THREE.Vector3(minx+data.root_offset[0],data.origin_z_ft,-maxy+data.root_offset[2]),new THREE.Vector3(maxx+data.root_offset[0],data.origin_z_ft,-miny+data.root_offset[2]));
    [wallGroup,objectGroup,openingGroup,stairGroup,upperGroup,roofGroup,featureGroup].filter(g=>g.visible).forEach(g=>{if(g.children.length)bounds.union(new THREE.Box3().setFromObject(g));});
    bounds.expandByScalar(.35);
    const vector=direction||camera.position.clone().sub(controls.target).normalize();
    bounds.getCenter(center);center.y=data.origin_z_ft+(bounds.max.y-data.origin_z_ft)*(data.room_id==='F1' ? .04 : data.staircase ? .48 : .28);controls.target.copy(center);
    camera.position.copy(center).addScaledVector(vector,extent*2);camera.lookAt(center);camera.updateMatrixWorld(true);
    const rotation=camera.quaternion.clone().invert(),tanV=Math.tan(camera.fov*Math.PI/360)*.84,tanH=tanV*camera.aspect;
    let distance=1;
    const include=p=>{
      p.sub(center).applyQuaternion(rotation);
      distance=Math.max(distance,Math.abs(p.x)/tanH+p.z,Math.abs(p.y)/tanV+p.z);
    };
    [wallGroup,objectGroup,openingGroup,stairGroup,upperGroup,roofGroup,featureGroup].filter(g=>g.visible).forEach(g=>g.traverse(o=>{if(!o.isMesh)return;const vertices=o.geometry.getAttribute('position');for(let i=0;i<vertices.count;i++)include(new THREE.Vector3().fromBufferAttribute(vertices,i).applyMatrix4(o.matrixWorld));}));
    for(const x of [minx,maxx])for(const z of [-maxy,-miny])include(new THREE.Vector3(x+data.root_offset[0],data.origin_z_ft,z+data.root_offset[2]));
    camera.position.copy(center).addScaledVector(vector,distance);controls.update();controls.enableDamping=true;dirty=true;
  }
  function overview(top=false) {
    if(!renderer)return;
    controls.enableDamping=false;controls.update();
    view=top?'top':'overview';activeViewPhoto=null;mode='room';showMode();
    camera.fov=45;camera.updateProjectionMatrix();controls.enableRotate=!top;controls.maxPolarAngle=Math.PI*.495;
    controls.target.copy(center);
    camera.up.set(0,1,0);
    if(top){camera.up.set(0,0,-1);camera.position.set(center.x,center.y+extent*1.65,center.z+.01);}
    else camera.position.set(center.x+extent*.84,center.y+extent*1.12,center.z+extent*.98);
    controls.update();controls.enableDamping=true;setText('#view-name',top?'Top view':'Overview');setText('#photo-heading',`${data.title} photographs`);buildGeometry();fitOverview(new THREE.Vector3(top?0:.84,top?1:1.12,top?.0001:.98).normalize());dirty=true;
  }
  function showMode(){
    $('#webgl-host').hidden=mode!=='room';$('#alignment').toggleAttribute('hidden',mode!=='alignment');$('#alignment-legend').hidden=mode!=='alignment';$('#stage-label').hidden=mode==='alignment';$('#compass').hidden=mode==='alignment'||view==='photo';
    $('#tab-room').setAttribute('aria-pressed',mode==='room');$('#tab-alignment').setAttribute('aria-pressed',mode==='alignment');
    if(mode==='alignment')buildAlignment();else {size();describeView();}
  }
  const svgNS='http://www.w3.org/2000/svg';
  function svg(tag,attributes,parent){const e=document.createElementNS(svgNS,tag);Object.entries(attributes).forEach(([k,v])=>e.setAttribute(k,String(v)));parent.append(e);return e;}
  function polygonPath(p){return [p.e,...p.h].map(r=>'M'+r.map(p=>p.join(',')).join('L')+'Z').join(' ');}
  function buildAlignment(){
    const host=$('#alignment');host.replaceChildren();
    const ring=data.room_px.flatMap(p=>p.e),xs=ring.map(p=>p[0]),ys=ring.map(p=>p[1]);
    const x=Math.min(...xs)-95,y=Math.min(...ys)-45,w=Math.max(...xs)-x+40,h=Math.max(...ys)-y+55;
    host.setAttribute('viewBox',`${x} ${y} ${w} ${h}`);
    svg('image',{href:data.trace_url,x:0,y:0,width:data.trace_dimensions[0],height:data.trace_dimensions[1],opacity:.64},host);
    data.legacy_alignment_px.forEach(p=>svg('path',{d:polygonPath(p),fill:'#796aab','fill-opacity':.18,stroke:'#796aab','stroke-width':1,'fill-rule':'evenodd'},host));
    data.wall_footprints_px.forEach(p=>svg('path',{d:polygonPath(p),fill:'#bd6c36','fill-opacity':.12,stroke:'#b66a32','stroke-width':1.3,'fill-rule':'evenodd'},host));
    data.room_px.forEach(p=>svg('path',{d:polygonPath(p),fill:'none',stroke:'#3376ab','stroke-width':2,'stroke-dasharray':'6 4'},host));
    data.annotation_objects.forEach(o=>{
      const p=o.points_px,attributes={fill:'none',stroke:o.type==='door'||o.type==='window'?'#b46632':'#28665a','stroke-width':1.5,'data-feature-id':o.id,tabindex:0,role:'button','aria-label':named(o.label)};
      if(o.type==='open_space')Object.assign(attributes,{stroke:'#007f86','stroke-dasharray':'6 4'});
      const e=p.length===2?svg('path',{...attributes,d:'M'+p.map(p=>p.join(',')).join('L')},host):svg('polygon',{...attributes,points:p.map(p=>p.join(',')).join(' ')},host);
      const title=svg('title',{},e);title.textContent=named(o.label);
      e.addEventListener('click',()=>selectFeature(o.id));e.addEventListener('keydown',ev=>{if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();selectFeature(o.id);}});
    });
    (data.spaces||[]).forEach(s=>s.source_polygons.forEach(p=>{
      const e=svg('path',{d:polygonPath(p),fill:'transparent',stroke:'#6a8078','stroke-width':.8,'data-space-id':s.id,tabindex:0,role:'button','aria-label':s.label},host);
      e.addEventListener('click',()=>selectFeature(s.id));e.addEventListener('keydown',ev=>{if(ev.key==='Enter')selectFeature(s.id);});
      const x=p.e.reduce((a,v)=>a+v[0],0)/p.e.length,y=p.e.reduce((a,v)=>a+v[1],0)/p.e.length;
      const t=svg('text',{x,y,fill:'#233d39','font-size':s.room_label?22:11,'text-anchor':'middle','pointer-events':'none'},host);t.textContent=s.room_label||s.label;
    }));
    if($('#show-cameras').checked)data.annotation_cameras.forEach(c=>{const a=c.heading_deg*Math.PI/180,g=svg('g',{'data-photo-id':c.id,tabindex:0,role:'button','aria-label':c.id},host);svg('circle',{cx:c.x_px,cy:c.y_px,r:3,fill:'#b24d8c'},g);svg('path',{d:`M${c.x_px},${c.y_px}l${18*Math.sin(a)},${-18*Math.cos(a)}`,stroke:'#b24d8c','stroke-width':1.5},g);g.addEventListener('click',()=>selectPhoto(c.id));g.addEventListener('keydown',ev=>{if(ev.key==='Enter'){selectPhoto(c.id);}});});
    setText('#view-name','Plan alignment');setText('#view-caption','Compare the reference plan, existing model and saved annotations in the same coordinate frame.');
  }
  function selectFeature(id){
    const o=features.get(id);if(!o)return;
    setText('#selection-name',named(o.label));setText('#selection-confidence',o.revision===null?'Evidence-based study · dimensions estimated':`${o.confidence} · saved r${o.revision}`);
    let description=o.review_status?`A-106 opening review · ${o.review_status}`:['wall','wall_polygon'].includes(o.type)?`Saved internal wall footprint · ${data.display_estimates.wall_height_m.toFixed(2)} m estimated display height.`:o.type==='door'||o.type==='window'?(o.unresolved||`Opening in ${String(o.host_id).replaceAll('-',' ')}. Span projected ${Math.round(o.offset_m*100)} cm to its wall.`):o.placement?`${o.placement} placement · ${o.height_m.toFixed(2)} m display height (estimated).`:'Saved footprint · no solid display role assigned.';
    if(o.trims_m?.some(v=>v))description+=` Clear span shortened by ${Math.round(o.trims_m.reduce((a,b)=>a+b,0)*100)} cm at the adjoining walls; saved marker retained.`;
    if(['court roof','hanging sculpture','entry stair'].includes(o.type))description=o.status+'.';
    if(o.id==='GRAND-STAIR')description=`Three connected flights · ${o.rise_m.toFixed(2)} m rise to floor 2 · ${o.summary.risers_estimated} estimated risers. `;
    setText('#selection-description',description+(o.notes?' '+o.notes:''));$('#evidence-links').replaceChildren();
    if(!o.photo_ids.length){const span=document.createElement('span');span.className='small';span.textContent='No photograph linked to this annotation.';$('#evidence-links').append(span);}
    o.photo_ids.forEach(id=>{const b=document.createElement('button');b.textContent=id;b.addEventListener('click',()=>selectPhoto(id));$('#evidence-links').append(b);});
    if(o.type==='space'&&o.room_label){const target=data.floor_navigation?.find(n=>n.id===`${data.room_id.split('-')[0]}-${o.room_label}`);if(target){const a=document.createElement('a');a.className='button';a.href=target.url;a.textContent=`Open Room ${o.room_label}`;$('#evidence-links').append(a);}}
    if(o.photo_ids.length)selectPhoto(o.photo_ids[0]);dirty=true;
  }
  function selectPhoto(id){
    const p=data.photos[id];if(!p)return;selectedPhoto=id;const c=cameras.get(id),index=data.photo_ids.indexOf(id);
    $('#photo-select').value=id;setText('#photo-id',id);$('#reference-photo').hidden=!p.available;$('#missing-photo').hidden=p.available;
    if(p.available){$('#reference-photo').src=p.url;$('#reference-photo').alt=`Original photograph ${id} associated with ${data.title}`;}
    else $('#reference-photo').removeAttribute('src');
    $('#open-original').href=p.url;$('#open-original').hidden=!p.available;
    $('#previous-photo').disabled=index<=0;$('#next-photo').disabled=index<0||index>=data.photo_ids.length-1;
    const warnings=c?c.warnings:['No saved camera placement; this photograph remains available for reference.'];
    $('#photo-warning').hidden=!warnings.length;$('#photo-warning').textContent=warnings.join(' · ');
    $('#view-estimate').disabled=!c||!!c.warnings.length||!renderer;
    setText('#photo-description',c?`Saved camera estimate · ${c.confidence}${c.outside_room?` · positioned outside the ${data.title} boundary`:''}`:'Reference photograph · camera position unplaced');
    document.querySelectorAll('.thumb').forEach(b=>b.setAttribute('aria-current',b.dataset.photoId===id));dirty=true;
  }
  function viewPhoto(){
    const c=cameras.get(selectedPhoto);if(!c||c.warnings.length||!renderer)return;
    controls.enableDamping=false;controls.update();controls.maxPolarAngle=Math.PI-.01;
    mode='room';view='photo';activeViewPhoto=selectedPhoto;$('#cutaway').checked=false;showMode();buildGeometry();
    const pos=new THREE.Vector3(...c.world_position),heading=new THREE.Vector3(...c.heading);
    camera.up.set(0,1,0);camera.position.copy(pos);camera.fov=2*Math.atan(Math.tan(c.fov_deg*Math.PI/360)/camera.aspect)*180/Math.PI;camera.updateProjectionMatrix();
    const pitch=data.display_estimates.camera_pitch_deg*Math.PI/180;heading.y=Math.tan(pitch);
    controls.enableRotate=true;controls.target.copy(pos.clone().addScaledVector(heading,8));controls.update();controls.enableDamping=true;
    describeView();setText('#photo-heading','Compare with the photograph');dirty=true;
  }
  data.photo_ids.forEach(id=>{const p=data.photos[id],opt=document.createElement('option');opt.value=id;opt.textContent=id+(cameras.has(id)?' · placed':' · unplaced');$('#photo-select').append(opt);const b=document.createElement('button');b.className='thumb';b.dataset.photoId=id;b.setAttribute('aria-label',`Select ${id}`);b.title=id;const im=document.createElement('img');if(p.available)im.src=p.url;im.alt=id;im.loading='lazy';b.append(im);b.addEventListener('click',()=>selectPhoto(id));$('#gallery').append(b);});
  $('#photo-select').addEventListener('change',e=>selectPhoto(e.target.value));
  $('#previous-photo').addEventListener('click',()=>selectPhoto(data.photo_ids[data.photo_ids.indexOf(selectedPhoto)-1]));
  $('#next-photo').addEventListener('click',()=>selectPhoto(data.photo_ids[data.photo_ids.indexOf(selectedPhoto)+1]));
  $('#view-estimate').addEventListener('click',viewPhoto);
  $('#overview').addEventListener('click',()=>overview());$('#top-view').addEventListener('click',()=>overview(true));
  $('#tab-room').addEventListener('click',()=>{mode='room';showMode();});$('#tab-alignment').addEventListener('click',()=>{mode='alignment';showMode();});
  $('#cutaway').addEventListener('change',buildGeometry);$('#show-details').addEventListener('change',buildGeometry);$('#show-cameras').addEventListener('change',()=>{if(cameraGroup)cameraGroup.visible=$('#show-cameras').checked;if(mode==='alignment')buildAlignment();dirty=true;});
  $('#show-upper-floor').addEventListener('change',()=>{if(upperGroup)upperGroup.visible=$('#show-upper-floor').checked;dirty=true;});
  $('#show-room-labels').addEventListener('change',()=>{if(labelGroup)labelGroup.visible=$('#show-room-labels').checked&&view!=='photo';dirty=true;});
  function stairView(upper){
    if(!renderer)return;
    controls.enableDamping=false;controls.update();view='detail';activeViewPhoto=null;mode='room';$('#cutaway').checked=false;showMode();buildGeometry();
    const [x0,y0,x1,y1]=data.hall_bounds_ft||data.bounds_ft,h=upper?data.staircase.rise_m+1.65:1.65;
    camera.up.set(0,1,0);camera.fov=65;camera.updateProjectionMatrix();
    camera.position.set(x1-(upper?2.3:.4)*ft+data.root_offset[0],data.origin_z_ft+h*ft,-(upper?(y0+y1)/2:y0+.4*ft)+data.root_offset[2]);
    controls.target.set(x0+(x1-x0)*.28+data.root_offset[0],data.origin_z_ft+(upper?1.5:2.5)*ft,-(upper?(y0+y1)/2:y0+(y1-y0)*.54)+data.root_offset[2]);
    controls.enableRotate=true;controls.maxPolarAngle=Math.PI-.01;controls.update();controls.enableDamping=true;
    setText('#view-name',upper?'From floor 2':'At the stairs');setText('#view-caption','Illustrative inspection viewpoint. Drag to look around; scroll to zoom.');dirty=true;
  }
  $('#entry-view').addEventListener('click',()=>stairView(false));$('#landing-view').addEventListener('click',()=>stairView(true));
  function size(){if(!renderer||mode!=='room')return;const host=$('#webgl-host'),w=host.clientWidth,h=host.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);camera.aspect=w/h;const c=cameras.get(activeViewPhoto);if(view==='photo'&&c)camera.fov=2*Math.atan(Math.tan(c.fov_deg*Math.PI/360)/camera.aspect)*180/Math.PI;camera.updateProjectionMatrix();fitOverview();dirty=true;}
  try {
    renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});renderer.setPixelRatio(Math.min(window.devicePixelRatio,2));renderer.setClearColor('#e9ece7');renderer.outputEncoding=THREE.sRGBEncoding;
    $('#webgl-host').append(renderer.domElement);renderer.domElement.setAttribute('aria-label',`${data.title} 3D reconstruction. Drag to orbit and scroll to zoom.`);renderer.domElement.tabIndex=0;
    scene=new THREE.Scene();scene.add(new THREE.HemisphereLight('#fffaf0','#7b8b7d',.7));const light=new THREE.DirectionalLight('#fff9e7',.45);light.position.set(-15,60,20);scene.add(light);
    root=new THREE.Group();root.position.set(...data.root_offset);scene.add(root);
    camera=new THREE.PerspectiveCamera(45,1,.02,1500);controls=new THREE.OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.dampingFactor=.12;controls.minDistance=.2;controls.maxDistance=150;controls.maxPolarAngle=Math.PI*.495;controls.addEventListener('change',()=>{dirty=true;});
    const slabTop=(data.structural_slab_top_m??-.04/ft)*ft;
    root.add(mesh(data.floor,(data.slab_bottom_m??-.15/ft)*ft,slabTop,palette.context));root.add(mesh(data.room,slabTop,0,palette.floor));
    (data.floor_surfaces||[]).forEach(s=>root.add(mesh(s.polygons,.002,.009,new THREE.MeshLambertMaterial({
      color:new THREE.Color(s.color).convertSRGBToLinear(),side:THREE.DoubleSide,
      polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2
    }))));
    // Plan-view materials from the floor-covering snips, above the flat room colours.
    if(data.floor_coverings?.layers.length){
      const coverings=createFloorCoverings(THREE,data.floor_coverings.materials,()=>{dirty=true;});
      data.floor_coverings.layers.forEach(l=>{const m=coverings.mesh(l,.004);if(m){m.position.y=data.origin_z_ft+.009+.004*l.order;root.add(m);}});
    }
    wallGroup=new THREE.Group();objectGroup=new THREE.Group();openingGroup=new THREE.Group();cameraGroup=new THREE.Group();stairGroup=new THREE.Group();upperGroup=new THREE.Group();hallGroup=new THREE.Group();labelGroup=new THREE.Group();roofGroup=new THREE.Group();featureGroup=new THREE.Group();root.add(wallGroup,objectGroup,openingGroup,cameraGroup,stairGroup,upperGroup,hallGroup,labelGroup,roofGroup,featureGroup);
    // The feature builders work in metres; this scene is in feet.
    const place=(target,built,id)=>{built.scale.setScalar(ft);built.position.multiplyScalar(ft);built.position.y+=data.origin_z_ft;selectTag(built,id);target.add(built);};
    (data.court_roofs||[]).forEach(r=>place(roofGroup,createCourtRoof(THREE,r,material).group,r.id));
    (data.entry_stairs||[]).forEach(s=>place(featureGroup,createEntryStair(THREE,s),s.id));
    (data.hanging_sculptures||[]).forEach(s=>place(featureGroup,createHangingSculpture(THREE,s),s.id));
    if(data.spaces){
      $('#room-label-control').hidden=false;
      data.spaces.filter(s=>s.room_label&&(!data.label_space_ids||data.label_space_ids.includes(s.id))).forEach(s=>{
        const canvas=document.createElement('canvas');canvas.width=128;canvas.height=80;const ctx=canvas.getContext('2d');ctx.fillStyle='#f7f5e9';ctx.fillRect(8,8,112,64);ctx.fillStyle='#29433d';ctx.font='bold 48px Segoe UI';ctx.textAlign='center';ctx.fillText(s.room_label,64,58);
        const map=new THREE.CanvasTexture(canvas),sprite=new THREE.Sprite(new THREE.SpriteMaterial({map,depthTest:false,transparent:true,opacity:.92}));
        const ring=s.polygons[0].e,x=ring.reduce((a,v)=>a+v[0],0)/ring.length,y=ring.reduce((a,v)=>a+v[1],0)/ring.length;
        sprite.position.set(x,data.origin_z_ft+.5,-y);sprite.scale.set(3.8,2.4,1);sprite.userData.featureId=s.id;sprite.renderOrder=20;labelGroup.add(sprite);
      });
    }
    data.cameras.forEach(c=>{const g=new THREE.Group(),dot=new THREE.Mesh(new THREE.SphereGeometry(.13,10,8),material(c.warnings.length?'#c38b52':'#a75b86'));dot.position.set(c.position[0],data.origin_z_ft+.17,c.position[2]);dot.userData.photoId=c.id;g.add(dot);const direction=new THREE.Vector3(...c.heading);g.add(new THREE.ArrowHelper(direction,new THREE.Vector3(c.position[0],data.origin_z_ft+.17,c.position[2]),.75,'#a75b86',.18,.12));cameraGroup.add(g);});
    const raycaster=new THREE.Raycaster();let down;
    renderer.domElement.addEventListener('pointerdown',ev=>{down=[ev.clientX,ev.clientY];});
    renderer.domElement.addEventListener('pointerup',ev=>{if(!down||Math.hypot(ev.clientX-down[0],ev.clientY-down[1])>4)return;down=null;const r=renderer.domElement.getBoundingClientRect();raycaster.setFromCamera(new THREE.Vector2((ev.clientX-r.left)/r.width*2-1,-(ev.clientY-r.top)/r.height*2+1),camera);const hit=raycaster.intersectObjects([objectGroup,openingGroup,stairGroup,...(upperGroup.visible?[upperGroup]:[]),...(labelGroup.visible?[labelGroup]:[]),...(roofGroup.visible?[roofGroup]:[]),featureGroup,...(cameraGroup.visible?[cameraGroup]:[])],true).find(h=>h.object.userData.featureId||h.object.userData.photoId);if(hit){if(hit.object.userData.photoId)selectPhoto(hit.object.userData.photoId);else selectFeature(hit.object.userData.featureId);}});
    new ResizeObserver(size).observe($('#viewport'));window.addEventListener('resize',size);
    overview();size();
    // Arrow keys travel while the pointer is over the view or the canvas has focus, so the page still scrolls elsewhere.
    let hover=false;
    $('#viewport').addEventListener('pointerenter',()=>{hover=true;});$('#viewport').addEventListener('pointerleave',()=>{hover=false;});
    const travel=createKeyTravel(THREE,{camera,controls,unit:ft,active:()=>mode==='room'&&(hover||document.activeElement===renderer.domElement)});
    function animate(){requestAnimationFrame(animate);if(mode!=='room')return;if(travel.step())dirty=true;controls.update();if(dirty){renderer.render(scene,camera);const p=center.clone().project(camera),q=center.clone().add(new THREE.Vector3(0,0,-1)).project(camera);$('#compass').style.setProperty('--compass-angle',Math.atan2(q.x-p.x,q.y-p.y)*180/Math.PI+'deg');dirty=false;}}animate();
  } catch(error) {
    $('#webgl-error').hidden=false;$('#webgl-error').textContent='3D could not start: '+error.message+'. The plan comparison and original photographs are still available.';
    renderer=null;mode='alignment';showMode();
  }
  selectPhoto(data.initial_photo_id||(data.photos['EFTA00000016-000']?'EFTA00000016-000':data.photo_ids[0]));
  // PREVIEW_READY
})();
