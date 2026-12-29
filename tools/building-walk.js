/* Walk-through for the building preview. Plan metres: x and y as in the scene data; world z is -y. */

/* Wall collision for a standing body. Pure geometry: no rendering. */
function createWalkCollision(options){
  "use strict";
  options=options||{};
  const radius=options.radius??.22,stepUp=options.stepUp??.32,height=options.height??1.7,cell=options.cell??1;
  const floors=new Map();
  // segments: [ax,ay,bx,by,bottom,top]. bottom and top are metres above the level's floor.
  function addFloor(key,segments){
    const data=new Float64Array(segments.length*6),grid=new Map();let low=Infinity,high=-Infinity;
    segments.forEach((s,n)=>{
      const i=n*6;data.set(s,i);low=Math.min(low,s[4]);high=Math.max(high,s[5]);
      const x0=Math.floor(Math.min(s[0],s[2])/cell),x1=Math.floor(Math.max(s[0],s[2])/cell);
      const y0=Math.floor(Math.min(s[1],s[3])/cell),y1=Math.floor(Math.max(s[1],s[3])/cell);
      for(let cx=x0;cx<=x1;cx++)for(let cy=y0;cy<=y1;cy++){
        const k=cx*8192+cy;let list=grid.get(k);if(!list)grid.set(k,list=[]);list.push(i);
      }
    });
    floors.set(key,{data,grid,low,high});
  }
  // Visit each segment near the box that stands in the way of a body with its feet at `feet`.
  // A wall that ends below step height, or starts above the head, does not block.
  function each(levels,x0,y0,x1,y1,feet,visit){
    const low=feet+stepUp+.01,high=feet+height;
    const cx0=Math.floor(Math.min(x0,x1)/cell),cx1=Math.floor(Math.max(x0,x1)/cell),cy0=Math.floor(Math.min(y0,y1)/cell),cy1=Math.floor(Math.max(y0,y1)/cell);
    for(const level of levels){
      const f=floors.get(level.key);if(!f||level.base+f.high<=low||level.base+f.low>=high)continue;
      const d=f.data;
      for(let cx=cx0;cx<=cx1;cx++)for(let cy=cy0;cy<=cy1;cy++){
        const list=f.grid.get(cx*8192+cy);if(!list)continue;
        for(const i of list){
          if(level.base+d[i+5]<=low||level.base+d[i+4]>=high)continue;
          if(visit(d[i],d[i+1],d[i+2],d[i+3])===false)return false;
        }
      }
    }
    return true;
  }
  // Squared distance from a point to a segment; `out` receives the nearest point.
  const out=[0,0];
  function near(ax,ay,bx,by,x,y){
    const dx=bx-ax,dy=by-ay,l=dx*dx+dy*dy,t=l?Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/l)):0;
    out[0]=ax+dx*t;out[1]=ay+dy*t;
    return (x-out[0])**2+(y-out[1])**2;
  }
  function free(levels,x,y,feet,slack=.002){
    const limit=(radius-slack)**2;
    return each(levels,x-radius,y-radius,x+radius,y+radius,feet,(ax,ay,bx,by)=>near(ax,ay,bx,by,x,y)>=limit);
  }
  const side=(ax,ay,bx,by,x,y)=>(bx-ax)*(y-ay)-(by-ay)*(x-ax);
  function crosses(levels,x0,y0,x1,y1,feet){
    return !each(levels,x0,y0,x1,y1,feet,(ax,ay,bx,by)=>
      !(side(ax,ay,bx,by,x0,y0)*side(ax,ay,bx,by,x1,y1)<0&&side(x0,y0,x1,y1,ax,ay)*side(x0,y0,x1,y1,bx,by)<0));
  }
  // Move from (x0,y0) toward (x1,y1). Returns the nearest free position, which slides along walls, or null.
  function resolve(levels,x0,y0,x1,y1,feet){
    let x=x1,y=y1,stuck=false;
    for(let pass=0;pass<4;pass++){
      let pushed=false;
      each(levels,x-radius,y-radius,x+radius,y+radius,feet,(ax,ay,bx,by)=>{
        const d2=near(ax,ay,bx,by,x,y);if(d2>=radius*radius)return;
        const d=Math.sqrt(d2);if(d<1e-9){stuck=true;return false;}
        const push=(radius-d+1e-6)/d;x+=(x-out[0])*push;y+=(y-out[1])*push;pushed=true;
      });
      if(stuck)return null;
      if(!pushed)break;
    }
    // A push can come from the far face of a thin wall. Never accept a path through a wall.
    if(!free(levels,x,y,feet)||crosses(levels,x0,y0,x,y,feet))return null;
    return [x,y];
  }
  // Clear distance from a point along a unit direction, up to `reach`.
  function clearance(levels,x,y,dx,dy,feet,reach=12){
    let best=reach;
    each(levels,x,y,x+dx*reach,y+dy*reach,feet,(ax,ay,bx,by)=>{
      const ex=bx-ax,ey=by-ay,den=dx*ey-dy*ex;if(Math.abs(den)<1e-12)return;
      const t=((ax-x)*ey-(ay-y)*ex)/den,u=((ax-x)*dy-(ay-y)*dx)/den;
      if(t>=0&&u>=0&&u<=1&&t<best)best=t;
    });
    return best;
  }
  return {addFloor,resolve,free,crosses,clearance,radius,stepUp,height};
}

/* Eye-level camera that walks on floors and stairs. Walls, stair rails, ledges and low soffits stop it.
   options.levels() lists the shown levels, lowest first: {key, base, floor, ground, boxes}. base is the
   world height of the level's floor; ground holds the meshes a person can stand on; boxes holds the world
   bounds of each as [mesh, minX, minY, minZ, maxX, maxY, maxZ]; blockers holds the shown wall groups. */
function createWalkMode(THREE,options){
  "use strict";
  const {camera,dom,collision,levels,extraGround=()=>[],onChange=()=>{},onStatus=()=>{},onExit=()=>{}}=options;
  const eye=options.eye??1.65,maxDrop=options.maxDrop??.6,headroom=options.headroom??eye+.1,fov=options.fov??68;
  const speed=options.speed??1.4,runSpeed=options.runSpeed??3.6,turnRate=options.turnRate??1.9,stride=.08,stepUp=collision.stepUp;
  const ray=new THREE.Raycaster(),origin=new THREE.Vector3(),down=new THREE.Vector3(0,-1,0),up=new THREE.Vector3(0,1,0);
  const state={x:0,y:0,feet:0,shown:0,yaw:0,pitch:0};
  const keys=new Set(),near=[];
  // cameraHeld: another controller (the WebXR rig) owns the camera; the walker keeps the body and the status.
  let active=false,last=0,fast=false,drag=null,status='',cameraHeld=false;
  const bindings={KeyW:'ahead',ArrowUp:'ahead',KeyS:'back',ArrowDown:'back',KeyA:'left',KeyD:'right',ArrowLeft:'turnLeft',ArrowRight:'turnRight'};
  const typing=e=>e.target.closest?.('input:not([type=checkbox]),textarea,select,[contenteditable]:not([contenteditable="false"])');

  // Highest standing surface or soffit on a vertical ray. Levels far above or below the ray are skipped.
  function probe(x,y,from,direction,reach){
    origin.set(x,from,-y);ray.set(origin,direction);ray.near=0;ray.far=reach;
    const low=direction.y<0?from-reach:from,high=direction.y<0?from:from+reach;
    let best=null;
    const test=list=>{
      if(!list.length)return;
      const hit=ray.intersectObjects(list,false)[0];
      if(hit&&(best===null||hit.distance<best.distance))best=hit;
    };
    // Stairs rise above their level's floor, and roof surfaces step below it.
    // Only meshes whose bounds meet the ray are tested.
    for(const level of levels())if(level.base-3<=high&&level.base+6.5>=low){
      near.length=0;
      for(const b of level.boxes)if(b[1]<=x+.01&&b[4]>=x-.01&&b[3]<=-y+.01&&b[6]>=-y-.01&&b[2]<=high&&b[5]>=low)near.push(b[0]);
      test(near);
    }
    test(extraGround());
    return best;
  }
  const surface=(x,y,from,reach)=>{const hit=probe(x,y,from,down,reach);return hit?hit.point.y:null;};
  // Floor height under the body. Where the centre finds none, samples around it bridge a small gap
  // between a stair and a slab.
  function ground(x,y,feet){
    let best=surface(x,y,feet+stepUp,stepUp+maxDrop);
    if(best===null)for(const [dx,dy] of [[.12,0],[-.12,0],[0,.12],[0,-.12]]){
      const h=surface(x+dx,y+dy,feet+stepUp,stepUp+maxDrop);
      if(h!==null&&(best===null||h>best))best=h;
    }
    return best;
  }
  const lowSoffit=(x,y,feet)=>probe(x,y,feet+stepUp,up,headroom-stepUp)!==null;
  function attempt(dx,dy){
    const all=levels(),p=collision.resolve(all,state.x,state.y,state.x+dx,state.y+dy,state.feet);
    if(!p)return false;
    const h=ground(p[0],p[1],state.feet);
    if(h===null||lowSoffit(p[0],p[1],h))return false;
    state.x=p[0];state.y=p[1];state.feet=h;
    return true;
  }
  // What stops a stride from here: 'wall', 'drop' (no floor within reach), 'headroom', or null.
  function obstacle(dx,dy){
    const p=collision.resolve(levels(),state.x,state.y,state.x+dx,state.y+dy,state.feet);
    if(!p)return 'wall';
    const h=ground(p[0],p[1],state.feet);
    if(h===null)return 'drop';
    if(lowSoffit(p[0],p[1],h))return 'headroom';
    return Math.hypot(p[0]-state.x,p[1]-state.y)<Math.hypot(dx,dy)*.2?'wall':null;
  }
  // One short stride. A blocked diagonal still moves along the free axis.
  const stepBy=(dx,dy)=>attempt(dx,dy)||(dx&&dy?attempt(dx,0)||attempt(0,dy):false);
  function travel(dx,dy){
    const length=Math.hypot(dx,dy);if(length<1e-9)return false;
    const count=Math.ceil(length/stride);let moved=false;
    for(let i=0;i<count;i++){if(stepBy(dx/count,dy/count))moved=true;else break;}
    return moved;
  }
  function apply(){
    if(!cameraHeld){
      camera.rotation.order='YXZ';camera.rotation.set(state.pitch,state.yaw,0);
      camera.position.set(state.x,state.shown+eye,-state.y);
    }
    onChange();report();
  }
  // The shown floor height follows the feet smoothly over steps. Returns true when it moved.
  function settle(seconds){
    const gap=state.feet-state.shown;
    if(Math.abs(gap)<=1e-4)return false;
    state.shown+=Math.abs(gap)<.002?gap:gap*(1-Math.exp(-seconds*14));
    return true;
  }
  const inside=(polygons,x,y)=>polygons.some(p=>{
    const within=r=>{let hit=false;for(let i=0,j=r.length-1;i<r.length;j=i++){const a=r[i],b=r[j];if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])hit=!hit;}return hit;};
    return within(p.e)&&!p.h.some(within);
  });
  function current(){
    const all=levels();let found=all[0]||null;
    for(const level of all)if(level.base<=state.feet+.75)found=level;
    return found;
  }
  function report(){
    const level=current();if(!level)return;
    const room=level.floor.spaces.find(s=>s.polygons.length&&inside(s.polygons,state.x,state.y));
    const text=level.floor.label+(room?' · '+room.label:'');
    if(text!==status){status=text;onStatus({level,room,text});}
  }
  // Stand at a plan point on a level. offset is the height of the chosen surface above the level's floor.
  function place(key,x,y,offset){
    const all=levels(),level=all.find(l=>l.key===key);if(!level)return false;
    const h=offset===undefined?surface(x,y,level.base+.6,3.4):surface(x,y,level.base+offset+.3,.9);
    if(h===null)return false;
    let p=[x,y];
    if(!collision.free(all,x,y,h))p=collision.resolve(all,x,y,x,y,h);
    if(!p||lowSoffit(p[0],p[1],h))return false;
    const g=ground(p[0],p[1],h);if(g===null)return false;
    state.x=p[0];state.y=p[1];state.feet=state.shown=g;
    return true;
  }
  // Face the longest clear run, so that a walk does not start against a wall.
  function faceOpen(){
    const all=levels();let best=-1;
    for(let i=0;i<16;i++){
      const yaw=i*Math.PI/8,d=collision.clearance(all,state.x,state.y,-Math.sin(yaw),Math.cos(yaw),state.feet);
      if(d>best+1e-6){best=d;state.yaw=yaw;}
    }
  }
  // spots: plan points to try in order. Returns false when none is free.
  function start(key,spots,offset,facing){
    const level=levels().find(l=>l.key===key);if(!level)return false;
    let placed=spots.some(p=>place(key,p[0],p[1],offset));
    if(facing&&(!placed||Math.hypot(state.x-spots[0][0],state.y-spots[0][1])>.02||Math.abs(state.feet-level.base-offset)>.05))return false;
    if(!placed){
      const [x0,y0,x1,y1]=level.floor.bounds;
      scan:for(let x=x0+.5;x<x1;x+=.5)for(let y=y0+.5;y<y1;y+=.5)if(place(key,x,y)){placed=true;break scan;}
    }
    if(!placed)return false;
    active=true;keys.clear();drag=null;status='';last=performance.now();
    state.pitch=facing?.pitch??0;
    if(facing)state.yaw=facing.yaw;else faceOpen();
    camera.fov=fov;camera.updateProjectionMatrix();apply();
    return true;
  }
  function stop(){active=false;keys.clear();drag=null;}
  function moveTo(key,x,y,offset){
    if(!active||!place(key,x,y,offset))return false;
    apply();return true;
  }
  // Go to the next shown level, at the same plan point where that is free. The ground must be that level's
  // own floor (offset 0), not a lower surface such as the street seen through it.
  function changeLevel(direction,spots){
    const all=levels(),here=current(),target=all[all.indexOf(here)+direction];
    if(!active||!target)return false;
    const options=[[state.x,state.y],...spots(target)];
    if(!options.some(p=>place(target.key,p[0],p[1],0)))return false;
    apply();return true;
  }
  // Floor point under the pointer: the first surface that faces up, where no wall stands in front of it.
  function pick(clientX,clientY){
    const r=dom.getBoundingClientRect(),normal=new THREE.Vector3();
    ray.near=0;ray.far=Infinity;ray.setFromCamera(new THREE.Vector2((clientX-r.x)/r.width*2-1,-(clientY-r.y)/r.height*2+1),camera);
    let best=null;
    for(const level of levels())for(const hit of ray.intersectObjects(level.ground,false)){
      if(!hit.face||normal.copy(hit.face.normal).transformDirection(hit.object.matrixWorld).y<.5)continue;
      if(!best||hit.distance<best.distance)best={key:level.key,x:hit.point.x,y:-hit.point.z,offset:hit.point.y-level.base,distance:hit.distance};
      break;
    }
    // A wall in front of the floor point hides it: no move through a wall.
    if(best)for(const level of levels()){
      const hit=ray.intersectObjects(level.blockers||[],true)[0];
      if(hit&&hit.distance<best.distance)return null;
    }
    return best;
  }
  // Call once for each frame. Returns true when the view changed.
  function step(now=performance.now()){
    const seconds=Math.min(.1,Math.max(0,(now-last)/1000));last=now;
    if(!active)return false;
    const held=name=>[...keys].some(k=>bindings[k]===name);
    let changed=false;
    const turn=(held('turnLeft')?1:0)-(held('turnRight')?1:0);
    if(turn){state.yaw+=turn*turnRate*seconds;changed=true;}
    const ahead=(held('ahead')?1:0)-(held('back')?1:0),across=(held('right')?1:0)-(held('left')?1:0);
    if(ahead||across){
      const fx=-Math.sin(state.yaw),fy=Math.cos(state.yaw),length=Math.hypot(ahead,across),reach=(fast?runSpeed:speed)*seconds/length;
      if(travel((fx*ahead+fy*across)*reach,(fy*ahead-fx*across)*reach))changed=true;
    }
    if(settle(seconds))changed=true;
    if(changed)apply();
    return changed;
  }
  addEventListener('keydown',e=>{
    fast=e.shiftKey;
    if(!active||e.defaultPrevented||e.ctrlKey||e.altKey||e.metaKey||typing(e))return;
    if(e.key==='Escape'){e.preventDefault();onExit();}
    else if(e.key==='PageUp'||e.key==='PageDown'){e.preventDefault();if(!e.repeat)options.onLevelKey?.(e.key==='PageUp'?1:-1);}
    else if(bindings[e.code]){e.preventDefault();keys.add(e.code);}
  });
  addEventListener('keyup',e=>{fast=e.shiftKey;keys.delete(e.code);});
  addEventListener('blur',()=>keys.clear());
  dom.addEventListener('pointerdown',e=>{
    if(!active||e.button!==0)return;
    drag={id:e.pointerId,x:e.clientX,y:e.clientY};dom.setPointerCapture?.(e.pointerId);
  });
  dom.addEventListener('pointermove',e=>{
    if(!active||!drag||e.pointerId!==drag.id)return;
    state.yaw-=(e.clientX-drag.x)*.0042;state.pitch=Math.max(-1.45,Math.min(1.45,state.pitch-(e.clientY-drag.y)*.0042));
    drag.x=e.clientX;drag.y=e.clientY;apply();
  });
  for(const name of ['pointerup','pointercancel'])dom.addEventListener(name,e=>{if(drag&&e.pointerId===drag.id)drag=null;});
  // Walk in a straight line toward a plan point without the frame clock. Used by the checks.
  function walkTo(x,y){
    // A walker that slides to a stop against a wall makes no more progress.
    for(let i=0,stalled=0;i<4000&&stalled<4;i++){
      const dx=x-state.x,dy=y-state.y,d=Math.hypot(dx,dy);
      if(d<.03)break;
      const reach=Math.min(stride,d);if(!stepBy(dx/d*reach,dy/d*reach))break;
      stalled=d-Math.hypot(x-state.x,y-state.y)<.004?stalled+1:0;
    }
    state.shown=state.feet;if(active)apply();
    return {reached:Math.hypot(x-state.x,y-state.y)<.05,x:state.x,y:state.y,feet:state.feet};
  }
  // travel, settle, refresh and hold let another input source (the WebXR controllers) drive the same body.
  return {start,stop,step,moveTo,changeLevel,pick,walkTo,obstacle,travel,settle,refresh:apply,hold:v=>{cameraHeld=Boolean(v);},
    state,eye,get active(){return active;},get status(){return status;},get level(){return current();}};
}
if(typeof module!=='undefined')module.exports={createWalkCollision,createWalkMode};
