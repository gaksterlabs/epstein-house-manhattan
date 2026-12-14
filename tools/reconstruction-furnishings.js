/* Schematic furnishings for explicitly configured room studies. No photo textures. */
function createRoomFurnishings(THREE,data,helpers){
  'use strict';
  const {mesh,palette,fixtureBox,material}=helpers,ft=1/.3048,p=data.presentation;
  const color=(value,shine=12)=>new THREE.MeshPhongMaterial({color:new THREE.Color(value).convertSRGBToLinear(),shininess:shine});
  const white=color('#eeeade'),wood=color(p.wood_color||'#604329',25),steel=color('#939b9b',65),black=color('#262c2c',30),gold=color('#af9359',45),accent=color(p.accent_color||'#788475');
  const fabrics=[color('#263a4c'),color('#e6ded1'),color('#777e7a'),color('#963d34'),color('#ceb35c')];
  palette.floor=color(p.floor_color||'#b3aa94');palette.wall=color(p.wall_color||'#eeeade');palette.roomDoor=color(p.door_color||'#eeeade',20);
  const floorLine=color(p.floor==='carpet'?'#a69d88':'#5c402b'),glass=material('#6a8c8f',.38);
  function local(o){
    const a=o.points_ft[0],p1=o.points_ft[1],p3=o.points_ft[3];
    const reverse=Math.hypot(p3[0]-a[0],p3[1]-a[1])>Math.hypot(p1[0]-a[0],p1[1]-a[1]);
    const b=reverse?p3:p1,d=reverse?p1:p3,g=new THREE.Group(),m=new THREE.Matrix4();
    m.set(b[0]-a[0],0,d[0]-a[0],a[0],0,ft,0,data.origin_z_ft+o.bottom_m*ft,-(b[1]-a[1]),0,-(d[1]-a[1]),-a[1],0,0,0,1);g.applyMatrix4(m);return g;
  }
  const box=(g,x,y,z,w,h,d,mat)=>fixtureBox(g,x,y,z,w,h,d,mat);
  function legged(g,height,mat=wood){
    box(g,.5,height-.035,.5,1,.07,1,mat);
    for(const x of [.08,.92])for(const z of [.1,.9])box(g,x,(height-.07)/2,z,.045,height-.07,.06,mat);
  }
  function cylinder(g,x,y,z,r,h,mat,radial=16){
    const m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,h,radial),mat);m.position.set(x,y,z);g.add(m);return m;
  }
  function render(o){
    const supported=new Set(['vanity','bench','dining-table','dining-chair','bar-stool','counter','pantry-unit','fridge','double-oven','range-hood','lantern','clothes-rack','ladder','mirror','framed-art','fireplace','floor-lamp','vase','gong','water-cooler','bin','appliance','clock','sink']);
    if(!supported.has(o.style))return null;
    const g=new THREE.Group(),lo=o.bottom_m*ft,hi=(o.bottom_m+o.height_m)*ft,h=o.height_m;
    if(o.style==='counter'||o.style==='vanity'){
      g.add(mesh(o.polygons,hi-.045*ft,hi,o.style==='counter'?black:steel));
      if(o.style==='counter')g.add(mesh(o.polygons,lo+.08*ft,hi-.045*ft,white));
      else for(const q of o.points_ft)box(g,q[0],data.origin_z_ft+(lo+hi)/2,-q[1],.035*ft,hi-lo,.035*ft,steel);
      if(o.style==='counter'){
        for(let i=0;i<o.points_ft.length;i++){
          const a=o.points_ft[i],b=o.points_ft[(i+1)%o.points_ft.length],length=Math.hypot(b[0]-a[0],b[1]-a[1]);
          for(let n=1;n<Math.floor(length/(.45*ft));n++){
            const t=n/Math.floor(length/(.45*ft));box(g,a[0]+(b[0]-a[0])*t,data.origin_z_ft+lo+(hi-lo)*.51,-a[1]-(b[1]-a[1])*t,.012*ft,(hi-lo)*.79,.012*ft,floorLine);
          }
        }
      }return g;
    }
    const q=local(o);g.add(q);
    if(o.style==='dining-table'){
      legged(q,h,white);box(q,.5,h-.11,.5,1,.20,1,white);
      const bowl=new THREE.Mesh(new THREE.SphereGeometry(1,16,10),accent);bowl.scale.set(.075,.1,.15);bowl.position.set(.5,h+.10,.5);q.add(bowl);
    }else if(o.style==='dining-chair'||o.style==='bar-stool'){
      const seat=o.style==='bar-stool'?.70:.46,cloth=o.style==='bar-stool'?white:accent;
      box(q,.5,seat,.52,.92,.10,.85,cloth);box(q,.5,(seat+h)/2,.09,.94,h-seat,.12,cloth);
      for(const x of [.12,.88])for(const z of [.14,.85])box(q,x,seat/2,z,.045,seat,.055,o.style==='bar-stool'?steel:wood);
      if(o.style==='dining-chair'){
        for(let n=0;n<20;n++){const x=.08+(n%8)*.12,z=.27+Math.floor(n/8)*.19;box(q,x,seat+.053,z,.045,.005,.055,black);}
      }
    }else if(o.style==='bench'){
      legged(q,.43);box(q,.5,.49,.5,.96,.15,.9,accent);
      if(p.subtitle==='Powder room E')for(let n=0;n<12;n++)box(q,(n+.5)/12,.567,.5,.045,.005,.88,n%2?white:fabrics[3]);
      for(const x of [.02,.98])box(q,x,.58,.5,.04,.36,.9,wood);
    }else if(o.style==='pantry-unit'){
      box(q,.5,.45,.5,1,.82,1,white);box(q,.5,.89,.5,1,.04,1,steel);
      box(q,.5,(1.48+h)/2,.32,1,h-1.48,.64,white);
      for(const x of [.25,.50,.75]){
        box(q,x,.48,.999,.008,.72,.006,floorLine);box(q,x,(1.55+h)/2,.642,.008,h-1.62,.006,floorLine);
        box(q,x+.035,.68,1.008,.035,.025,.01,steel);box(q,x+.035,1.68,.65,.035,.025,.01,steel);
      }
      // Small counter appliance, kept schematic rather than asserting a specific brand.
      box(q,.70,1.08,.65,.25,.32,.45,white);box(q,.70,1.08,.88,.19,.20,.015,black);
    }else if(o.style==='fridge'||o.style==='double-oven'){
      box(q,.5,h/2,.5,1,h,1,steel);
      for(const y of o.style==='fridge'?[h*.36]:[h*.27,h*.73]){
        box(q,.5,y,1.007,.9,o.style==='fridge'?.014:h*.31,.015,black);
        box(q,.5,y+.16,1.03,.7,.025,.025,steel);
      }
      if(o.style==='fridge')box(q,.88,h*.66,1.04,.025,.6,.025,black);
    }else if(o.style==='range-hood'){
      box(q,.5,.04,.5,1,.08,1,steel);box(q,.5,h/2,.35,.68,h,.65,steel);
      // Range underneath the saved hood footprint is supported by the kitchen photos.
      box(q,.5,-o.bottom_m+.45,.5,.94,.88,.96,steel);
      for(const x of [.22,.52,.80])for(const z of [.28,.70]){
        const m=new THREE.Mesh(new THREE.TorusGeometry(.10,.025,5,16),black);m.rotation.x=Math.PI/2;m.position.set(x,-o.bottom_m+.91,z);q.add(m);
      }
    }else if(o.style==='sink'){
      const m=new THREE.Mesh(new THREE.SphereGeometry(1,24,14),p.subtitle.startsWith('Kitchen')?steel:white);m.scale.set(.46,.12,.44);m.position.set(.5,h-.12,.5);q.add(m);
      const rim=new THREE.Mesh(new THREE.TorusGeometry(.37,.035,8,28),steel);rim.rotation.x=Math.PI/2;rim.scale.set(1,1,1.1);rim.position.set(.5,h-.015,.5);q.add(rim);
      box(q,.5,h+.07,.12,.03,.20,.03,steel);box(q,.5,h+.16,.22,.03,.025,.22,steel);
    }else if(o.style==='mirror'||o.style==='framed-art'){
      box(q,.5,h/2,.5,1,h,.65,o.style==='mirror'?glass:black);
      for(const x of [.025,.975])box(q,x,h/2,.75,.05,h,.5,gold);
      for(const y of [.025,h-.025])box(q,.5,y,.75,1,.05,.5,gold);
    }else if(o.style==='fireplace'){
      box(q,.5,h*.47,.52,1,h*.94,.95,black);
      for(const x of [.08,.92])box(q,x,h*.46,.98,.16,h*.9,.16,steel);
      box(q,.5,h-.055,.5,1,.11,1,steel);box(q,.5,.07,.5,1,.14,1,steel);
      box(q,.5,h*.40,1.01,.62,h*.62,.012,black);
    }else if(o.style==='clothes-rack'){
      box(q,.5,h-.08,.35,1,.06,.65,wood);box(q,.5,h-.42,.65,1,.025,.025,steel);
      const count=9;
      for(let n=0;n<count;n++){
        const x=(n+.5)/count,mat=fabrics[n%fabrics.length];
        box(q,x,h-.85,.67,.082,.80,.36,mat);
        for(const dx of [-.044,.044])box(q,x+dx,h-.65,.67,.025,.42,.38,mat);
      }
    }else if(o.style==='ladder'){
      for(const x of [.10,.90])box(q,x,h/2,.45,.05,h,.08,steel);
      for(let n=1;n<=4;n++)box(q,.5,n*h/5,.45,.85,.035,.24,steel);
    }else if(o.style==='lantern'){
      box(q,.5,h/2,.5,.75,h,.75,glass);
      for(const x of [.12,.88])for(const z of [.12,.88])box(q,x,h/2,z,.035,h,.035,black);
      for(const y of [0,h])box(q,.5,y,.5,.85,.035,.85,black);
    }else if(o.style==='floor-lamp'){
      box(q,.5,.04,.5,.75,.08,.75,gold);box(q,.5,h/2,.5,.045,h,.045,gold);
      cylinder(q,.5,h-.04,.5,.45,.05,gold,24);
    }else if(o.style==='gong'){
      const m=new THREE.Mesh(new THREE.CylinderGeometry(.4,.4,.04,32),gold);m.rotation.x=Math.PI/2;m.position.set(.5,h*.55,.5);q.add(m);
      for(const x of [.05,.95])box(q,x,h/2,.5,.04,h,.05,wood);
      box(q,.5,h-.03,.5,1,.05,.05,wood);
    }else if(o.style==='water-cooler'){
      box(q,.5,h*.38,.5,.8,h*.76,.9,white);cylinder(q,.5,h*.88,.5,.28,h*.24,glass);
    }else if(o.style==='vase'){
      cylinder(q,.5,h/2,.5,.30,h,white);
    }else if(o.style==='clock'){
      box(q,.5,h*.37,.5,.55,h*.74,.65,black);box(q,.5,h*.85,.5,.9,h*.30,.85,gold);
    }else if(o.style==='bin'){
      cylinder(q,.5,h/2,.5,.45,h,steel);
    }else{
      box(q,.5,h/2,.5,.9,h,.9,black);box(q,.5,h*.60,.96,.6,h*.5,.03,steel);
    }
    return g;
  }
  function contains(x,y){
    const ringHas=ring=>{let yes=false;for(let i=0,j=ring.length-1;i<ring.length;j=i++){const a=ring[i],b=ring[j];if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])yes=!yes;}return yes;};
    return data.room.some(poly=>ringHas(poly.e)&&!poly.h.some(ringHas));
  }
  function details(group){
    const [x0,y0,x1,y1]=data.bounds_ft;
    // Narrow surface seams communicate material scale without invented image textures.
    const spacing=(p.floor==='wood'?.20:p.floor==='stone'?.6:.20)*ft;
    const seams=[];
    for(let y=y0+spacing;p.floor!=='carpet'&&p.floor!=='none'&&y<y1;y+=spacing)for(let x=x0;x<x1;x+=.22*ft){
      const w=Math.min(.22*ft,x1-x);
      if(contains(x,y)&&contains(x+w,y))seams.push(x,data.origin_z_ft+.006,-y,x+w,data.origin_z_ft+.006,-y);
    }
    const lines=new THREE.BufferGeometry();lines.setAttribute('position',new THREE.Float32BufferAttribute(seams,3));group.add(new THREE.LineSegments(lines,new THREE.LineBasicMaterial({color:floorLine.color})));
    const cap=document.querySelector('#cutaway').checked?1.15:data.display_estimates.wall_height_m;
    data.room.forEach(poly=>poly.e.forEach((a,i)=>{
      const b=poly.e[(i+1)%poly.e.length],dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy);
      if(length<.1)return;
      const nx=-dy/length*.05*ft,ny=dx/length*.05*ft,strip={e:[[a[0]+nx,a[1]+ny],[b[0]+nx,b[1]+ny],[b[0]-nx,b[1]-ny],[a[0]-nx,a[1]-ny]],h:[]};
      // Only upper cornice; skirting at door spans is omitted so the route stays visually clear.
      if(cap>1.2)group.add(mesh([strip],(cap-.10)*ft,cap*ft,white));
    }));
  }
  return {render,details};
}
