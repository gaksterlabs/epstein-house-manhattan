/* Read-only rendering; all state is local to this generated study. */
(() => {
  'use strict';
  const data = ROOM_STUDY, $ = s => document.querySelector(s), ft = 1 / .3048;
  const cameras = new Map(data.cameras.map(c => [c.id, c]));
  const features = new Map([...data.annotation_objects, ...data.objects, ...data.openings].map(o => [o.id, o]));
  let selectedPhoto = null, activeViewPhoto = null, mode = 'room', view = 'overview', renderer, camera, controls, scene, root;
  let wallGroup, objectGroup, cameraGroup, openingGroup, dirty = true;
  const [minx, miny, maxx, maxy] = data.bounds_ft;
  const center = new THREE.Vector3((minx + maxx) / 2 + data.root_offset[0], data.origin_z_ft + 3.5, -(miny + maxy) / 2 + data.root_offset[2]);
  const extent = Math.max(maxx - minx, maxy - miny);
  const named = text => text.replaceAll('_', ' ');
  const setText = (selector, text) => { $(selector).textContent = text; };
  setText('#count-objects', data.report.selected_objects);
  setText('#count-openings', data.openings.filter(o => !o.unresolved).length);
  setText('#count-cameras', data.cameras.length);
  setText('#snapshot-id', data.snapshot_hash.slice(0, 12));
  data.notes.forEach(note => { const li = document.createElement('li'); li.textContent = note; $('#estimate-notes').append(li); });
  if (data.report.warnings.length) { $('#build-notice').hidden = false; $('#build-notice').textContent = data.report.warnings.join(' · '); }

  function polygons(values) {
    return values.map(p => {
      const s = new THREE.Shape(p.e.map(v => new THREE.Vector2(...v)));
      p.h.forEach(h => s.holes.push(new THREE.Path(h.map(v => new THREE.Vector2(...v)))));
      return s;
    });
  }
  function mesh(values, low, high, material) {
    const geometry = new THREE.ExtrudeGeometry(polygons(values), {depth: Math.max(.002, high - low), bevelEnabled: false, curveSegments: 12});
    const result = new THREE.Mesh(geometry, material);
    result.rotation.x = -Math.PI / 2; result.position.y = data.origin_z_ft + low;
    return result;
  }
  function material(color, opacity = 1) { return new THREE.MeshLambertMaterial({color, side: THREE.DoubleSide, transparent: opacity < 1, opacity}); }
  const palette = {wall:material('#d4c9b2'), floor:material('#c9c9b8'), context:material('#e0e4db'),
    wood:material('#b88b62'), cabinet:material('#dddccf'), dark:material('#354744'), seat:material('#556763'),
    white:material('#f5f3e9'), monitor:material('#202e33'), shelf:material('#dad7c9'), glass:material('#79a7ab', .25),
    curtain:material('#a5ad9b', .65), plaque:material('#6f8076'), hatch:material('#8e9c8f', .65), select:material('#d19a4c', .7)};
  function clear(group) {
    group.children.slice().forEach(child => { child.traverse(o => { if (o.geometry) o.geometry.dispose(); }); group.remove(child); });
  }
  function selectTag(group, id) { group.userData.featureId=id;group.traverse(o => { if (o.isMesh) o.userData.featureId = id; }); }
  function fixtureBox(group, x, y, z, w, h, d, mat) {
    const obj = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); obj.position.set(x, y, z); group.add(obj); return obj;
  }
  function fixture(o) {
    // Unit X/Z follow the authored footprint, including reflected/rotated corner order.
    const p = o.points_ft, a = p[0], b = p[1], d = p[3], basis = new THREE.Matrix4();
    const heightScale=o.height_m/(o.style==='toilet'?.78:.91);
    basis.set(b[0]-a[0],0,d[0]-a[0],a[0], 0,heightScale,0,data.origin_z_ft+o.bottom_m*ft, -(b[1]-a[1]),0,-(d[1]-a[1]),-a[1], 0,0,0,1);
    const group = new THREE.Group(); group.applyMatrix4(basis);
    if (o.style === 'toilet') {
      fixtureBox(group,.5,.53*ft,.17,.8,.5*ft,.22,palette.white);
      const bowl = new THREE.Mesh(new THREE.SphereGeometry(1,24,14), palette.white); bowl.scale.set(.38,.22*ft,.34); bowl.position.set(.5,.35*ft,.59); group.add(bowl);
      const seat = new THREE.Mesh(new THREE.TorusGeometry(.3,.045,8,30), palette.cabinet); seat.rotation.x=-Math.PI/2; seat.scale.set(1,1,1.1); seat.position.set(.5,.53*ft,.59); group.add(seat);
      fixtureBox(group,.5,.18*ft,.58,.42,.35*ft,.45,palette.white);
    } else {
      fixtureBox(group,.5,.73*ft,.5,.92,.12*ft,.84,palette.white);
      const basin = new THREE.Mesh(new THREE.SphereGeometry(1,24,12), palette.white); basin.scale.set(.4,.16*ft,.34); basin.position.set(.5,.69*ft,.5); group.add(basin);
      fixtureBox(group,.5,.35*ft,.65,.15,.7*ft,.18,palette.white);
      fixtureBox(group,.5,.83*ft,.15,.035,.16*ft,.035,palette.dark);
    }
    return group;
  }
  function objectMesh(o) {
    const group = new THREE.Group(), bottom = o.bottom_m*ft, top = (o.bottom_m+o.height_m)*ft;
    const bounds = new THREE.Box2().setFromPoints(o.points_ft.map(p => new THREE.Vector2(...p)));
    const width = bounds.max.x-bounds.min.x, depth = bounds.max.y-bounds.min.y, cx=(bounds.min.x+bounds.max.x)/2, cy=-(bounds.min.y+bounds.max.y)/2;
    if (o.style === 'closet') {const hit=material('#ffffff',0);hit.depthWrite=false;group.add(mesh(o.polygons,bottom,top,hit));return group;} // Visible sides/front are generated hosts.
    if (o.style === 'toilet' || o.style === 'sink') { group.add(fixture(o)); return group; }
    const mat = palette[o.style] || (o.style === 'desk' ? palette.white : o.style === 'painting' ? palette.wood : o.style === 'mirror' ? palette.glass : palette.cabinet);
    if (o.style === 'round-table' || o.style === 'rug') {
      const ellipse={e:Array.from({length:64},(_,i)=>{const a=i*Math.PI/32;return[cx+width/2*Math.cos(a),-cy+depth/2*Math.sin(a)];}),h:[]};
      group.add(mesh([ellipse],o.style==='rug'?bottom:top-.05*ft,top,o.style==='rug'?palette.seat:palette.wood));
      if(o.style==='round-table')fixtureBox(group,cx,data.origin_z_ft+(bottom+top)/2,cy,.18,top-bottom,.18,palette.dark);
    } else if (o.style === 'sofa') {
      group.add(mesh(o.polygons,bottom+.12*ft,bottom+.46*ft,palette.white));
      const p=o.points_ft,a=p[0],b=Math.hypot(p[1][0]-a[0],p[1][1]-a[1])>Math.hypot(p[3][0]-a[0],p[3][1]-a[1])?p[1]:p[3];
      const dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy),nx=-dy/length*.1*ft,ny=dx/length*.1*ft;
      group.add(mesh([{e:[[a[0]+nx,a[1]+ny],[b[0]+nx,b[1]+ny],[b[0]-nx,b[1]-ny],[a[0]-nx,a[1]-ny]],h:[]}],bottom+.4*ft,top,palette.white));
    } else if (o.style === 'desk') {
      group.add(mesh(o.polygons, top-.065*ft, top, palette.white));
      // Legs at interior samples; keep the distinctive polygonal desktop footprint.
      o.points_ft.filter((p,i)=>i%2===0).forEach(p=>{const leg=fixtureBox(group,p[0],data.origin_z_ft+(top-.065*ft)/2,-p[1],.11,(top-.065*ft),.11,palette.dark);leg.position.y+=bottom/2;});
    } else if (o.style === 'shelf') {
      [0,.33,.66,1].forEach(t=>group.add(mesh(o.polygons,bottom+t*(top-bottom),bottom+t*(top-bottom)+.035*ft,palette.shelf)));
    } else if (o.style === 'chair') {
      group.add(mesh(o.polygons,.4*ft,.49*ft,palette.seat));
      fixtureBox(group,cx,data.origin_z_ft+.25*ft,cy,.12,.5*ft,.12,palette.dark);
      fixtureBox(group,cx,data.origin_z_ft+.76*ft,cy+depth*.3,width*.85,.5*ft,Math.min(depth*.18,.3),palette.seat);
    } else if (o.style === 'shower') {
      group.add(mesh(o.polygons,0,.06*ft,palette.white));
      const points=o.points_ft.map(p=>new THREE.Vector3(p[0],data.origin_z_ft+top,-p[1])); points.push(points[0]);
      group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(points),new THREE.LineBasicMaterial({color:'#749c9c',transparent:true,opacity:.8})));
      o.points_ft.slice(0,4).forEach(p=>fixtureBox(group,p[0],data.origin_z_ft+top/2,-p[1],.025*ft,top,.025*ft,palette.glass));
    } else {
      group.add(mesh(o.polygons,bottom,top,mat));
      if (o.style === 'monitors') {
        // A schematic monitor bank; panel count and height are illustrative.
        const long=depth>width;
        for(let row=0;row<2;row++)for(let col=0;col<3;col++){
          const xx=long?cx:bounds.min.x+(col+.5)*width/3, zz=long?-(bounds.min.y+(col+.5)*depth/3):cy;
          fixtureBox(group,xx,data.origin_z_ft+bottom+(row+.5)*(top-bottom)/2,zz,long?width+.01:width/3-.035,(top-bottom)/2-.04,long?depth/3-.035:depth+.01,palette.monitor);
        }
      }
    }
    return group;
  }
  function buildGeometry() {
    if (!renderer) return;
    clear(wallGroup); clear(objectGroup); clear(openingGroup);
    const cap = $('#cutaway').checked ? 1.15 : data.display_estimates.wall_height_m;
    data.walls.forEach(w=>{const top=Math.min(w.top_m,cap);if(top>w.bottom_m+.001)wallGroup.add(mesh(w.polygons,w.bottom_m*ft,top*ft,palette.wall));});
    data.objects.forEach(o=>{if(!o.major&&!$('#show-details').checked)return;const group=objectMesh(o);selectTag(group,o.id);objectGroup.add(group);});
    data.openings.forEach(o=>{
      const group=new THREE.Group();
      if(o.unresolved){
        const pts=o.points_ft.map(p=>new THREE.Vector3(p[0],data.origin_z_ft+.07,-p[1]));
        group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts),new THREE.LineBasicMaterial({color:'#d67b43'})));
      }else if(o.type==='door'){if(view!=='photo')group.add(mesh(o.leaves,0,Math.min(o.top_m,cap)*ft,palette.wood));}
      else if(o.type==='window') {
        const [a,b]=o.points_ft,dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy),t=.025*ft,nx=-dy/length*t,ny=dx/length*t;
        const p={e:[[a[0]+nx,a[1]+ny],[b[0]+nx,b[1]+ny],[b[0]-nx,b[1]-ny],[a[0]-nx,a[1]-ny]],h:[]};
        const top=Math.min(o.top_m,cap);if(top>o.bottom_m)group.add(mesh([p],o.bottom_m*ft,top*ft,palette.glass));
      }
      selectTag(group,o.id);openingGroup.add(group);
    });
    cameraGroup.visible=$('#show-cameras').checked;
    describeView();
    dirty=true;
  }
  function describeView(){
    setText('#view-name',view==='photo'?`View: ${activeViewPhoto}`:view==='top'?'Top view':'Overview');
    setText('#view-caption',view==='photo'?`Estimated viewpoint for ${activeViewPhoto}. Height, pitch and perspective are illustrative; unverified door poses are hidden.`:$('#cutaway').checked?'Cutaway walls reveal the internal layout. Turn Cutaway off to inspect full openings.':'Full estimated wall heights with generated door and window openings.');
  }
  function fitOverview(direction){
    if(!renderer||!wallGroup||view==='photo')return;
    controls.enableDamping=false;controls.update();scene.updateMatrixWorld(true);
    const bounds=new THREE.Box3(new THREE.Vector3(minx+data.root_offset[0],data.origin_z_ft,-maxy+data.root_offset[2]),new THREE.Vector3(maxx+data.root_offset[0],data.origin_z_ft,-miny+data.root_offset[2]));
    [wallGroup,objectGroup,openingGroup].forEach(g=>{if(g.children.length)bounds.union(new THREE.Box3().setFromObject(g));});
    bounds.expandByScalar(.35);
    const vector=direction||camera.position.clone().sub(controls.target).normalize();
    bounds.getCenter(center);center.y=data.origin_z_ft+(bounds.max.y-data.origin_z_ft)*.28;controls.target.copy(center);
    camera.position.copy(center).addScaledVector(vector,extent*2);camera.lookAt(center);camera.updateMatrixWorld(true);
    const rotation=camera.quaternion.clone().invert(),tanV=Math.tan(camera.fov*Math.PI/360)*.84,tanH=tanV*camera.aspect;
    let distance=1;
    const include=p=>{
      p.sub(center).applyQuaternion(rotation);
      distance=Math.max(distance,Math.abs(p.x)/tanH+p.z,Math.abs(p.y)/tanV+p.z);
    };
    [wallGroup,objectGroup,openingGroup].forEach(g=>g.traverse(o=>{if(!o.isMesh)return;const vertices=o.geometry.getAttribute('position');for(let i=0;i<vertices.count;i++)include(new THREE.Vector3().fromBufferAttribute(vertices,i).applyMatrix4(o.matrixWorld));}));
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
    const ring=data.room_px[0].e,xs=ring.map(p=>p[0]),ys=ring.map(p=>p[1]);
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
    if($('#show-cameras').checked)data.annotation_cameras.forEach(c=>{const a=c.heading_deg*Math.PI/180,g=svg('g',{'data-photo-id':c.id,tabindex:0,role:'button','aria-label':c.id},host);svg('circle',{cx:c.x_px,cy:c.y_px,r:3,fill:'#b24d8c'},g);svg('path',{d:`M${c.x_px},${c.y_px}l${18*Math.sin(a)},${-18*Math.cos(a)}`,stroke:'#b24d8c','stroke-width':1.5},g);g.addEventListener('click',()=>selectPhoto(c.id));g.addEventListener('keydown',ev=>{if(ev.key==='Enter'){selectPhoto(c.id);}});});
    setText('#view-name','Plan alignment');setText('#view-caption','Compare the original trace, existing model and new annotations. Agreement checks coordinate mapping; it does not verify a survey.');
  }
  function selectFeature(id){
    const o=features.get(id);if(!o)return;
    setText('#selection-name',named(o.label));setText('#selection-confidence',`${o.confidence} · saved r${o.revision}`);
    let description=o.type==='wall'?`Saved internal wall footprint · ${data.display_estimates.wall_height_m.toFixed(2)} m estimated display height.`:o.type==='door'||o.type==='window'?(o.unresolved||`Opening in ${o.host_id.replaceAll('-',' ')}. Span projected ${Math.round(o.offset_m*100)} cm to its wall.`):o.placement?`${o.placement} placement · ${o.height_m.toFixed(2)} m display height (estimated).`:'Saved footprint · no solid display role assigned.';
    if(o.trims_m?.some(v=>v))description+=` Clear span shortened by ${Math.round(o.trims_m.reduce((a,b)=>a+b,0)*100)} cm at the adjoining walls; saved marker retained.`;
    setText('#selection-description',description+(o.notes?' '+o.notes:''));$('#evidence-links').replaceChildren();
    if(!o.photo_ids.length){const span=document.createElement('span');span.className='small';span.textContent='No photograph linked to this annotation.';$('#evidence-links').append(span);}
    o.photo_ids.forEach(id=>{const b=document.createElement('button');b.textContent=id;b.addEventListener('click',()=>selectPhoto(id));$('#evidence-links').append(b);});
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
  function size(){if(!renderer||mode!=='room')return;const host=$('#webgl-host'),w=host.clientWidth,h=host.clientHeight;if(!w||!h)return;renderer.setSize(w,h,false);camera.aspect=w/h;const c=cameras.get(activeViewPhoto);if(view==='photo'&&c)camera.fov=2*Math.atan(Math.tan(c.fov_deg*Math.PI/360)/camera.aspect)*180/Math.PI;camera.updateProjectionMatrix();fitOverview();dirty=true;}
  try {
    renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});renderer.setPixelRatio(Math.min(window.devicePixelRatio,2));renderer.setClearColor('#e9ece7');renderer.outputEncoding=THREE.sRGBEncoding;
    $('#webgl-host').append(renderer.domElement);renderer.domElement.setAttribute('aria-label',`${data.title} 3D reconstruction. Drag to orbit and scroll to zoom.`);renderer.domElement.tabIndex=0;
    scene=new THREE.Scene();scene.add(new THREE.HemisphereLight('#fffaf0','#7b8b7d',.7));const light=new THREE.DirectionalLight('#fff9e7',.45);light.position.set(-15,60,20);scene.add(light);
    root=new THREE.Group();root.position.set(...data.root_offset);scene.add(root);
    camera=new THREE.PerspectiveCamera(45,1,.02,1500);controls=new THREE.OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.dampingFactor=.12;controls.minDistance=.2;controls.maxDistance=150;controls.maxPolarAngle=Math.PI*.495;controls.addEventListener('change',()=>{dirty=true;});
    root.add(mesh(data.floor,-.15,-.04,palette.context));root.add(mesh(data.room,-.04,0,palette.floor));
    wallGroup=new THREE.Group();objectGroup=new THREE.Group();openingGroup=new THREE.Group();cameraGroup=new THREE.Group();root.add(wallGroup,objectGroup,openingGroup,cameraGroup);
    data.cameras.forEach(c=>{const g=new THREE.Group(),dot=new THREE.Mesh(new THREE.SphereGeometry(.13,10,8),material(c.warnings.length?'#c38b52':'#a75b86'));dot.position.set(c.position[0],data.origin_z_ft+.17,c.position[2]);dot.userData.photoId=c.id;g.add(dot);const direction=new THREE.Vector3(...c.heading);g.add(new THREE.ArrowHelper(direction,new THREE.Vector3(c.position[0],data.origin_z_ft+.17,c.position[2]),.75,'#a75b86',.18,.12));cameraGroup.add(g);});
    const raycaster=new THREE.Raycaster();let down;
    renderer.domElement.addEventListener('pointerdown',ev=>{down=[ev.clientX,ev.clientY];});
    renderer.domElement.addEventListener('pointerup',ev=>{if(!down||Math.hypot(ev.clientX-down[0],ev.clientY-down[1])>4)return;down=null;const r=renderer.domElement.getBoundingClientRect();raycaster.setFromCamera(new THREE.Vector2((ev.clientX-r.left)/r.width*2-1,-(ev.clientY-r.top)/r.height*2+1),camera);const hit=raycaster.intersectObjects([objectGroup,openingGroup,...(cameraGroup.visible?[cameraGroup]:[])],true).find(h=>h.object.userData.featureId||h.object.userData.photoId);if(hit){if(hit.object.userData.photoId)selectPhoto(hit.object.userData.photoId);else selectFeature(hit.object.userData.featureId);}});
    new ResizeObserver(size).observe($('#viewport'));window.addEventListener('resize',size);
    overview();size();
    function animate(){requestAnimationFrame(animate);if(mode!=='room')return;controls.update();if(dirty){renderer.render(scene,camera);const p=center.clone().project(camera),q=center.clone().add(new THREE.Vector3(0,0,-1)).project(camera);$('#compass').style.setProperty('--compass-angle',Math.atan2(q.x-p.x,q.y-p.y)*180/Math.PI+'deg');dirty=false;}}animate();
  } catch(error) {
    $('#webgl-error').hidden=false;$('#webgl-error').textContent='3D could not start: '+error.message+'. The plan comparison and original photographs are still available.';
    renderer=null;mode='alignment';showMode();
  }
  selectPhoto(data.photos['EFTA00000016-000']?'EFTA00000016-000':data.photo_ids[0]);
  // PREVIEW_READY
})();
