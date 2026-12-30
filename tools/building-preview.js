/* Building preview and local issue reports. */
(() => {
  'use strict';
  const data = BUILDING_STUDY, $ = s => document.querySelector(s), host = $('#viewport');
  const isWall = type => type === 'wall' || type === 'wall_polygon';
  const isArchitectural = type => isWall(type) || ['door','window','open_space','closet'].includes(type);
  const buildingTitle = () => data.title || `${data.floors.filter(f=>f.metric).length} levels · three stair systems`;
  let chosen = 'all', mode = '3d', dirty = true, selectedMesh = null, lastTop = false, canvasOnly = false, preserveCanvasView = false;
  // Levels switched off in Explore the house; they apply to the whole-building view.
  const hiddenLevels = new Set();
  // Set once the user moves the camera, so layout changes stop refitting it.
  let userView = false, outsideState = null;
  // Walk-through state: the controller, the study view to restore, and the shown levels.
  let walk = null, walkSaved = null, walkLevelCache = null;
  // Immersive VR: the session adapter, the pavement start point and the desktop settings to restore.
  let xr = null, vrActive = false, vrState = null, entrance = null;
  const entranceLeaves = [];
  const interiorReview=data.focused_stair?null:data.floors.find(f=>f.key==='floor6')?.interior_wall_review;
  const wallReviewLegend=[];
  const wallReviewToggle=document.createElement('input');
  wallReviewToggle.type='checkbox';wallReviewToggle.id='f6-interior-walls';
  if(interiorReview){
    const choice=document.createElement('label');
    choice.title='Show Floor 6 saved walls and A-107 wall solids in place of inferred partitions.';
    wallReviewToggle.checked=new URLSearchParams(location.hash.slice(1)).get('walls')==='f6';
    choice.append(wallReviewToggle,' F6 interior wall review');$('.toolbar').append(choice);
    for(const [color,label] of [['#63ad99','Saved F6 walls'],['#829bcf','A-107 wall runs']]){
      const entry=document.createElement('span'), swatch=document.createElement('i');
      swatch.style.background=color;entry.hidden=true;entry.append(swatch,label);
      $('.legend').append(entry);wallReviewLegend.push(entry);
    }
  }
  // Illustrative street section in metres, shared by Surroundings and the Street view.
  const street = {walk:4.6, kerb:.15, road:9.4}, studyFov = 42;
  const levelShown = key => chosen==='all' ? !hiddenLevels.has(key) : chosen===key;
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#e8ece6');
  const camera = new THREE.PerspectiveCamera(studyFov, 1, .05, 1500);
  let renderer, controls, coverings, issueUI;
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
  // Floor numbers as solid lettering: stroke glyphs built from boxes and joints, so they are real geometry for screenshots.
  const numberMat=mat('#1f7a80');
  const numberGlyphs={
    '0':[[[.3,0],[.08,.15],[.02,.5],[.08,.85],[.3,1],[.52,.85],[.58,.5],[.52,.15],[.3,0]]],
    '1':[[[.12,.78],[.32,1],[.32,0]]],
    '2':[[[.02,.78],[.1,.94],[.3,1],[.5,.94],[.58,.78],[.5,.6],[.02,0],[.6,0]]],
    '3':[[[.02,.9],[.3,1],[.55,.9],[.58,.72],[.4,.54],[.22,.52],[.4,.5],[.6,.32],[.58,.1],[.3,0],[.02,.1]]],
    '4':[[[.45,0],[.45,1],[0,.3],[.62,.3]]],
    '5':[[[.58,1],[.1,1],[.04,.55],[.3,.62],[.5,.58],[.6,.4],[.58,.15],[.3,0],[.02,.1]]],
    '6':[[[.55,.95],[.3,1],[.08,.8],[.02,.4],[.1,.12],[.3,0],[.52,.1],[.6,.32],[.5,.52],[.3,.58],[.08,.45]]],
    '7':[[[0,1],[.6,1],[.2,0]]],
    '8':[[[.3,.52],[.08,.7],[.1,.9],[.3,1],[.5,.9],[.52,.7],[.3,.52],[.05,.32],[.04,.12],[.3,0],[.55,.12],[.56,.32],[.3,.52]]],
    '-':[[[.05,.5],[.5,.5]]],
    'R':[[[.02,0],[.02,1],[.4,1],[.58,.85],[.58,.65],[.4,.5],[.02,.5]],[[.35,.5],[.6,0]]],
    // Capitals for the named levels.
    'A':[[[0,0],[.3,1],[.6,0]],[[.11,.36],[.49,.36]]],
    'B':[[[.02,0],[.02,1],[.4,1],[.55,.9],[.55,.62],[.4,.52],[.02,.52]],[[.4,.52],[.6,.4],[.6,.12],[.45,0],[.02,0]]],
    'C':[[[.58,.85],[.45,.98],[.3,1],[.12,.92],[.02,.7],[.02,.3],[.12,.08],[.3,0],[.45,.02],[.58,.15]]],
    'E':[[[.56,1],[.02,1],[.02,0],[.56,0]],[[.02,.52],[.46,.52]]],
    'F':[[[.56,1],[.02,1],[.02,0]],[[.02,.52],[.44,.52]]],
    'L':[[[.02,1],[.02,0],[.54,0]]],
    'O':[[[.32,0],[.1,.1],[.02,.5],[.1,.9],[.32,1],[.54,.9],[.62,.5],[.54,.1],[.32,0]]],
    'S':[[[.56,.86],[.42,.98],[.25,1],[.08,.9],[.04,.72],[.15,.58],[.45,.45],[.58,.3],[.56,.1],[.38,0],[.18,0],[.02,.14]]],
    'U':[[[.02,1],[.02,.25],[.12,.06],[.3,0],[.48,.06],[.58,.25],[.58,1]]]
  };
  numberGlyphs['9']=numberGlyphs['6'].map(st=>st.map(([x,y])=>[.6-x,1-y]));
  function floorNumber(text,height) {
    const root=new THREE.Group(),stroke=height*.16,depth=height*.12,advance=height*.9;
    [...text].forEach((ch,i)=>(numberGlyphs[ch]||[]).forEach(points=>{
      const at=([x,y])=>new THREE.Vector2(i*advance+x*height,y*height);
      points.forEach((pt,k)=>{
        const a=at(pt),joint=new THREE.Mesh(new THREE.CylinderGeometry(stroke/2,stroke/2,depth,14),numberMat);
        joint.rotation.x=Math.PI/2;joint.position.set(a.x,a.y,0);root.add(joint);
        if(!k)return;
        const b=at(points[k-1]),length=a.distanceTo(b);
        const bar=new THREE.Mesh(new THREE.BoxGeometry(length,stroke,depth),numberMat);
        bar.position.set((a.x+b.x)/2,(a.y+b.y)/2,0);bar.rotation.z=Math.atan2(a.y-b.y,a.x-b.x);root.add(bar);
      });
    }));
    return root;
  }
  // Numbered floors get large figures; the named levels get smaller words so they do not dominate the view.
  const floorNumberText=key=>({subcellar:'SUBCELLAR',cellar:'CELLAR',roof:'ROOF'})[key]||(/^floor\d+$/.test(key)?key.slice(5):'');
  function buildFloor(f,index) {
    const group=new THREE.Group(), walls=new THREE.Group(), infill=new THREE.Group(), closets=new THREE.Group(), objects=new THREE.Group(), cameras=new THREE.Group(), names=new THREE.Group();
    // Opening markers and stair guides: study aids that VR hides.
    const overlays=new THREE.Group();
    // Slabs, room surfaces and stairs: what a person can stand on in the walk-through.
    const ground=[];
    groups.set(f.key,{group,walls,infill,closets,objects,cameras,names,ground,overlays});building.add(group);group.add(walls,infill,closets,objects,cameras,names,overlays);
    // The number stands upright in front of the slab's left end and moves with the floor when floors separate.
    const numberText=f.metric&&f.bounds?floorNumberText(f.key):'';
    if(numberText){
      const number=floorNumber(numberText,/^\d+$/.test(numberText)?2.6:1);number.position.set(f.bounds[0]+.6,.05,-f.bounds[1]+1.3);number.visible=false;
      group.add(number);groups.get(f.key).number=number;
    }
    (f.slabs||[{polygons:f.floor,bottom_m:-f.slab_thickness_m,top_m:0}]).forEach(s=>{const m=mesh(s.polygons,s.bottom_m,s.top_m,slabMat);ground.push(m);group.add(m);});
    // Floor under door openings in thick walls, where the saved room outlines leave a gap in the slab.
    if(f.thresholds){const m=mesh(f.thresholds,-f.slab_thickness_m,0,slabMat);ground.push(m);group.add(m);}
    (f.floor_surfaces||[]).forEach(s=>group.add(mesh(s.polygons,.001,.008,mat(s.color))));
    // Plan-view materials from the floor-covering snips. Room selection stays on the surfaces below.
    if(f.floor_coverings?.length){
      coverings=coverings||createFloorCoverings(THREE,data.floor_materials,()=>{dirty=true;});
      f.floor_coverings.forEach(l=>{const m=coverings.mesh(l,.002);if(m){m.position.y=(l.elevation||0)+.010+.002*l.order;group.add(m);}});
    }
    f.spaces.forEach((s,i)=>{
      // Clip visual room surfaces to the generated slab so labels/selection cannot conceal a stair void.
      const z=s.surface_elevation_m||0;
      const surface=mesh(s.surface_polygons||s.polygons,z+.001,z+.009,mat(s.model_role==='roof_reference'?'#a6afaa':roomColors[(i+index)%roomColors.length],.84));
      if(f.detail){surface.material.opacity=0;surface.material.depthWrite=false;}
      identify(surface,f,{...s,type:s.model_role||'room',notes:s.model_role==='photo_mapping_sector'?'Owner photo-mapping sector within the continuous bedroom stair; its outline is not a room wall.':s.interpretation_note});group.add(surface);ground.push(surface);
      const ring=s.polygons[0]?.e||[];if(ring.length){const x=ring.reduce((t,p)=>t+p[0],0)/ring.length,y=ring.reduce((t,p)=>t+p[1],0)/ring.length;names.add(label(s.label,x,z+.22,-y,.90));}
    });
    buildLifts(f,index,group);
    // Markers on a sunken entry landing sit on that landing, not at the floor level above it.
    const pits=f.detail?.entry_stairs||[];
    const sunk=p=>{
      const pit=pits.find(s=>{const [u,v]=s.along==='y'?[p[1],p[0]]:p,ends=[s.low_m,s.foot_m].sort((a,b)=>a-b);return u>=ends[0]&&u<=ends[1]&&v>=s.side_m[0]&&v<=s.side_m[1];});
      return pit?-pit.drop_m:0;
    };
    f.openings.forEach(o=>{
      const feature=f.objects.find(a=>a.id===o.id), color=o.status.startsWith('unresolved')?'#ba7045':'#2d8c79',low=Math.min(0,o.bottom_m||0);
      if(o.type==='open_space') overlays.add(line(o.points,.08,color,true));
      else{
        overlays.add(line(o.points,low+.08,color));
        const [a,b]=o.points, span=Math.hypot(b[0]-a[0],b[1]-a[1]);
        const marker=new THREE.Mesh(new THREE.BoxGeometry(Math.max(.08,span),.07,.14),mat(color));
        marker.position.set((a[0]+b[0])/2,low+.055,-(a[1]+b[1])/2);marker.rotation.y=Math.atan2(b[1]-a[1],b[0]-a[0]);
        identify(marker,f,{...(feature||o),status:o.status,host_ids:o.host_ids});overlays.add(marker);
      }
    });
    f.stairs.forEach(s=>{
      const z=s.elevation_offset_m||0;
      s.polygons.forEach(p=>overlays.add(line(p.e,z+.055,s.color,true)));
      const marker=label(s.label,s.point[0],z+.36,-s.point[1],.48);names.add(marker);
    });
    for(const [kind,stair] of [['spiral',f.spiral_staircase],['service',f.service_staircase]])if(stair){
      const spiral=new THREE.Group();group.add(spiral);groups.get(f.key)[kind]=spiral;ground.push(spiral);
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
    const planOnlyStairs=new Set(f.detail?.grand_stair_landing?.plan_only_stair_ids);
    f.objects.filter(a=>!rendered.has(a.id)&&!planOnlyStairs.has(a.id)&&!pits.some(s=>s.stair_object_id===a.id)&&!isArchitectural(a.type)&&
      !(spiralCore&&a.type==='stairs'&&a.points.some(p=>Math.hypot(p[0]-spiralCore.point[0],p[1]-spiralCore.point[1])<2.4))).forEach(a=>{
      const z=sunk([a.points.reduce((t,p)=>t+p[0],0)/a.points.length,a.points.reduce((t,p)=>t+p[1],0)/a.points.length]);
      if(a.fixture_parts){
        a.fixture_parts.forEach(p=>{const shape=mesh(p.polygons,z+p.bottom_m,z+p.top_m,mat(p.color));identify(shape,f,a);objects.add(shape);});
        return;
      }
      const shape=mesh([{e:a.points,h:[]}],z+.025,z+.045,mat('#6e8580',.48));identify(shape,f,a);objects.add(shape);
    });
    f.cameras.forEach(c=>{
      const m=new THREE.Mesh(new THREE.ConeGeometry(.07,.22,5),mat('#597c93'));m.rotation.x=Math.PI/2;m.position.set(c.point[0],sunk(c.point)+.10,-c.point[1]);
      identify(m,f,{id:c.id,label:c.id,type:'camera',photo_ids:[c.id],notes:'Saved plan position; camera height and pitch are not calibrated.'});cameras.add(m);
    });
    if(f.mechanical&&!data.focused_stair)buildMechanical(f,group);
    if(f.court_roofs&&!data.focused_stair)buildCourtRoofs(f,group);
    if(!data.focused_stair)(f.street_doors||[]).forEach(s=>{const part=createStreetDoor(THREE,s);identify(part,f,s);group.add(part);ground.push(part);});
    if(f.detail&&!data.focused_stair){
      // Entry steps are structure. Hung sculptures follow the Objects switch.
      (f.detail.entry_stairs||[]).forEach(s=>{const part=createEntryStair(THREE,s);identify(part,f,s);group.add(part);ground.push(part);});
      (f.detail.hanging_sculptures||[]).forEach(s=>{const part=createHangingSculpture(THREE,s);identify(part,f,s);objects.add(part);});
    }
    if(f.detail){
      const geometry=createRoomGeometry(THREE,f.detail);
      const furniture=new THREE.Group(),stairs=new THREE.Group(),upper=new THREE.Group(),hall=new THREE.Group(),openings=new THREE.Group();
      [furniture,stairs,upper,hall,openings].forEach(g=>g.scale.setScalar(.3048));
      objects.add(furniture);group.add(stairs,upper,hall,openings);ground.push(stairs,upper);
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
    if(interiorReview && f.key==='floor6'){
      const review=new THREE.Group();review.visible=false;group.add(review);groups.get(f.key).wallReview=review;
      for(const [key,name,color] of [['authored','Saved interior walls','#63ad99'],['drawing','A-107 interior walls','#829bcf']]){
        const solid=mesh(interiorReview[key],0,interiorReview.height_m,mat(color));
        identify(solid,f,{id:key,label:name,type:'interior wall review',status:interiorReview.source,
          notes:interiorReview.notes.join(' ')});review.add(solid);
      }
    }
    const infillMaterial=groups.get(f.key).detail?.geometry.palette.wall||wallMat;
    (f.stacked_wall_infill||[]).forEach(w=>infill.add(mesh(w.polygons,w.bottom_m,w.top_m,infillMaterial)));
  }
  // Court roofs stand above the room walls, so they show with full-height walls only.
  function buildCourtRoofs(f,group) {
    const root=new THREE.Group(),bands=[];group.add(root);Object.assign(groups.get(f.key),{courtRoofs:root,courtBands:bands});
    f.court_roofs.forEach(r=>{
      const built=createCourtRoof(THREE,r,mat);
      identify(built.group,f,r);root.add(built.group);if(built.band)bands.push(built.band);
    });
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
  // Draft room wall finishes, shared with the floor previews.
  const wallFinishes=createWallFinishes(THREE,data.wall_materials||{},()=>{dirty=true;});
  function rebuildWalls(f) {
    const group=groups.get(f.key).walls;
    group.children.slice().forEach(m=>{m.geometry.dispose();group.remove(m);});
    const cap=$('#cutaway').checked?1.1:f.wall_height_m;
    const wallMaterial=groups.get(f.key).detail?.geometry.palette.wall||wallMat;
    f.walls.forEach(w=>{
      const parapet=w.kind==='estimated parapet';
      const top=parapet||!$('#cutaway').checked?w.top_m:Math.min(cap,w.top_m);
      if(top>w.bottom_m+.001){const m=w.color?mesh(w.polygons,w.bottom_m,top,mat(w.color)):wallFinishes.apply(mesh(w.polygons,w.bottom_m,top,wallMaterial),f.spaces,wallMaterial,w.bottom_m);m.userData.parapet=parapet;group.add(m);}
    });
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
        if(o.fitting_parts)shape=geometry.reviewedFitting(o,cap);
        else if(o.type==='door'&&top>0)shape=geometry.doorMesh(o,top);
        else if(o.type==='window'&&top>o.bottom_m){
          const [a,b]=o.points_ft,dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy),t=.025/.3048,nx=-dy/length*t,ny=dx/length*t;
          const polygon={e:[[a[0]+nx,a[1]+ny],[b[0]+nx,b[1]+ny],[b[0]-nx,b[1]-ny],[a[0]-nx,a[1]-ny]],h:[]};
          shape=geometry.mesh([polygon],o.bottom_m/.3048,top/.3048,geometry.palette.glass);
        }
        if(shape){identify(shape,f,o.review_status?{...o,status:'A-106 '+o.review_status}:f.objects.find(a=>a.id===o.id)||o);openings.add(shape);}
      });
    }
    dirty=true;
  }
  // Lift shafts as one translucent tube per storey, so they follow Separate floors and the level switches.
  const centre=s=>{const r=s.polygons[0].e;return [r.reduce((t,p)=>t+p[0],0)/r.length,r.reduce((t,p)=>t+p[1],0)/r.length];};
  const mainShaft=data.focused_stair?null:data.floors.find(f=>f.key==='floor1')?.spaces.find(s=>s.classification==='elevator_shaft');
  const liftMaterials={};
  function buildLifts(f,index,group) {
    if(!mainShaft||f.key==='roof')return;
    const levels=data.floors.filter(l=>l.metric),next=levels[index+1],height=next?next.elevation_m-f.elevation_m:f.wall_height_m;
    const origin=centre(mainShaft),lifts=new THREE.Group();group.add(lifts);groups.get(f.key).lifts=lifts;
    const found=f.spaces.filter(s=>s.polygons.length&&(s.classification==='elevator_shaft'||s.id==='STUDY-SUBCELLAR-LIFT'||/^(elevator|lift|service lift)$/i.test(s.label)))
      .map(s=>{const c=centre(s);return {space:s,kind:Math.hypot(c[0]-origin[0],c[1]-origin[1])<3?'elevator':'service'};});
    // Below street level the plans do not mark the passenger shaft; continue it from F1 as an estimate.
    if(f.elevation_m<0&&!found.some(l=>l.kind==='elevator'))found.push({kind:'elevator',estimated:true,space:{...mainShaft,id:f.key+'-elevator-continuation',label:'Elevator shaft (continued from F1)'}});
    found.forEach(l=>{
      const color=l.kind==='elevator'?'#4f9cc4':'#c4913f';
      if(!liftMaterials[l.kind]){liftMaterials[l.kind]=mat(color,.3);liftMaterials[l.kind].depthWrite=false;}
      const tube=mesh(f.lift_opening&&l.kind==='elevator'?f.lift_opening:l.space.polygons,.02,Math.max(.3,height-.02),liftMaterials[l.kind].clone());tube.renderOrder=4;
      tube.add(new THREE.LineSegments(new THREE.EdgesGeometry(tube.geometry),new THREE.LineBasicMaterial({color,transparent:true,opacity:.9})));
      identify(tube,f,{...l.space,type:l.kind==='elevator'?'elevator shaft':'service lift shaft',status:l.estimated?'estimated continuation':'saved plan region',
        notes:(l.kind==='elevator'?'Passenger elevator shaft. ':'Service lift shaft. ')+(f.lift_opening&&l.kind==='elevator'?'The tube follows the fitted A-106 shaft opening. ':'The tube follows the saved plan region on this level. ')+'Car, doors, pit and overrun are not modelled.'});
      lifts.add(tube);
    });
    if(f.key==='floor1'){
      // A schematic car at the entrance level.
      const r=mainShaft.polygons[0].e,xs=r.map(p=>p[0]),ys=r.map(p=>p[1]),inset=.14;
      const car=new THREE.Mesh(new THREE.BoxGeometry(Math.max(...xs)-Math.min(...xs)-inset*2,2.2,Math.max(...ys)-Math.min(...ys)-inset*2),mat('#8a6f47'));
      car.position.set((Math.min(...xs)+Math.max(...xs))/2,1.14,-(Math.min(...ys)+Math.max(...ys))/2);
      car.add(new THREE.LineSegments(new THREE.EdgesGeometry(car.geometry),new THREE.LineBasicMaterial({color:'#4a3a22'})));
      identify(car,f,{id:'elevator-car',label:'Elevator car (schematic)',type:'elevator car',status:'illustrative',notes:'Car size and position are illustrative.'});lifts.add(car);
    }
  }
  // Keep the sidewalk at its drawing elevation, rebased with the selected floor in a single-floor view.
  function streetY() {
    const f=data.floors.find(f=>f.key==='floor1');
    const origin=data.floors.find(level=>level.key===chosen)?.elevation_m??0;
    return f.elevation_m-origin+(data.street_elevation_m??-(f.slab_thickness_m+.02));
  }
  // Level heights beside the street front: a pole with a mark for each level and the storey heights between floors.
  let heights=null;
  function buildHeights() {
    const levels=data.floors.filter(f=>f.metric).sort((a,b)=>a.elevation_m-b.elevation_m),f1=data.floors.find(f=>f.key==='floor1');
    if(!f1||data.focused_stair||levels.length<2)return null;
    const group=new THREE.Group(),street=data.street_elevation_m,datum=street??0,ink='#2f5d6b',material=new THREE.LineBasicMaterial({color:ink,depthTest:false});
    const x=Math.min(...levels.map(f=>f.bounds[0]))-1.6,z=-(f1.bounds[1]-.4);
    const signed=v=>(v>=0?'+':'−')+Math.abs(v).toFixed(2)+' m';
    const feet=v=>{const inches=Math.round(v/.0254),a=Math.abs(inches);return (inches<0?'−':'')+Math.floor(a/12)+' ft '+a%12+' in';};
    const stroke=points=>{const l=new THREE.Line(new THREE.BufferGeometry().setFromPoints(points.map(p=>new THREE.Vector3(...p))),material);l.renderOrder=11;group.add(l);};
    // Each figure is a sprite of fixed screen size on its side of the pole, so that it stays readable at any zoom.
    const tag=(text,y,side)=>{
      const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d'),font='600 30px system-ui';
      ctx.font=font;canvas.width=Math.ceil(ctx.measureText(text).width)+24;canvas.height=44;
      ctx.fillStyle='#ffffffe6';ctx.fillRect(0,0,canvas.width,44);ctx.font=font;ctx.textBaseline='middle';ctx.fillStyle=ink;ctx.fillText(text,12,23);
      const texture=new THREE.CanvasTexture(canvas);textures.push(texture);
      const s=new THREE.Sprite(new THREE.SpriteMaterial({map:texture,depthTest:false,transparent:true,sizeAttenuation:false}));
      s.position.set(x+side*.7,y,z);s.scale.set(.034*canvas.width/44,.034,1);s.center.set(side<0?1:0,.5);s.renderOrder=12;group.add(s);
    };
    const head=(y,direction)=>{const c=new THREE.Mesh(new THREE.ConeGeometry(.09,.28,10),new THREE.MeshBasicMaterial({color:ink,depthTest:false}));c.position.set(x,y-direction*.14,z);c.rotation.x=direction>0?0:Math.PI;c.renderOrder=11;group.add(c);};
    stroke([[x,levels[0].elevation_m,z],[x,levels[levels.length-1].elevation_m,z]]);
    levels.forEach((f,i)=>{
      stroke([[x-.35,f.elevation_m,z],[x+.35,f.elevation_m,z]]);
      tag(`${f.label} · ${signed(f.elevation_m-datum)}${street===undefined?'':' · EL '+feet(f.elevation_m-datum)}`,f.elevation_m,-1);
      const next=levels[i+1];if(!next)return;
      head(next.elevation_m,1);head(f.elevation_m,-1);
      tag(`${(next.elevation_m-f.elevation_m).toFixed(2)} m`,(f.elevation_m+next.elevation_m)/2,1);
    });
    // The sidewalk is the datum. The entry landing is a little above it.
    const extra=street===undefined?[]:[['Sidewalk · 0.00 m · EL 0 ft 0 in',street,-1],...(f1.detail?.entry_stairs||[]).map(s=>[`Entry landing · ${signed(-s.drop_m-street)}`,-s.drop_m,1])];
    extra.forEach(([text,y,side])=>{stroke([[x-.6,y,z],[x+.6,y,z]]);tag(text,y+side*.28,side);});
    group.userData.top=levels[levels.length-1].elevation_m;
    group.visible=false;scene.add(group);return group;
  }
  function visibleFloors() { return data.floors.filter(f=>f.metric&&levelShown(f.key)); }
  function buildExterior() {
    if(!data.exterior_facade||data.focused_stair)return null;
    const group=new THREE.Group();group.name='Photographic exterior study';group.visible=false;scene.add(group);
    const materials=new Map(),floorGroups=new Map();group.userData.floorGroups=floorGroups;
    const library=data.exterior_materials||{};
    // The main street opening: its closed door panel and glazing bars give way to the open leaves in VR.
    const main=data.exterior_facade.windows?.find(w=>w.plane==='front'&&w.door&&!w.service);
    const inMain=p=>main&&p.plane==='front'&&['Exterior door','Window joinery'].includes(p.label)&&p.polygons.every(q=>q.e.every(([u,z])=>
      Math.abs(u-main.center_m)<=main.width_m/2+.01&&z>=main.bottom_m-.01&&z<=main.top_m+.01));
    // Materials stay separate per level: each level has its own cutaway clipping plane.
    const material=(color,key,textureId)=>{
      const id=key+(textureId||color);
      if(!materials.has(id))materials.set(id,textureId?texturedMaterial(textureId,color):mat(color));
      return materials.get(id);
    };
    // Sloped and flat roof surfaces carry no UVs; lay the texture along the slope.
    const surfaceUv=geometry=>{
      const p=geometry.attributes.position,a=new THREE.Vector3().fromBufferAttribute(p,0),b=new THREE.Vector3().fromBufferAttribute(p,1),c=new THREE.Vector3().fromBufferAttribute(p,2);
      const normal=b.clone().sub(a).cross(c.clone().sub(a)).normalize();
      let u=new THREE.Vector3(0,1,0).cross(normal);if(u.lengthSq()<1e-6)u.set(1,0,0);u.normalize();
      const v=normal.clone().cross(u),uv=[];
      for(let i=0;i<p.count;i++){const q=new THREE.Vector3().fromBufferAttribute(p,i);uv.push(q.dot(u),q.dot(v));}
      geometry.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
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
      const textureId=library[p.material]?p.material:null;
      if(p.plane==='plan')shape=mesh(p.polygons,p.bottom_m,p.top_m,material(p.color,key,textureId));
      else if(p.plane==='surface'){
        const vertices=p.vertices_m.map(v=>new THREE.Vector3(v[0],v[2],-v[1]));
        const triangles=[];for(let i=1;i<vertices.length-1;i++)triangles.push(vertices[0],vertices[i],vertices[i+1]);
        const geometry=new THREE.BufferGeometry().setFromPoints(triangles);geometry.computeVertexNormals();
        if(textureId)surfaceUv(geometry);
        shape=new THREE.Mesh(geometry,material(p.color,key,textureId));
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
        geometry.computeVertexNormals();shape=new THREE.Mesh(geometry,material(p.color,key,textureId));
      }
      shape.name=p.label;floorGroup.add(shape);
      if(inMain(p)){shape.userData.mainEntrance=true;entranceLeaves.push(shape);}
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
      g.visible=levelShown(key);
      g.position.y=display.position.y-f.elevation_m;
      g.userData.clipPlane.constant=display.position.y+1.1;
      const planes=$('#cutaway').checked?[g.userData.clipPlane]:[];
      g.traverse(o=>{if(o.material){
        if((o.material.clippingPlanes?.length||0)!==planes.length)o.material.needsUpdate=true;
        o.material.clippingPlanes=planes;
      }});
    });
    // Stair guide lines are study aids; a walk shows the stairs themselves.
    building.visible=true;routes.visible=!walk?.active;
    $('#exterior-evidence').hidden=!active;
    $('#interior-evidence').hidden=false;
    $('.legend').hidden=Boolean(data.focused_stair);
    $('#counts').hidden=false;$('#exterior-counts').hidden=!active;
    $('#exterior-note').hidden=!active;
    $('#exterior-note').textContent=active?data.exterior_facade.status:'';
    if(chosen==='all'&&mode==='3d'&&!walk?.active){
      $('#view-title').textContent=active?'The house · exterior study':buildingTitle();
      $('#view-subtitle').textContent=active?'Drag to orbit · scroll to zoom · arrow keys to move':'Drag to orbit · scroll to zoom · arrow keys to move · select a room or opening';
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
  function updateStreet() {
    const context=$('#surroundings');
    context.parentElement.hidden=!surroundings;
    context.disabled=!surroundings||mode!=='3d';
    if(surroundings){
      surroundings.visible=!context.disabled&&context.checked;
      surroundings.position.y=streetY();
    }
    const toggle=$('#street-level');
    toggle.parentElement.hidden=!streetLevel;
    toggle.disabled=!streetLevel||chosen!=='all'||mode!=='3d';
    if(streetLevel){
      streetLevel.position.y=streetY();
      streetLevel.visible=!toggle.disabled&&toggle.checked&&!surroundings?.visible;
    }
    dirty=true;
  }
  // Exterior textures are plan-view tiles sized in metres; UVs are already in metres.
  const exteriorTextures=new Map();
  function texturedMaterial(id,fallback) {
    const item=(data.exterior_materials||{})[id];if(!item)return mat(fallback);
    if(!exteriorTextures.has(id)){
      const map=new THREE.TextureLoader().load(item.url,()=>{dirty=true;});
      map.encoding=THREE.sRGBEncoding;map.wrapS=map.wrapT=THREE.RepeatWrapping;map.anisotropy=8;map.repeat.set(1/item.size_m[0],1/item.size_m[1]);
      exteriorTextures.set(id,map);
    }
    return new THREE.MeshLambertMaterial({map:exteriorTextures.get(id),side:THREE.DoubleSide});
  }
  function buildSurroundings() {
    const f=data.floors.find(f=>f.key==='floor1'&&f.metric);
    if(!f||!data.exterior_facade||data.focused_stair)return null;
    const group=new THREE.Group();group.name='Street and context massing';group.visible=false;scene.add(group);
    // Local origin is street level. Front is minimum plan Y; the street lies beyond it.
    const b=data.exterior_facade.bounds_m,x0=b[0],x1=b[3],front=-b[5],rear=-b[2];
    const west=x0-46,east=x1+34,{walk,kerb,road}=street,far=front-walk-kerb-road;
    const rect=(xa,ya,xb,yb)=>({e:[[xa,ya],[xb,ya],[xb,yb],[xa,yb]],h:[]});
    // Solid earth down to the lowest level, so the areas below the street stay hidden from the side.
    const depth=Math.min(...data.floors.filter(l=>l.metric).map(l=>l.elevation_m-l.slab_thickness_m))-f.elevation_m-.4-(data.street_elevation_m||0),earth=mat('#77726a');
    const slab=(polygon,high,id,color)=>{const m=mesh([polygon],depth,high,[texturedMaterial(id,color),earth]);group.add(m);return m;};
    // Opaque ground with an opening for the house, its areas and the rear yard.
    const lot=rect(west,front,east,rear+44);lot.h.push([[x0,front],[x0,rear],[x1,rear],[x1,front]]);
    slab(lot,0,'yard-paving','#8c8d86');
    // The near sidewalk reaches the street front. Each sunken areaway is a notch in it.
    const face=front+.68,wells=data.floors.flatMap(l=>(l.street_doors||[]).filter(d=>d.areaway&&d.along==='x'&&d.out<0)
      .map(d=>[d.door_m[0]-.22,d.door_m[1]+.22,d.wall_m-.32-d.areaway.depth_m])).sort((p,q)=>q[0]-p[0]);
    const nearWalk=[[west,front-walk],[east,front-walk],[east,front],[x1,front],[x1,face]];
    wells.forEach(([a,b,low])=>nearWalk.push([b,face],[b,low],[a,low],[a,face]));
    nearWalk.push([x0,face],[x0,front],[west,front]);
    slab({e:nearWalk,h:[]},0,'sidewalk-concrete','#b3b0a8');
    // Main entrance: the sunken landing behind the street doors faces this sidewalk.
    const entry=f.detail?.entry_stairs?.[0];
    if(entry&&entry.along==='y'&&entry.low_m<entry.head_m&&entry.low_m>face&&data.street_elevation_m!==undefined){
      const [d0,d1]=entry.door_m,sill=-entry.drop_m-data.street_elevation_m;
      // Derived surface: the plans leave no floor between the sidewalk edge and the landing, inside the door opening only.
      const threshold=mesh([rect(d0,face-.02,d1,entry.low_m+.02)],depth,sill,mat('#d9d2c0'));
      threshold.name='Main entrance threshold (derived)';threshold.userData.walkable=true;group.add(threshold);
      // Start on the footpath three metres out from the facade, centred on the doors and facing them.
      entrance={key:f.key,x:(d0+d1)/2,y:face-3,offset:data.street_elevation_m,yaw:0,face,door:[d0,d1],stair:entry};
    }
    slab(rect(west,front-walk-kerb,east,front-walk),0,'curb-granite','#9a9a98');
    const asphaltTop=-.15;
    const asphalt=slab(rect(west,far,east,front-walk-kerb),asphaltTop,'asphalt','#4b4d50');
    // Keep the marking coplanar with the asphalt. A depth bias draws the paint over it.
    const canvas=document.createElement('canvas');canvas.width=1024;canvas.height=256;
    const ctx=canvas.getContext('2d'),streetName='71st Street';
    ctx.font='bold 182px Arial, sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.fillStyle='#eeeae0';ctx.fillText(streetName,512,128,960);
    const paintMap=new THREE.CanvasTexture(canvas);paintMap.encoding=THREE.sRGBEncoding;paintMap.anisotropy=8;
    const paint=new THREE.Mesh(new THREE.PlaneGeometry(14,3.5),new THREE.MeshLambertMaterial({
      map:paintMap,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2
    }));
    paint.name=streetName;
    // Place the text between the foreground tree canopies in the outside view.
    paint.position.set(x0-14,far+road/2+1.2,asphaltTop-depth);
    asphalt.add(paint);
    slab(rect(west,far-kerb,east,far),0,'curb-granite','#9a9a98');
    slab(rect(west,far-kerb-walk,east,far-kerb),0,'sidewalk-concrete','#b3b0a8');
    slab(rect(west,far-kerb-walk-14,east,far-kerb-walk),0,'yard-paving','#8c8d86');
    // Street trees: two flank the entrance in the photographs; the rest are context.
    const bark=mat('#5d4b3b'),leaves=['#4c7741','#5c8a4b','#3f6a3a'].map(c=>{const m=mat(c);m.flatShading=true;return m;});
    const tree=(x,y,height,seed)=>{
      const t=new THREE.Group(),trunk=new THREE.Mesh(new THREE.CylinderGeometry(.11,.17,height*.5,8),bark);trunk.position.y=height*.25;t.add(trunk);
      for(let i=0;i<5;i++){
        const a=seed*1.7+i*2.399,r=height*(.2+.05*((seed*7+i*3)%4)/3);
        const blob=new THREE.Mesh(new THREE.IcosahedronGeometry(r,1),leaves[(seed+i)%3]);
        blob.position.set(Math.cos(a)*height*.13*(i?1:0),height*(.56+.09*(i%3)),Math.sin(a)*height*.13*(i?1:0));blob.scale.y=.85;t.add(blob);
      }
      const pit=mesh([rect(x-.6,y-.6,x+.6,y+.6)],0,.012,mat('#57503f'));group.add(pit);
      t.position.set(x,0,-y);group.add(t);
    };
    const near=front-walk+.9,opposite=far-kerb-.9,width=x1-x0;
    [[x0+width*.17,near,9.5,1],[x1-width*.17,near,10.5,2],[x0-9,near,8.5,3],[x0-24,near,9,4],[x1+10,near,8,5],[x1+24,near,9.5,6],
     [x0-16,opposite,9,7],[x0+width*.5,opposite,10,8],[x1+15,opposite,8.5,9],[x0-34,opposite,9.5,10]].forEach(t=>tree(...t));
    // Ghost massing of the adjoining buildings. Sizes are illustrative, not surveyed.
    const ghost=mat('#93a0a5',.16);ghost.depthWrite=false;const outline=new THREE.LineBasicMaterial({color:'#6d7b80',transparent:true,opacity:.55});
    const massing=(polygon,height,label)=>{
      const m=mesh([polygon],.02,height,ghost);m.name=label;m.renderOrder=3;m.add(new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry),outline));group.add(m);
    };
    massing(rect(x0-24,front+.2,x0-.08,front+31),27,'West neighbour (context massing)');
    massing(rect(x1+.08,front+.3,x1+7.7,front+21),18.5,'East neighbour (context massing)');
    massing(rect(x1+7.8,front+.5,x1+15.2,front+20),20,'Second east neighbour (context massing)');
    massing(rect(x0-20,rear+8,x1+14,rear+32),52,'Rear apartment block (context massing)');
    return group;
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
    const showInteriorReview=wallReviewToggle.checked && levelShown('floor6') && !walk?.active;
    for(const entry of wallReviewLegend)entry.hidden=!showInteriorReview;
    const metricFloors=data.floors.filter(f=>f.metric);
    // Open the stack around Floor 1 so the entrance stays aligned with the sidewalk.
    const separationOrigin=Math.max(0,metricFloors.findIndex(f=>f.key==='floor1'));
    metricFloors.forEach((f,i)=>{
      const g=groups.get(f.key);g.group.visible=levelShown(f.key);
      const review=g.wallReview && showInteriorReview;
      if(g.wallReview){
        g.wallReview.visible=!!review;
        g.wallReview.scale.y=$('#cutaway').checked?Math.min(1.1,interiorReview.height_m)/interiorReview.height_m:1;
        g.walls.children.forEach(w=>{w.visible=!review||w.userData.parapet;});
      }
      if(g.lifts)g.lifts.visible=$('#elevator').checked;
      g.group.position.y=chosen==='all'?f.elevation_m+($('#exploded').checked?(i-separationOrigin)*4.5:0):0;
      g.infill.visible=!review&&!data.focused_stair&&chosen==='all'&&!$('#exploded').checked&&!$('#cutaway').checked;
      // The joined view already carries the walls up to the next slab.
      if(g.courtRoofs){g.courtRoofs.visible=!$('#cutaway').checked;g.courtBands.forEach(b=>{b.visible=!g.infill.visible;});}
      if(g.number)g.number.visible=$('#floor-numbers').checked&&!vrActive;
      g.objects.visible=$('#objects').checked;g.cameras.visible=$('#cameras').checked;g.names.visible=$('#labels').checked;
      if(g.serviceOutlines)g.serviceOutlines.visible=$('#service-outlines').checked;
      if(g.mechanical)g.mechanical.visible=$('#mechanical').checked;
      g.overlays.visible=!vrActive;
    });
    // The main street doors stand open in VR.
    entranceLeaves.forEach(m=>{m.visible=!vrActive;});
    // Heights belong to the joined building: separated floors have no true spacing.
    const mark=$('#heights');mark.parentElement.hidden=!heights;mark.disabled=!heights||chosen!=='all'||mode!=='3d';
    if(heights)heights.visible=!mark.disabled&&mark.checked&&!$('#exploded').checked;
    updateExterior();rebuildRoutes();updateStreet();walkLevelCache=null;dirty=true;
  }
  function fit(top=false,view=null) {
    lastTop=top;userView=false;camera.fov=studyFov;
    const floors=visibleFloors();if(!floors.length)return;
    const bounds=new THREE.Box3();floors.forEach(f=>{const g=groups.get(f.key),[x,y,xx,yy]=f.bounds,z=g.group.position.y,[low,top]=f.vertical_bounds_m||[0,f.wall_height_m];
      const high=g.courtRoofs?.visible?Math.max(top,...f.court_roofs.map(r=>r.cap.apex_m)):top;
      bounds.expandByPoint(new THREE.Vector3(x,z+low,-yy));bounds.expandByPoint(new THREE.Vector3(xx,z+high,-y));});
    if(exterior?.visible){exterior.updateMatrixWorld(true);exterior.userData.floorGroups.forEach(g=>{if(g.visible)bounds.union(new THREE.Box3().setFromObject(g));});}
    const center=bounds.getCenter(new THREE.Vector3()), size=bounds.getSize(new THREE.Vector3());
    const direction=top?new THREE.Vector3(0,1,.0001).normalize():(view||new THREE.Vector3(.95,.75,1.15)).clone().normalize();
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
  // Walk-through: an eye-level camera on joined floors with full-height walls.
  const walkHint='W/S or ↑/↓ walk · A/D sidestep · ←/→ or drag to look · Shift runs · PgUp/PgDn change level · double-click a floor to go there · Esc leaves';
  // Wall faces, closet sides and stair rails that stop the walker, as plan segments with a height band.
  function walkSegments(f) {
    const out=[],ring=(r,low,high)=>{for(let i=0;i<r.length;i++){const a=r[i],b=r[(i+1)%r.length];out.push([a[0],a[1],b[0],b[1],low,high]);}};
    const solid=w=>w.polygons.forEach(p=>{ring(p.e,w.bottom_m,w.top_m);p.h.forEach(h=>ring(h,w.bottom_m,w.top_m));});
    f.walls.forEach(solid);(f.stacked_wall_infill||[]).forEach(solid);(f.closets||[]).forEach(c=>c.walls.forEach(solid));
    // Rail points are [x,y,height]. The detailed grand stair is in feet.
    const rails=(s,unit)=>s.rails.forEach(points=>{for(let i=1;i<points.length;i++){const a=points[i-1],b=points[i];
      out.push([a[0]*unit,a[1]*unit,b[0]*unit,b[1]*unit,Math.min(a[2],b[2]),Math.max(a[2],b[2])+s.rail_height_m]);}});
    for(const s of [f.spiral_staircase,f.service_staircase])if(s)rails(s,1);
    if(f.detail?.staircase)rails(f.detail.staircase,.3048);
    return out;
  }
  const standable=new Set(['ExtrudeGeometry','BoxGeometry','BufferGeometry']);
  function groundMeshes(key) {
    const g=groups.get(key);
    if(!g.groundMeshes){g.groundMeshes=[];g.ground.forEach(root=>root.traverse(m=>{if(m.isMesh&&standable.has(m.geometry.type))g.groundMeshes.push(m);}));}
    return g.groundMeshes;
  }
  // Shown levels, lowest first, with the world bounds of each standing surface. Rebuilt after each layout change.
  function walkLevels() {
    if(!walkLevelCache){
      scene.updateMatrixWorld(true);
      const box=new THREE.Box3(),bounds=m=>{box.setFromObject(m);return [m,box.min.x,box.min.y,box.min.z,box.max.x,box.max.y,box.max.z];};
      walkLevelCache=data.floors.filter(f=>f.metric&&groups.get(f.key).group.visible)
        .map(f=>{const g=groups.get(f.key),ground=groundMeshes(f.key);return {key:f.key,floor:f,base:g.group.position.y,ground,boxes:ground.map(bounds),blockers:[g.walls,g.infill,g.closets].filter(o=>o.visible)};}).sort((a,b)=>a.base-b.base);
    }
    return walkLevelCache;
  }
  // Sidewalks and roadway, when the surroundings show. Ghost massing and trees are not ground.
  let streetGround=null;
  const walkStreet=()=>surroundings?.visible?streetGround||(streetGround=surroundings.children.filter(m=>m.isMesh&&(m.userData.walkable||m.geometry.type==='ExtrudeGeometry'&&!m.name))):[];
  // Area centroid of a plan ring: [x, y, area].
  const centroid=ring=>{
    let a=0,x=0,y=0;
    for(let i=0,j=ring.length-1;i<ring.length;j=i++){const p=ring[j],q=ring[i],c=p[0]*q[1]-q[0]*p[1];a+=c;x+=(p[0]+q[0])*c;y+=(p[1]+q[1])*c;}
    return Math.abs(a)<1e-9?[ring[0][0],ring[0][1],0]:[x/(3*a),y/(3*a),Math.abs(a)/2];
  };
  // Places to start on a level: the selected feature, the head of the entry steps, then the largest rooms.
  function walkSpots(f) {
    const spots=[],feature=selectedMesh?.userData.floorKey===f.key?selectedMesh.userData.feature:null;
    const ring=feature&&(feature.polygons?.[0]?.e||feature.points);
    if(ring?.length>2)spots.push(centroid(ring));
    (f.detail?.entry_stairs||[]).forEach(s=>{const u=s.head_m+Math.sign(s.head_m-s.foot_m)*.9,v=(s.side_m[0]+s.side_m[1])/2;spots.push(s.along==='y'?[v,u]:[u,v]);});
    f.spaces.filter(s=>s.polygons.length).map(s=>centroid(s.polygons[0].e)).sort((a,b)=>b[2]-a[2]).forEach(c=>spots.push(c));
    return spots;
  }
  // Plan pixels from building metres: [a,b,c,d,e,f] with px=a*x+b*y+c and py=d*x+e*y+f.
  // Fitted from the saved outlines, which the scene holds in both frames.
  const planFits=new Map();
  function planFit(f) {
    if(!planFits.has(f.key)){
      const S=[[0,0,0],[0,0,0],[0,0,0]],bx=[0,0,0],by=[0,0,0];
      const add=(m,p)=>{const v=[m[0],m[1],1];for(let i=0;i<3;i++){for(let j=0;j<3;j++)S[i][j]+=v[i]*v[j];bx[i]+=v[i]*p[0];by[i]+=v[i]*p[1];}};
      f.spaces.forEach(s=>s.polygons.forEach((p,i)=>{const q=s.source_polygons?.[i];if(q&&q.e.length===p.e.length)p.e.forEach((m,k)=>add(m,q.e[k]));}));
      f.objects.forEach(o=>{if(o.points_px?.length===o.points.length)o.points.forEach((m,k)=>add(m,o.points_px[k]));});
      const det=m=>m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1])-m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0])+m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0]);
      const d=det(S),solve=b=>[0,1,2].map(k=>det(S.map((r,i)=>r.map((v,j)=>j===k?b[i]:v)))/d);
      planFits.set(f.key,Math.abs(d)<1e-9?null:[...solve(bx),...solve(by)]);
    }
    return planFits.get(f.key);
  }
  // Walk minimap: the source plan of the level underfoot, the walker and the view cone.
  // The cone shows the heading and the horizontal field of view. Walls do not clip it.
  let walkMap=null;
  function updateWalkMap() {
    const box=$('#walk-map'),level=walk?.active?walk.level:null,fit=level&&planFit(level.floor);
    box.hidden=!fit;if(!fit)return;
    const f=level.floor,px=(x,y)=>[fit[0]*x+fit[1]*y+fit[2],fit[3]*x+fit[4]*y+fit[5]];
    if(walkMap?.key!==f.key){
      const [w,h]=f.dimensions_px,angle=f.display_rotation_clockwise_deg||0,r=angle*Math.PI/180,c=Math.cos(r),s=Math.sin(r);
      // Show the level's extent with a margin, turned as in Source plan.
      const [x0,y0,x1,y1]=f.bounds,pad=1.2,scale=Math.hypot(fit[0],fit[3]);
      const corners=[[x0-pad,y0-pad],[x1+pad,y0-pad],[x1+pad,y1+pad],[x0-pad,y1+pad]].map(p=>px(...p)).map(([x,y])=>[c*x-s*y,s*x+c*y]);
      const xs=corners.map(p=>p[0]),ys=corners.map(p=>p[1]),left=Math.min(...xs),top=Math.min(...ys),width=Math.max(...xs)-left,height=Math.max(...ys)-top;
      const svg=svgElement('svg',{viewBox:`${left} ${top} ${width} ${height}`,role:'img','aria-label':f.label+' source plan with your position and view'});
      const content=svgElement('g',{transform:`rotate(${angle})`});
      const cone=svgElement('path',{fill:'#d9622b','fill-opacity':'.3',stroke:'#b0481a','stroke-width':scale*.06,'stroke-linejoin':'round'});
      const dot=svgElement('circle',{r:scale*.32,fill:'#b0481a',stroke:'#fff','stroke-width':scale*.1});
      content.append(svgElement('image',{href:f.trace_url,width:w,height:h}),cone,dot);svg.append(content);
      box.replaceChildren(svg);box.style.aspectRatio=width+' / '+height;
      walkMap={key:f.key,cone,dot};
    }
    const {x,y,yaw}=walk.state,half=Math.atan(Math.tan(camera.fov*Math.PI/360)*camera.aspect),reach=4.5,points=[px(x,y)];
    for(let i=0;i<=10;i++){const a=yaw-half+half*i/5;points.push(px(x-Math.sin(a)*reach,y+Math.cos(a)*reach));}
    walkMap.cone.setAttribute('d','M'+points.map(p=>p[0].toFixed(1)+','+p[1].toFixed(1)).join('L')+'Z');
    walkMap.dot.setAttribute('cx',points[0][0].toFixed(1));walkMap.dot.setAttribute('cy',points[0][1].toFixed(1));
  }
  function walkLayout(exploded,cutaway) {
    $('#exploded').checked=exploded;
    if($('#cutaway').checked!==cutaway){$('#cutaway').checked=cutaway;data.floors.filter(f=>f.metric).forEach(rebuildWalls);}
    updateVisibility();
  }
  // spot is a picked floor point: {key, x, y, offset}. Without it the walk starts on the chosen or selected level.
  function setWalk(on,spot) {
    // During VR the session owns the walk: leaving the walk ends the session, which then restores the desktop.
    if(xr?.presenting){if(!on)xr.end();return false;}
    if(!walk||on===walk.active)return false;
    const button=$('#walk'),show=()=>{button.setAttribute('aria-pressed',String(walk.active));button.classList.toggle('active',walk.active);document.body.classList.toggle('walking',walk.active);updateWalkMap();};
    if(on){
      if(mode!=='3d')setMode('3d');
      const metric=data.floors.filter(f=>f.metric);
      const key=spot?.key||(chosen!=='all'?chosen:selectedMesh?.userData.floorKey)||(metric.some(f=>f.key==='floor1')?'floor1':metric[0].key);
      const floor=metric.find(f=>f.key===key);if(!floor)return false;
      const spots=spot?[[spot.x,spot.y]]:walkSpots(floor);
      walkSaved={chosen,exploded:$('#exploded').checked,cutaway:$('#cutaway').checked,position:camera.position.clone(),target:controls.target.clone(),fov:camera.fov,userView,lastTop};
      if(hiddenLevels.delete(key)){syncLevelToggles();writeRoute();}
      if(chosen!=='all')setFloor('all');
      walkLayout(false,false);
      if(!walk.start(key,spots,spot?.offset,spot?.facing)){
        endWalk();$('#view-subtitle').textContent='No free floor to stand on at this level.';return false;
      }
      for(const id of ['exploded','cutaway'])$('#'+id).disabled=true;
      controls.enabled=false;userView=true;updateVisibility();routes.visible=false;show();button.blur();
    }else{endWalk();show();}
    dirty=true;return true;
  }
  function endWalk() {
    const s=walkSaved;walkSaved=null;if(!s)return;
    walk.stop();updateWalkMap();
    for(const id of ['exploded','cutaway'])$('#'+id).disabled=false;
    controls.enabled=true;camera.rotation.order='XYZ';
    walkLayout(s.exploded,s.cutaway);
    if(s.chosen!==chosen)setFloor(s.chosen);
    camera.fov=s.fov;camera.position.copy(s.position);controls.target.copy(s.target);camera.updateProjectionMatrix();controls.update();
    userView=s.userView;lastTop=s.lastTop;dirty=true;
  }
  // Immersive VR from the pavement: joined floors at their elevations, full walls, the exterior and the street.
  // Cutaway, labels, camera markers, guides and the heights pole are hidden; their settings come back on exit.
  const vrSettings={exterior:true,surroundings:true,labels:false,cameras:false,heights:false,'service-outlines':false,'street-level':false};
  function prepareVR() {
    if(!entrance||!walk)return {ok:false,reason:'This preview has no street entrance to start from.'};
    issueUI?.cancelPlacement();
    if(walk.active)setWalk(false);
    vrState={boxes:Object.fromEntries(Object.keys(vrSettings).map(id=>[id,$('#'+id).checked])),hidden:[...hiddenLevels],review:wallReviewToggle.checked};
    hiddenLevels.clear();syncLevelToggles();
    Object.entries(vrSettings).forEach(([id,value])=>{$('#'+id).checked=value;});
    wallReviewToggle.checked=false;vrActive=true;
    const {key,x,y,offset,yaw}=entrance;
    if(!setWalk(true,{key,x,y,offset,facing:{yaw,pitch:0}})){
      restoreVR();
      return {ok:false,reason:'The pavement start point has no clear, supported ground. Check the sidewalk and entrance geometry.'};
    }
    return {ok:true,spawn:{key,x,y,offset,yaw}};
  }
  function restoreVR() {
    const s=vrState;vrState=null;if(!s)return;
    vrActive=false;
    setWalk(false);
    Object.entries(s.boxes).forEach(([id,value])=>{$('#'+id).checked=value;});
    wallReviewToggle.checked=s.review;
    hiddenLevels.clear();s.hidden.forEach(k=>hiddenLevels.add(k));syncLevelToggles();writeRoute();
    updateVisibility();
    // The canvas may have changed size while the headset presented.
    renderWidth=renderHeight=0;resize(true);dirty=true;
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
      if(!$('#objects').checked&&!isArchitectural(a.type))return;
      const lineShape=['door','window'].includes(a.type), points=a.points_px||a.points;
      const el=svgElement(lineShape?'polyline':'polygon',{points:points.map(p=>p.join(',')).join(' '),fill:lineShape?'none':isWall(a.type)?'#335e5e':'#c19a55','fill-opacity':'.25',stroke:a.type==='door'?'#2d8c79':'#8a633a','stroke-width':lineShape?6:2,tabindex:0});
      el.onclick=e=>{e.stopPropagation();selectFeature(f,a);};el.onkeydown=e=>{if(e.key==='Enter')el.onclick(e);};content.append(el);
    });
    if(f.key==='floor6' && interiorReview && wallReviewToggle.checked){
      for(const run of interiorReview.footprints){
        const d=run.polygons_px.map(p=>[p.e,...p.h].map(r=>'M'+r.map(v=>v.join(',')).join('L')+'Z').join('')).join('');
        if(!d)continue;
        const el=svgElement('path',{d,fill:'#7894c9','fill-opacity':'.65',stroke:'#264474','stroke-width':2,'fill-rule':'evenodd',tabindex:0});
        const title=svgElement('title',{});title.textContent=run.label;el.append(title);
        el.onclick=()=>selectFeature(f,{...run,type:'A-107 wall footprint',status:interiorReview.source,
          notes:'Wall faces picked from the registered A-107 scan. The preview height is provisional.'});
        el.onkeydown=e=>{if(e.key==='Enter')el.onclick();};content.append(el);
      }
    }
    container.append(svg);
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
    writeRoute();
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
    $('#view-subtitle').textContent=metric?'Drag to orbit · scroll to zoom · arrow keys to move · select a room or opening':'Building alignment pending · native saved plan coordinates';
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
    if(value!=='3d')issueUI?.cancelPlacement();
    if(value!=='3d'&&walk?.active)setWalk(false);
    if(value!=='3d'&&canvasOnly)setCanvasOnly(false);
    mode=value;$('#viewport').hidden=value!=='3d';$('#plan-view').hidden=value!=='plan';$('#view-3d').classList.toggle('active',value==='3d');$('#view-plan').classList.toggle('active',value==='plan');
    updateVisibility();
    $('#canvas-only').disabled=value!=='3d'||!renderer;
    $('#webgl-error').hidden=Boolean(renderer)||value==='plan';
    if(value==='plan'){const f=data.floors.find(f=>f.key===(chosen==='all'?data.floors[0].key:chosen));drawPlan(f);$('#view-title').textContent=f.label+' · source plan';}
    else {const f=data.floors.find(f=>f.key===chosen);$('#view-title').textContent=chosen==='all'?buildingTitle():f.label+(f.detail?' · detailed rooms':' · structural study');}
    updateExterior();
    issueUI?.render();resize();dirty=true;
  }
  function resize(preserveView=false) {
    if(renderer?.xr.isPresenting)return;
    const width=host.clientWidth, height=host.clientHeight;
    if(!renderer||!width||!height||(width===renderWidth&&height===renderHeight))return;
    renderWidth=width;renderHeight=height;
    const previous=camera.aspect;
    camera.aspect=width/height;
    camera.updateProjectionMatrix();
    renderer.setSize(width,height);
    if(controls&&!preserveView&&!canvasOnly&&!preserveCanvasView&&!userView&&Math.abs(camera.aspect-previous)>.05)fit(lastTop);
    // The view cone follows the canvas shape.
    if(walk?.active)updateWalkMap();
    dirty=true;
  }
  function renderFrame() {
    // XR frames render in the animation loop, every frame.
    if(!dirty||mode!=='3d'||!renderWidth||!renderHeight||renderer.xr.isPresenting)return;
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
  function issueHit(placing) {
    scene.updateMatrixWorld(true);
    const candidates=new Map();
    for(const [key,{group}] of groups)group.traverseVisible(object=>{
      if(object.isMesh&&(!placing||!object.userData.issueId)&&
        [object.material].flat().some(material=>material.visible&&material.opacity>0))candidates.set(object,key);
    });
    const hit=raycaster.intersectObjects([...candidates.keys()])[0];
    if(!hit)return null;
    const floor=candidates.get(hit.object);
    return {hit,floor};
  }
  function issuePin({hit,floor}) {
    const viewFloor=walk?.active?walk.level.key:floor, group=groups.get(viewFloor).group;
    const target=walk?.active?camera.getWorldDirection(new THREE.Vector3()).add(camera.position):controls.target.clone();
    const view={floor:viewFloor,selection:chosen,hidden:[...hiddenLevels],
      position:group.worldToLocal(camera.position.clone()).toArray(),target:group.worldToLocal(target).toArray(),
      fov:camera.fov,exploded:$('#exploded').checked,cutaway:$('#cutaway').checked};
    if(walk?.active){
      const {feet,yaw,pitch}=walk.state;
      view.walk={offset:feet-walk.level.base,yaw,pitch};
    }
    return {floor,point:groups.get(floor).group.worldToLocal(hit.point).toArray(),view};
  }
  function restoreIssueView({view}) {
    if(!groups.has(view.floor)||(view.selection!=='all'&&!groups.has(view.selection)))return 'This viewpoint needs a level absent from the preview.';
    setWalk(false);
    hiddenLevels.clear();view.hidden.forEach(key=>hiddenLevels.add(key));
    syncLevelToggles();setFloor(view.selection);setMode('3d');walkLayout(view.exploded,view.cutaway);
    const [x,,z]=view.position;
    if(view.walk&&setWalk(true,{key:view.floor,x,y:-z,offset:view.walk.offset,facing:view.walk}))return 'Walkthrough viewpoint restored.';
    const group=groups.get(view.floor).group;
    scene.updateMatrixWorld(true);
    const damping=controls.enableDamping;
    controls.enableDamping=false;controls.update();
    camera.position.copy(group.localToWorld(new THREE.Vector3().fromArray(view.position)));
    controls.target.copy(group.localToWorld(new THREE.Vector3().fromArray(view.target)));
    camera.fov=view.fov;camera.updateProjectionMatrix();controls.update();controls.enableDamping=damping;
    userView=true;dirty=true;
    return view.walk?'Saved view restored. Walk mode needs clear floor at this spot.':'Viewpoint restored.';
  }
  document.addEventListener('keydown',event=>{
    if(event.key==='Escape'&&issueUI?.cancelPlacement())event.preventDefault();
  },true);
  document.addEventListener('fullscreenchange',()=>{
    if(!document.fullscreenElement&&canvasOnly)setCanvasOnly(false);
    resize(true);
  });
  document.addEventListener('keydown',event=>{
    if(event.defaultPrevented||event.repeat||event.ctrlKey||event.altKey||event.metaKey||event.target.closest('input,textarea,select,[contenteditable]:not([contenteditable="false"])'))return;
    if(event.key==='Escape'&&canvasOnly){event.preventDefault();setCanvasOnly(false);}
    else if(event.key.toLowerCase()==='f'&&mode==='3d'&&renderer){event.preventDefault();setCanvasOnly(!canvasOnly);}
    else if(event.key.toLowerCase()==='m'&&mode==='3d'&&issueUI){
      event.preventDefault();if(canvasOnly)setCanvasOnly(false);issueUI.startPlacement();
    }
  });
  // Each level has a button (inspect it alone) and a switch (show it in the whole building).
  const levelRow=(key,label,metric)=>{
    const row=document.createElement('div'),box=document.createElement('input'),b=document.createElement('button');row.className='floor-row';
    box.type='checkbox';box.className='level-toggle';box.dataset.level=key;box.checked=true;box.disabled=!metric;
    box.title=key==='all'?'Show or hide every level':'Show or hide '+label+' in the whole building';box.setAttribute('aria-label',box.title);
    b.className='floor-button';b.dataset.floor=key;b.textContent=label;
    if(!metric){const small=document.createElement('small');small.textContent='Plan only';b.append(small);}
    b.onclick=()=>{setWalk(false);setFloor(key);};
    box.onchange=()=>{
      const keys=key==='all'?data.floors.filter(f=>f.metric).map(f=>f.key):[key];
      keys.forEach(k=>box.checked?hiddenLevels.delete(k):hiddenLevels.add(k));
      syncLevelToggles();
      // From a single-floor view, return to the building; otherwise keep the camera where it is.
      if(chosen!=='all')setFloor('all');else{writeRoute();updateVisibility();}
    };
    row.append(box,b);$('#floor-list').append(row);
  };
  function syncLevelToggles(){
    const metric=data.floors.filter(f=>f.metric),shown=metric.filter(f=>!hiddenLevels.has(f.key)).length;
    document.querySelectorAll('.level-toggle').forEach(box=>{
      if(box.dataset.level==='all'){box.checked=shown>0;box.indeterminate=shown>0&&shown<metric.length;}
      else box.checked=!hiddenLevels.has(box.dataset.level);
    });
  }
  function writeRoute(){
    const route=new URL(location.href);route.hash='floor='+chosen+(hiddenLevels.size?'&hide='+[...hiddenLevels].join(','):'')+(wallReviewToggle.checked?'&walls=f6':'');
    history.replaceState(null,'',route.href);
  }
  levelRow('all',data.focused_stair?'Complete stair':'Whole building',true);
  [...data.floors].reverse().forEach(f=>levelRow(f.key,f.label,f.metric));
  (new URLSearchParams(location.hash.slice(1)).get('hide')||'').split(',').forEach(k=>{if(data.floors.some(f=>f.metric&&f.key===k))hiddenLevels.add(k);});
  syncLevelToggles();
  const pending=data.floors.filter(f=>!f.metric).length;
  if(data.floors.some(f=>f.detail))$('#objects').checked=true;
  $('.nav-note').textContent=data.focused_stair==='service'?'Subcellar–F7, stacked by default. Amber dashes show saved regions; select a floor to compare the fit. Upper roof access remains provisional.':data.focused_stair?'F2–F4, stacked by default. Separate floors to inspect each rise. Source plans retain your saved coordinates.':pending?`${data.floors.length-pending} levels in 3D; ${pending} independent plans.`:
    `${data.floors.length} levels, Subcellar to Roof. Added-level alignment remains provisional. Source plans retain your saved coordinates.`;
  data.notes.forEach(n=>{const li=document.createElement('li');li.textContent=n;$('#notes').append(li);});$('#snapshot').textContent='Snapshot '+data.snapshot_sha256.slice(0,16);
  scene.add(new THREE.HemisphereLight('#ffffff','#9da995',.75));const sun=new THREE.DirectionalLight('#ffffff',.35);sun.position.set(30,70,25);scene.add(sun);
  data.floors.filter(f=>f.metric).forEach(buildFloor);
  const streetLevel=buildStreetLevel();
  heights=buildHeights();
  const exterior=buildExterior();
  const surroundings=buildSurroundings();
  let lastIssuePin=-Infinity;
  try {
    renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});renderer.localClippingEnabled=true;renderer.outputEncoding=THREE.sRGBEncoding;renderer.setPixelRatio(Math.min(devicePixelRatio,2));host.append(renderer.domElement);
    renderer.domElement.addEventListener('webglcontextlost',()=>{$('#webgl-lost').hidden=false;try{if(xr?.presenting)xr.end();}catch(e){console.error(e);}});
    $('#webgl-reload').addEventListener('click',()=>location.reload());
    controls=new THREE.OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.dampingFactor=.12;controls.addEventListener('change',()=>{dirty=true;});controls.addEventListener('start',()=>{userView=true;});
    let down;
    renderer.domElement.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY];});
    renderer.domElement.addEventListener('pointerup',e=>{
      if(e.button!==0||!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>5)return;
      camera.updateMatrixWorld();
      const r=renderer.domElement.getBoundingClientRect();raycaster.setFromCamera(new THREE.Vector2((e.clientX-r.x)/r.width*2-1,-(e.clientY-r.y)/r.height*2+1),camera);
      if(issueUI?.open){
        const picked=issueHit(issueUI.placing), issueId=picked?.hit.object.userData.issueId;
        if(issueUI.placing){
          lastIssuePin=performance.now();
          issueUI.place(picked?issuePin(picked):null);return;
        }
        if(issueId){issueUI.select(issueId);return;}
      }
      const visible=m=>{let p=m;while(p){if(!p.visible)return false;p=p.parent;}return true;};
      const hit=raycaster.intersectObjects(pickable.filter(visible))[0];if(hit){const key=hit.object.userData.floorKey;selectFeature(data.floors.find(f=>f.key===key),hit.object.userData.feature);}
    });
    new ResizeObserver(()=>{resize();renderFrame();}).observe(host);
  } catch(e){$('#webgl-error').hidden=false;console.error(e);}
  if(renderer&&controls&&!data.focused_stair){
    const collision=createWalkCollision();
    data.floors.filter(f=>f.metric).forEach(f=>collision.addFloor(f.key,walkSegments(f)));
    walk=createWalkMode(THREE,{camera,dom:renderer.domElement,collision,levels:walkLevels,extraGround:walkStreet,
      onChange:()=>{dirty=true;updateWalkMap();},onExit:()=>setWalk(false),onLevelKey:direction=>{if(!xr?.presenting)walk.changeLevel(direction,level=>walkSpots(level.floor));},
      onStatus:s=>{$('#view-title').textContent='Walk · '+s.text;$('#view-subtitle').textContent=walkHint;}});
    $('#walk').onclick=()=>setWalk(!walk.active);
    // Double-click a floor to stand there. Outside a walk, this starts one.
    renderer.domElement.addEventListener('dblclick',e=>{
      if(mode!=='3d'||issueUI?.placing||xr?.presenting||performance.now()-lastIssuePin<550)return;
      const spot=walk.pick(e.clientX,e.clientY);if(!spot)return;
      if(walk.active)walk.moveTo(spot.key,spot.x,spot.y,spot.offset);else setWalk(true,spot);
    });
  }
  $('#walk').hidden=!walk;
  // Enter VR: a user click starts the session. Unavailability is explained on the button and on click.
  const vrButton=$('#enter-vr'),vrPosture=$('#vr-posture'),vrNote=$('#vr-note');
  const vrMessage=text=>{vrNote.textContent=text;vrNote.hidden=!text;};
  if(walk&&entrance&&typeof createBuildingXR==='function'){
    renderer.xr.enabled=true;
    xr=createBuildingXR(THREE,{renderer,scene,camera,walk,prepare:prepareVR,restore:restoreVR,onMessage:vrMessage,
      changeLevel:direction=>walk.changeLevel(direction,level=>walkSpots(level.floor))});
    let vrReason='';
    const check=()=>xr.availability().then(a=>{vrReason=a.ok?'':a.reason;vrButton.setAttribute('aria-disabled',String(!a.ok));
      vrButton.title=a.ok?'Start on the East 71st Street footpath. Left stick moves, right stick turns 30°, hold Y to return to the footpath.':a.reason;});
    check();navigator.xr?.addEventListener?.('devicechange',check);
    vrButton.onclick=()=>{
      if(xr.presenting){xr.end();return;}
      if(vrReason){vrMessage(vrReason);return;}
      xr.start(vrPosture.value);
    };
  }
  vrButton.hidden=vrPosture.hidden=!xr;
  if(renderer&&data.review_issues&&location.protocol==='http:'&&location.hostname==='127.0.0.1'){
    issueUI=createBuildingIssues(THREE,{floors:data.floors.filter(f=>f.metric),snapshot:data.snapshot_sha256,
      groupForFloor:key=>groups.get(key)?.group,restoreView:restoreIssueView,repaint:()=>{dirty=true;},canPlace:()=>mode==='3d'});
  }
  $('#view-3d').onclick=()=>setMode('3d');$('#view-plan').onclick=()=>setMode('plan');$('#overview').onclick=()=>{setWalk(false);fit();};$('#top').onclick=()=>{setWalk(false);fit(true);};
  $('#canvas-only').onclick=()=>setCanvasOnly(!canvasOnly);
  $('#cutaway').onchange=()=>{data.floors.filter(f=>f.metric).forEach(rebuildWalls);updateVisibility();};
  // Heights joins the floors and moves the camera with the viewed storey.
  const keepStorey=change=>{
    if(!controls||chosen!=='all'){change();return;}
    let anchor=null,best=Infinity;
    visibleFloors().forEach(f=>{const d=Math.abs(controls.target.y-groups.get(f.key).group.position.y-1.5);if(d<best){best=d;anchor=groups.get(f.key).group;}});
    const before=anchor?anchor.position.y:0;change();
    if(anchor){const shift=anchor.position.y-before;camera.position.y+=shift;controls.target.y+=shift;controls.update();}
  };
  $('#exploded').onchange=updateVisibility;
  $('#street-level').onchange=updateStreet;
  $('#heights').onchange=()=>{if($('#heights').checked&&$('#exploded').checked){$('#exploded').checked=false;keepStorey(updateVisibility);}else updateVisibility();};
  $('#exterior').onchange=updateVisibility;
  $('#surroundings').onchange=updateStreet;
  $('#elevator').parentElement.hidden=!mainShaft;
  $('#elevator').onchange=updateVisibility;
  // Outside view: the joined, full-height exterior from the street, with its surroundings.
  const outside=$('#outside-view');outside.hidden=!exterior;
  const showOutside=on=>{
    const ids=['exterior','surroundings','exploded','cutaway'],set=(id,value)=>{const box=$('#'+id);if(box.checked!==value){box.checked=value;if(id==='cutaway')data.floors.filter(f=>f.metric).forEach(rebuildWalls);}};
    if(!on&&outsideState){ids.forEach(id=>set(id,outsideState[id]));outsideState=null;}
    else if(on){outsideState=outsideState||Object.fromEntries(ids.map(id=>[id,$('#'+id).checked]));set('exterior',true);set('surroundings',true);set('exploded',false);set('cutaway',false);}
    outside.setAttribute('aria-pressed',String(Boolean(outsideState)));outside.classList.toggle('active',Boolean(outsideState));
    if(chosen!=='all')setFloor('all');else updateVisibility();
    if(on&&mode!=='3d')setMode('3d');
  };
  outside.onclick=()=>{
    setWalk(false);
    showOutside(!outsideState);
    if(renderer)fit(false,outsideState?new THREE.Vector3(.62,.34,1):null);
  };
  // Street: a person on the far side of the roadway, facing the street front.
  const streetButton=$('#street-view');streetButton.hidden=!exterior;
  streetButton.onclick=()=>{
    if(!renderer)return;
    setWalk(false);
    showOutside(true);
    const b=data.exterior_facade.bounds_m;
    const x=(b[0]+b[3])/2,front=-b[5],ground=streetY();
    lastTop=false;userView=true;
    camera.fov=64;camera.updateProjectionMatrix();
    camera.position.set(x,ground+1.65,-(front-street.walk-street.kerb-street.road+.6));
    controls.target.set(x,ground+8.5,-front);controls.update();dirty=true;
  };
  $('#service-outlines').parentElement.hidden=!data.floors.some(f=>f.service_fit);
  $('#service-outlines').checked=data.focused_stair==='service';
  $('#service-outlines').onchange=updateVisibility;
  wallReviewToggle.onchange=()=>{
    if(wallReviewToggle.checked){setWalk(false);if(!levelShown('floor6')){setFloor('floor6');return;}}
    writeRoute();updateVisibility();
    if(mode==='plan')drawPlan(data.floors.find(f=>f.key===(chosen==='all'?data.floors[0].key:chosen)));
  };
  $('#mechanical').parentElement.hidden=Boolean(data.focused_stair)||!data.floors.some(f=>f.mechanical);
  $('#mechanical').onchange=updateVisibility;
  ['labels','objects','cameras','floor-numbers'].forEach(id=>{$('#'+id).onchange=()=>{updateVisibility();if(mode==='plan')drawPlan(data.floors.find(f=>f.key===(chosen==='all'?data.floors[0].key:chosen)));};});
  window.addEventListener('hashchange',()=>{setWalk(false);setFloor(floorFromHash());});
  setFloor(floorFromHash());resize();
  if(renderer&&controls){
    // Arrow keys travel over the ground plane. A moved view is the user's own, like a drag.
    const travel=createKeyTravel(THREE,{camera,controls,active:()=>mode==='3d'&&!walk?.active});
    // Paint at the final size before relying on animation frames, which pause in background tabs.
    // One loop serves both: three.js drives it from the window, or from the XR session while the headset presents.
    function animate(time,frame){
      if(xr?.presenting){xr.frame(time,frame);renderer.render(scene,camera);return;}
      // The walker owns the camera; orbit controls would turn it back to their target.
      if(walk?.active){if(walk.step())dirty=true;}
      else{if(travel.step()){userView=true;dirty=true;}controls.update();}
      renderFrame();
    }
    animate();renderer.setAnimationLoop(animate);
  }
  // BUILDING_PREVIEW_READY
})();
