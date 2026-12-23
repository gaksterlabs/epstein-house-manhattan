/* Shared room geometry in building XY feet, with metric height inputs. */
function createRoomGeometry(THREE,data){
  "use strict";
  const ft=1/.3048;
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

  }
  const furnishings=data.presentation?createRoomFurnishings(THREE,data,{mesh,palette,fixtureBox,material}):null;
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
    if (o.fixture_parts) {
      const group = new THREE.Group();
      o.fixture_parts.forEach(p => group.add(mesh(p.polygons, p.bottom_m*ft, p.top_m*ft, material(p.color))));
      return group;
    }
    const custom=furnishings?.render(o);if(custom)return custom;
    const group = new THREE.Group(), bottom = o.bottom_m*ft, top = (o.bottom_m+o.height_m)*ft;
    const bounds = new THREE.Box2().setFromPoints(o.points_ft.map(p => new THREE.Vector2(...p)));
    const width = bounds.max.x-bounds.min.x, depth = bounds.max.y-bounds.min.y, cx=(bounds.min.x+bounds.max.x)/2, cy=-(bounds.min.y+bounds.max.y)/2;
    if (o.style === 'closet') {const hit=material('#ffffff',0);hit.depthWrite=false;group.add(mesh(o.polygons,bottom,top,hit));return group;} // Visible sides/front are generated hosts.
    if (o.style === 'toilet' || o.style === 'sink') { group.add(fixture(o)); return group; }
    const mat = o.color?material(o.color,o.style==='curtain'?.84:1):palette[o.style] || (o.style === 'desk' ? palette.white : o.style === 'painting' ? palette.wood : o.style === 'mirror' ? palette.glass : palette.cabinet);
    if (o.style === 'octagon-table') {
      const oct={e:Array.from({length:8},(_,i)=>{const a=(i+.5)*Math.PI/4;return[cx+width/2*Math.cos(a),-cy+depth/2*Math.sin(a)];}),h:[]};
      group.add(mesh([oct],top-.06*ft,top,palette.wood));
      fixtureBox(group,cx,data.origin_z_ft+top/2,cy,.2*ft,top,.2*ft,palette.brass);
      for(let i=0;i<4;i++){const a=i*Math.PI/2;fixtureBox(group,cx+Math.cos(a)*width*.23,data.origin_z_ft+.06*ft,cy+Math.sin(a)*depth*.23,width*.35,.08*ft,.08*ft,palette.iron);}
    } else if (o.style === 'armchair') {
      const basis=new THREE.Matrix4(),p=o.points_ft,a=p[0],b=p[1],d=p[3],g=new THREE.Group();
      basis.set(b[0]-a[0],0,d[0]-a[0],a[0],0,ft,0,data.origin_z_ft,-(b[1]-a[1]),0,-(d[1]-a[1]),-a[1],0,0,0,1);g.applyMatrix4(basis);
      const seat=o.color?mat:palette.seat;
      fixtureBox(g,.5,.34,.5,.94,.4,.94,seat);fixtureBox(g,.5,.66,.12,1,.34,.24,seat);
      for(const x of [.11,.89])fixtureBox(g,x,.57,.54,.22,.30,.84,seat);
      group.add(g);
    } else if (o.style === 'lamp' || o.style === 'sculpture') {
      fixtureBox(group,cx,data.origin_z_ft+bottom+.03*ft,cy,width*.6,.06*ft,depth*.6,palette.brass);
      fixtureBox(group,cx,data.origin_z_ft+(bottom+top)/2,cy,.08*ft,top-bottom,.08*ft,palette.brass);
      const head=new THREE.Mesh(o.style==='lamp'?new THREE.CylinderGeometry(width*.27,width*.48,(top-bottom)*.4,20):new THREE.SphereGeometry(width*.4,16,12),palette.white);
      head.position.set(cx,data.origin_z_ft+top-(top-bottom)*.2,cy);group.add(head);
    } else if (o.style === 'round-table' || o.style === 'rug') {
      const ellipse={e:Array.from({length:64},(_,i)=>{const a=i*Math.PI/32;return[cx+width/2*Math.cos(a),-cy+depth/2*Math.sin(a)];}),h:[]};
      group.add(mesh([ellipse],o.style==='rug'?bottom:top-.05*ft,top,o.color?mat:o.style==='rug'?palette.seat:palette.wood));
      if(o.style==='round-table')fixtureBox(group,cx,data.origin_z_ft+(bottom+top)/2,cy,.18,top-bottom,.18,palette.dark);
    } else if (o.style === 'sofa') {
      const upholstery=o.color?mat:palette.white;
      group.add(mesh(o.polygons,bottom+.12*ft,bottom+.46*ft,upholstery));
      const p=o.points_ft,a=p[0],b=Math.hypot(p[1][0]-a[0],p[1][1]-a[1])>Math.hypot(p[3][0]-a[0],p[3][1]-a[1])?p[1]:p[3];
      const dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy),nx=-dy/length*.1*ft,ny=dx/length*.1*ft;
      group.add(mesh([{e:[[a[0]+nx,a[1]+ny],[b[0]+nx,b[1]+ny],[b[0]-nx,b[1]-ny],[a[0]-nx,a[1]-ny]],h:[]}],bottom+.4*ft,top,upholstery));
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
  function buildStairs(stairGroup,upperGroup){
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
  }
  function buildHall(hallGroup,upperGroup,cap,showUpper=true,includeUpper=true){
    if(!data.staircase)return;
    const [x0,y0,x1,y1]=data.hall_bounds_ft||data.bounds_ft;
    // Floor insets, sampled only inside the room polygon. A floor-covering texture replaces them.
    if(!(data.hall_floor_covered||data.floor_coverings?.hall_floor_covered))for(let x=x0+1.2;x<x1-.8;x+=2.4)for(let y=y0+1.1;y<y1-.8;y+=2.4){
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
    if(cap>4.4){
      for(const x of [x0+.15*ft,x1-.15*ft]){
        fixtureBox(hallGroup,x,data.origin_z_ft+5.95*ft,cy,.035*ft,2.9*ft,y1-y0-.6*ft,palette.mural);
        for(const h of [4.45,7.45])fixtureBox(hallGroup,x,data.origin_z_ft+h*ft,cy,.08*ft,.05*ft,y1-y0,palette.brass);
      }
    }
    // Low library shelving at the mezzanine edge, schematic photo context.
    if(!includeUpper)return;
    const h=data.staircase.rise_m,group=upperGroup,sz=(y1-y0)*.52;
    fixtureBox(group,x1-.22*ft,data.origin_z_ft+(h+.55)*ft,cy,.42*ft,1.1*ft,sz,palette.wood);
    for(let row=0;row<3;row++)for(let col=0;col<27;col++){
      const mat=[palette.cabinet,palette.iron,palette.seat,palette.brass][(col+row*3)%4];
      fixtureBox(group,x1-.45*ft,data.origin_z_ft+(h+.18+row*.32)*ft,cy-sz/2+(col+.5)*sz/27,.04*ft,.27*ft,sz/30,mat);
    }
    upperGroup.visible=showUpper;
  }
  function doorMesh(door, top){
    const finish=palette.roomDoor||palette.wood;
    // A door onto a sunken landing starts below the floor.
    if(!door.glazed)return mesh(door.leaves,Math.min(0,door.bottom_m||0)*ft,top*ft,finish);
    const group=new THREE.Group();
    group.add(mesh(door.leaves,0,top*ft,palette.glass));
    for(const y of [0,door.top_m*.48,door.top_m-.07]){
      if(top>y)group.add(mesh(door.leaves,y*ft,Math.min(top,y+.065)*ft,finish));
    }
    return group;
  }
  function reviewedFitting(opening, cap, showLeaf=true) {
    const group = new THREE.Group();
    for (const part of opening.fitting_parts) {
      const top = Math.min(part.top_m, cap);
      if (top <= part.bottom_m || part.state === 'closed' || (part.role === 'leaf' && !showLeaf)) continue;
      const finish = part.role === 'glass' ? palette.glass : part.role === 'leaf' ? palette.wood : palette.cabinet;
      group.add(mesh(part.polygons, part.bottom_m*ft, top*ft, finish));
    }
    return group;
  }
  return {mesh,material,palette,objectMesh,doorMesh,reviewedFitting,buildStairs,buildHall,furnishings};
}
/* Coved court roof with an oval glazed lantern. Metres above the room floor; plan Y maps to -Z. */
function createCourtRoof(THREE,r,mat){
  "use strict";
  const [cx,cy]=r.center_m,[a,b]=r.half_m,L=r.lantern,C=r.cap;
  const la=L.axes_m[0]/2,lb=L.axes_m[1]/2,ca=C.axes_m[0]/2,cb=C.axes_m[1]/2;
  const roof=mat('#7c8a86'),frame=mat('#ded8c7'),wall=mat('#e2dccb'),glass=mat('#9cc3c7',.3);glass.depthWrite=false;
  const group=new THREE.Group(),at=(x,y,z)=>new THREE.Vector3(x,z,-y);
  const surface=(points,material)=>{const g=new THREE.BufferGeometry().setFromPoints(points);g.computeVertexNormals();const m=new THREE.Mesh(g,material);group.add(m);return m;};
  const ellipse=(ra,rb,n)=>Array.from({length:n},(_,i)=>[cx+ra*Math.cos(i/n*Math.PI*2),cy+rb*Math.sin(i/n*Math.PI*2)]);
  const rect=(ra,rb)=>[[cx-ra,cy-rb],[cx+ra,cy-rb],[cx+ra,cy+rb],[cx-ra,cy+rb]];
  const ring=(outer,inner,low,high,material)=>{
    const shape=new THREE.Shape(outer.map(p=>new THREE.Vector2(...p)));shape.holes.push(new THREE.Path(inner.map(p=>new THREE.Vector2(...p))));
    const m=new THREE.Mesh(new THREE.ExtrudeGeometry(shape,{depth:high-low,bevelEnabled:false}),material);m.rotation.x=-Math.PI/2;m.position.y=low;return m;
  };
  // The shell runs from the rectangular wall head to the oval lantern curb. Corner angles keep the hips.
  const corner=Math.atan2(b,a),angles=[...Array.from({length:72},(_,i)=>i/72*Math.PI*2),corner,Math.PI-corner,Math.PI+corner,2*Math.PI-corner].sort((p,q)=>p-q);
  const steps=10,rise=r.crown_m-r.spring_m;
  const rings=Array.from({length:steps+1},(_,k)=>{
    const t=k/steps*Math.PI/2;
    return angles.map(v=>{
      const c=Math.cos(v),s=Math.sin(v),edge=Math.min(a/Math.abs(c),b/Math.abs(s)),curb=1/Math.hypot(c/la,s/lb),d=curb+(edge-curb)*Math.cos(t);
      return at(cx+d*c,cy+d*s,r.spring_m+rise*Math.sin(t));
    });
  });
  const shell=[],n=angles.length;
  for(let k=0;k<steps;k++)for(let i=0;i<n;i++){const j=(i+1)%n;shell.push(rings[k][i],rings[k][j],rings[k+1][j],rings[k][i],rings[k+1][j],rings[k+1][i]);}
  surface(shell,roof);
  const hip=new THREE.LineBasicMaterial({color:'#4f5b58'});
  [corner,Math.PI-corner,Math.PI+corner,2*Math.PI-corner].forEach(v=>{
    const i=angles.indexOf(v);group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(rings.map(points=>points[i].clone().setY(points[i].y+.012))),hip));
  });
  group.add(ring(rect(a+.26,b+.26),rect(a-.03,b-.03),r.spring_m-.10,r.spring_m+.03,frame));
  // Lantern: curb, posts, glazing and head.
  const sill=r.crown_m+.24,head=L.top_m-.12,inner=ellipse(la-.10,lb-.10,48);
  group.add(ring(ellipse(la+.06,lb+.06,48),inner,r.crown_m-.04,sill,frame));
  group.add(ring(ellipse(la+.08,lb+.08,48),inner,head,L.top_m,frame));
  const glazing=ellipse(la-.02,lb-.02,48),panes=[];
  glazing.forEach((p,i)=>{const q=glazing[(i+1)%48];panes.push(at(...p,sill),at(...q,sill),at(...q,head),at(...p,sill),at(...q,head),at(...p,head));});
  surface(panes,glass);
  ellipse(la-.02,lb-.02,L.posts).forEach(p=>{
    const post=new THREE.Mesh(new THREE.CylinderGeometry(.045,.045,head-sill,8),frame);post.position.copy(at(...p,(sill+head)/2));group.add(post);
  });
  // Faceted conical cap with an eaves plate.
  const eaves=ellipse(ca,cb,C.facets),cone=[];
  group.add(ring(eaves,inner,L.top_m,C.eaves_m,frame));
  eaves.forEach((p,i)=>cone.push(at(...p,C.eaves_m),at(...eaves[(i+1)%C.facets],C.eaves_m),at(cx,cy,C.apex_m)));
  surface(cone,roof);
  // Wall band between the estimated room wall height and the springing.
  const band=r.spring_m-.10>r.wall_top_m+.01?ring(rect(a+.22,b+.22),rect(a,b),r.wall_top_m,r.spring_m-.10,wall):null;
  if(band)group.add(band);
  return {group,band};
}
/* Bronze figure on a hanging rope, in a lace dress and veil. Metres; the group origin is the rope at the feet. */
function createHangingSculpture(THREE,s){
  "use strict";
  const tone=c=>new THREE.Color(c).convertSRGBToLinear(),k=s.height_m/1.73,B=-.16;
  const bronze=new THREE.MeshPhongMaterial({color:tone(s.colors.bronze),shininess:55,specular:tone('#6f5a30')});
  // A little self-light keeps the white cloth from reading as grey in shade.
  const cloth=(opacity=1)=>{const m=new THREE.MeshLambertMaterial({color:tone(s.colors.dress),emissive:tone('#4a4844'),side:THREE.DoubleSide,transparent:opacity<1,opacity});if(opacity<1)m.depthWrite=false;return m;};
  const cord=new THREE.MeshLambertMaterial({color:tone(s.colors.rope)});
  const group=new THREE.Group(),body=new THREE.Group(),ball=new THREE.SphereGeometry(1,16,12),up=new THREE.Vector3(0,1,0);
  group.position.set(s.point_m[0],s.feet_m,-s.point_m[1]);group.rotation.y=(s.facing_deg+90)*Math.PI/180;
  body.scale.setScalar(k);group.add(body);
  const blob=(x,y,z,sx,sy,sz,material=bronze)=>{const m=new THREE.Mesh(ball,material);m.position.set(x,y,z);m.scale.set(sx,sy,sz);body.add(m);return m;};
  const limb=(a,b,ra,rb)=>{
    const u=new THREE.Vector3(...a),v=new THREE.Vector3(...b),d=v.clone().sub(u);
    const m=new THREE.Mesh(new THREE.CylinderGeometry(rb,ra,d.length(),12),bronze);
    m.position.copy(u).add(v).multiplyScalar(.5);m.quaternion.setFromUnitVectors(up,d.normalize());body.add(m);
    blob(...a,ra,ra,ra);blob(...b,rb,rb,rb);
  };
  const drape=(profile,z,depth,material)=>{
    const m=new THREE.Mesh(new THREE.LatheGeometry(profile.map(p=>new THREE.Vector2(...p)),28),material);m.position.z=z;m.scale.z=depth;body.add(m);return m;
  };
  // Torso and head. The figure faces the rope and holds it beside the face.
  blob(0,.95,B,.165,.125,.115);blob(0,1.10,B,.128,.15,.095);blob(0,1.30,B,.15,.15,.105);
  limb([0,1.42,B],[.012,1.53,B+.03],.046,.042);
  blob(.02,1.615,B+.06,.078,.105,.092).rotation.z=-.22;
  for(const side of [1,-1]){
    const shoulder=[side*.165,1.40,B],elbow=[side*.155,1.18,-.03],hand=[side*.035,side>0?1.52:1.45,-.005];
    limb(shoulder,elbow,.05,.039);limb(elbow,hand,.038,.03);blob(...hand,.04,.045,.04);
    const hip=[side*.085,.92,B+.02],knee=[side*.068,side>0?.52:.55,-.045],ankle=[-side*.03,side>0?.10:.145,side>0?-.03:.03];
    limb(hip,knee,.08,.053);limb(knee,ankle,.05,.034);
    limb(ankle,[ankle[0],ankle[1]-.10,ankle[2]+.035],.034,.02);
  }
  // Short lace dress, then the veil over the head and shoulders.
  drape([[.168,1.37],[.166,1.30],[.146,1.12],[.186,.95],[.192,.80],[.188,.62]],B,.8,cloth());
  drape([[.188,.62],[.194,.585],[.189,.55]],B,.8,cloth(.72));
  drape([[.001,1.748],[.07,1.738],[.118,1.66],[.165,1.5],[.24,1.36],[.275,1.2],[.285,1.1]],B+.05,.86,cloth(.5));
  drape([[.285,1.1],[.293,1.065],[.287,1.03]],B+.05,.86,cloth(.85));
  // Three twisted strands from the ceiling to the tail below the feet.
  const top=s.ceiling_m-s.feet_m,length=top+s.tail_m,turns=length/.085;
  for(let strand=0;strand<3;strand++){
    const curve=new THREE.Curve();
    curve.getPoint=(t,target=new THREE.Vector3())=>{const a=t*turns*Math.PI*2+strand*Math.PI*2/3;return target.set(Math.cos(a)*.011,-s.tail_m+t*length,Math.sin(a)*.011);};
    group.add(new THREE.Mesh(new THREE.TubeGeometry(curve,Math.ceil(turns*9),.0125,5,false),cord));
  }
  const whipping=new THREE.Mesh(new THREE.CylinderGeometry(.026,.026,.05,10),cord);whipping.position.y=-s.tail_m;group.add(whipping);
  const tassel=new THREE.Mesh(new THREE.CylinderGeometry(.024,.05,.14,10),cord);tassel.position.y=-s.tail_m-.09;group.add(tassel);
  const plate=new THREE.Mesh(new THREE.CylinderGeometry(.06,.06,.02,16),bronze);plate.position.y=top-.01;group.add(plate);
  return group;
}
/* Sunken entry landing, steps, lining walls and handrails. Plan metres; heights are metres above the upper floor. */
function createEntryStair(THREE,s){
  "use strict";
  const tone=c=>new THREE.Color(c).convertSRGBToLinear();
  const stone=new THREE.MeshLambertMaterial({color:tone('#ddd5c2')}),lining=new THREE.MeshLambertMaterial({color:tone('#e6dfce')});
  const rail=new THREE.MeshPhongMaterial({color:tone('#5d4c30'),shininess:48,specular:tone('#8a7448')}),mat=new THREE.MeshLambertMaterial({color:tone('#2a2b2d')});
  const group=new THREE.Group(),dir=Math.sign(s.head_m-s.foot_m),[a,b]=s.side_m,half=s.wall_m/2,base=-s.drop_m-s.slab_m;
  // u runs along the stair, v across it.
  const at=(u,v,z)=>s.along==='y'?new THREE.Vector3(v,z,-u):new THREE.Vector3(u,z,-v);
  const box=(u0,u1,v0,v1,z0,z1,material)=>{
    const du=Math.abs(u1-u0),dv=Math.abs(v1-v0),m=new THREE.Mesh(new THREE.BoxGeometry(s.along==='y'?dv:du,z1-z0,s.along==='y'?du:dv),material);
    m.position.copy(at((u0+u1)/2,(v0+v1)/2,(z0+z1)/2));group.add(m);return m;
  };
  const bar=(p,q,r)=>{
    const d=q.clone().sub(p),m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,d.length(),10),rail);
    m.position.copy(p).add(q).multiplyScalar(.5);m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.normalize());group.add(m);
  };
  const rise=s.drop_m/s.risers,going=(s.head_m-s.foot_m)/(s.risers-1);
  box(s.low_m,s.foot_m,a,b,base,-s.drop_m,stone);
  for(let i=1;i<s.risers;i++)box(s.foot_m+(i-1)*going,s.foot_m+i*going,a,b,base,-s.drop_m+i*rise,stone);
  // Lining walls below the upper floor, with a gap for the street doors.
  for(const v of [a,b])box(s.low_m-dir*half,s.head_m,v-half,v+half,base,0,lining);
  const [d0,d1]=s.door_m;
  if(d0-a+half>.02)box(s.low_m-dir*half,s.low_m+dir*half,a-half,d0,base,0,lining);
  if(b+half-d1>.02)box(s.low_m-dir*half,s.low_m+dir*half,d1,b+half,base,0,lining);
  box(s.low_m+dir*.3,s.low_m+dir*1.25,(d0+d1)/2-.8,(d0+d1)/2+.8,-s.drop_m,-s.drop_m+.012,mat);
  // One handrail on each side, parallel to the nosings.
  const h=s.rail_height_m,low=-s.drop_m+rise+h,ends=[s.foot_m-dir*.32,s.head_m+dir*.32];
  for(const v of [a+half+.19,b-half-.19]){
    const points=[at(ends[0],v,low),at(s.foot_m,v,low),at(s.head_m,v,h),at(ends[1],v,h)];
    for(let i=0;i<3;i++)bar(points[i],points[i+1],.022);
    points.forEach(p=>{const cap=new THREE.Mesh(new THREE.SphereGeometry(.022,10,8),rail);cap.position.copy(p);group.add(cap);});
    bar(at(ends[0],v,-s.drop_m),points[0],.016);bar(at(ends[1],v,0),points[3],.016);
    const mid=(s.foot_m+s.head_m)/2,tread=-s.drop_m+Math.floor((mid-s.foot_m)/going+1)*rise;
    bar(at(mid,v,tread),at(mid,v,(low+h)/2),.016);
  }
  return group;
}
/* Arrow keys move the camera and its orbit point over the ground plane. unit is scene units for one metre. */
function createKeyTravel(THREE,options){
  "use strict";
  const {camera,controls,unit=1,active}=options;
  const moves={ArrowUp:[1,0],ArrowDown:[-1,0],ArrowLeft:[0,-1],ArrowRight:[0,1]},keys=new Set();
  let last=0,fast=false;
  const typing=e=>e.target.closest?.('input:not([type=checkbox]),textarea,select,[contenteditable]:not([contenteditable="false"])');
  addEventListener('keydown',e=>{
    fast=e.shiftKey;
    if(!moves[e.key]||e.defaultPrevented||e.ctrlKey||e.altKey||e.metaKey||typing(e)||!active(e))return;
    e.preventDefault();keys.add(e.key);
  });
  addEventListener('keyup',e=>{fast=e.shiftKey;keys.delete(e.key);});
  addEventListener('blur',()=>keys.clear());
  // Call once for each frame. Returns true when the view moved.
  function step(now=performance.now()){
    const seconds=Math.min(.1,(now-last)/1000);last=now;
    if(!keys.size||!active())return false;
    let ahead=0,side=0;keys.forEach(k=>{ahead+=moves[k][0];side+=moves[k][1];});
    if(!ahead&&!side)return false;
    const forward=camera.getWorldDirection(new THREE.Vector3());forward.y=0;
    // In a view straight down, the top of the screen is forward.
    if(forward.lengthSq()<.0025){forward.set(0,1,0).applyQuaternion(camera.quaternion);forward.y=0;}
    forward.normalize();
    const right=new THREE.Vector3().crossVectors(forward,new THREE.Vector3(0,1,0));
    // Travel faster from far away; Shift triples the speed.
    const reach=camera.position.distanceTo(controls.target)/unit,speed=Math.min(12,Math.max(1.5,reach*.5))*(fast?3:1)*unit;
    const delta=forward.multiplyScalar(ahead).addScaledVector(right,side).normalize().multiplyScalar(speed*seconds);
    camera.position.add(delta);controls.target.add(delta);
    return true;
  }
  return {step,keys};
}
/* Street door below the ground floor, with an optional inside stair and outside areaway. Heights are metres above the level's floor. */
function createStreetDoor(THREE,s){
  "use strict";
  const tone=c=>new THREE.Color(c).convertSRGBToLinear(),flat=c=>new THREE.MeshLambertMaterial({color:tone(c)});
  const blue=flat('#2c5cab'),tread=flat('#8d9095'),stone=flat('#d9d2c0'),iron=new THREE.MeshPhongMaterial({color:tone('#1c1e21'),shininess:40,specular:tone('#55585c')});
  const group=new THREE.Group(),[d0,d1]=s.door_m,up=new THREE.Vector3(0,1,0);
  // u runs along the wall, v across it.
  const at=(u,v,z)=>s.along==='x'?new THREE.Vector3(u,z,-v):new THREE.Vector3(v,z,-u);
  const box=(u0,u1,v0,v1,z0,z1,material)=>{
    const du=Math.abs(u1-u0),dv=Math.abs(v1-v0),m=new THREE.Mesh(new THREE.BoxGeometry(s.along==='x'?du:dv,z1-z0,s.along==='x'?dv:du),material);
    m.position.copy(at((u0+u1)/2,(v0+v1)/2,(z0+z1)/2));group.add(m);return m;
  };
  const bar=(p,q,r,material)=>{
    const d=q.clone().sub(p),m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,d.length(),10),material);
    m.position.copy(p).add(q).multiplyScalar(.5);m.quaternion.setFromUnitVectors(up,d.normalize());group.add(m);
  };
  // The leaf stands in the wall and shows on both faces.
  box(d0,d1,s.wall_m-.13,s.wall_m+.13,s.sill_m,s.sill_m+s.height_m,iron);
  if(s.stair){
    const t=s.stair,[v0,v1]=t.side_m,rise=s.sill_m/t.risers,going=(t.head_m-t.foot_m)/(t.risers-1);
    for(let i=1;i<t.risers;i++){
      const a=t.foot_m+(i-1)*going,b=t.foot_m+i*going;
      box(a,b,v0,v1,0,i*rise-.03,blue);box(a,b,v0,v1,i*rise-.03,i*rise,tread);
    }
    box(t.head_m,t.end_m,v0,v1,0,s.sill_m-.03,blue);box(t.head_m,t.end_m,v0,v1,s.sill_m-.03,s.sill_m,tread);
    for(const v of [v0+.07,v1-.07]){
      const low=at(t.foot_m,v,rise+t.rail_height_m),high=at(t.head_m,v,s.sill_m+t.rail_height_m);
      bar(low,high,.022,blue);bar(at(t.foot_m,v,0),low,.02,blue);bar(at(t.head_m,v,s.sill_m),high,.02,blue);
    }
  }
  if(s.areaway){
    // A well in the sidewalk: steps go down toward the door between two railings.
    const w=s.areaway,face=s.wall_m+s.out*.32,end=face+s.out*w.depth_m,rise=(s.sidewalk_m-s.sill_m)/w.risers;
    const landing=.4,going=(w.depth_m-landing)/Math.max(1,w.risers-1),base=s.sill_m-.15,a=d0-.12,b=d1+.12;
    for(let i=1;i<w.risers;i++)box(a,b,end-s.out*(i-1)*going,end-s.out*i*going,base,s.sidewalk_m-i*rise,stone);
    box(a,b,face+s.out*landing,face,base,s.sill_m,stone);
    for(const u of [a-.05,b+.05]){
      box(u-.05,u+.05,face,end,base,s.sidewalk_m,stone);
      const top=s.sidewalk_m+.9,p=at(u,face+s.out*.05,top),q=at(u,end,top);
      bar(p,q,.018,iron);bar(at(u,end,s.sidewalk_m+.12),at(u,face+s.out*.05,s.sidewalk_m+.12),.012,iron);
      for(let i=0;i<=6;i++){const v=end+(face+s.out*.05-end)*i/6;bar(at(u,v,s.sidewalk_m),at(u,v,top),i%6?.008:.016,iron);}
    }
  }
  return group;
}
