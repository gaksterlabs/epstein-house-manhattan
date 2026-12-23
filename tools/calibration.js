'use strict';
const byId = id => document.getElementById(id);
const fixed = (n, places = 3) => n.toFixed(places);
function project(m, [x, y]) {
  const [u, v, w] = m.map(([a,b,c]) => a*x+b*y+c);
  return [u/w, v/w];
}
const pointsOf = ([w,h]) => [[0,0],[w,0],[w,h],[0,h]];
const gap = (a,b) => Math.hypot(a[0]-b[0], a[1]-b[1]);

function properties(parent, rows) {
  parent.replaceChildren();
  for (const [label, value] of rows) {
    const row = document.createElement('div');
    row.className = 'pair';
    for (const [tag, text] of [['span', label], ['b', value]]) {
      const item = document.createElement(tag);
      item.textContent = text;
      row.append(item);
    }
    parent.append(row);
  }
}

const layers = {
  blueprint: ['Blueprint', 'paper', true],
  slab: ['Floor slab', 'model', true],
  exterior: ['Exterior walls', 'envelope', true],
  interior: ['Authored interior walls', 'partitions', true],
  derived: ['A-106 interior walls', 'drawing-walls', true],
  doors: ['Door models', 'fitting-layers', true],
  windows: ['Window models', 'fitting-layers', true],
  doorVoids: ['Door opening guides', 'guides', false],
  windowVoids: ['Window opening guides', 'guides', false],
  rooms: ['Room boundaries', 'traced', false, '#0076df'],
  walls: ['Wall footprints', 'traced', false, '#ef5600'],
  openings: ['Opening marks', 'traced', false, '#bc197b'],
  objects: ['Objects & fittings', 'traced', false, '#008261'],
  cameras: ['Camera marks', 'traced', false, '#6445cc'],
  grid: ['1 m grid', 'guides', false],
  axes: ['Building axes', 'guides', false],
  checks: ['Check points', 'guides', false]
};

function setupLayers(data, redraw) {
  let solo, prior;
  const buttons = {};
  const keys = Object.keys(layers);
  function update(active = null) {
    solo = active;
    for (const k of keys) buttons[k].setAttribute('aria-pressed', String(k === active));
    redraw();
  }
  function set(key, checked) { byId(key).checked = checked; }
  for (const [k, [name, group, visible, color]] of Object.entries(layers)) {
    const div = document.createElement('div');
    div.className = 'layer';
    div.innerHTML = '<label><input type="checkbox" id="'+k+'">'+
      (color ? '<i style="background:'+color+'"></i>' : '')+name+'</label>'+
      (color ? '<small>'+data.records.filter(r=>r.layer===k).length+'</small>' : '')+
      '<button aria-label="Isolate '+name+'" aria-pressed="false">Solo</button>';
    byId(group).append(div);
    set(k, visible);
    byId(k).onchange = () => {
      if (color && byId(k).checked) set('traces',true);
      update();
    };
    buttons[k] = div.querySelector('button');
    buttons[k].onclick = () => {
      if (solo === k) {
        for (const [id, enabled] of Object.entries(prior)) set(id, enabled);
        update();
        return;
      }
      if (!solo) prior = Object.fromEntries([...keys,'traces'].map(id=>[id, byId(id).checked]));
      for (const id of keys) set(id,id===k);
      set('traces',!!color);
      update(k);
    };
  }
  for (const id of ['show','hide']) byId(id).onclick = () => {
    for (const key of [...keys,'traces']) set(key,id==='show');
    update();
  };
  byId('traces').onchange = () => {
    if (byId('traces').checked && !keys.some(k=>layers[k][3] && byId(k).checked))
      for (const k of keys) if (layers[k][3]) set(k,true);
    update();
  };
  for (const id of ['paper-alpha','trace-alpha','model-alpha','wall-alpha','interior-alpha','derived-alpha']) {
    const range = byId(id);
    const refresh = () => { range.nextElementSibling.value = range.value+'%'; };
    refresh();
    range.oninput = () => { refresh(); redraw(); };
  }
  return k => {
    if (k) { set(k,true); if (layers[k][3]) set('traces',true); }
    update();
  };
}

// Sample the original raster using the inverse registration at every fragment.
// Cropping changes only the clip boundary, never the image-to-plan transform.
function makePaper() {
  const material = new THREE.ShaderMaterial({
    side:THREE.DoubleSide, transparent:true, depthWrite:false,
    uniforms:{raster:{value:null}, xyToImage:{value:new THREE.Matrix3()},
              size:{value:new THREE.Vector2()}, opacity:{value:1}},
    vertexShader:`
      uniform mat3 xyToImage;
      varying vec3 pixel;
      void main(){
        pixel = xyToImage * vec3(position.x, -position.z, 1.);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.);
      }`,
    fragmentShader:`
      uniform sampler2D raster;
      uniform vec2 size;
      uniform float opacity;
      varying vec3 pixel;
      void main(){
        vec2 uv = pixel.xy / pixel.z / size;
        if(any(lessThan(uv, vec2(0.))) || any(greaterThan(uv, vec2(1.)))) discard;
        gl_FragColor = vec4(texture2D(raster, uv).rgb, opacity);
      }`
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setIndex([0,1,2,0,2,3]);
  const plane = new THREE.Mesh(geometry, material);
  plane.frustumCulled = false;
  return plane;
}

// Consume the builder's indexed solids and physical edges. The display
// adapter only changes axes. It never extrudes or infers geometry from traces.
function solidGeometry(solid) {
  const indexed=new THREE.BufferGeometry();
  indexed.setAttribute('position',new THREE.Float32BufferAttribute(solid.vertices_m.flatMap(([x,y,z])=>[x,z,-y]),3));
  indexed.setIndex(solid.triangles.flat());
  const geometry=indexed.toNonIndexed();
  geometry.computeVertexNormals();
  indexed.dispose();
  return geometry;
}

function makeSolid(solid,color,order) {
  const body = new THREE.Mesh(solidGeometry(solid),new THREE.MeshLambertMaterial({
    color, transparent:true
  }));
  body.name=solid.id;
  body.renderOrder=order;
  return body;
}

async function inspect(data) {
  const {registration, elevation, records, slab, exterior, interior, openings, fittings, circulation} = data;
  const drawing=interior.drawing;
  const view = byId('viewport'), lines = byId('lines');
  let z = elevation.z_m;
  const world = ([x,y], height=z) => new THREE.Vector3(x,height,-y);
  const scene = new THREE.Scene();
  const renderer = new THREE.WebGLRenderer({antialias:true,alpha:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  const canvas = renderer.domElement;
  canvas.setAttribute('aria-label','Calibrated floor plan. Scroll to zoom, drag to pan in top view, orbit in isometric.');
  view.prepend(canvas);
  const paper = makePaper();
  paper.renderOrder=-1;
  scene.add(paper);
  const slabMesh = makeSolid(slab,0xb7b9bb,1);
  const cutSlab=circulation?.slab_with_openings;
  const slabState=byId('slab-state');
  const slabVariants={rectangle:slabMesh.geometry, openings:cutSlab?solidGeometry(cutSlab):slabMesh.geometry};
  const activeSlab=()=>slabState.value==='openings' && cutSlab?cutSlab:slab;
  const wallMesh = makeSolid(exterior,0xe4d5b9,2);
  const partitions=interior.solids.map(s=>makeSolid(s,0x74c7bc,3));
  const supplements=drawing.solids.map(s=>makeSolid(s,0x91a7ea,3));
  for (const mesh of [...partitions,...supplements]) scene.add(mesh);
  const sources=new Map([...records,...drawing.records].map(item=>[item.id,item]));
  let finding;
  let opening;
  let circulationFeature;
  const circulationColors={sheet:'#077b38',sample:'#586472',clash:'#cb2334',trace:'#9e39c6',study:'#b05700',
    floor4:'#2653b9',floor6:'#06798b'};
  const shownCirculationGuides=()=>circulationFeature?.guides.filter(g=>
    g.role==='sheet' || g.role==='clash' || byId('circulation-compare').checked) || [];
  const wallState=byId('wall-state');
  const pose=byId('door-pose');
  const poses=new Map();
  const models=new Map(fittings.items.map(item=>[item.id,item]));
  const fittingParts=fittings.items.flatMap(item=>item.parts.map(part=>{
    const tint=part.role==='glass'?0x75cde3:
      item.kind==='door'?(part.role==='leaf'?0x956838:0xdcc29b):0x4d5d69;
    const mesh=makeSolid(part,tint,part.role==='glass'?5:4);
    mesh.material.opacity=part.role==='glass'?.46:1;
    mesh.material.depthWrite=part.role!=='glass';
    scene.add(mesh);
    return {item,part,mesh};
  }));
  const uncut={exterior:[exterior],authored:interior.solids,drawing:drawing.solids};
  const activeWalls=()=>wallState.value==='uncut'?uncut:openings.walls;
  const wallMeshes={exterior:[wallMesh],authored:partitions,drawing:supplements};
  const wallVariants=Object.entries(wallMeshes).flatMap(([layer,meshes])=>
    meshes.map((mesh,i)=>({
      mesh, uncut:mesh.geometry,
      cut:solidGeometry(openings.walls[layer][i])
    })));
  function updateWallGeometry() {
    for (const item of wallVariants) item.mesh.geometry=item[wallState.value];
    byId('wall-id').textContent=exterior.id+' · '+wallState.value;
    refreshFittingControls();
    if (selected===exterior) select(exterior);
    queue();
  }
  wallState.onchange=updateWallGeometry;
  function updateSlabGeometry() {
    slabMesh.geometry=slabVariants[slabState.value];
    byId('slab-id').textContent=slab.id+(activeSlab()===slab?' · main rectangle':' · stair and shaft openings');
    if (selected===slab) select(slab);
    queue();
  }
  slabState.onchange=updateSlabGeometry;
  const sun=new THREE.DirectionalLight(0xffffff,.74);
  sun.position.set(-3,6,4);
  scene.add(slabMesh,wallMesh,sun,new THREE.HemisphereLight(0xffffff,0xb7c3ca,.42));
  const textures = {};
  const loader = new THREE.TextureLoader();
  for (const [name, src] of Object.entries(data.sources)) {
    const texture = await loader.loadAsync(src);
    texture.flipY = false;
    textures[name] = texture;
  }
  const title = 'Floor '+data.floor.replace(/^floor/,'');
  byId('level').textContent = title;
  document.title = title+' · Doors and windows · 9 East 71st Street';
  byId('review').href = 'http://127.0.0.1:8765/?floor='+encodeURIComponent(data.floor);
  byId('frame').value=data.primary_frame;
  byId('frame').options[0].textContent=data.sheet+' · drawing dimensions';
  const source = byId('source');
  for (const [id, label] of Object.entries({sheet:data.sheet+' · '+data.page_id,editor:'Registered editor background',trace:'Original marked trace'}))
    source.add(new Option(label,id));
  const selector = byId('object');
  selector.add(new Option('Choose a source object…',''));
  for (const item of records) selector.add(new Option((item.object_id || item.id)+' · '+item.label, item.id));
  const derivedOptions=document.createElement('optgroup');
  derivedOptions.label='A-106 · drawing-derived';
  for (const item of drawing.records) derivedOptions.append(new Option(item.label,item.id));
  selector.append(derivedOptions);

  let frame, clip, full = false, selected, measure = [], measuring = false, checking = false;
  let camera, controls, preset = 'top', renderPending = false;
  const isSheet = () => source.value==='sheet';
  const ortho = () => byId('projection').value==='Orthographic';
  const elevationView = () => ['Front','Rear','Left','Right'].includes(preset);
  const xy = p => project(frame.trace_to_xy,p);
  const trace = p => project(frame.xy_to_trace,p);
  function queue() {
    if (!renderPending) { renderPending=true; requestAnimationFrame(draw); }
  }
  const reveal = setupLayers(data,queue);
  const drawingActive = ()=>byId('frame').value===slab.frame;
  const slabVisible = ()=>drawingActive() && byId('slab').checked && +byId('model-alpha').value>0;
  const wallsVisible = ()=>drawingActive() && byId('exterior').checked && +byId('wall-alpha').value>0;
  const interiorVisible = ()=>drawingActive() && byId('interior').checked && +byId('interior-alpha').value>0;
  const derivedVisible = ()=>drawingActive() && byId('derived').checked && +byId('derived-alpha').value>0;
  const fittingLayer=kind=>kind==='door'?'doors':'windows';
  const fittingPose=id=>poses.get(id) || 'closed';
  const fittingVisible=({item,part})=>drawingActive() && wallState.value==='cut' &&
    byId(fittingLayer(item.kind)).checked && (part.state==='both' || part.state===fittingPose(item.id));
  const wire = ()=>byId('wire').getAttribute('aria-pressed')==='true';
  for (const mode of ['solid','wire']) byId(mode).onclick=()=>{
    byId('solid').setAttribute('aria-pressed',String(mode==='solid'));
    byId('wire').setAttribute('aria-pressed',String(mode==='wire'));
    if (!['slab','exterior','interior','derived','doors','windows'].some(id=>byId(id).checked)) reveal('slab');
    queue();
  };

  function updatePaper() {
    const name = source.value;
    const size = data.images[name][2];
    const u = paper.material.uniforms;
    u.raster.value = textures[name];
    u.size.value.set(...size);
    u.xyToImage.value.set(...(isSheet()?frame.xy_to_sheet:frame.xy_to_trace).flat());
    clip = full ? pointsOf(size).map(p=>project(frame.sheet_to_xy,p)) : pointsOf(data.size).map(xy);
    paper.geometry.setAttribute('position', new THREE.Float32BufferAttribute(clip.flatMap(p=>world(p).toArray()),3));
    byId('sheet').hidden = !isSheet();
    byId('sheet').setAttribute('aria-pressed',String(full));
    byId('sheet').textContent = full?'Crop to trace':'View full sheet';
    queue();
  }

  const directions = {top:[0,1,0],iso:[1,1,1],Front:[0,0,1],Rear:[0,0,-1],Left:[-1,0,0],Right:[1,0,0]};
  const fov = 40;
  const aspect = () => view.clientWidth/view.clientHeight;
  function resizeCamera(span) {
    if (camera.isOrthographicCamera) {
      camera.top=span/2; camera.bottom=-camera.top;
      camera.right=span*aspect()/2; camera.left=-camera.right;
      camera.zoom=1;
    } else camera.aspect=aspect();
    camera.updateProjectionMatrix();
  }
  function viewSpan() {
    return camera.isOrthographicCamera ? (camera.top-camera.bottom)/camera.zoom :
      camera.position.distanceTo(controls.target)*2*Math.tan(fov*Math.PI/360);
  }
  function fitView() {
    const points = [];
    if (slabVisible()) points.push(...slab.vertices_m.map(([x,y,h])=>world([x,y],h)));
    if (wallsVisible()) points.push(...exterior.vertices_m.map(([x,y,h])=>world([x,y],h)));
    if (interiorVisible()) for (const s of interior.solids) points.push(...s.vertices_m.map(([x,y,h])=>world([x,y],h)));
    if (derivedVisible()) for (const s of drawing.solids) points.push(...s.vertices_m.map(([x,y,h])=>world([x,y],h)));
    for (const fitting of fittingParts) if (fittingVisible(fitting)) {
      points.push(...fitting.part.vertices_m.map(([x,y,h])=>world([x,y],h)));
    }
    if (!points.length || (!elevationView() && byId('blueprint').checked)) points.push(...clip.map(p=>world(p)));
    if (elevationView() && (byId('axes').checked || !(slabVisible() || wallsVisible() || interiorVisible() || derivedVisible()))) points.push(world([0,0],0),world([0,0]));
    const center = new THREE.Box3().setFromPoints(points).getCenter(new THREE.Vector3());
    const dir = camera.position.clone().sub(controls.target).normalize();
    const inv = camera.quaternion.clone().invert();
    const relative = points.map(p=>p.sub(center).applyQuaternion(inv));
    const extent = p=>Math.max(Math.abs(p.x)/aspect(),Math.abs(p.y));
    const span = Math.max(.1,...relative.map(extent))*2.16;
    resizeCamera(span);
    const distance = ortho()?Math.max(60,span*2):Math.max(...relative.map(p=>p.z+extent(p)*1.08/Math.tan(fov*Math.PI/360)));
    controls.target.copy(center);
    camera.position.copy(center).addScaledVector(dir,distance);
    controls.update();
    queue();
  }
  function setCamera(next, preserve = false) {
    const target = preserve ? controls.target.clone() : world([0,0]);
    const direction = preserve ? camera.position.clone().sub(target).normalize() : new THREE.Vector3(...directions[next]).normalize();
    const span = preserve ? viewSpan() : 30;
    preset = next;
    controls?.dispose();
    camera = ortho() ? new THREE.OrthographicCamera(-1,1,1,-1,.01,2000) :
                       new THREE.PerspectiveCamera(fov,aspect(),.01,2000);
    resizeCamera(span);
    camera.position.copy(target).addScaledVector(direction,ortho()?60:span/(2*Math.tan(fov*Math.PI/360)));
    controls = new THREE.OrbitControls(camera,canvas);
    controls.target.copy(target);
    controls.screenSpacePanning = true;
    controls.enableRotate = preset==='iso';
    controls.maxPolarAngle = Math.PI/2-.005;
    if (!controls.enableRotate) {
      controls.maxPolarAngle = Math.PI;
      controls.mouseButtons.LEFT = THREE.MOUSE.PAN;
      controls.touches.ONE = THREE.TOUCH.PAN;
    }
    controls.minDistance=.2; controls.maxDistance=450;
    controls.minZoom=.12; controls.maxZoom=200;
    controls.update();
    controls.addEventListener('change',queue);
    if (!preserve) fitView();
    byId('top').setAttribute('aria-pressed',String(next==='top' && ortho()));
    byId('iso').setAttribute('aria-pressed',String(next==='iso'));
    byId('elevation').value=elevationView()?next:'';
    byId('measure').disabled=elevationView();
    if (elevationView()) clearMeasurement();
    hint();
    queue();
  }
  function hint() {
    byId('hint').textContent = elevationView()?'Elevation · Turn on axes and fit to include ground':
      measuring?'Click two points on the floor plane · Esc to clear':
      preset==='iso'?'Drag to orbit · Right drag to pan · Scroll to zoom':
      'Drag to pan · Scroll to zoom · Iso to orbit';
  }
  function presetView(id) {
    byId('projection').value='Orthographic';
    setCamera(id);
  }
  byId('projection').onchange = ()=>setCamera(preset,true);
  byId('top').onclick = ()=>presetView('top');
  byId('iso').onclick = ()=>presetView('iso');
  byId('elevation').onchange = e=>presetView(e.target.value || 'top');
  byId('fit').onclick = fitView;
  byId('reset').onclick = ()=>presetView('top');
  source.onchange = () => {
    const refit = full;
    full=false; updatePaper(); reveal('blueprint');
    if (refit) fitView();
  };
  byId('sheet').onclick = () => { full=!full; updatePaper(); reveal('blueprint'); fitView(); };
  new ResizeObserver(()=>{
    renderer.setSize(view.clientWidth,view.clientHeight);
    if (camera) { resizeCamera(viewSpan()); queue(); }
  }).observe(view);
  // All guide strokes are projected from the same plane as the paper. SVG keeps
  // their line weights legible when the user zooms into a few millimetres.
  const screen = (p,h=z) => {
    const q = world(p,h).project(camera);
    return [(q.x+1)*view.clientWidth/2,(1-q.y)*view.clientHeight/2,q.z];
  };
  const coord = p => fixed(p[0],2)+','+fixed(p[1],2);
  function path(points, color, width=1, close=false, fill='none') {
    if (points.some(p=>p[2]>1 || p[2]<-1)) return '';
    return '<path d="M'+points.map(coord).join('L')+(close?'Z':'')+'" stroke="'+color+
      '" stroke-width="'+width+'" stroke-linejoin="round" fill="'+fill+'" fill-opacity=".16"/>';
  }
  const dot = (p,r,color) => '<circle cx="'+p[0]+'" cy="'+p[1]+'" r="'+r+'" stroke="white" stroke-width="1.5" fill="'+color+'"/>';
  const label = (p,text,dx=7,dy=-6) => '<text x="'+(p[0]+dx)+'" y="'+(p[1]+dy)+'">'+text+'</text>';
  let hits = [];
  function draw() {
    renderPending=false;
    paper.visible=byId('blueprint').checked;
    paper.material.uniforms.opacity.value=byId('paper-alpha').value/100;
    slabMesh.visible=slabVisible() && !wire();
    slabMesh.material.opacity=byId('model-alpha').value/100;
    wallMesh.visible=wallsVisible() && !wire();
    wallMesh.material.opacity=byId('wall-alpha').value/100;
    for (const fitting of fittingParts) fitting.mesh.visible=fittingVisible(fitting) && !wire();
    const partitionAlpha=byId('interior-alpha').value/100;
    const derivedAlpha=byId('derived-alpha').value/100;
    for (const mesh of partitions) {
      mesh.visible=interiorVisible() && !wire();
      mesh.material.opacity=partitionAlpha;
    }
    for (const mesh of supplements) {
      mesh.visible=derivedVisible() && !wire();
      mesh.material.opacity=derivedAlpha;
    }
    // OrbitControls clamps the pole. Snap the locked plan camera to exactly
    // vertical so perspective and orthographic use the same rear-up basis.
    if (preset==='top') {
      camera.position.x=controls.target.x; camera.position.z=controls.target.z;
      camera.rotation.set(-Math.PI/2,0,0);
    }
    camera.updateMatrixWorld();
    renderer.render(scene,camera);
    let markup='';
    const displayed=activeWalls();
    // SVG keeps edge widths constant on high-DPI screens. Show every edge in
    // wireframe and only the top perimeter on the plan overlay.
    if (slabVisible() && (wire() || preset==='top' || selected===slab)) {
      const displayedSlab=activeSlab();
      const points=displayedSlab.vertices_m.map(([x,y,h])=>screen([x,y],h));
      const light=paper.visible && paper.material.uniforms.opacity.value>.5 && !elevationView();
      const color=selected===slab?'#ed7400':light?'#00675f':'#81ede3';
      const alpha=slabMesh.material.opacity;
      markup+='<g data-slab="true" opacity="'+(wire()?alpha:Math.min(1,alpha*2.5))+'">';
      for (const [a,b] of displayedSlab.edges) {
        if (wire() || [a,b].every(i=>displayedSlab.vertices_m[i][2]===slab.top_m)) markup+=path([points[a],points[b]],color,2);
      }
      markup+='</g>';
    }
    if (wallsVisible() && (wire() || preset==='top' || selected===exterior)) {
      const points=displayed.exterior[0].vertices_m.map(([x,y,h])=>screen([x,y],h));
      const color=selected===exterior?'#ea3a00':paper.visible && preset==='top'?'#874600':'#ffdb94';
      markup+='<g opacity="'+wallMesh.material.opacity+'">';
      for (const [a,b] of displayed.exterior[0].edges) {
        if (wire() || (displayed.exterior[0].vertices_m[a][2]===exterior.top_m &&
                      displayed.exterior[0].vertices_m[b][2]===exterior.top_m))
          markup+=path([points[a],points[b]],color,1.7);
      }
      markup+='</g>';
    }
    if (interiorVisible()) {
      markup+='<g opacity="'+partitionAlpha+'">';
      if (wire() || preset==='top') for (const s of displayed.authored) {
        const pts=s.vertices_m.map(([x,y,h])=>screen([x,y],h));
        for (const [a,b] of s.edges)
          if (wire() || (s.vertices_m[a][2]===interior.top_m && s.vertices_m[b][2]===interior.top_m))
            markup+=path([pts[a],pts[b]],paper.visible && preset==='top'?'#005554':'#86fff2',1.6);
      }
      for (const id of finding?.ids || [selected?.id]) {
        const ring=interior.footprints_m[id];
        if (!ring) continue;
        const upper=ring.map(p=>screen(p,interior.top_m));
        markup+=path(upper,'#e34d00',2.5,true,'#ffb000');
        if (preset!=='top') ring.forEach((p,i)=>{markup+=path([screen(p),upper[i]],'#e34d00',2);});
      }
      markup+='</g>';
    }
    if (derivedVisible()) {
      markup+='<g opacity="'+derivedAlpha+'">';
      if (wire() || preset==='top') for (const solid of displayed.drawing) {
        const points=solid.vertices_m.map(([x,y,h])=>screen([x,y],h));
        for (const [a,b] of solid.edges) {
          if (wire() || (solid.vertices_m[a][2]===interior.top_m && solid.vertices_m[b][2]===interior.top_m)) {
            const color=paper.visible && preset==='top'?'#263d86':'#bccbff';
            markup+=path([points[a],points[b]],color,1.6);
          }
        }
      }
      for (const rings of drawing.footprints_m[selected?.id] || []) {
        for (const ring of rings) {
          markup+=path(ring.map(p=>screen(p,interior.top_m)),'#ff5e19',2.5,true);
        }
      }
      markup+='</g>';
    }
    const screenXY = p=>screen(p);
    const grid = byId('grid').checked;
    const axes = byId('axes').checked;
    const box = new THREE.Box2().setFromPoints(clip.map(p=>new THREE.Vector2(...p)));
    const {min,max} = box;
    if (elevationView()) {
      const across = ['Front','Rear'].includes(preset);
      const axis = n=>across?[n,0]:[0,n];
      const a = across?min.x:min.y, b = across?max.x:max.y;
      const row = h=>[screen(axis(a),h),screen(axis(b),h)];
      if (grid) for(let h=Math.floor(Math.min(0,z));h<=Math.max(0,z);h++)
        markup+=path(row(h),'#8197ac',.6);
      if (axes || grid) {
        markup+=path(row(0),'#a9c6d9',2)+label(screen(axis((a+b)/2),0),'Ground · 0 m');
        markup+=path([screen([0,0],0),screen([0,0])],'#86dfcf',2);
      }
      if (wallsVisible() || interiorVisible() || derivedVisible()) {
        const mid=axis(across?slab.width_m/2:(slab.front_m+slab.rear_m)/2);
        markup+=label(screen(mid,exterior.top_m),'Wall top · '+fixed(exterior.top_m,4)+' m',-58,-9);
      }
      if (paper.visible && paper.material.uniforms.opacity.value>0 && !slabVisible() && !wallsVisible() && !interiorVisible() && !derivedVisible())
        markup+='<g opacity="'+paper.material.uniforms.opacity.value+'">'+path(row(z),'#fff',2)+
          label(screen(axis((a+b)/2)),data.floor_id+' · '+fixed(z,4)+' m')+'</g>';
      if (slabVisible()) {
        const mid=axis(across?slab.width_m/2:(slab.front_m+slab.rear_m)/2);
        markup+=label(screen(mid,slab.top_m),'Slab top · '+fixed(slab.top_m,4)+' m',-58,-9)+
          label(screen(mid,slab.bottom_m),'Underside · '+fixed(slab.bottom_m,4)+' m',-64,19);
        if (axes) markup+=label(screen(mid,elevation.z_m),'Finish · '+fixed(elevation.z_m,4)+' m',-52,-27);
      }
    } else {
      if (grid) {
        markup+='<g opacity=".45">';
        for(let x=Math.ceil(min.x);x<=max.x;x++)
          markup+=path([[x,min.y],[x,max.y]].map(screenXY),'#55738c',x%5? .8:1.6);
        for(let y=Math.ceil(min.y);y<=max.y;y++)
          markup+=path([[min.x,y],[max.x,y]].map(screenXY),'#55738c',y%5? .8:1.6);
        markup+='</g>';
      }
      if (axes) {
        const o = screen([0,0]), x = screen([Math.min(5,max.x),0]), y = screen([0,Math.min(5,max.y)]);
        markup+=path([o,x],'#e34226',2.5)+path([o,y],'#009771',2.5)+dot(o,4,'#1b4056')+
          label(x,'+X across')+label(y,'+Y rear')+label(o,'0, 0',7,15);
      }
    }
    hits=[];
    let highlight='';
    if (byId('traces').checked && +byId('trace-alpha').value) {
      markup+='<g opacity="'+byId('trace-alpha').value/100+'">';
      for (const item of records) {
        if (!byId(item.layer).checked) continue;
        const color=layers[item.layer][3];
        for (const pixels of item.paths) {
          const pts=pixels.map(p=>screen(xy(p)));
          if (pts.some(p=>Math.abs(p[2])>1)) continue;
          const closed=pts.length>2;
          const active=item===selected;
          hits.push({item,pts,closed});
          if (item.layer==='cameras') {
            const rad=item.heading*Math.PI/180;
            const [x,y]=pixels[0], p=pts[0];
            const q=screen(xy([x+Math.sin(rad),y-Math.cos(rad)]));
            const k=17/Math.max(.001,gap(p,q));
            const end=[p[0]+(q[0]-p[0])*k,p[1]+(q[1]-p[1])*k];
            markup+=path([p,end],color,2)+dot(p,3.4,color);
            if (active) highlight+=dot(p,7,'#ffb400');
          } else {
            const fill = item.layer==='walls' || item.layer==='objects';
            markup+=path(pts,color,closed?1.65:3,closed,fill?color:'none');
            if (active) highlight+=path(pts,'#152e48',5,closed)+path(pts,'#ffb400',3,closed,'#ffb400');
          }
        }
      }
      markup+=highlight+'</g>';
    }
    if (!elevationView() && measure.length) {
      const pts=measure.map(screenXY);
      if (pts.length===2) markup+=path(pts,'#162338',5)+path(pts,'#ffd540',2.5);
      if (!checking) for (const p of pts) markup+=dot(p,5,'#132636');
      if (pts.length===2) markup+=label(screen(measure[0].map((n,i)=>(n+measure[1][i])/2)),fixed(gap(...measure))+' m');
    }
    if (!elevationView() && byId('checks').checked) {
      registration.checks.forEach((c,i)=>{
        const p=screen(xy(c.px)), q=screen(xy(c.mapped_px));
        markup+=path([p,q],'#142c41',2)+dot(q,5,'#ee6f23')+dot(p,3,'#034d85')+label(p,i+1);
      });
    }
    if (finding && !elevationView() && drawingActive()) {
      const pts=finding.points_m.map(screenXY);
      if (pts.length>1) markup+=path(pts,'white',6)+path(pts,'#bb2251',3);
      for (const p of pts) markup+=dot(p,4,'#bb2251');
    }
    if (wire()) for (const fitting of fittingParts) {
      if (!fittingVisible(fitting)) continue;
      const color=fitting.item.kind==='door'?'#edb575':'#8ddbea';
      const points=fitting.part.vertices_m.map(([x,y,h])=>screen([x,y],h));
      for (const [a,b] of fitting.part.edges) markup+=path([points[a],points[b]],color,1);
    }
    if (drawingActive()) for (const item of openings.records) {
      const guide=item.kind==='door'?'doorVoids':'windowVoids';
      if (!byId(guide).checked || (item.status!=='cut' && item!==opening)) continue;
      const color=item===opening?'#f64c36':item.kind==='door'?'#ff9138':'#9e39c6';
      if (item.status==='cut' && preset!=='top') {
        const lower=item.void_m.map(p=>screen(p,item.bottom_m));
        const upper=item.void_m.map(p=>screen(p,item.top_m));
        markup+=path(lower,color,2,true)+path(upper,color,2,true);
        for (let i=0;i<lower.length;i++) markup+=path([lower[i],upper[i]],color,2);
      } else {
        const points=(item.span_m || item.points_m).map(screenXY);
        markup+=path(points,'white',5)+path(points,color,3);
      }
    }
    if (drawingActive() && circulationFeature && !elevationView()) {
      markup+='<g data-circulation="true">';
      for (const guide of shownCirculationGuides()) {
        const color=circulationColors[guide.role];
        const points=guide.xy_m.map(p=>screen(p,slab.top_m));
        if (circulationFeature.slab_overlap_m3 && guide.role==='sheet' && preset==='iso') {
          const base=guide.xy_m.map(p=>screen(p,slab.bottom_m));
          markup+=path(base,color,1.5,true);
          points.forEach((p,i)=>{markup+=path([base[i],p],color,1.5);});
        }
        markup+=path(points,'white',5,guide.closed)+path(points,color,2.5,guide.closed,
          ['sheet','clash'].includes(guide.role) && guide.closed?color:'none');
      }
      markup+='</g>';
    }
    lines.innerHTML=markup;
    document.body.dataset.ready='true';
  }

  const ray = new THREE.Raycaster();
  const plane = new THREE.Plane(new THREE.Vector3(0,1,0),-z);
  function locate(event) {
    if (elevationView()) return;
    const rect=canvas.getBoundingClientRect();
    const p=[event.clientX-rect.left,event.clientY-rect.top];
    ray.setFromCamera(new THREE.Vector2(2*p[0]/rect.width-1,1-2*p[1]/rect.height),camera);
    const hit=ray.ray.intersectPlane(plane,new THREE.Vector3());
    if (hit) return {xy:[hit.x,-hit.z],screen:p};
  }
  canvas.addEventListener('pointermove',e=>{
    const hit=locate(e);
    if (!hit) { byId('position').textContent='Edge-on view'; return; }
    const [u,v]=trace(hit.xy);
    byId('position').textContent='X '+fixed(hit.xy[0])+'   Y '+fixed(hit.xy[1])+' m   ·   '+fixed(u,1)+', '+fixed(v,1)+' px';
  });
  function distance(p,a,b) {
    const dx=b[0]-a[0],dy=b[1]-a[1];
    const t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy||1)));
    return gap(p,[a[0]+t*dx,a[1]+t*dy]);
  }
  function pick(p) {
    let min=8, result;
    for (const {item,pts,closed} of hits) {
      for (let i=0;i<pts.length;i++) {
        const d=distance(p,pts[i],pts[i+1] || pts[closed?0:i]);
        if (d<=min) { min=d; result=item; }
      }
    }
    return result;
  }
  let start;
  canvas.addEventListener('pointerdown',e=>{ start=[e.clientX,e.clientY]; });
  canvas.addEventListener('pointerup',e=>{
    if (e.button!==0 || !start || gap(start,[e.clientX,e.clientY])>4) return;
    const hit=locate(e);
    if (!hit) return;
    if (!measuring) {
      const traceItem=pick(hit.screen);
      if (traceItem) return select(traceItem);
      const solids = [...(wallsVisible()?[wallMesh]:[]),...(interiorVisible()?partitions:[]),
                      ...(derivedVisible()?supplements:[]),...fittingParts.filter(fittingVisible).map(f=>f.mesh)];
      const nearest=ray.intersectObjects(solids)[0];
      if (nearest?.object===wallMesh) return select(exterior);
      if (nearest) {
        const fitting=fittingParts.find(f=>f.mesh===nearest.object);
        if (fitting) {
          chooseOpening(openings.records.find(item=>item.id===fitting.item.id),false);
          return;
        }
        const p=[nearest.point.x,-nearest.point.z];
        const authoredIndex=partitions.indexOf(nearest.object);
        const id=authoredIndex>=0
          ? interior.solids[authoredIndex].ids.find(key=>inRing(p,interior.footprints_m[key]))
          : drawing.solids[supplements.indexOf(nearest.object)].ids.find(key=>
            drawing.footprints_m[key].some(([outer,...holes])=>inRing(p,outer) &&
              !holes.some(hole=>inRing(p,hole))));
        if(id) return select(sources.get(id));
      }
      const onSlab=slabVisible() && ray.intersectObject(slabMesh).length;
      return select(onSlab?slab:undefined);
    }
    if (measure.length===2) measure=[];
    measure.push(hit.xy);
    displayMeasure();
  });
  function displayMeasure(prefix='') {
    byId('measurement').hidden=!(measure.length || measuring);
    byId('measurement').querySelector('span').textContent=prefix+(measure.length===2?
      fixed(gap(...measure))+' m':measure.length?'Choose end point':'Choose start point');
    byId('measure').setAttribute('aria-pressed',String(measuring));
    canvas.style.cursor=measuring?'crosshair':'grab';
    hint(); queue();
  }
  function inRing(p,ring) {
    let inside=false;
    for (let i=0;i<ring.length;i++) {
      const a=ring[i], b=ring[(i+1)%ring.length];
      if (distance(p,a,b)<1e-5) return true;
      if ((a[1]>p[1])!==(b[1]>p[1]) && p[0]<a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1])) inside=!inside;
    }
    return inside;
  }
  function clearMeasurement() {
    measure=[]; measuring=false; checking=false; displayMeasure();
  }
  byId('measure').onclick=()=>{
    if (measuring) return clearMeasurement();
    measure=[]; measuring=true; checking=false; displayMeasure();
  };
  byId('clear').onclick=clearMeasurement;
  document.addEventListener('keydown',e=>{if(e.key==='Escape'){clearMeasurement(); select();}});
  function focus(p,span) {
    presetView('top');
    resizeCamera(span);
    controls.target.copy(world(p));
    camera.position.copy(controls.target).y+=60;
    controls.update(); queue();
  }
  function select(item) {
    clearFinding();
    selected=item; selector.value=item===slab?'':item?.id || '';
    byId('selection').hidden=!item;
    queue();
    if (!item) return;
    const panel=byId('properties');
    if (item.layer==='derived') {
      if (drawingActive() && !byId('derived').checked) reveal('derived');
      properties(panel,[
        ['ID',item.id],['Wall',item.label],['Source',data.sheet+' · '+item.page_id],
        ...(item.owner_review?[['Owner review',item.owner_review]]:[]),
        ...(item.holes_sheet_px?.length?[['Flue openings',item.holes_sheet_px.length]]:[]),
        ['Geometry','Drawing-derived · provisional'],
        ['Footprint after clipping',fixed(item.area_m2)+' m²'],
        ['Base / top Z',fixed(interior.bottom_m,4)+' / '+fixed(interior.top_m,4)+' m']
      ]);
      const more=document.createElement('details');
      more.innerHTML='<summary>A-106 outline · sheet px</summary><pre></pre>';
      more.lastChild.textContent=JSON.stringify(item.holes_sheet_px?[item.sheet_px,...item.holes_sheet_px]:item.sheet_px);
      panel.append(more);
      byId('selection').parentElement.scrollTop=0;
      return;
    }
    if (item===exterior) {
      properties(panel,[
        ['ID',item.id],['Source',item.floor_id+' · '+item.source.page_id],
        ['Type',wallState.value==='cut'?'Exterior with openings':'Uncut exterior'],['Material',item.material],['Confidence',item.confidence],
        ['Base Z',fixed(item.bottom_m,4)+' m'],['Top Z',fixed(item.top_m,4)+' m'],
        ['Footprint',fixed(item.area_m2)+' m²'],['Volume',fixed(activeWalls().exterior[0].volume_m3)+' m³']
      ]);
      const more=document.createElement('details');
      more.innerHTML='<summary>Sheet samples · px</summary><pre></pre>';
      more.lastChild.textContent=JSON.stringify(item.source,null,2);
      panel.append(more);
      byId('selection').parentElement.scrollTop=0;
      return;
    }
    if (item===slab) {
      const displayedSlab=activeSlab();
      properties(panel,[
        ['ID',slab.id],['Source',slab.floor_id+' · '+slab.source_page],
        ['Type','Structural slab'],['Material',slab.material],
        ['Shape',displayedSlab===slab?slab.footprint_status+' rectangle':'Rectangle with stair and shaft openings'],['Rotation','0° · building axes'],
        ['Front left XY','0, '+fixed(slab.front_m,4)+' m'],['Rear right XY',fixed(slab.width_m,4)+', '+fixed(slab.rear_m,4)+' m'],
        ['Top Z',fixed(slab.top_m,4)+' m'],['Bottom Z',fixed(slab.bottom_m,4)+' m'],
        ['Area',fixed(displayedSlab.area_m2)+' m²'],['Volume',fixed(displayedSlab.volume_m3)+' m³']
      ]);
      byId('selection').parentElement.scrollTop=0;
      return;
    }
    if (item.layer!=='walls' || !interiorVisible()) reveal(item.layer);
    const points=item.paths.flat().map(xy);
    const [x,y]=points[0];
    const rows=[['Source',data.floor_id+' · '+item.kind],['ID',item.id]];
    if (item.object_id) rows.push(['Object',item.object_id]);
    if (item.layer==='walls' && drawingActive()) {
      rows.push(['Solid',interior.footprints_m[item.id]?'Authored wall':'Withheld'],
        ['Base / top Z',fixed(interior.bottom_m,4)+' / '+fixed(interior.top_m,4)+' m'],
        ['Material','Neutral · interior']);
      const adjacent=(interior.merged_overlaps || []).filter(pair=>pair.includes(item.id))
        .map(pair=>sources.get(pair.find(id=>id!==item.id)).label);
      if (adjacent.length) rows.push(['Overlap merged with',adjacent.join(', ')]);
    }
    rows.push(['Label',item.label],['Confidence',item.confidence],['First XY',fixed(x)+', '+fixed(y)+' m']);
    if (points.length>1) {
      const [a,b]=points;
      rows.push(['First edge',fixed(gap(a,b))+' m'],['Angle from +X',fixed(Math.atan2(b[1]-y,b[0]-x)*180/Math.PI,2)+'°']);
      if (points.length===4) rows.push(['Next edge',fixed(gap(b,points[2]))+' m']);
    } else rows.push(['Trace heading',item.heading+'°']);
    if (item.revision) rows.push(['Revision',item.revision]);
    rows.push(['Linked evidence',item.evidence.join(', ') || 'None recorded here']);
    properties(panel,rows);
    const more=document.createElement('details');
    more.innerHTML='<summary>Source vertices · px</summary><pre></pre>';
    more.lastChild.textContent=JSON.stringify(item.paths);
    panel.append(more);
    byId('selection').parentElement.scrollTop=0;
  }
  selector.onchange=()=>{
    const item=sources.get(selector.value);
    select(item);
    if (drawingActive() && item?.layer==='derived') {
      const points=drawing.footprints_m[item.id].flat(2);
      if (points.length) {
        const box=new THREE.Box2().setFromPoints(points.map(p=>new THREE.Vector2(...p)));
        const size=box.getSize(new THREE.Vector2());
        focus(box.getCenter(new THREE.Vector2()).toArray(),Math.max(2,size.x/aspect()*1.45,size.y*1.45));
      }
    }
  };
  byId('dismiss').onclick=()=>select();
  function describe() {
    const [sx,sy]=frame.centre_m_per_px.map(n=>fixed(n*1000,4));
    properties(byId('metrics'),[
      ['Centre X / Y',sx+' / '+sy+' mm/px'],
      ['X rotation',fixed(frame.axis_rotation_deg)+'°'],
      ['Max sampled skew',fixed(frame.max_skew_deg)+'°'],
      ['Axes','+X across · +Y rear · +Z up'],
      ['Floor finish','+'+fixed(elevation.z_m,4)+' m']
    ]);
    byId('datum').textContent='XY zero at the front-left building line. Z zero at ground finish. '+
      elevation.source+' minus '+elevation.ground+' ('+elevation.inches+' − '+elevation.datum_inches+' in).';
    const table=byId('distances');
    table.replaceChildren();
    for (const row of frame.distances) {
      const tr=table.insertRow();
      const button=document.createElement('button');
      button.textContent=row.label;
      button.onclick=()=>{
        source.value='sheet';
        full=true; updatePaper(); reveal('blueprint');
        measuring=false; checking=false;
        measure=row.ends;
        const [a,b]=measure;
        const span=Math.max(Math.abs(a[0]-b[0])/aspect(),Math.abs(a[1]-b[1]));
        focus([(a[0]+b[0])/2,(a[1]+b[1])/2],Math.max(5,span*1.28));
        displayMeasure(row.label+' · ');
      };
      tr.insertCell().append(button);
      for (const n of [row.reference_m,row.printed_m,row.measured_m]) tr.insertCell().textContent=n==null?'—':fixed(n);
    }
    const shared=data.frames.shared.distances[2];
    byId('warning').textContent='The shared grid measures '+fixed(shared.measured_m)+' m along the '+
      fixed(shared.printed_m,4)+' m printed chain. The slab uses the printed dimensions.';
    byId('position').textContent='Move over the plan for coordinates';
  }
  function changeFrame() {
    frame=data.frames[byId('frame').value];
    const active=drawingActive();
    byId('slab-info').hidden=!active;
    byId('wall-info').hidden=!active;
    byId('interior-review').hidden=!active;
    byId('opening-review').hidden=!active;
    byId('circulation-review').hidden=!active || !circulation;
    byId('slab-state-label').hidden=!active || !cutSlab;
    wallState.disabled=!active;
    refreshFittingControls();
    if (!active) chooseOpening();
    byId('model-note').hidden=active;
    for (const el of document.querySelectorAll('#model input, #model button, #envelope input, #envelope button, #partitions input, #partitions button, #drawing-walls input, #drawing-walls button, #derived-alpha, #interior-alpha, #style button, #model-alpha, #wall-alpha'))
      el.disabled=!active;
    // In the drawing frame, paper and traces are projected to the slab top.
    // Render the paper first without depth writes to avoid parallax and Z-fighting.
    z=active?slab.top_m:elevation.z_m;
    plane.constant=-z;
    byId('height').textContent=(active?'Slab top':'Finish')+' Z +'+fixed(z,4)+' m';
    clearMeasurement();
    updatePaper(); describe(); select();
    presetView('top');
  }
  byId('frame').onchange=changeFrame;
  if (circulation) {
    byId('stage-title').textContent='Stage 6 / Circulation and penetrations';
    const choice=byId('circulation-choice');
    choice.add(new Option('Choose a feature…',''));
    for (const feature of circulation.features) choice.add(new Option(feature.label,feature.id));
    const legend=byId('circulation-legend');
    function describeGuides() {
      legend.replaceChildren();
      for (const [name,role] of new Map(shownCirculationGuides().map(g=>[g.label,g.role]))) {
        const item=document.createElement('li');
        const chip=document.createElement('i');
        chip.style.background=circulationColors[role];
        item.append(chip,name);
        legend.append(item);
      }
      queue();
    }
    function focusCirculation() {
      const points=shownCirculationGuides().flatMap(g=>g.xy_m.map(p=>new THREE.Vector2(...p)));
      const box=new THREE.Box2().setFromPoints(points);
      const size=box.getSize(new THREE.Vector2());
      focus(box.getCenter(new THREE.Vector2()).toArray(),Math.max(2.5,size.x/aspect()*1.4,size.y*1.4));
    }
    byId('circulation-compare').onchange=()=>{
      describeGuides();
      focusCirculation();
    };
    choice.onchange=()=>{
      circulationFeature=circulation.features.find(f=>f.id===choice.value);
      byId('circulation-detail').hidden=!circulationFeature;
      describeGuides();
      if (!circulationFeature) return;
      const feature=circulationFeature;
      const rows=[['Status',feature.status],['Source',feature.owner_review || circulation.sheet+' · '+circulation.page_id]];
      const fitted=!!feature.fit_wall_ids;
      const metrics=[[fitted?'Opening area':'Footprint','area_m2','m²'],['Span','span_m','m'],['Wall overlap','wall_overlap_m2','m²'],
        ['Wall overlap','wall_overlap_m','m'],
        ...(!fitted?[['Slab overlap','slab_overlap_m2','m²']]:[]),
        [fitted?'Opening volume':'Slab volume in outline','slab_overlap_m3','m³'],
        ['Area removed from sample','original_wall_overlap_m2','m²'],['Beyond F5 trace','outside_trace_m2','m²'],
        ['Study beyond sample','study_outside_sample_m2','m²'],['Offset from Door 03','passage_offset_m','m']];
      for (const [name,key,unit] of metrics) if (feature[key]!=null) rows.push([name,fixed(feature[key])+' '+unit]);
      if (feature.flue_count) rows.push(['Flues',feature.flue_count]);
      for (const adjacent of feature.adjacent || []) {
        const floor=adjacent.floor==='floor4'?'F4':'F6';
        rows.push([floor+' trace offset',fixed(adjacent.centroid_offset_m)+' m']);
      }
      properties(byId('circulation-values'),rows);
      byId('circulation-note').textContent=feature.note;
      byId('circulation-compare-label').hidden=!feature.guides.some(g=>!['sheet','clash'].includes(g.role));
      focusCirculation();
    };
    properties(byId('circulation-rises'),circulation.connections.map(c=>[
      (c.lower==='floor4'?'F4 → F5':'F5 → F6'),
      fixed(c.rise_m)+' m · '+c.risers.join(' + ')+' risers at '+fixed(c.riser_m*1000,1)+' mm estimated'
    ]));
  }
  const openingChoice=byId('opening-choice');
  const openingCounts=Object.fromEntries(['cut','existing_gap','unresolved'].map(status=>
    [status,openings.records.filter(item=>item.status===status).length]));
  properties(byId('opening-summary'),[
    ['Door / window models',fittings.items.filter(item=>item.kind==='door').length+' / '+
                         fittings.items.filter(item=>item.kind==='window').length],
    ['Modeled openings',openingCounts.cut],
    ['Open passages',openings.records.filter(item=>item.status==='passage').length],
    ['Unresolved marks',openingCounts.unresolved]
  ]);
  const statusText={cut:'Cut · provisional dimensions',existing_gap:'Gap in uncut plan',
                    unresolved:'Unresolved',passage:'Open passage',shared:'Companion mark'};
  openingChoice.add(new Option('Inspect a door or window…',''));
  for (const item of openings.records) openingChoice.add(new Option(item.label+' · '+
    (item.reviewed_gap && item.status==='cut'?'Reviewed doorway':statusText[item.status]),item.id));
  openingChoice.onchange=()=>chooseOpening(openings.records.find(item=>item.id===openingChoice.value));
  function refreshFittingControls() {
    const enabled=drawingActive() && wallState.value==='cut';
    for (const el of byId('fitting-layers').querySelectorAll('input,button')) el.disabled=!enabled;
    const door=models.get(opening?.id)?.kind==='door';
    byId('door-pose-label').hidden=!door;
    pose.disabled=!enabled;
    pose.value=fittingPose(opening?.id);
  }
  pose.onchange=()=>{
    if (!opening || models.get(opening.id)?.kind!=='door') return;
    poses.set(opening.id,pose.value);
    if (!byId('doors').checked) reveal('doors');
    queue();
  };
  function chooseOpening(item,zoom=true) {
    opening=item;
    openingChoice.value=item?.id || '';
    byId('opening-detail').hidden=!item;
    refreshFittingControls();
    queue();
    if (!item) return;
    select();
    const rows=[['ID',item.id],['Status',item.reviewed_gap && item.status==='cut'?
      'Reviewed · provisional dimensions':statusText[item.status]]];
    if (item.host_id) rows.push(['Host',sources.get(item.host_id)?.label || item.host_id]);
    if (item.status==='cut') {
      reveal({exterior:'exterior',drawing:'derived',authored:'interior'}[item.host_layer]);
      rows.push(['Width',fixed(item.width_m)+' m · A-106']);
      if (item.mark_width_m!=null) rows.push(['Saved mark width',fixed(item.mark_width_m)+' m']);
      rows.push(['Sill / head above finish',fixed(item.sill_m,2)+' / '+fixed(item.head_m,2)+' m']);
    }
    const model=models.get(item.id);
    let note=item.note;
    if (model) {
      rows.push(['Fitting',model.kind==='door'?'Provisional door':'Provisional fixed glazing'],
        ['Frame W × H × D',[model.frame_width_m,model.frame_height_m,model.frame_depth_m].map(n=>fixed(n)).join(' × ')+' m']);
      if (model.kind==='door') {
        const hinge=model.leaf_count===2?'A and B':model.hinge_side==='left'?'A':'B';
        rows.push(['Leaf count / hinge',model.leaf_count+' / '+hinge],
                  [item.reviewed_gap?'Reviewed swing':'Saved swing',model.swing_side.toUpperCase()+' · '+model.open_angle_deg+'° preview']);
      }
    }
    const review=fittings.review.find(r=>r.id===item.id);
    if (review) note+=' '+review.note+'.';
    if (item.evidence.length) rows.push(['Linked evidence',item.evidence.join(', ')]);
    properties(byId('opening-values'),rows);
    byId('opening-note').textContent=note;
    byId('opening-focus').hidden=item.status!=='cut';
    if (zoom) {
      if (!model || !byId(fittingLayer(item.kind)).checked)
        reveal(item.kind==='door'?'doorVoids':'windowVoids');
      const [a,b]=item.span_m || item.points_m;
      focus([(a[0]+b[0])/2,(a[1]+b[1])/2],Math.max(2.1,gap(a,b)*1.7));
    }
  }
  byId('opening-focus').onclick=()=>{
    if (opening?.status!=='cut') return;
    const [a,b]=opening.span_m;
    const centre=[(a[0]+b[0])/2,(a[1]+b[1])/2];
    const dx=Math.abs(b[0]-a[0]),dy=Math.abs(b[1]-a[1]);
    let side=-1;
    if (opening.host_layer==='exterior' && centre[1]>(slab.front_m+slab.rear_m)/2) side=1;
    if (opening.host_id.endsWith('COURT-FRONT')) side=1;
    presetView('iso');
    const h=(opening.bottom_m+opening.top_m)/2;
    controls.target.copy(world(centre,h));
    const distanceToWall=.75;
    const eye=dx>dy?[centre[0]+.17,centre[1]+distanceToWall*side]:
                    [centre[0]+distanceToWall*side,centre[1]+.17];
    camera.position.copy(world(eye,h+.16));
    resizeCamera(Math.max(2.5,(opening.top_m-opening.bottom_m)*1.4));
    controls.update();
    queue();
  };
  const issue=byId('issue');
  const count=kind=>interior.issues.filter(f=>f.kind===kind).length;
  properties(byId('wall-summary'),[
    ['Authored walls',interior.source_count],
    ['A-106 runs',drawing.records.length],
    ['Possible gaps',count('gap')],
    ['Overlapping pairs merged',(interior.merged_overlaps || []).length],
    ['Uncovered runs',count('coverage')+' of '+interior.checks.checks.length+' checks']
  ]);
  const names=f=>f.ids.map(id=>sources.get(id).label).join(' + ');
  issue.add(new Option('Review findings ('+interior.issues.length+')',''));
  interior.issues.forEach((f,i)=>issue.add(new Option([names(f),f.message].filter(Boolean).join(' · '),i)));
  function clearFinding() {
    finding=null;
    issue.value='';
    byId('issue-note').textContent='Overlapping authored walls join in 3D. The saved traces remain editable. Review gaps and other findings here.';
    byId('issue-reset').hidden=true;
  }
  byId('issue-reset').onclick=()=>{select();presetView('top');};
  issue.onchange=()=>{
    const f=interior.issues[issue.value];
    if (!f) return byId('issue-reset').click();
    const index=issue.value;
    clearMeasurement();
    source.value='sheet'; full=false; updatePaper();
    reveal('blueprint'); reveal('interior');
    select(sources.get(f.ids[0]));
    finding=f; issue.value=index;
    byId('issue-note').textContent=[names(f),f.message,f.ids.join(' / ')].filter(Boolean).join(' · ');
    byId('issue-reset').hidden=false;
    if (f.points_m.length) {
      const box=new THREE.Box2().setFromPoints(f.points_m.map(p=>new THREE.Vector2(...p)));
      const size=box.getSize(new THREE.Vector2());
      focus(box.getCenter(new THREE.Vector2()).toArray(),Math.max(1.1,size.x/aspect()*1.5,size.y*1.5));
    } else presetView('top');
    queue();
  };
  const thickness=exterior.thickness_m;
  properties(byId('wall-values'),[
    ['Front / rear',fixed(thickness.front)+' / '+fixed(thickness.rear)+' m'],
    ['Left / right',fixed(thickness.left)+' / '+fixed(thickness.right)+' m'],
    ['Above finish',fixed(exterior.clear_height_m)+' m'],
    ['Wall top','+'+fixed(exterior.top_m,4)+' m']
  ]);
  properties(byId('slab-values'),[
    ['Width × depth',fixed(slab.width_m,4)+' × '+fixed(slab.depth_m,4)+' m'],
    ['Front offset',fixed(slab.front_m,4)+' m'],
    ['Rear offset',fixed(slab.rear_offset_m,4)+' m'],
    ['Slab top','+'+fixed(slab.top_m,4)+' m'],
    ['Thickness',fixed(slab.thickness_m)+' m · '+slab.thickness_status]
  ]);
  byId('slab-sources').textContent=slab.source_sheet+' dimension chain. '+slab.section+
    ' places the slab top '+fixed(slab.finish_offset_m*1000,1)+' mm below finish.';
  slab.corner_checks.forEach((check,i)=>{
    const button=document.createElement('button');
    button.textContent=check.label+' · '+fixed(check.error_m*1000,1)+' mm';
    button.onclick=()=>{
      source.value='sheet'; full=true; updatePaper(); reveal('blueprint'); reveal('slab');
      clearMeasurement();
      const corner=slab.vertices_m[i+4].slice(0,2);
      focus(corner,1.25);
      measure=[corner,check.xy_m];
      displayMeasure(check.label+' · '+fixed(check.error_m*1000,1)+' mm · ');
    };
    byId('corners').append(button);
  });
  const worst=Math.max(...registration.checks.map(c=>c.error_px));
  properties(byId('quality'),[
    ['Sheet → trace',registration.controls+' controls'],
    [registration.checks.length+' held out · RMS',fixed(registration.check_rms_px,2)+' px'],
    ['Largest offset',fixed(worst,2)+' px'],
    ['SVG → trace · RMS',fixed(registration.svg_check_rms_px,2)+' px']
  ]);
  for (const [i,c] of registration.checks.entries()) {
    const button=document.createElement('button');
    button.textContent=(i+1)+'  ·  '+c.px.join(', ')+' px   /   '+fixed(c.error_px,2)+' px error';
    button.onclick=()=>{
      clearMeasurement();
      reveal('checks');
      focus(xy(c.px),1.4);
      checking=true;
      measure=[xy(c.px),xy(c.mapped_px)];
      displayMeasure('Check '+(i+1)+' · '+fixed(c.error_px,2)+' px · ');
    };
    byId('check-list').append(button);
  }
  properties(byId('grid-values'),[
    ['Width',fixed(data.grid_m.width,4)+' m'],['Overall depth',fixed(data.grid_m.main_depth,4)+' m'],
    ['F5 depth',fixed(data.grid_m.floor_depth,4)+' m'],['Setback',fixed(data.grid_m.setback,4)+' m']
  ]);
  renderer.setSize(view.clientWidth,view.clientHeight);
  changeFrame();
  updateSlabGeometry();
  updateWallGeometry();
}

inspect(calibration).catch(error=>{
  byId('failure').hidden=false;
  byId('failure').textContent='Unable to load the calibration view. Check WebGL and rebuild the review. '+error;
  console.error(error);
});
