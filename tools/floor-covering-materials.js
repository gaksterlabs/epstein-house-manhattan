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
