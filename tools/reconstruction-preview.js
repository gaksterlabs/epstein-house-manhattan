/* Read-only rendering; all state is local to this generated study. */
(() => {
  'use strict';
  const data = ROOM_STUDY, $ = s => document.querySelector(s), ft = 1 / .3048;
  const cameras = new Map(data.cameras.map(c => [c.id, c]));
  const features = new Map([...data.annotation_objects, ...data.objects, ...data.openings].map(o => [o.id, o]));
  (data.spaces||[]).forEach(s=>features.set(s.id,{id:s.id,label:s.room_label?`Room ${s.room_label}`:s.label,type:'space',room_label:s.room_label,confidence:'possible',revision:null,photo_ids:[],notes:`Saved physical region ${s.id}. Classification: ${s.classification}.`}));
  if(data.staircase)features.set(data.staircase.id,data.staircase);
  let selectedPhoto = null, activeViewPhoto = null, mode = 'room', view = 'overview', renderer, camera, controls, scene, root;
  let wallGroup, objectGroup, cameraGroup, openingGroup, stairGroup, upperGroup, hallGroup, labelGroup, dirty = true;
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
  if(data.staircase){
    palette.wood=new THREE.MeshPhongMaterial({color:new THREE.Color('#704425').convertSRGBToLinear(),shininess:30,specular:'#675039'});
    palette.iron=new THREE.MeshPhongMaterial({color:new THREE.Color('#343633').convertSRGBToLinear(),shininess:52,specular:'#888680'});
    palette.brass=new THREE.MeshPhongMaterial({color:new THREE.Color('#b79a59').convertSRGBToLinear(),shininess:65});
    palette.mural=material('#9daeb9');
    palette.limestone=material('#e0d8c5');palette.wall=material('#f0eee4');palette.seat=material('#e5decb');
    $('#entry-view').hidden=false;$('#landing-view').hidden=false;$('#upper-floor-control').hidden=false;
    setText('.subtitle','Entry hall and grand staircase · F1 to floor 2');
    setText('#stage-label b',data.room_id==='F1'?'Floor 1 · All rooms and shared spaces':`${data.title} · Grand staircase to floor 2`);
  }
  const furnishings=data.presentation?createRoomFurnishings(THREE,data,{mesh,palette,fixtureBox,material}):null;
  if(data.presentation?.subtitle)setText('.subtitle',data.presentation.subtitle+' · First floor');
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
    const custom=furnishings?.render(o);if(custom)return custom;
    const group = new THREE.Group(), bottom = o.bottom_m*ft, top = (o.bottom_m+o.height_m)*ft;
    const bounds = new THREE.Box2().setFromPoints(o.points_ft.map(p => new THREE.Vector2(...p)));
    const width = bounds.max.x-bounds.min.x, depth = bounds.max.y-bounds.min.y, cx=(bounds.min.x+bounds.max.x)/2, cy=-(bounds.min.y+bounds.max.y)/2;
    if (o.style === 'closet') {const hit=material('#ffffff',0);hit.depthWrite=false;group.add(mesh(o.polygons,bottom,top,hit));return group;} // Visible sides/front are generated hosts.
    if (o.style === 'toilet' || o.style === 'sink') { group.add(fixture(o)); return group; }
    const mat = palette[o.style] || (o.style === 'desk' ? palette.white : o.style === 'painting' ? palette.wood : o.style === 'mirror' ? palette.glass : palette.cabinet);
    if (o.style === 'octagon-table') {
      const oct={e:Array.from({length:8},(_,i)=>{const a=(i+.5)*Math.PI/4;return[cx+width/2*Math.cos(a),-cy+depth/2*Math.sin(a)];}),h:[]};
      group.add(mesh([oct],top-.06*ft,top,palette.wood));
      fixtureBox(group,cx,data.origin_z_ft+top/2,cy,.2*ft,top,.2*ft,palette.brass);
      for(let i=0;i<4;i++){const a=i*Math.PI/2;fixtureBox(group,cx+Math.cos(a)*width*.23,data.origin_z_ft+.06*ft,cy+Math.sin(a)*depth*.23,width*.35,.08*ft,.08*ft,palette.iron);}
    } else if (o.style === 'armchair') {
      const basis=new THREE.Matrix4(),p=o.points_ft,a=p[0],b=p[1],d=p[3],g=new THREE.Group();
      basis.set(b[0]-a[0],0,d[0]-a[0],a[0],0,ft,0,data.origin_z_ft,-(b[1]-a[1]),0,-(d[1]-a[1]),-a[1],0,0,0,1);g.applyMatrix4(basis);
      fixtureBox(g,.5,.34,.5,.94,.4,.94,palette.seat);fixtureBox(g,.5,.66,.12,1,.34,.24,palette.seat);
      for(const x of [.11,.89])fixtureBox(g,x,.57,.54,.22,.30,.84,palette.seat);
      group.add(g);
    } else if (o.style === 'lamp' || o.style === 'sculpture') {
      fixtureBox(group,cx,data.origin_z_ft+bottom+.03*ft,cy,width*.6,.06*ft,depth*.6,palette.brass);
      fixtureBox(group,cx,data.origin_z_ft+(bottom+top)/2,cy,.08*ft,top-bottom,.08*ft,palette.brass);
      const head=new THREE.Mesh(o.style==='lamp'?new THREE.CylinderGeometry(width*.27,width*.48,(top-bottom)*.4,20):new THREE.SphereGeometry(width*.4,16,12),palette.white);
      head.position.set(cx,data.origin_z_ft+top-(top-bottom)*.2,cy);group.add(head);
    } else if (o.style === 'round-table' || o.style === 'rug') {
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
  function tube(group,points,radius,mat){
    const path=new THREE.CatmullRomCurve3(points);
    const m=new THREE.Mesh(new THREE.TubeGeometry(path,Math.max(8,points.length*3),radius,6,false),mat);group.add(m);return m;
  }
  function buildStairs(){
    if(!data.staircase)return;
    const s=data.staircase;
    const faces=[0,1,2,0,2,3,4,6,5,4,7,6,0,4,5,0,5,1,1,5,6,1,6,2,2,6,7,2,7,3,3,7,4,3,4,0];
    s.steps.forEach(step=>{
      const vertices=step.vertices.map(p=>[p[0],data.origin_z_ft+p[2]*ft,-p[1]]);
      const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.Float32BufferAttribute(faces.flatMap(i=>vertices[i]),3));geometry.computeVertexNormals();
      stairGroup.add(new THREE.Mesh(geometry,palette.wood));
    });
    s.solids.forEach(o=>{const upper=o.label==='Floor 2 landing';(upper?upperGroup:stairGroup).add(mesh(o.polygons,o.bottom_m*ft,o.top_m*ft,palette[o.style]));});
    s.rails.forEach((rail,index)=>{
      const target=index===s.rails.length-1?upperGroup:stairGroup;
      const base=rail.map(p=>new THREE.Vector3(p[0],data.origin_z_ft+p[2]*ft,-p[1]));
      const hand=base.map(p=>p.clone().add(new THREE.Vector3(0,s.rail_height_m*ft,0)));
      tube(target,hand,.036*ft,palette.wood);
      tube(target,base.map(p=>p.clone().add(new THREE.Vector3(0,.10*ft,0))),.012*ft,palette.iron);
      for(let segment=0;segment<base.length-1;segment++){
        const a=base[segment],b=base[segment+1],delta=b.clone().sub(a),horizontal=new THREE.Vector3(delta.x,0,delta.z),length=horizontal.length();horizontal.normalize();
        const panels=Math.max(1,Math.round(length/(.28*ft)));
        for(let n=0;n<=panels;n++){
          const p=a.clone().lerp(b,n/panels),bottom=p.clone(),top=p.clone().add(new THREE.Vector3(0,s.rail_height_m*ft,0));
          tube(target,[bottom,top],.010*ft,palette.iron);
          if(n===panels)continue;
          const mid=a.clone().lerp(b,(n+.5)/panels),half=length/panels*.40;
          const local=(x,y)=>mid.clone().addScaledVector(horizontal,x).add(new THREE.Vector3(0,y*ft+x*delta.y/length,0));
          // Repeated lyre/diamond and paired scrolls, simplified from the photographs.
          tube(target,[local(0,.12),local(-half,.45),local(0,.81),local(half,.45),local(0,.12)],.008*ft,palette.iron);
          for(const y of [.24,.70]){
            const curl=Array.from({length:25},(_,i)=>{const t=i/24*Math.PI*3,r=(1-i/28)*.08*ft;return local(Math.cos(t)*r,y+Math.sin(t)*r/ft);});
            tube(target,curl,.008*ft,palette.iron);
          }
          const collar=new THREE.Mesh(new THREE.SphereGeometry(.021*ft,8,6),palette.brass);collar.position.copy(local(0,.47));target.add(collar);
        }
      }
    });
    selectTag(stairGroup,s.id);selectTag(upperGroup,s.id);
  }
  function buildHall(){
    if(!data.staircase)return;
    const [x0,y0,x1,y1]=data.hall_bounds_ft||data.bounds_ft;
    // Floor insets, sampled only inside the room polygon; no photo texture invented.
    for(let x=x0+1.2;x<x1-.8;x+=2.4)for(let y=y0+1.1;y<y1-.8;y+=2.4){
      const r=.19;hallGroup.add(mesh([{e:[[x-r,y],[x,y-r],[x+r,y],[x,y+r]],h:[]}],.003,.018,palette.iron));
    }
    // Fireplace at the middle of the east wall, visible in EFTA00000824.
    const cy=-(y0+y1)/2,fx=x1-.28*ft;
    fixtureBox(hallGroup,fx,data.origin_z_ft+.67*ft,cy,.12*ft,1.3*ft,1.26*ft,palette.iron);
    for(const side of [-1,1])fixtureBox(hallGroup,fx-.15*ft,data.origin_z_ft+.65*ft,cy+side*.81*ft,.34*ft,1.3*ft,.28*ft,palette.limestone);
    fixtureBox(hallGroup,fx-.15*ft,data.origin_z_ft+1.43*ft,cy,.42*ft,.22*ft,2.05*ft,palette.limestone);
    fixtureBox(hallGroup,fx-.10*ft,data.origin_z_ft+2.35*ft,cy,.10*ft,1.1*ft,.92*ft,palette.brass);
    // Skirting and upper mouldings. Full walls show the schematic blue mural fields.
    for(const x of [x0,x1])fixtureBox(hallGroup,x,data.origin_z_ft+.15*ft,cy,.075*ft,.30*ft,y1-y0,palette.limestone);
    const cap=$('#cutaway').checked?1.15:data.display_estimates.wall_height_m;
    if(cap>4.4){
      for(const x of [x0+.15*ft,x1-.15*ft]){
        fixtureBox(hallGroup,x,data.origin_z_ft+5.95*ft,cy,.035*ft,2.9*ft,y1-y0-.6*ft,palette.mural);
        for(const h of [4.45,7.45])fixtureBox(hallGroup,x,data.origin_z_ft+h*ft,cy,.08*ft,.05*ft,y1-y0,palette.brass);
      }
    }
    // Low library shelving at the mezzanine edge, schematic photo context.
    const h=data.staircase.rise_m,group=upperGroup,sz=(y1-y0)*.52;
    fixtureBox(group,x1-.22*ft,data.origin_z_ft+(h+.55)*ft,cy,.42*ft,1.1*ft,sz,palette.wood);
    for(let row=0;row<3;row++)for(let col=0;col<27;col++){
      const mat=[palette.cabinet,palette.iron,palette.seat,palette.brass][(col+row*3)%4];
      fixtureBox(group,x1-.45*ft,data.origin_z_ft+(h+.18+row*.32)*ft,cy-sz/2+(col+.5)*sz/27,.04*ft,.27*ft,sz/30,mat);
    }
    upperGroup.visible=$('#show-upper-floor').checked;
  }
  function buildGeometry() {
    if (!renderer) return;
    clear(wallGroup); clear(objectGroup); clear(openingGroup);clear(stairGroup);clear(upperGroup);clear(hallGroup);
    const cap = $('#cutaway').checked ? 1.15 : data.display_estimates.wall_height_m;
    data.walls.forEach(w=>{const top=Math.min(w.top_m,cap);if(top>w.bottom_m+.001)wallGroup.add(mesh(w.polygons,w.bottom_m*ft,top*ft,palette.wall));});
    data.objects.forEach(o=>{if(!o.major&&!$('#show-details').checked)return;const group=objectMesh(o);selectTag(group,o.id);objectGroup.add(group);});
    data.openings.forEach(o=>{
      const group=new THREE.Group();
      if(o.unresolved){
        const pts=o.points_ft.map(p=>new THREE.Vector3(p[0],data.origin_z_ft+.07,-p[1]));
        group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts),new THREE.LineBasicMaterial({color:'#d67b43'})));
      }else if(o.type==='door'){if(view!=='photo')group.add(mesh(o.leaves,0,Math.min(o.top_m,cap)*ft,palette.roomDoor||palette.wood));}
      else if(o.type==='window') {
        const [a,b]=o.points_ft,dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy),t=.025*ft,nx=-dy/length*t,ny=dx/length*t;
        const p={e:[[a[0]+nx,a[1]+ny],[b[0]+nx,b[1]+ny],[b[0]-nx,b[1]-ny],[a[0]-nx,a[1]-ny]],h:[]};
        const top=Math.min(o.top_m,cap);if(top>o.bottom_m)group.add(mesh([p],o.bottom_m*ft,top*ft,palette.glass));
      }
      selectTag(group,o.id);openingGroup.add(group);
    });
    cameraGroup.visible=$('#show-cameras').checked;
    labelGroup.visible=!!data.spaces&&view!=='photo'&&$('#show-room-labels').checked;
    buildStairs();buildHall();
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
    [wallGroup,objectGroup,openingGroup,stairGroup,upperGroup].filter(g=>g.visible).forEach(g=>{if(g.children.length)bounds.union(new THREE.Box3().setFromObject(g));});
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
    [wallGroup,objectGroup,openingGroup,stairGroup,upperGroup].filter(g=>g.visible).forEach(g=>g.traverse(o=>{if(!o.isMesh)return;const vertices=o.geometry.getAttribute('position');for(let i=0;i<vertices.count;i++)include(new THREE.Vector3().fromBufferAttribute(vertices,i).applyMatrix4(o.matrixWorld));}));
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
    setText('#view-name','Plan alignment');setText('#view-caption','Compare the original trace, existing model and new annotations. Agreement checks coordinate mapping; it does not verify a survey.');
  }
  function selectFeature(id){
    const o=features.get(id);if(!o)return;
    setText('#selection-name',named(o.label));setText('#selection-confidence',o.revision===null?'Evidence-based study · dimensions estimated':`${o.confidence} · saved r${o.revision}`);
    let description=o.type==='wall'?`Saved internal wall footprint · ${data.display_estimates.wall_height_m.toFixed(2)} m estimated display height.`:o.type==='door'||o.type==='window'?(o.unresolved||`Opening in ${String(o.host_id).replaceAll('-',' ')}. Span projected ${Math.round(o.offset_m*100)} cm to its wall.`):o.placement?`${o.placement} placement · ${o.height_m.toFixed(2)} m display height (estimated).`:'Saved footprint · no solid display role assigned.';
    if(o.trims_m?.some(v=>v))description+=` Clear span shortened by ${Math.round(o.trims_m.reduce((a,b)=>a+b,0)*100)} cm at the adjoining walls; saved marker retained.`;
    if(o.id==='GRAND-STAIR')description=`Three connected flights · ${o.rise_m.toFixed(2)} m rise to floor 2 · ${o.summary.risers_estimated} estimated risers. `;
    setText('#selection-description',description+(o.notes?' '+o.notes:''));$('#evidence-links').replaceChildren();
    if(!o.photo_ids.length){const span=document.createElement('span');span.className='small';span.textContent='No photograph linked to this annotation.';$('#evidence-links').append(span);}
    o.photo_ids.forEach(id=>{const b=document.createElement('button');b.textContent=id;b.addEventListener('click',()=>selectPhoto(id));$('#evidence-links').append(b);});
    if(o.type==='space'&&o.room_label){const target=data.floor_navigation?.find(n=>n.id===`F1-${o.room_label}`);if(target){const a=document.createElement('a');a.className='button';a.href=target.url;a.textContent=`Open Room ${o.room_label}`;$('#evidence-links').append(a);}}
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
    root.add(mesh(data.floor,-.15,-.04,palette.context));root.add(mesh(data.room,-.04,0,palette.floor));
    (data.floor_surfaces||[]).forEach(s=>root.add(mesh(s.polygons,0,.002,new THREE.MeshLambertMaterial({color:new THREE.Color(s.color).convertSRGBToLinear(),side:THREE.DoubleSide}))));
    wallGroup=new THREE.Group();objectGroup=new THREE.Group();openingGroup=new THREE.Group();cameraGroup=new THREE.Group();stairGroup=new THREE.Group();upperGroup=new THREE.Group();hallGroup=new THREE.Group();labelGroup=new THREE.Group();root.add(wallGroup,objectGroup,openingGroup,cameraGroup,stairGroup,upperGroup,hallGroup,labelGroup);
    if(data.spaces){
      $('#room-label-control').hidden=false;
      data.spaces.filter(s=>s.room_label).forEach(s=>{
        const canvas=document.createElement('canvas');canvas.width=128;canvas.height=80;const ctx=canvas.getContext('2d');ctx.fillStyle='#f7f5e9';ctx.fillRect(8,8,112,64);ctx.fillStyle='#29433d';ctx.font='bold 48px Segoe UI';ctx.textAlign='center';ctx.fillText(s.room_label,64,58);
        const map=new THREE.CanvasTexture(canvas),sprite=new THREE.Sprite(new THREE.SpriteMaterial({map,depthTest:false,transparent:true,opacity:.92}));
        const ring=s.polygons[0].e,x=ring.reduce((a,v)=>a+v[0],0)/ring.length,y=ring.reduce((a,v)=>a+v[1],0)/ring.length;
        sprite.position.set(x,data.origin_z_ft+.5,-y);sprite.scale.set(3.8,2.4,1);sprite.userData.featureId=s.id;sprite.renderOrder=20;labelGroup.add(sprite);
      });
    }
    data.cameras.forEach(c=>{const g=new THREE.Group(),dot=new THREE.Mesh(new THREE.SphereGeometry(.13,10,8),material(c.warnings.length?'#c38b52':'#a75b86'));dot.position.set(c.position[0],data.origin_z_ft+.17,c.position[2]);dot.userData.photoId=c.id;g.add(dot);const direction=new THREE.Vector3(...c.heading);g.add(new THREE.ArrowHelper(direction,new THREE.Vector3(c.position[0],data.origin_z_ft+.17,c.position[2]),.75,'#a75b86',.18,.12));cameraGroup.add(g);});
    const raycaster=new THREE.Raycaster();let down;
    renderer.domElement.addEventListener('pointerdown',ev=>{down=[ev.clientX,ev.clientY];});
    renderer.domElement.addEventListener('pointerup',ev=>{if(!down||Math.hypot(ev.clientX-down[0],ev.clientY-down[1])>4)return;down=null;const r=renderer.domElement.getBoundingClientRect();raycaster.setFromCamera(new THREE.Vector2((ev.clientX-r.left)/r.width*2-1,-(ev.clientY-r.top)/r.height*2+1),camera);const hit=raycaster.intersectObjects([objectGroup,openingGroup,stairGroup,...(upperGroup.visible?[upperGroup]:[]),...(labelGroup.visible?[labelGroup]:[]),...(cameraGroup.visible?[cameraGroup]:[])],true).find(h=>h.object.userData.featureId||h.object.userData.photoId);if(hit){if(hit.object.userData.photoId)selectPhoto(hit.object.userData.photoId);else selectFeature(hit.object.userData.featureId);}});
    new ResizeObserver(size).observe($('#viewport'));window.addEventListener('resize',size);
    overview();size();
    function animate(){requestAnimationFrame(animate);if(mode!=='room')return;controls.update();if(dirty){renderer.render(scene,camera);const p=center.clone().project(camera),q=center.clone().add(new THREE.Vector3(0,0,-1)).project(camera);$('#compass').style.setProperty('--compass-angle',Math.atan2(q.x-p.x,q.y-p.y)*180/Math.PI+'deg');dirty=false;}}animate();
  } catch(error) {
    $('#webgl-error').hidden=false;$('#webgl-error').textContent='3D could not start: '+error.message+'. The plan comparison and original photographs are still available.';
    renderer=null;mode='alignment';showMode();
  }
  selectPhoto(data.initial_photo_id||(data.photos['EFTA00000016-000']?'EFTA00000016-000':data.photo_ids[0]));
  // PREVIEW_READY
})();
