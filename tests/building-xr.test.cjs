// VR locomotion for the building preview. Pure logic; no browser, headset or WebXR.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const {xrStick, createSnapTurn, createHold, xrHeadYaw, createXrMotion} = require(path.join(__dirname, '..', 'tools', 'building-xr.js'));

const dt = 1 / 72, close = (a, b, tolerance = 1e-6) => Math.abs(a - b) <= tolerance;
// A walker on open ground, with an optional wall across the plan at y = wall. The body keeps its radius from the wall.
function fakeWalk({wall = Infinity, radius = .22} = {}) {
  const state = {x: 0, y: 0, feet: 0, shown: 0, yaw: 0, pitch: 0}, calls = [];
  return {
    state, calls,
    travel(dx, dy) {
      calls.push([dx, dy]);
      const y = Math.min(state.y + dy, wall - radius), x = state.x + dx;
      const moved = x !== state.x || y !== state.y;
      state.x = x; state.y = y; return moved;
    },
    settle(seconds) {
      const gap = state.feet - state.shown;
      if (Math.abs(gap) <= 1e-4) return false;
      state.shown += Math.abs(gap) < .002 ? gap : gap * (1 - Math.exp(-seconds * 14)); return true;
    },
    moveTo(key, x, y, offset) { Object.assign(state, {x, y, feet: offset, shown: offset}); return key === 'floor1'; },
    refresh() {}
  };
}
// Rotation about the vertical axis, then pitch about the head's own x axis.
function quaternion(yaw, pitch = 0) {
  const cy = Math.cos(yaw / 2), sy = Math.sin(yaw / 2), cp = Math.cos(pitch / 2), sp = Math.sin(pitch / 2);
  return {x: cy * sp, y: sy * cp, z: -sy * sp, w: cy * cp};
}
const spawn = {key: 'floor1', x: 7.5, y: -2.7, offset: -1.524, yaw: 0};
function setup(options = {}, choice = {}) {
  const walk = options.walk || fakeWalk(options);
  Object.assign(walk.state, {x: spawn.x, y: spawn.y, feet: spawn.offset, shown: spawn.offset});
  const motion = createXrMotion({walk});
  motion.begin({posture: 'standing', floor: true, spawn, ...choice});
  return {walk, motion};
}
const run = (motion, head, input, frames, focused = true) => { let r; for (let i = 0; i < frames; i++) r = motion.update(dt, head, input, focused); return r; };
const headAt = (x = 0, y = 1.6, z = 0, yaw = 0) => ({x, y, z, yaw});

test('stick dead zone is radial and rescaled; diagonals never exceed full deflection', () => {
  assert.equal(xrStick(.1, .1).length, 0);
  assert.equal(xrStick(.17, 0).length, 0);
  assert.ok(close(xrStick(0, .59).length, (.59 - .18) / .82));
  const diagonal = xrStick(1, 1);
  assert.ok(close(diagonal.length, 1) && close(Math.hypot(diagonal.x, diagonal.y), 1));
  assert.deepEqual(xrStick(NaN, undefined), {x: 0, y: 0, length: 0});
});

test('first frame places the head over the spawn, facing it, whatever the headset offset', () => {
  const {walk, motion} = setup();
  const head = headAt(.5, 1.7, .3, .7);
  motion.update(dt, head, {});
  const [x, y] = motion.toPlan(head);
  assert.ok(close(x, spawn.x, 1e-9) && close(y, spawn.y, 1e-9), `head over spawn: ${[x, y]}`);
  assert.ok(close(motion.rig.yaw + head.yaw, spawn.yaw, 1e-9), 'facing the doors');
  assert.ok(close(walk.state.x, spawn.x) && close(walk.state.y, spawn.y), 'body unmoved');
  assert.ok(close(motion.rig.y, spawn.offset), 'standing: the floor-relative head height is not raised');
});

test('left stick: analogue speed up to 1.4 m/s, head-relative, pitch removed', () => {
  let {walk, motion} = setup();
  const head = headAt();
  motion.update(dt, head, {});
  run(motion, head, {move: [0, -1]}, 72);
  assert.ok(close(walk.state.y - spawn.y, 1.4, .03) && close(walk.state.x, spawn.x), `full forward for 1 s: ${walk.state.y - spawn.y}`);
  ({walk, motion} = setup());
  motion.update(dt, head, {});
  run(motion, head, {move: [0, -(.18 + .82 * .5)]}, 72);
  assert.ok(close(walk.state.y - spawn.y, .7, .03), `half deflection walks at half speed: ${walk.state.y - spawn.y}`);
  ({walk, motion} = setup());
  motion.update(dt, head, {});
  run(motion, head, {move: [1, -1]}, 72);
  assert.ok(close(Math.hypot(walk.state.x - spawn.x, walk.state.y - spawn.y), 1.4, .03), 'diagonal is clamped to walking pace');
  // After facing the doors, turn the head to plan -x (yaw +90°) and look down 50°: forward runs level along the face direction.
  ({walk, motion} = setup());
  motion.update(dt, head, {});
  const turned = headAt(0, 1.6, 0, xrHeadYaw(quaternion(Math.PI / 2, -.87)));
  assert.ok(close(turned.yaw, Math.PI / 2, 1e-9), `yaw ignores pitch: ${turned.yaw}`);
  run(motion, turned, {move: [0, -1]}, 36);
  assert.ok(walk.state.x - spawn.x < -.6 && close(walk.state.y, spawn.y, 1e-6), `moves along the face direction: ${[walk.state.x, walk.state.y]}`);
});

test('head yaw holds when looking straight down or up', () => {
  assert.ok(close(xrHeadYaw(quaternion(.8, -Math.PI / 2)), .8, 1e-6));
  assert.ok(close(xrHeadYaw(quaternion(-1.2, Math.PI / 2)), -1.2, 1e-6));
});

test('right stick snaps 30 degrees about the head, once per deflection', () => {
  const {walk, motion} = setup();
  const head = headAt(.3, 1.6, -.2, .4);
  motion.update(dt, head, {});
  const before = motion.toPlan(head), yaw = motion.rig.yaw;
  let r = motion.update(dt, head, {turn: .9});
  assert.equal(r.turned, -1, 'right deflection turns right');
  assert.ok(close(motion.rig.yaw, yaw - Math.PI / 6, 1e-9));
  const after = motion.toPlan(head);
  assert.ok(close(before[0], after[0], 1e-9) && close(before[1], after[1], 1e-9), 'the head stays where it is');
  assert.ok(close(walk.state.x, spawn.x) && close(walk.state.y, spawn.y), 'the body does not move');
  r = run(motion, head, {turn: .9}, 30);
  assert.ok(close(motion.rig.yaw, yaw - Math.PI / 6, 1e-9), 'a held stick does not repeat');
  run(motion, head, {turn: .5}, 5);
  assert.ok(close(motion.rig.yaw, yaw - Math.PI / 6, 1e-9), 'partial release does not rearm');
  run(motion, head, {turn: 0}, 1);
  r = motion.update(dt, head, {turn: -.8});
  assert.equal(r.turned, 1);
  assert.ok(close(motion.rig.yaw, yaw, 1e-9), 'released stick rearms; left deflection turns left');
});

test('snap turn waits for a centred stick after a session start', () => {
  const snap = createSnapTurn();
  snap.reset();
  assert.equal(snap.update(1), 0);
  assert.equal(snap.update(0), 0);
  assert.equal(snap.update(1), -1);
});

test('elapsed time is bounded after a pause', () => {
  const {walk, motion} = setup();
  const head = headAt();
  motion.update(dt, head, {});
  motion.update(5, head, {move: [0, -1]});
  assert.ok(close(walk.state.y - spawn.y, .14, 1e-9), `one bounded step: ${walk.state.y - spawn.y}`);
  motion.update(-1, head, {move: [0, -1]});
  motion.update(NaN, head, {move: [0, -1]});
  assert.ok(close(walk.state.y - spawn.y, .14, 1e-9), 'negative or missing time moves nothing');
});

test('seated mode raises the view once to 1.70 m; later leaning stays physical', () => {
  const {motion} = setup({}, {posture: 'seated'});
  motion.update(dt, headAt(0, 1.15), {});
  assert.ok(close(motion.seat, .55, 1e-9) && close(motion.rig.y, spawn.offset + .55, 1e-9));
  motion.update(dt, headAt(0, 1.3, -.1), {});
  assert.ok(close(motion.seat, .55, 1e-9), 'one-time offset');
  const local = setup({}, {floor: false}).motion;
  local.update(dt, headAt(0, 0), {});
  assert.ok(close(local.seat, 1.65, 1e-9), 'without floor tracking, standing eye height is set once');
});

test('step height eases while head tracking passes through unfiltered', () => {
  const {walk, motion} = setup();
  motion.update(dt, headAt(), {});
  walk.state.feet = spawn.offset + .165;
  motion.update(dt, headAt(), {});
  const first = motion.rig.y - spawn.offset;
  assert.ok(first > 0 && first < .165 * .5, `eases over a riser: ${first}`);
  run(motion, headAt(), {}, 72);
  assert.ok(close(motion.rig.y - spawn.offset, .165, 1e-6), 'settles on the step');
});

test('hold Y for one second to return to the footpath, once per hold', () => {
  const {walk, motion} = setup();
  const head = headAt(.2, 1.6, .1, .3);
  motion.update(dt, head, {});
  run(motion, head, {move: [0, -1]}, 72);
  run(motion, head, {turn: 1}, 1); run(motion, head, {}, 1);
  const moved = [walk.state.x, walk.state.y];
  let r = run(motion, head, {recover: true}, 60);
  assert.ok(!r.recovered && close(walk.state.x, moved[0]) && close(walk.state.y, moved[1]), 'a short press does nothing');
  let recovered = 0;
  for (let i = 0; i < 40; i++) if (motion.update(dt, head, {recover: true}).recovered) recovered++;
  assert.equal(recovered, 1, 'fires once after a second');
  const [x, y] = motion.toPlan(head);
  assert.ok(close(x, spawn.x, 1e-9) && close(y, spawn.y, 1e-9) && close(motion.rig.yaw + head.yaw, spawn.yaw, 1e-9), 'back on the spawn, facing the doors');
  run(motion, head, {recover: true}, 200);
  run(motion, head, {}, 1);
  recovered = 0;
  for (let i = 0; i < 80; i++) if (motion.update(dt, head, {recover: true}).recovered) recovered++;
  assert.equal(recovered, 1, 'a new hold recovers again');
  const hold = createHold(1);
  assert.equal(hold.update(true, .5), false);
  hold.reset();
  assert.equal(hold.update(true, 2), false, 'a reset waits for release');
});

test('lost focus or tracking stops travel and clears pending input', () => {
  const {walk, motion} = setup();
  const head = headAt();
  motion.update(dt, head, {});
  run(motion, head, {move: [0, -1], turn: 1, recover: true}, 100, false);
  assert.ok(close(walk.state.y, spawn.y) && close(motion.rig.yaw, 0), 'no travel, turn or recovery without focus');
  let r = motion.update(dt, head, {turn: 1});
  assert.equal(r.turned, 0, 'a stick held through the focus loss must recentre first');
  r = run(motion, null, {move: [0, -1]}, 50);
  assert.ok(r.lost && close(walk.state.y, spawn.y), 'no travel without tracking');
});

test('walls stop the body; the rig moves only as far as the body', () => {
  const {walk, motion} = setup({wall: spawn.y + 1});
  const head = headAt();
  motion.update(dt, head, {});
  run(motion, head, {move: [0, -1]}, 144);
  assert.ok(close(walk.state.y, spawn.y + 1 - .22, 1e-9), 'stops one radius from the wall');
  const [, y] = motion.toPlan(head);
  assert.ok(close(y, walk.state.y, 1e-9), 'the head stays with the body');
});

test('a real lean into a wall fades the view instead of pushing it back', () => {
  const {walk, motion} = setup({wall: spawn.y + .5});
  motion.update(dt, headAt(), {});
  const rig = {...motion.rig};
  let r;
  for (let i = 1; i <= 15; i++) r = motion.update(dt, headAt(0, 1.6, -.01 * i), {});
  assert.ok(r.gap < .01 && r.fade === 0, 'a gradual lean in open space moves the body with the head');
  r = motion.update(dt, headAt(0, 1.6, -3), {});
  assert.ok(r.gap > 2.5 && walk.state.y - spawn.y < .3, 'a tracking jump does not carry the body');
  r = run(motion, headAt(0, 1.6, -.15), {}, 10);
  r = run(motion, headAt(0, 1.6, -.75), {}, 30);
  assert.ok(close(walk.state.y, spawn.y + .5 - .22, 1e-9), 'the body stops at the wall');
  assert.ok(r.gap > .4 && r.fade > .5, `the view fades: ${JSON.stringify(r)}`);
  assert.deepEqual({x: motion.rig.x, z: motion.rig.z, yaw: motion.rig.yaw}, {x: rig.x, z: rig.z, yaw: rig.yaw}, 'tracked view is not moved');
  r = run(motion, headAt(0, 1.6, -.2), {}, 30);
  assert.equal(r.fade, 0, 'clears when the head returns');
});

test('a recentre keeps the body and heading', () => {
  const {walk, motion} = setup();
  motion.update(dt, headAt(), {});
  run(motion, headAt(), {move: [0, -1]}, 20);
  const body = [walk.state.x, walk.state.y], yaw = walk.state.yaw;
  motion.realign(yaw);
  const jumped = headAt(1.2, 1.6, -.8, 1.1);
  motion.update(dt, jumped, {});
  const [x, y] = motion.toPlan(jumped);
  assert.ok(close(x, body[0], 1e-9) && close(y, body[1], 1e-9) && close(motion.rig.yaw + jumped.yaw, yaw, 1e-9));
});

test('right stick up and down change level once per push, behind a short fade, and only when focused', () => {
  const walk = fakeWalk(), levels = [];
  walk.changeLevel = direction => {
    levels.push(direction);
    if (walk.state.feet + direction * 5 > 12) return false;
    Object.assign(walk.state, {x: walk.state.x + .4, feet: walk.state.feet + direction * 5, shown: walk.state.feet + direction * 5});
    return true;
  };
  Object.assign(walk.state, {x: spawn.x, y: spawn.y, feet: 0, shown: 0});
  const motion = createXrMotion({walk, changeLevel: walk.changeLevel});
  motion.begin({posture: 'standing', floor: true, spawn});
  const head = headAt(.2, 1.6, -.1, .3);
  run(motion, head, {}, 3);
  const yaw = motion.rig.yaw + head.yaw;
  let r = motion.update(dt, head, {level: -.9});
  assert.equal(r.level, 1);
  assert.deepEqual(levels, [1]);
  const [x, y] = motion.toPlan(head);
  assert.ok(close(x, walk.state.x, 1e-9) && close(y, walk.state.y, 1e-9), 'head over the new body point');
  assert.ok(close(motion.rig.yaw + head.yaw, yaw, 1e-9), 'same facing');
  assert.ok(close(motion.rig.y, 5), `eye level follows the new floor: ${motion.rig.y}`);
  assert.ok(r.fade > .9, 'fade covers the jump');
  r = run(motion, head, {level: -.9}, 30);
  assert.deepEqual(levels, [1], 'holding the stick does not repeat');
  assert.ok(r.fade < .01, 'fade clears');
  run(motion, head, {level: 0}, 2);
  r = motion.update(dt, head, {level: .9});
  assert.equal(r.level, -1);
  assert.ok(close(walk.state.feet, 0));
  run(motion, head, {level: 0}, 2);
  motion.update(dt, head, {level: -.9}); run(motion, head, {level: 0}, 2);
  motion.update(dt, head, {level: -.9}); run(motion, head, {level: 0}, 2);
  r = motion.update(dt, head, {level: -.9});
  assert.equal(r.level, 0, 'a refused change does nothing');
  assert.ok(close(walk.state.feet, 10));
  run(motion, head, {level: 0}, 2);
  r = motion.update(dt, head, {level: .9}, false);
  assert.equal(r.level, 0, 'no level change while the system menu is open');
  r = motion.update(dt, head, {level: .4});
  assert.equal(r.level, 0, 'a half push does nothing');
});
