// Wall collision for the building walk-through. Pure geometry; no browser.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const {createWalkCollision} = require(path.join(__dirname, '..', 'tools', 'building-walk.js'));

const level = [{key: 'f', base: 0}];
// A wall as plan segments around a rectangle, with a height band above the level's floor.
const wall = (x0, y0, x1, y1, low = 0, high = 3) => [[x0, y0, x1, y0, low, high], [x1, y0, x1, y1, low, high], [x1, y1, x0, y1, low, high], [x0, y1, x0, y0, low, high]];
function collision(segments) {
  const c = createWalkCollision();
  c.addFloor('f', segments);
  return c;
}
// Walk in short strides, as the preview does.
function walk(c, from, to, feet = 0, levels = level) {
  let [x, y] = from;
  for (let i = 0; i < 400; i++) {
    const dx = to[0] - x, dy = to[1] - y, d = Math.hypot(dx, dy);
    if (d < .01) break;
    const reach = Math.min(.08, d), p = c.resolve(levels, x, y, x + dx / d * reach, y + dy / d * reach, feet);
    if (!p || Math.hypot(p[0] - x, p[1] - y) < 1e-4) break;
    [x, y] = p;
  }
  return [x, y];
}

test('a wall stops the body one radius from its face', () => {
  const c = collision(wall(0, 1, 10, 1.2));
  const [x, y] = walk(c, [5, 0], [5, 3]);
  assert.ok(Math.abs(x - 5) < 1e-6);
  assert.ok(Math.abs(y - (1 - c.radius)) < .001, `stops at the near face: ${y}`);
  assert.equal(c.free(level, x, y, 0), true);
});

test('a blocked diagonal slides along the wall', () => {
  const c = collision(wall(0, 1, 10, 1.2));
  const [x, y] = walk(c, [2, 0], [6, 4]);
  assert.ok(x > 4, `moves along the wall: ${x}`);
  assert.ok(y <= 1 - c.radius + .001, `stays in front of the wall: ${y}`);
});

test('a thin wall is never crossed, in a stride or in one long move', () => {
  const c = collision(wall(0, 1, 10, 1.03));
  assert.ok(walk(c, [5, 0], [5, 3])[1] < 1);
  assert.equal(c.resolve(level, 5, .5, 5, 1.6, 0), null, 'a move that lands beyond the wall is refused');
  assert.equal(c.crosses(level, 5, .5, 5, 1.6, 0), true);
});

test('a door gap wider than the body passes; a narrower gap does not', () => {
  const wide = collision([...wall(0, 1, 4.6, 1.2), ...wall(5.4, 1, 10, 1.2)]);
  assert.ok(walk(wide, [5, 0], [5, 3])[1] > 2.9, '0.8 m door');
  const narrow = collision([...wall(0, 1, 4.85, 1.2), ...wall(5.15, 1, 10, 1.2)]);
  assert.ok(walk(narrow, [5, 0], [5, 3])[1] < 1, '0.3 m gap');
});

test('only walls at body height block', () => {
  const kerb = collision(wall(0, 1, 10, 1.2, 0, .3));
  assert.ok(walk(kerb, [5, 0], [5, 3])[1] > 2.9, 'a wall below step height is stepped over');
  const lintel = collision(wall(0, 1, 10, 1.2, 2.1, 3));
  assert.ok(walk(lintel, [5, 0], [5, 3])[1] > 2.9, 'a lintel above the head is passed');
  const sill = collision(wall(0, 1, 10, 1.2, 0, .8));
  assert.ok(walk(sill, [5, 0], [5, 3])[1] < 1, 'a window sill blocks');
});

test('height bands follow the level and the feet', () => {
  const c = collision(wall(0, 1, 10, 1.2));
  const upper = [{key: 'f', base: 5}];
  assert.ok(walk(c, [5, 0], [5, 3], 0, upper)[1] > 2.9, 'a wall on the level above does not block the level below');
  assert.ok(walk(c, [5, 0], [5, 3], 5, upper)[1] < 1, 'the same wall blocks a walker on its own level');
  assert.ok(walk(c, [5, 0], [5, 3], 2.8)[1] > 2.9, 'a walker on a stair above the wall top passes');
});

test('clear distance is measured to the nearest blocking wall', () => {
  const c = collision([...wall(0, 4, 10, 4.2), ...wall(0, 2, 10, 2.2, 2.1, 3)]);
  assert.ok(Math.abs(c.clearance(level, 5, 0, 0, 1, 0) - 4) < 1e-9, 'the lintel is ignored');
  assert.equal(c.clearance(level, 5, 0, 0, -1, 0, 7), 7, 'open direction returns the reach');
});

test('a start inside the radius of a wall is pushed clear', () => {
  const c = collision(wall(0, 1, 10, 1.2));
  assert.equal(c.free(level, 5, .9, 0), false);
  const p = c.resolve(level, 5, .9, 5, .9, 0);
  assert.ok(p && c.free(level, p[0], p[1], 0) && p[1] < 1);
});
