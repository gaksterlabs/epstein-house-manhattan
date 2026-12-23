/* Plan-view floor materials shared by the room and building previews.
   Layers arrive in plan units with a plan-to-UV matrix, so the renderer gives the perspective. */
function createFloorCoverings(THREE, library, redraw) {
  'use strict';
  const textures = new Map(), materials = new Map();
  function texture(id) {
    if (!textures.has(id)) {
      const item = library[id], map = new THREE.TextureLoader().load(item.url, redraw);
      map.encoding = THREE.sRGBEncoding; map.anisotropy = 8; // The renderer clamps this to its limit.
      map.wrapS = map.wrapT = item.repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
      textures.set(id, map);
    }
    return textures.get(id);
  }
  function material(layer) {
    const opacity = layer.opacity === undefined ? 1 : layer.opacity, key = [layer.material, layer.order, opacity].join('|');
    if (!materials.has(key)) materials.set(key, new THREE.MeshLambertMaterial({
      map: texture(layer.material), side: THREE.DoubleSide, transparent: opacity < 1, opacity,
      // Later layers in a room draw above earlier ones without visible thickness.
      polygonOffset: true, polygonOffsetFactor: -2 - layer.order, polygonOffsetUnits: -4 - 2 * layer.order
    }));
    return materials.get(key);
  }
  /* A thin slab whose UVs follow the layer matrix. The caller sets position.y. */
  function mesh(layer, thickness) {
    if (!library[layer.material]) return null;
    const m = layer.matrix, uv = v => new THREE.Vector2(m[0] * v.x + m[1] * v.y + m[2], m[3] * v.x + m[4] * v.y + m[5]);
    const point = (vertices, i) => new THREE.Vector3(vertices[i * 3], vertices[i * 3 + 1], vertices[i * 3 + 2]);
    const UVGenerator = {
      generateTopUV: (geometry, vertices, a, b, c) => [a, b, c].map(i => uv(point(vertices, i))),
      generateSideWallUV: (geometry, vertices, a, b, c, d) => [a, b, c, d].map(i => uv(point(vertices, i)))
    };
    const shapes = layer.polygons.map(p => {
      const s = new THREE.Shape(p.e.map(v => new THREE.Vector2(v[0], v[1])));
      p.h.forEach(h => s.holes.push(new THREE.Path(h.map(v => new THREE.Vector2(v[0], v[1])))));
      return s;
    });
    const result = new THREE.Mesh(new THREE.ExtrudeGeometry(shapes, {depth: thickness, bevelEnabled: false, UVGenerator}), material(layer));
    result.rotation.x = -Math.PI / 2; result.userData.floorCovering = layer.space_id;
    return result;
  }
  return {mesh, loaded: id => !!textures.get(id)?.image};
}

/* Draft room wall finishes: each wall face takes the texture of the room in front of it.
   unit is plan units per metre: 1 for metres, 1 / .3048 for feet. */
function createWallFinishes(THREE, library, redraw, unit) {
  'use strict';
  unit = unit || 1;
  const materials = new Map(), probe = .3 * unit;
  function side(id) {
    const item = library[id]; if (!item) return null;
    if (!materials.has(id)) {
      const map = new THREE.TextureLoader().load(item.url, redraw);
      map.encoding = THREE.sRGBEncoding; map.wrapS = map.wrapT = THREE.RepeatWrapping; map.anisotropy = 8;
      map.repeat.set(1 / (item.size_m[0] * unit), -1 / (item.size_m[1] * unit)); // Negative V shows the image upright.
      materials.set(id, new THREE.MeshLambertMaterial({map, side: THREE.DoubleSide}));
    }
    return materials.get(id);
  }
  const inRing = (x, y, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [a, b] = r[i], [d, e] = r[j]; if ((b > y) !== (e > y) && x < (d - a) * (y - b) / (e - b) + a) c = !c; } return c; };
  const inSpace = (x, y, s) => (s.polygons || []).some(q => inRing(x, y, q.e) && !q.h.some(h => inRing(x, y, h)));
  /* m is an extruded wall mesh before rotation; bottom is its base height in plan units. */
  function apply(m, spaces, plain, bottom) {
    const rooms = (spaces || []).filter(s => s.wall_material && side(s.wall_material)); if (!rooms.length) return m;
    const g = m.geometry, pos = g.attributes.position, nrm = g.attributes.normal, uv = g.attributes.uv;
    const mats = [plain, plain], order = [[], []];
    // Each extruded shape adds a cap group (0) and a side group (1).
    g.groups.forEach(({start, count, materialIndex}) => {
      if (materialIndex === 0) { for (let i = start; i < start + count; i++) order[0].push(i); return; }
      for (let i = start; i < start + count; i++) uv.setY(i, uv.getY(i) - 1 - bottom); // V runs from the floor across stacked bands.
      for (let i = start; i < start + count; i += 3) {
        const x = (pos.getX(i) + pos.getX(i + 1) + pos.getX(i + 2)) / 3 + nrm.getX(i) * probe, y = (pos.getY(i) + pos.getY(i + 1) + pos.getY(i + 2)) / 3 + nrm.getY(i) * probe;
        const r = rooms.find(r => inSpace(x, y, r)), t = r ? side(r.wall_material) : plain;
        let k = mats.indexOf(t, 1); if (k < 0) { k = mats.length; mats.push(t); order.push([]); }
        order[k].push(i, i + 1, i + 2);
      }
    });
    const index = []; g.clearGroups();
    order.forEach((ids, k) => { if (ids.length) g.addGroup(index.length, ids.length, k); index.push(...ids); });
    g.setIndex(index); m.material = mats; return m;
  }
  return {apply};
}
