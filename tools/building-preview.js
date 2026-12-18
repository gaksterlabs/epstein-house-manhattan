/* Local, read-only building preview. Source annotations are never edited. */
(() => {
  'use strict';
  const data = BUILDING_STUDY, $ = s => document.querySelector(s), host = $('#viewport');
  const buildingTitle = () => data.title || `${data.floors.filter(f=>f.metric).length} levels · three stair systems`;
  let chosen = 'all', mode = '3d', dirty = true, selectedMesh = null, lastTop = false, canvasOnly = false, preserveCanvasView = false;
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#e8ece6');
  const camera = new THREE.PerspectiveCamera(42, 1, .05, 1500);
  let renderer, controls;
  let renderWidth = 0, renderHeight = 0;
  const building = new THREE.Group(), routes = new THREE.Group(); scene.add(building, routes);
  const groups = new Map(), pickable = [], textures = [], raycaster = new THREE.Raycaster();
  const roomColors = ['#e3ddca','#d6dfd1','#dfd2c2','#d0dedc','#e6d9c9','#dad6e2'];
  const mat = (color, opacity=1) => new THREE.MeshLambertMaterial({color:new THREE.Color(color).convertSRGBToLinear(), side:THREE.DoubleSide, transparent:opacity<1, opacity});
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
    const group=new THREE.Group(), walls=new THREE.Group(), infill=new THREE.Group(), closets=new THREE.Group(), objects=new THREE.Group(), cameras=new THREE.Group(), names=new THREE.Group();
    groups.set(f.key,{group,walls,infill,closets,objects,cameras,names});building.add(group);group.add(walls,infill,closets,objects,cameras,names);
    (f.slabs||[{polygons:f.floor,bottom_m:-f.slab_thickness_m,top_m:0}]).forEach(s=>group.add(mesh(s.polygons,s.bottom_m,s.top_m,slabMat)));
    (f.floor_surfaces||[]).forEach(s=>group.add(mesh(s.polygons,.001,.008,mat(s.color))));
    f.spaces.forEach((s,i)=>{
      // Clip visual room surfaces to the generated slab so labels/selection cannot conceal a stair void.
      const z=s.surface_elevation_m||0;
      const surface=mesh(s.surface_polygons||s.polygons,z+.001,z+.009,mat(s.model_role==='roof_reference'?'#a6afaa':roomColors[(i+index)%roomColors.length],.84));
      if(f.detail){surface.material.opacity=0;surface.material.depthWrite=false;}
      identify(surface,f,{...s,type:s.model_role||'room',notes:s.model_role==='photo_mapping_sector'?'Owner photo-mapping sector within the continuous bedroom stair; its outline is not a room wall.':s.interpretation_note});group.add(surface);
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
    for(const [kind,stair] of [['spiral',f.spiral_staircase],['service',f.service_staircase]])if(stair){
      const spiral=new THREE.Group();group.add(spiral);groups.get(f.key)[kind]=spiral;
      const wood=mat(kind==='service'?'#987448':'#71492e'),riser=mat(kind==='service'?'#525d70':'#a47c54'),iron=mat(kind==='service'?'#606c80':'#49473e'),carpet=mat('#77797a');
      stair.solids.forEach(s=>spiral.add(mesh(s.polygons,s.bottom_m,s.top_m,s.style==='riser'?riser:s.style==='carpet'?carpet:wood)));
      const bar=(a,b,r,material)=>{
        const u=new THREE.Vector3(a[0],a[2],-a[1]),v=new THREE.Vector3(b[0],b[2],-b[1]),delta=v.clone().sub(u);
        if(delta.length()<.00001)return;
        const m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,delta.length(),8),material);
        m.position.copy(u).add(v).multiplyScalar(.5);m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),delta.normalize());spiral.add(m);
      };
      stair.rails.forEach(points=>{
        points.forEach(p=>bar(p,[p[0],p[1],p[2]+stair.rail_height_m],.012,iron));
        for(let i=1;i<points.length;i++){
          const a=points[i-1],b=points[i];
          bar([a[0],a[1],a[2]+stair.rail_height_m],[b[0],b[1],b[2]+stair.rail_height_m],.035,wood);
        }
      });
      identify(spiral,f,stair);
    }
    if(f.service_fit){
      const outlines=new THREE.Group();group.add(outlines);groups.get(f.key).serviceOutlines=outlines;
      f.service_fit.source_outline.forEach(p=>{
        const l=line(p.e,.07,'#b47630',true);
        l.material=new THREE.LineDashedMaterial({color:'#b47630',dashSize:.10,gapSize:.065,depthTest:false});
        l.computeLineDistances();l.renderOrder=10;outlines.add(l);
      });
    }
    const rendered=new Set(f.detail?.objects.map(o=>o.id)||[]),spiralCore=f.spiral_staircase&&f.stairs.find(s=>s.system==='spiral');
    f.objects.filter(a=>!rendered.has(a.id)&&!['wall','door','window','open_space','closet'].includes(a.type)&&
      !(spiralCore&&a.type==='stairs'&&a.points.some(p=>Math.hypot(p[0]-spiralCore.point[0],p[1]-spiralCore.point[1])<2.4))).forEach(a=>{
      if(a.fixture_parts){
        a.fixture_parts.forEach(p=>{const shape=mesh(p.polygons,p.bottom_m,p.top_m,mat(p.color));identify(shape,f,a);objects.add(shape);});
        return;
      }
      const shape=mesh([{e:a.points,h:[]}],.025,.045,mat('#6e8580',.48));identify(shape,f,a);objects.add(shape);
    });
    f.cameras.forEach(c=>{
      const m=new THREE.Mesh(new THREE.ConeGeometry(.07,.22,5),mat('#597c93'));m.rotation.x=Math.PI/2;m.position.set(c.point[0],.10,-c.point[1]);
      identify(m,f,{id:c.id,label:c.id,type:'camera',photo_ids:[c.id],notes:'Saved plan position; camera height and pitch are not calibrated.'});cameras.add(m);
    });
    if(f.mechanical&&!data.focused_stair)buildMechanical(f,group);
    if(f.detail){
      const geometry=createRoomGeometry(THREE,f.detail);
      const furniture=new THREE.Group(),stairs=new THREE.Group(),upper=new THREE.Group(),hall=new THREE.Group(),openings=new THREE.Group();
      [furniture,stairs,upper,hall,openings].forEach(g=>g.scale.setScalar(.3048));
      objects.add(furniture);group.add(stairs,upper,hall,openings);
      f.detail.objects.forEach(o=>{
        const shape=geometry.objectMesh(o),source=f.objects.find(a=>a.id===o.id)||o;
        identify(shape,f,source);furniture.add(shape);
      });
      geometry.buildStairs(stairs,upper);
      geometry.buildHall(hall,upper,0);
      if(f.detail.staircase){identify(stairs,f,f.detail.staircase);identify(upper,f,f.detail.staircase);}
      groups.get(f.key).detail={geometry,furniture,stairs,upper,hall,openings};
    }
    rebuildWalls(f);
    const infillMaterial=groups.get(f.key).detail?.geometry.palette.wall||wallMat;
    (f.stacked_wall_infill||[]).forEach(w=>infill.add(mesh(w.polygons,w.bottom_m,w.top_m,infillMaterial)));
  }
  // Traced ducts, piping and plant. Plan positions are approximate; heights are assumed.
  function buildMechanical(f,group) {
    const layer=f.mechanical,root=new THREE.Group();group.add(root);groups.get(f.key).mechanical=root;
    const at=p=>new THREE.Vector3(p[0],p[2],-p[1]),edge=new THREE.LineBasicMaterial({color:'#39444c',transparent:true,opacity:.5});
    const feature=(item,type,size)=>({id:item.id,label:item.label,type,status:layer.systems[item.sys||'equip'].label+(size?' · '+size:''),photo_ids:item.photo_ids,
      notes:'Traced from the 1990 mechanical drawings M-100 and M-101. Plan position is approximate; height is assumed.'});
    const outlined=m=>{m.add(new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry),edge));return m;};
    layer.ducts.forEach(run=>{
      const part=new THREE.Group(),material=mat(layer.systems[run.sys].color),pts=run.pts.map(at);let heading=0;
      for(let i=0;i<pts.length-1;i++){
        const a=pts[i],b=pts[i+1],d=b.clone().sub(a),flat=Math.hypot(d.x,d.z);let m;
        if(flat>.02)heading=Math.atan2(d.x,d.z);
        else{const o=pts[i+2]||pts[i-1];if(o){const q=o.clone().sub(a);if(Math.hypot(q.x,q.z)>.02)heading=Math.atan2(q.x,q.z);}}
        if(flat<=.02){m=new THREE.Mesh(new THREE.BoxGeometry(run.w_m,Math.abs(d.y)+run.h_m,run.h_m),material);m.position.copy(a).add(b).multiplyScalar(.5);m.rotation.y=heading;}
        else{
          // Extend each leg by half a width at bends so the corner closes.
          const before=i>0?run.w_m/2:0,after=i<pts.length-2?run.w_m/2:0,unit=d.clone().normalize();
          const mid=a.clone().add(b).multiplyScalar(.5).addScaledVector(unit,(after-before)/2);
          m=new THREE.Mesh(new THREE.BoxGeometry(run.w_m,run.h_m,d.length()+before+after),material);m.position.copy(mid);m.lookAt(mid.clone().add(d));
        }
        part.add(outlined(m));
      }
      identify(part,f,feature(run,'duct',Math.round(run.w_m/.0254)+' x '+Math.round(run.h_m/.0254)+' in'));root.add(part);
    });
    layer.pipes.forEach(run=>{
      // Pipes are drawn at twice their nominal diameter so they remain legible.
      const part=new THREE.Group(),material=mat(layer.systems[run.sys].color),pts=run.pts.map(at),r=run.d_m;
      pts.forEach((p,i)=>{
        const joint=new THREE.Mesh(new THREE.SphereGeometry(r,8,6),material);joint.position.copy(p);part.add(joint);
        if(i===pts.length-1)return;
        const d=pts[i+1].clone().sub(p);if(d.length()<.001)return;
        const m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,d.length(),10,1,true),material);
        m.position.copy(p).add(pts[i+1]).multiplyScalar(.5);m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize());part.add(m);
      });
      identify(part,f,feature(run,'pipe'));root.add(part);
    });
    layer.solids.forEach(s=>{
      const material=s.ghost?mat('#6f95ad',.22):mat(layer.systems.equip.color);if(s.ghost)material.depthWrite=false;
      const m=mesh(s.polygons,s.bottom_m,s.top_m,material);if(!s.ghost)outlined(m);
      identify(m,f,feature(s,'equipment'));root.add(m);
      const ring=s.polygons[0].e,x=ring.reduce((t,p)=>t+p[0],0)/ring.length,y=ring.reduce((t,p)=>t+p[1],0)/ring.length;
      groups.get(f.key).names.add(label(s.label,x,s.top_m+.2,-y,.42));
    });
  }
  function rebuildWalls(f) {
    const group=groups.get(f.key).walls;
    group.children.slice().forEach(m=>{m.geometry.dispose();group.remove(m);});
    const cap=$('#cutaway').checked?1.1:f.wall_height_m;
    const wallMaterial=groups.get(f.key).detail?.geometry.palette.wall||wallMat;
    f.walls.forEach(w=>{const top=w.kind==='estimated parapet'||!$('#cutaway').checked?w.top_m:Math.min(cap,w.top_m);if(top>w.bottom_m+.001)group.add(mesh(w.polygons,w.bottom_m,top,w.color?mat(w.color):wallMaterial));});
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
    const detail=groups.get(f.key).detail;
    if(detail){
      const {geometry,hall,upper,openings}=detail;
      [hall,openings].forEach(g=>g.children.slice().forEach(child=>{
        child.traverse(m=>{const i=pickable.indexOf(m);if(i>=0)pickable.splice(i,1);if(m.geometry)m.geometry.dispose();if(selectedMesh===m)selectedMesh=null;});g.remove(child);
      }));
      // Hall context uses the same cut height as the detailed shell.
      // Upper-level shelving is built once along with the stair assembly.
      geometry.buildHall(hall,upper,cap,true,false);
      geometry.furnishings?.details(hall);
      f.detail.openings.filter(o=>!o.unresolved&&!o.plan_only).forEach(o=>{
        const top=Math.min(o.top_m,cap);let shape;
        if(o.type==='door'&&top>0)shape=geometry.doorMesh(o,top);
        else if(o.type==='window'&&top>o.bottom_m){
          const [a,b]=o.points_ft,dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy),t=.025/.3048,nx=-dy/length*t,ny=dx/length*t;
          const polygon={e:[[a[0]+nx,a[1]+ny],[b[0]+nx,b[1]+ny],[b[0]-nx,b[1]-ny],[a[0]-nx,a[1]-ny]],h:[]};
          shape=geometry.mesh([polygon],o.bottom_m/.3048,top/.3048,geometry.palette.glass);
        }
        if(shape){identify(shape,f,f.objects.find(a=>a.id===o.id)||o);openings.add(shape);}
      });
    }
    dirty=true;
  }
  function visibleFloors() { return data.floors.filter(f=>f.metric&&(chosen==='all'||f.key===chosen)); }
  function buildExterior() {
    if(!data.exterior_facade||data.focused_stair)return null;
    const group=new THREE.Group();group.name='Photographic exterior study';group.visible=false;scene.add(group);
    const materials=new Map(),floorGroups=new Map();group.userData.floorGroups=floorGroups;
    const material=(color,key)=>{
      const id=key+color;if(!materials.has(id))materials.set(id,mat(color));return materials.get(id);
    };
    (data.exterior_facade.floor_parts||data.exterior_facade.parts).forEach(p=>{
      const key=p.floor_key||'floor1';
      if(!floorGroups.has(key)){
        const g=new THREE.Group();g.userData.floorKey=key;
        g.userData.clipPlane=new THREE.Plane(new THREE.Vector3(0,-1,0),0);
        floorGroups.set(key,g);group.add(g);
      }
      const floorGroup=floorGroups.get(key);
      let shape;
      if(p.plane==='plan')shape=mesh(p.polygons,p.bottom_m,p.top_m,material(p.color,key));
      else if(p.plane==='surface'){
        const vertices=p.vertices_m.map(v=>new THREE.Vector3(v[0],v[2],-v[1]));
        const triangles=[];for(let i=1;i<vertices.length-1;i++)triangles.push(vertices[0],vertices[i],vertices[i+1]);
        const geometry=new THREE.BufferGeometry().setFromPoints(triangles);geometry.computeVertexNormals();
        shape=new THREE.Mesh(geometry,material(p.color,key));
      }else{
        const geometry=new THREE.ExtrudeGeometry(shapes(p.polygons),{depth:p.depth_m,bevelEnabled:false});
        const a=geometry.attributes.position;
        for(let i=0;i<a.count;i++){
          const u=a.getX(i),z=a.getY(i),d=a.getZ(i),o=p.offset_m;
          if(p.plane==='front')a.setXYZ(i,u,z,o+d);
          else if(p.plane==='rear')a.setXYZ(i,u,z,-o-d);
          else if(p.plane==='left')a.setXYZ(i,-o-d,z,-u);
          else a.setXYZ(i,o+d,z,-u);
        }
        geometry.computeVertexNormals();shape=new THREE.Mesh(geometry,material(p.color,key));
      }
      shape.name=p.label;floorGroup.add(shape);
      if(p.plane==='surface'){
        const edges=new THREE.LineSegments(new THREE.EdgesGeometry(shape.geometry),new THREE.LineBasicMaterial({color:'#475758'}));
        edges.name=p.label+' seams';floorGroup.add(edges);
      }
    });
    const sources=$('#exterior-sources');
    data.exterior_facade.sources.forEach(s=>{const a=document.createElement('a');a.href=s.url;a.target='_blank';a.rel='noopener';a.textContent=s.label;const li=document.createElement('li');li.append(a);sources.append(li);});
    data.exterior_facade.notes.forEach(n=>{const li=document.createElement('li');li.textContent=n;$('#notes').append(li);});
    return group;
  }
  function updateExterior() {
    const toggle=$('#exterior');toggle.parentElement.hidden=!exterior;
    toggle.disabled=!exterior||mode!=='3d'||(chosen!=='all'&&!exterior.userData.floorGroups.has(chosen));
    const active=!toggle.disabled&&toggle.checked;
    if(exterior)exterior.visible=active;
    // The inspection shell supplies the roof surfaces in full exterior views.
    // Hide the older structural roof overlay so it cannot fill the east court.
    if(active&&data.exterior_facade.inspection_report&&!$('#cutaway').checked){
      groups.get('roof').group.visible=false;
    }
    if(exterior)exterior.userData.floorGroups.forEach((g,key)=>{
      const f=data.floors.find(f=>f.key===key),display=groups.get(key).group;
      g.visible=chosen==='all'||chosen===key;
      g.position.y=display.position.y-f.elevation_m;
      g.userData.clipPlane.constant=display.position.y+1.1;
      const planes=$('#cutaway').checked?[g.userData.clipPlane]:[];
      g.traverse(o=>{if(o.material){
        if((o.material.clippingPlanes?.length||0)!==planes.length)o.material.needsUpdate=true;
        o.material.clippingPlanes=planes;
      }});
    });
    building.visible=true;routes.visible=true;
    $('#exterior-evidence').hidden=!active;
    $('#interior-evidence').hidden=false;
    $('.legend').hidden=Boolean(data.focused_stair);
    $('#counts').hidden=false;$('#exterior-counts').hidden=!active;
    $('#exterior-note').hidden=!active;
    $('#exterior-note').textContent=active?data.exterior_facade.status:'';
    if(chosen==='all'&&mode==='3d'){
      $('#view-title').textContent=active?'The house · exterior study':buildingTitle();
      $('#view-subtitle').textContent=active?'Drag to orbit · scroll to zoom':'Drag to orbit · scroll to zoom · select a room or opening';
    }
  }
  function buildStreetLevel() {
    const f=data.floors.find(f=>f.key==='floor1'&&f.metric);
    if(!f||data.focused_stair)return null;
    const [x,y,xx,yy]=f.bounds, margin=Math.max(8,Math.max(xx-x,yy-y)*.35);
    const material=mat('#87918e',.28);material.depthWrite=false;
    const plane=new THREE.Mesh(new THREE.PlaneGeometry(xx-x+margin*2,yy-y+margin*2),material);
    plane.name='Street level reference';plane.rotation.x=-Math.PI/2;
    plane.position.set((x+xx)/2,0,-(y+yy)/2);plane.visible=false;
    scene.add(plane);return plane;
  }
  function updateStreetLevel() {
    const toggle=$('#street-level');
    toggle.parentElement.hidden=!streetLevel;
    toggle.disabled=!streetLevel||chosen!=='all'||mode!=='3d';
    if(streetLevel){
      const f=data.floors.find(f=>f.key==='floor1');
      streetLevel.position.y=groups.get(f.key).group.position.y-f.slab_thickness_m-.02;
      streetLevel.visible=!toggle.disabled&&toggle.checked;
    }
    dirty=true;
  }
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
      g.infill.visible=!data.focused_stair&&chosen==='all'&&!$('#exploded').checked&&!$('#cutaway').checked;
      g.objects.visible=$('#objects').checked;g.cameras.visible=$('#cameras').checked;g.names.visible=$('#labels').checked;
      if(g.serviceOutlines)g.serviceOutlines.visible=$('#service-outlines').checked;
      if(g.mechanical)g.mechanical.visible=$('#mechanical').checked;
    });updateExterior();rebuildRoutes();updateStreetLevel();dirty=true;
  }
  function fit(top=false) {
    lastTop=top;
    const floors=visibleFloors();if(!floors.length)return;
    const bounds=new THREE.Box3();floors.forEach(f=>{const [x,y,xx,yy]=f.bounds,z=groups.get(f.key).group.position.y,[low,high]=f.vertical_bounds_m||[0,f.wall_height_m];bounds.expandByPoint(new THREE.Vector3(x,z+low,-yy));bounds.expandByPoint(new THREE.Vector3(xx,z+high,-y));});
    if(exterior?.visible){exterior.updateMatrixWorld(true);exterior.userData.floorGroups.forEach(g=>{if(g.visible)bounds.union(new THREE.Box3().setFromObject(g));});}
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
    updatePreviewLinks(f.key);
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
  function updatePreviewLinks(key){
    const target=document.querySelector(`#preview-navigation a[data-preview-floor="${key}"]`);
    const link=$('#floor-preview-link');link.hidden=!target;
    if(target){link.href=target.href;link.textContent=`Open ${target.textContent} preview →`;}
    const buildingLink=document.querySelector('#preview-navigation a[data-preview-id="building"]');
    if(buildingLink)buildingLink.hash='floor='+key;
    const editorLink=document.querySelector('#preview-navigation a[data-preview-id="editor"]');
    if(editorLink){
      // Served by the review server: stay on its origin, whatever port it uses.
      const served=location.hostname==='127.0.0.1'&&location.pathname.startsWith('/.asset-work/');
      const editor=new URL(served?location.origin+'/':editorLink.href);
      editor.search=data.floors.some(f=>f.key===key)?'?floor='+encodeURIComponent(key):'';
      editorLink.href=editor.href;
    }
  }
  function floorFromHash(){
    const key=new URLSearchParams(location.hash.slice(1)).get('floor');
    return data.floors.some(f=>f.key===key)?key:'all';
  }
  function setFloor(key) {
    if(key!=='all'&&!data.floors.some(f=>f.key===key))key='all';
    chosen=key;const f=data.floors.find(f=>f.key===key);
    const route=new URL(location.href);route.hash='floor='+key;
    history.replaceState(null,'',route.href);
    updatePreviewLinks(key);
    if(selectedMesh){selectedMesh.material.emissive?.set('#000000');selectedMesh=null;}
    $('#feature-title').textContent=f?f.label+(f.detail?' · detailed rooms':f.metric?' · structural study':' · independent plan'):data.focused_stair?'One continuous staircase':'A connected building';
    $('#feature-status').textContent=f&&f.metric?`${f.elevation_m.toFixed(3)} m relative to F1 finish`:'Choose a floor, room or opening';
    $('#feature-note').textContent=data.focused_stair?data.notes[0]:f?.detail?`${f.label} reuses ${f.counts.detailed_rooms} detailed room studies and their fixtures and furnishings. Select an area or object for its evidence.`:'Select an area or stair for its evidence. The bedroom spiral stair connects F2–F4; estimated service flights connect Subcellar–F7. Roof-door elevation remains unresolved.';
    $('#evidence').replaceChildren();
    document.querySelectorAll('.floor-button').forEach(b=>b.classList.toggle('active',b.dataset.floor===key));
    $('#room-list').replaceChildren();const spaces=f?f.spaces:[];
    spaces.forEach(s=>{const b=document.createElement('button');b.textContent=s.label;b.onclick=()=>selectFeature(f,{...s,type:s.model_role||'room',notes:s.model_role==='photo_mapping_sector'?'Owner photo-mapping sector within the continuous bedroom stair; its outline is not a room wall.':s.interpretation_note});$('#room-list').append(b);});
    const metric=key==='all'||f.metric;if(!metric)mode='plan';
    $('#view-3d').disabled=!metric;
    $('#canvas-only').disabled=!metric||!renderer;
    $('#view-title').textContent=key==='all'?buildingTitle():f.label+(f.detail?' · detailed rooms':metric?' · structural study':' · independent plan');
    $('#view-subtitle').textContent=metric?'Drag to orbit · scroll to zoom · select a room or opening':'Building alignment pending · native saved plan coordinates';
    const fs=key==='all'?visibleFloors():[f];const count=k=>fs.reduce((n,f)=>n+(f.counts?.[k]||0),0);
    $('#counts').textContent=data.focused_stair?`${fs.reduce((n,f)=>n+((data.focused_stair==='service'?f.service_staircase:f.spiral_staircase)?.flights||[]).reduce((s,r)=>s+r.risers,0),0)} risers · ${fs.length} levels · drawing-based spacing`:metric?`${count('spaces')} areas · ${count('openings')} opening markers · ${count('stair_cavities')} stair cavities · ${count('unresolved')} unresolved`:`${f.spaces.length} areas · ${f.objects.length} saved objects`;
    $('#units').textContent=metric?'Metres · estimated geometry':'Native pixels · plan only';
    const note=$('#level-note');
    const issues=f?.warnings||[];
    const pending=data.floors.filter(level=>!level.metric).length;
    note.textContent=data.focused_stair==='service'?(f?`${f.counts.service_flights} flights · estimated fit outside saved region: ${f.service_fit.outside_saved_region_m2.toFixed(2)} m². `:'Amber dashed outlines show saved plan regions. ')+(f?.service_fit.sampled_clearance_m?`Sampled stair/slab clearance: ${f.service_fit.sampled_clearance_m.toFixed(2)} m. `:'')+'Dimensions and riser counts estimated. Upper arrival at F7 is provisional; roof door unresolved.':data.focused_stair?'Drawing levels and marked riser counts; plan fit, access poses and finishes estimated.':f?[(f.registration?'Provisional alignment. ':''),...issues].join(' '):
      (pending?`${data.floors.length-pending} levels in 3D; ${pending} remain independent plans. `:
        'All levels included. Added-level alignment is provisional; select a level to inspect landmark discrepancies. ')+
      'Stair guides do not represent measured flights or roof access.';
    note.hidden=!note.textContent;
    updateVisibility();setMode(mode);if(renderer&&metric)fit();
  }
  function setMode(value) {
    if(value!=='3d'&&canvasOnly)setCanvasOnly(false);
    mode=value;$('#viewport').hidden=value!=='3d';$('#plan-view').hidden=value!=='plan';$('#view-3d').classList.toggle('active',value==='3d');$('#view-plan').classList.toggle('active',value==='plan');
    updateVisibility();
    $('#canvas-only').disabled=value!=='3d'||!renderer;
    $('#webgl-error').hidden=Boolean(renderer)||value==='plan';
    if(value==='plan'){const f=data.floors.find(f=>f.key===(chosen==='all'?data.floors[0].key:chosen));drawPlan(f);$('#view-title').textContent=f.label+' · source plan';}
    else {const f=data.floors.find(f=>f.key===chosen);$('#view-title').textContent=chosen==='all'?buildingTitle():f.label+(f.detail?' · detailed rooms':' · structural study');}
    updateExterior();
    resize();dirty=true;
  }
  function resize(preserveView=false) {
    const width=host.clientWidth, height=host.clientHeight;
    if(!renderer||!width||!height||(width===renderWidth&&height===renderHeight))return;
    renderWidth=width;renderHeight=height;
    const previous=camera.aspect;
    camera.aspect=width/height;
    camera.updateProjectionMatrix();
    renderer.setSize(width,height);
    if(controls&&!preserveView&&!canvasOnly&&!preserveCanvasView&&Math.abs(camera.aspect-previous)>.05)fit(lastTop);
    dirty=true;
  }
  function renderFrame() {
    if(!dirty||mode!=='3d'||!renderWidth||!renderHeight)return;
    renderer.render(scene,camera);
    dirty=false;
  }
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
  const allButton=document.createElement('button');allButton.className='floor-button';allButton.dataset.floor='all';allButton.textContent=data.focused_stair?'Complete stair':'Whole building';allButton.onclick=()=>setFloor('all');$('#floor-list').append(allButton);
  [...data.floors].reverse().forEach(f=>{const b=document.createElement('button');b.className='floor-button';b.dataset.floor=f.key;b.textContent=f.label;if(!f.metric){const small=document.createElement('small');small.textContent='Plan only';b.append(small);}b.onclick=()=>setFloor(f.key);$('#floor-list').append(b);});
  const pending=data.floors.filter(f=>!f.metric).length;
  if(data.floors.some(f=>f.detail))$('#objects').checked=true;
  $('.nav-note').textContent=data.focused_stair==='service'?'Subcellar–F7, stacked by default. Amber dashes show saved regions; select a floor to compare the fit. Upper roof access remains provisional.':data.focused_stair?'F2–F4, stacked by default. Separate floors to inspect each rise. Source plans retain your saved coordinates.':pending?`${data.floors.length-pending} levels in 3D; ${pending} independent plans.`:
    `${data.floors.length} levels, Subcellar to Roof. Added-level alignment remains provisional. Source plans retain your saved coordinates.`;
  data.notes.forEach(n=>{const li=document.createElement('li');li.textContent=n;$('#notes').append(li);});$('#snapshot').textContent='Snapshot '+data.snapshot_sha256.slice(0,16);
  scene.add(new THREE.HemisphereLight('#ffffff','#9da995',.75));const sun=new THREE.DirectionalLight('#ffffff',.35);sun.position.set(30,70,25);scene.add(sun);
  data.floors.filter(f=>f.metric).forEach(buildFloor);
  const streetLevel=buildStreetLevel();
  const exterior=buildExterior();
  try {
    renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});renderer.localClippingEnabled=true;renderer.outputEncoding=THREE.sRGBEncoding;renderer.setPixelRatio(Math.min(devicePixelRatio,2));host.append(renderer.domElement);
    controls=new THREE.OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.dampingFactor=.12;controls.addEventListener('change',()=>{dirty=true;});
    let down;
    renderer.domElement.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY];});
    renderer.domElement.addEventListener('pointerup',e=>{
      if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>5)return;
      const r=renderer.domElement.getBoundingClientRect();raycaster.setFromCamera(new THREE.Vector2((e.clientX-r.x)/r.width*2-1,-(e.clientY-r.y)/r.height*2+1),camera);
      const visible=m=>{let p=m;while(p){if(!p.visible)return false;p=p.parent;}return true;};
      const hit=raycaster.intersectObjects(pickable.filter(visible))[0];if(hit){const key=hit.object.userData.floorKey;selectFeature(data.floors.find(f=>f.key===key),hit.object.userData.feature);}
    });
    new ResizeObserver(()=>{resize();renderFrame();}).observe(host);
  } catch(e){$('#webgl-error').hidden=false;console.error(e);}
  $('#view-3d').onclick=()=>setMode('3d');$('#view-plan').onclick=()=>setMode('plan');$('#overview').onclick=()=>fit();$('#top').onclick=()=>fit(true);
  $('#canvas-only').onclick=()=>setCanvasOnly(!canvasOnly);
  $('#cutaway').onchange=()=>{data.floors.filter(f=>f.metric).forEach(rebuildWalls);updateVisibility();};
  $('#exploded').onchange=()=>{updateVisibility();if(renderer)fit();};
  $('#street-level').onchange=updateStreetLevel;
  $('#exterior').onchange=()=>{
    updateVisibility();
    if(renderer)fit();
  };
  $('#service-outlines').parentElement.hidden=!data.floors.some(f=>f.service_fit);
  $('#service-outlines').checked=data.focused_stair==='service';
  $('#service-outlines').onchange=updateVisibility;
  $('#mechanical').parentElement.hidden=Boolean(data.focused_stair)||!data.floors.some(f=>f.mechanical);
  $('#mechanical').onchange=updateVisibility;
  ['labels','objects','cameras'].forEach(id=>{$('#'+id).onchange=()=>{updateVisibility();if(mode==='plan')drawPlan(data.floors.find(f=>f.key===(chosen==='all'?data.floors[0].key:chosen)));};});
  window.addEventListener('hashchange',()=>setFloor(floorFromHash()));
  setFloor(floorFromHash());resize();
  if(renderer&&controls){
    // Paint at the final size before relying on animation frames, which pause in background tabs.
    function animate(){controls.update();renderFrame();requestAnimationFrame(animate);}
    animate();
  }
  // BUILDING_PREVIEW_READY
})();
