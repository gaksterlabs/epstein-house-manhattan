/* Schematic furnishings for explicitly configured room studies. No photo textures. */
function createRoomFurnishings(THREE,data,helpers){
  'use strict';
  const {mesh,palette,fixtureBox,material}=helpers,ft=1/.3048,p=data.presentation;
  const color=(value,shine=12)=>new THREE.MeshPhongMaterial({color:new THREE.Color(value).convertSRGBToLinear(),shininess:shine});
  const white=color('#eeeade'),wood=color(p.wood_color||'#604329',25),steel=color('#939b9b',65),black=color('#262c2c',30),gold=color('#af9359',45),accent=color(p.accent_color||'#788475');
  const fabrics=[color('#263a4c'),color('#e6ded1'),color('#777e7a'),color('#963d34'),color('#ceb35c')];
  palette.floor=color(p.floor_color||'#b3aa94');palette.wall=color(p.wall_color||'#eeeade');palette.roomDoor=color(p.door_color||'#eeeade',20);
  const floorLine=color(p.floor==='carpet'?'#a69d88':'#5c402b'),glass=material('#6a8c8f',.38);
  const bookColors=['#73604a','#843d35','#2a4b52','#c7a875','#45483e'].map(value=>color(value));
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
  function rod(group,start,end,radius,finish){
    const a=new THREE.Vector3(...start),b=new THREE.Vector3(...end),axis=b.clone().sub(a);
    const part=new THREE.Mesh(new THREE.CylinderGeometry(radius,radius,axis.length(),10),finish);
    part.position.copy(a).lerp(b,.5);
    part.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),axis.normalize());
    group.add(part);
  }
  function fitnessEquipment(group,style,h,finish){
    for(const x of [.12,.88])box(group,x,.06,.5,.14,.10,.91,black);
    if(style==='exercise-bike'||style==='cross-trainer'){
      const wheel=new THREE.Mesh(new THREE.CylinderGeometry(.28,.28,.30,24),black);
      wheel.rotation.x=Math.PI/2;wheel.position.set(.32,h*.25,.5);group.add(wheel);
      rod(group,[.20,.09,.5],[.70,h*.64,.5],.065,steel);
      rod(group,[.71,.09,.5],[.80,h*.88,.5],.045,steel);
      box(group,.81,h*.93,.5,.16,.11,.49,black);
      for(const z of [.23,.77]){
        if(style==='cross-trainer'){
          rod(group,[.23,h*.19,z],[.71,h*.79,z],.036,steel);
          box(group,.37,h*.17,z,.43,.07,.26,black);
        }else{
          rod(group,[.34,h*.28,.5],[.42,h*.14,z],.033,steel);
          box(group,.42,h*.13,z,.18,.055,.23,black);
        }
      }
      if(style==='exercise-bike'){
        rod(group,[.34,h*.27,.5],[.43,h*.70,.5],.041,steel);
        box(group,.43,h*.72,.5,.30,.105,.43,black);
      }
    }else if(style==='strength-trainer'){
      for(const z of [.15,.85]){
        box(group,.75,h*.49,z,.075,h*.94,.073,finish);
        rod(group,[.75,h*.89,z],[.36,h*.98,z],.035,steel);
        rod(group,[.75,h*.67,z],[.40,h*.60,z],.040,steel);
      }
      box(group,.38,h*.98,.5,.06,.045,.85,black);
      box(group,.64,h*.55,.5,.11,h*.32,.43,black);
      box(group,.48,h*.24,.5,.45,.09,.49,black);
    }else{
      rod(group,[.18,.13,.52],[.37,h*.64,.52],.057,steel);
      rod(group,[.88,.13,.52],[.68,h*.77,.52],.057,steel);
      const pad=new THREE.Mesh(new THREE.BoxGeometry(.66,.12,.66),black);
      pad.rotation.z=.20;pad.position.set(.51,h*.76,.52);group.add(pad);
    }
  }
  const fitnessStyles=new Set(['exercise-bike','cross-trainer','strength-trainer','exercise-bench']);
  function render(o){
    const supported=new Set(['bed','massage-table','wardrobe','steam-room','round-seat','ottoman','candelabrum','vanity','bench','dining-table','dining-chair','bar-stool','counter','pantry-unit','fridge','double-oven','range-hood','lantern','clothes-rack','ladder','mirror','framed-art','fireplace','floor-lamp','vase','gong','water-cooler','bin','appliance','clock','sink',
      'side-table','bookcase','grand-piano','column','range','canopy','canopy-cord','chandelier','pleated-curtain','powder-vanity',
      ...fitnessStyles,'weight-rack','punching-bag','exercise-mats','exercise-ball','fitness-rings','pedestal-fan',
      'mirror-panel','tv','bathtub','bidet','plotter','printer','desktop-computer','ductwork','luggage','storage-box',
      'dishwasher','microwave','air-conditioner','radiator','binder-shelf','book-stack','display-model','cat-post','cat-tunnel',
      'kitchen-base','kitchen-upper','air-handler','pipe-bank','flat-file','rolled-carpets',
      'daybed','color-desk','speaker','panel-bank','glass-case','book-stand',
      'planter','tree-planter','outdoor-table','trolley','garden-bags','extinguishers','checked-rug']);
    if(!supported.has(o.style))return null;
    const g=new THREE.Group(),lo=o.bottom_m*ft,hi=(o.bottom_m+o.height_m)*ft,h=o.height_m;
    const finish=o.color?color(o.color):wood;
    if(o.style==='counter'||o.style==='vanity'){
      g.add(mesh(o.polygons,hi-.045*ft,hi,o.color?finish:o.style==='counter'?black:steel));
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
    if(fitnessStyles.has(o.style)){
      fitnessEquipment(q,o.style,h,o.color?finish:steel);
    }else if(o.style==='weight-rack'){
      legged(q,h*.86,black);
      for(const [x,radius] of [[.15,.11],[.38,.09],[.61,.07],[.83,.05]]){
        rod(q,[x,h*.89,.23],[x,h*.89,.77],.027,steel);
        for(const z of [.23,.77]){
          const weight=new THREE.Mesh(new THREE.CylinderGeometry(radius,radius,.13,8),black);
          weight.rotation.x=Math.PI/2;weight.position.set(x,h*.89,z);q.add(weight);
        }
      }
    }else if(o.style==='exercise-ball'){
      const ball=new THREE.Mesh(new THREE.SphereGeometry(.44,24,16),finish);
      ball.scale.y=h;ball.position.set(.5,h*.52,.5);q.add(ball);
    }else if(o.style==='punching-bag'){
      cylinder(q,.5,h*.46,.5,.40,h*.92,finish);
      rod(q,[.5,h*.92,.5],[.5,h,.5],.025,steel);
    }else if(o.style==='exercise-mats'){
      for(let i=0;i<5;i++)box(q,.5,(i+.5)*h/5,.5,.98,h*.18,.98,finish);
    }else if(o.style==='fitness-rings'){
      for(const x of [.28,.72]){
        const ring=new THREE.Mesh(new THREE.TorusGeometry(.21,.045,10,24),wood);
        ring.position.set(x,h*.23,.5);q.add(ring);
        box(q,x,h*.66,.5,.05,h*.66,.035,black);
      }
    }else if(o.style==='pedestal-fan'){
      cylinder(q,.5,.04,.5,.41,.08,white);
      rod(q,[.5,.08,.5],[.5,h*.77,.5],.032,steel);
      const rim=new THREE.Mesh(new THREE.TorusGeometry(.34,.032,10,24),steel);
      rim.position.set(.5,h*.80,.5);q.add(rim);
      for(let n=0;n<3;n++){
        const blade=new THREE.Mesh(new THREE.BoxGeometry(.10,.31,.03),white);
        const angle=n*2*Math.PI/3;
        blade.rotation.z=angle;blade.position.set(.5-Math.sin(angle)*.15,h*.80+Math.cos(angle)*.15,.5);q.add(blade);
      }
    }else if(o.style==='mirror-panel'||o.style==='tv'){
      box(q,.5,h/2,.5,1,h,.87,o.style==='tv'?black:steel);
      box(q,.5,h/2,.5,.98,h*.98,1,o.style==='tv'?finish:glass);
    }else if(o.style==='bathtub'||o.style==='bidet'){
      const base=h*(o.style==='bidet'?.55:.43);
      box(q,.5,base/2,.5,.92,base,.87,white);
      for(const x of [.055,.945])box(q,x,(h+base)/2,.5,.11,h-base,1,white);
      for(const z of [.055,.945])box(q,.5,(h+base)/2,z,.80,h-base,.11,white);
      rod(q,[.10,h,.5],[.10,h+.09,.5],.026,steel);
      rod(q,[.10,h+.09,.5],[.22,h+.09,.5],.026,steel);
    }else if(o.style==='plotter'||o.style==='printer'){
      const isPlotter=o.style==='plotter',base=isPlotter?h*.51:0;
      if(isPlotter){
        for(const x of [.13,.87]){
          box(q,x,base/2,.53,.06,base,.21,black);
          box(q,x,.04,.53,.21,.08,.84,black);
        }
        box(q,.50,h*.25,.49,.76,.04,.67,black);
      }
      box(q,.50,(h+base)/2,.52,.97,h-base,.78,black);
      box(q,.50,h*.86,.16,.88,h*.14,.11,steel);
      box(q,.47,h*.67,.084,.76,.065,.07,black);
      box(q,.47,h*.61,.085,.72,.04,.21,white);
    }else if(o.style==='desktop-computer'){
      box(q,.50,.027,.56,.42,.054,.73,steel);
      box(q,.50,h*.30,.58,.12,h*.59,.12,steel);
      box(q,.50,h*.73,.49,.99,h*.54,.19,steel);
      box(q,.50,h*.75,.38,.91,h*.44,.04,black);
    }else if(o.style==='ductwork'){
      box(q,.5,h*.16,.54,.88,h*.32,.90,steel);
      box(q,.5,h*.47,.56,.70,h*.31,.76,finish);
      box(q,.43,h*.80,.58,.57,h*.38,.62,steel);
      for(const y of [.31,.59,.96])box(q,.5,h*y,.55,.84,.033,.84,black);
    }else if(o.style==='luggage'||o.style==='storage-box'){
      box(q,.5,h*.47,.5,.93,h*.94,.9,finish);
      box(q,.5,h*.91,.5,1,.065,.97,finish);
      if(o.style==='luggage'){
        box(q,.5,h*.48,.966,.87,.017,.012,steel);
        rod(q,[.35,h*.95,.5],[.65,h*.95,.5],.025,black);
        for(const x of [.16,.84])box(q,x,.04,.5,.11,.08,.64,black);
      }
    }else if(o.style==='kitchen-base'||o.style==='kitchen-upper'){
      const base=o.style==='kitchen-base';
      const body=base?h-.052:h;
      box(q,.5,body/2,.5,1,body,.94,white);
      for(const x of [.25,.75]){
        box(q,x,h*.53,.975,.47,h*.81,.04,white);
        box(q,x,h*(base?.78:.20),1.004,.18,.026,.035,steel);
      }
      if(base)box(q,.5,h-.026,.5,1,.052,1,steel);
    }else if(o.style==='dishwasher'||o.style==='microwave'){
      const dishwasher=o.style==='dishwasher';
      box(q,.5,h/2,.5,1,h,.98,steel);
      box(q,.5,h*.49,.995,.91,h*.76,.03,dishwasher?finish:black);
      box(q,.5,h*.85,1.012,.66,.033,.04,black);
    }else if(o.style==='air-conditioner'||o.style==='radiator'){
      box(q,.5,h*.51,.5,.98,h*.95,.83,finish);
      for(let n=1;n<10;n++)box(q,n/10,h*.45,.955,.035,h*.67,.06,white);
    }else if(o.style==='binder-shelf'||o.style==='book-stack'){
      if(o.style==='binder-shelf'){
        box(q,.5,.022,.5,.99,.044,.96,wood);
        for(let n=0;n<9;n++){
          const x=(n+.5)/9;
          box(q,x,h*.50,.5,.091,h*.91,.79,black);
          box(q,x,h*.56,.91,.052,h*.27,.017,white);
        }
      }else{
        for(let n=0;n<4;n++)box(q,.5+(n%2)*.035,(n+.5)*h/4,.5,.97,h*.22,.89,bookColors[n]);
      }
    }else if(o.style==='display-model'){
      box(q,.5,h*.49,.5,.91,h*.56,.24,finish);
      box(q,.46,h*.52,.5,.26,h*.29,.91,finish);
      box(q,.13,h*.70,.5,.16,h*.60,.13,finish);
    }else if(o.style==='cat-post'){
      box(q,.5,.045,.5,.93,.09,.94,finish);cylinder(q,.5,h*.50,.5,.15,h*.90,finish);
      box(q,.5,h-.045,.5,.79,.09,.75,finish);
    }else if(o.style==='cat-tunnel'){
      const tunnel=new THREE.Mesh(new THREE.CylinderGeometry(.44,.44,.92,24,1,true),finish);
      tunnel.rotation.z=Math.PI/2;tunnel.scale.x=h;tunnel.position.set(.5,h*.46,.5);q.add(tunnel);
    }else if(o.style==='air-handler'){
      box(q,.5,.095,.5,.91,.19,.90,steel);
      box(q,.55,h*.42,.53,.85,h*.66,.82,finish);
      const blower=new THREE.Mesh(new THREE.CylinderGeometry(.36,.36,.78,28),finish);
      blower.rotation.z=Math.PI/2;blower.position.set(.50,h*.65,.53);q.add(blower);
      const inlet=new THREE.Mesh(new THREE.CylinderGeometry(.28,.28,.026,28),black);
      inlet.rotation.z=Math.PI/2;inlet.position.set(.096,h*.65,.53);q.add(inlet);
      box(q,.57,h*.89,.55,.39,h*.22,.62,steel);
    }else if(o.style==='pipe-bank'){
      for(const z of [.14,.31,.48,.65,.82]){
        rod(q,[.12,h*.91,z],[.93,h*.91,z],.031,finish);
        rod(q,[.14,h*.90,z],[.14,h*.16,z],.038,finish);
        rod(q,[.14,h*.16,z],[.42,h*.16,z],.032,finish);
      }
      box(q,.54,h*.83,.48,.053,.027,.96,steel);
      box(q,.82,h*.83,.48,.053,.027,.96,steel);
    }else if(o.style==='flat-file'){
      box(q,.5,h*.51,.48,.96,h*.93,.94,finish);
      for(let i=0;i<6;i++){
        const y=(i+.64)*h/6.5;
        box(q,.5,y,.978,.96,h*.142,.047,black);
        for(const x of [.29,.71])box(q,x,y,1.002,.15,.031,.042,steel);
      }
    }else if(o.style==='rolled-carpets'){
      for(const [z,y] of [[.21,h*.27],[.50,h*.27],[.78,h*.27],[.38,h*.72],[.65,h*.72]]){
        rod(q,[.045,y,z],[.955,y,z],.12,finish);
        rod(q,[.044,y,z],[.065,y,z],.05,wood);
      }
    }else if(o.style==='daybed'){
      box(q,.50,.19,.50,.96,.29,.96,black);
      box(q,.50,h-.08,.50,.98,.16,.98,finish);
      for(const x of [.17,.82])box(q,x,h+.014,.5,.26,.065,.91,steel);
    }else if(o.style==='color-desk'){
      box(q,.50,h-.087,.50,.99,.075,.98,color('#982f32'));
      box(q,.50,h-.036,.50,.96,.051,.94,finish);
      for(const x of [.15,.83])box(q,x,(h-.12)/2,.70,.19,h-.12,.49,gold);
    }else if(o.style==='speaker'){
      box(q,.5,h/2,.49,.98,h,.96,black);
      for(const y of [.29,.64,.83]){
        const driver=new THREE.Mesh(new THREE.CylinderGeometry(.29,.29,.028,22),steel);
        driver.rotation.x=Math.PI/2;driver.position.set(.5,y*h,.987);q.add(driver);
      }
    }else if(o.style==='panel-bank'){
      for(let x=0;x<4;x++)for(let y=0;y<3;y++){
        box(q,(x+.5)/4,(y+.5)*h/3,.46,.237,h*.31,.86,steel);
        box(q,(x+.5)/4,(y+.5)*h/3,.95,.211,h*.279,.87,finish);
      }
    }else if(o.style==='glass-case'){
      box(q,.5,.14,.5,.96,.28,.96,wood);
      box(q,.5,(h+.28)/2,.5,.97,h-.28,.97,glass);
    }else if(o.style==='book-stand'){
      rod(q,[.20,.05,.18],[.72,h*.85,.67],.044,steel);
      rod(q,[.81,.05,.82],[.26,h*.85,.34],.044,steel);
      const book=new THREE.Mesh(new THREE.BoxGeometry(.84,.093,.72),accent);
      book.rotation.z=.26;book.position.set(.5,h*.90,.5);q.add(book);
    }else if(o.style==='checked-rug'){
      const ground=white.clone(),grid=black.clone();
      ground.polygonOffset=grid.polygonOffset=true;
      ground.polygonOffsetFactor=-3;ground.polygonOffsetUnits=-4;
      grid.polygonOffsetFactor=-4;grid.polygonOffsetUnits=-6;
      box(q,.5,h/2,.5,1,h,1,ground);
      for(let i=0;i<=10;i++){
        const p=.02+i*.096;
        box(q,p,h+.001,.5,.0035,.002,.96,grid);
        box(q,.5,h+.001,p,.96,.002,.0035,grid);
      }
    }else if(o.style==='planter'||o.style==='tree-planter'){
      const trees=o.style==='tree-planter',rim=trees?.43:.32;
      box(q,.5,rim/2,.5,1,rim,1,finish);
      box(q,.5,rim+.005,.5,.89,.018,.82,wood);
      for(const [x,z] of [[.14,.52],[.34,.45],[.54,.56],[.74,.48],[.90,.52]]){
        const tall=(h-rim)*(trees?.75:.62);
        rod(q,[x,rim,z],[x,tall+rim,z],.018,wood);
        const leaves=new THREE.Mesh(new THREE.SphereGeometry(1,10,8),x>.5?accent:color('#617144'));
        leaves.scale.set(.15,tall*.52,.43);leaves.position.set(x,tall*.75+rim,z);q.add(leaves);
        if(!trees)cylinder(q,x,tall+rim,z,.071,.06,color('#b77983'),10);
      }
    }else if(o.style==='outdoor-table'){
      legged(q,h,black);
      for(let n=1;n<6;n++)box(q,n/6,h+.012,.5,.153,.025,.98,steel);
    }else if(o.style==='trolley'){
      for(const y of [.13,h*.52,h*.87])box(q,.5,y,.49,.98,.048,.91,finish);
      for(const x of [.06,.94])for(const z of [.07,.91]){
        rod(q,[x,.12,z],[x,h,z],.032,steel);
        cylinder(q,x,.069,z,.062,.093,black,12);
      }
    }else if(o.style==='garden-bags'){
      for(const y of [.25,.72])box(q,.5,h*y,.53,.86,h*.44,.89,color('#6a8254'));
    }else if(o.style==='extinguishers'){
      const red=color('#ae483e');
      for(const x of [.29,.70]){
        cylinder(q,x,h*.42,.5,.18,h*.80,red);
        cylinder(q,x,h*.86,.50,.11,.075,steel);
        rod(q,[x,h*.92,.54],[x+.13,h*.99,.54],.025,black);
      }
    }else if(o.style==='bed'){
      box(q,.50,.18,.5,.94,.28,.96,wood);box(q,.47,.42,.5,.90,.24,.96,white);
      box(q,.97,h/2,.5,.06,h,1,wood);box(q,.932,h*.57,.5,.028,h*.72,.88,accent);
      box(q,.42,.57,.5,.80,.09,.97,white);
      for(const z of [.28,.72])box(q,.79,.64,z,.18,.14,.36,white);
    }else if(o.style==='massage-table'){
      legged(q,h-.08);box(q,.5,h-.04,.5,1,.08,1,white);
      box(q,.5,h+.014,.5,.98,.028,.96,white);
    }else if(o.style==='wardrobe'){
      box(q,.5,h/2,.5,1,h,1,white);
      for(let n=0;n<8;n++){
        const x=(n+.5)/8;box(q,x,h*.51,1.008,.112,h*.90,.02,wood);
        box(q,x,h*.51,1.022,.104,h*.87,.02,white);box(q,x+.035,h*.42,1.045,.012,.035,.025,gold);
      }
    }else if(o.style==='steam-room'){
      box(q,.5,.025,.5,1,.05,1,black);
      for(const z of [.02,.98])box(q,.5,h/2,z,1,h,.035,glass);
      box(q,.98,h/2,.5,.035,h,1,glass);box(q,.65,.24,.80,.64,.48,.35,black);
      for(const z of [.02,.98])box(q,.02,h/2,z,.025,h,.025,gold);
    }else if(o.style==='round-seat'||o.style==='ottoman'){
      cylinder(q,.5,.16,.5,.45,.25,wood,40);
      cylinder(q,.5,.40,.5,.49,.28,o.color?finish:white,40);
      if(o.style==='round-seat'){
        const back=new THREE.Mesh(new THREE.CylinderGeometry(.49,.49,h-.42,40,1,true,Math.PI*.15,Math.PI*1.1),white);
        back.position.set(.5,(h+.42)/2,.5);q.add(back);
      }
    }else if(o.style==='candelabrum'){
      cylinder(q,.5,h/2,.5,.025,h,gold);
      for(const x of [.12,.5,.88]){box(q,x,h*.72,.5,.018,h*.42,.018,gold);box(q,x,h*.97,.5,.035,h*.14,.035,white);}
      box(q,.5,h*.55,.5,.78,.02,.035,gold);box(q,.5,.02,.5,.45,.04,.42,gold);
    }else if(o.style==='dining-table'){
      legged(q,h,white);box(q,.5,h-.11,.5,1,.20,1,white);
      const bowl=new THREE.Mesh(new THREE.SphereGeometry(1,16,10),accent);bowl.scale.set(.075,.1,.15);bowl.position.set(.5,h+.10,.5);q.add(bowl);
    }else if(o.style==='dining-chair'||o.style==='bar-stool'){
      const seat=o.style==='bar-stool'?.70:.46,cloth=o.color?finish:o.style==='bar-stool'?white:accent;
      box(q,.5,seat,.52,.92,.10,.85,cloth);box(q,.5,(seat+h)/2,.09,.94,h-seat,.12,cloth);
      for(const x of [.12,.88])for(const z of [.14,.85])box(q,x,seat/2,z,.045,seat,.055,o.style==='bar-stool'?steel:wood);
      if(o.style==='dining-chair'&&!o.color){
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
    }else if(o.style==='side-table'){
      legged(q,h,finish);
    }else if(o.style==='bookcase'){
      box(q,.5,h/2,.04,1,h,.08,white);
      for(const x of [.02,.98])box(q,x,h/2,.5,.04,h,1,white);
      for(let row=0;row<6;row++){
        const y=row*h/6;
        box(q,.5,y+.022,.5,1,.045,1,white);
        for(let n=0;n<14;n++){
          const height=(.37+(n%4)*.095)*h/6;
          box(q,.03+(n+.5)*.066,y+.045+height/2,.48,.053,height,.63,bookColors[(n+2*row)%bookColors.length]);
        }
      }
      box(q,.5,h-.035,.5,1,.07,1,white);
    }else if(o.style==='grand-piano'){
      const shape = new THREE.Shape();
      shape.moveTo(.08,0);shape.lineTo(.99,0);shape.lineTo(.99,.57);
      shape.bezierCurveTo(.93,1,.61,1,.52,.76);shape.lineTo(.08,.57);shape.closePath();
      const casework=new THREE.Mesh(new THREE.ExtrudeGeometry(shape,{depth:.19,bevelEnabled:false,curveSegments:10}),black);
      casework.rotation.x=Math.PI/2;casework.position.y=h; q.add(casework);
      box(q,.54,h-.16,.07,.83,.035,.13,white);
      for(let n=0;n<23;n++)if(n%7!==2&&n%7!==6)box(q,.14+n*.036,h-.136,.12,.017,.016,.08,black);
      for(const [x,z] of [[.15,.15],[.91,.15],[.72,.76]])box(q,x,(h-.19)/2,z,.039,h-.19,.05,black);
    }else if(o.style==='column'){
      cylinder(q,.5,h/2,.5,.35,h,finish,24);
      for(const y of [.045,h-.045])cylinder(q,.5,y,.5,.49,.09,finish,24);
    }else if(o.style==='range'){
      box(q,.5,h/2,.5,1,h,1,steel);box(q,.5,h-.025,.5,.98,.05,.98,black);
      box(q,.5,h*.40,1.01,.82,h*.53,.02,black);
      for(const x of [.26,.74])for(const z of [.26,.74])cylinder(q,x,h+.005,z,.15,.018,steel);
    }else if(o.style==='canopy'){
      const shade=new THREE.Mesh(new THREE.CylinderGeometry(.03,.5,h,8,1,true),white);
      shade.material=white.clone();shade.material.side=THREE.DoubleSide;
      shade.position.set(.5,h/2,.5);q.add(shade);
      cylinder(q,.5,.017,.5,.5,.034,black,8);
    }else if(o.style==='canopy-cord'){
      box(q,.5,h/2,.5,.05,h,.05,gold);
    }else if(o.style==='chandelier'){
      cylinder(q,.5,h*.56,.5,.035,h*.88,gold);
      for(let i=0;i<8;i++){
        const a=i*Math.PI/4,x=.5+Math.cos(a)*.39,z=.5+Math.sin(a)*.39;
        const arm=new THREE.Mesh(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(
          new THREE.Vector3(.5,.15,.5),new THREE.Vector3(x,.05,z),new THREE.Vector3(x,h*.42,z)),10,.015,6,false),gold);
        q.add(arm);cylinder(q,x,h*.44,z,.04,.065,gold);cylinder(q,x,h*.55,z,.023,h*.19,white);
      }
    }else if(o.style==='pleated-curtain'){
      box(q,.5,h/2,.45,1,h,.27,finish);
      for(let n=0;n<18;n++)box(q,(n+.5)/18,h/2,.56,.043,h,.26,finish);
    }else if(o.style==='powder-vanity'){
      box(q,.5,.38,.49,.96,.70,.88,finish);
      box(q,.5,.73,.5,1,.075,1,white);
      const basin=new THREE.Mesh(new THREE.SphereGeometry(1,20,12),white);
      basin.scale.set(.42,.09,.39);basin.position.set(.5,.78,.52);q.add(basin);
      cylinder(q,.5,.86,.15,.027,.19,steel);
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
