"""Build a walkable 3D model of the 2019 Cellar from its reconstructed layout record.

Outputs, under .asset-work/cellar-2019-model/ (generated, not committed):
- cellar-2019.glb: the model in metres, Y up. North (the rear) is -Z; East 71st Street is +Z.
- index.html: one self-contained page with an orbit view, a walk mode and WebXR for Quest Browser.
  It embeds the project's Three.js r128, building-walk.js and building-xr.js.

The layout is a reconstruction from photographs and partial drawings, not a survey. Walls are drawn where
rooms do not reach: unassigned areas become solid. Edit house-plan/_reconstruction/cellar-2019-layout.json
and rerun. Serve the page to a headset with:
    tools\\serve_vr_preview.py --page .asset-work\\cellar-2019-model\\index.html
"""
import argparse
import base64
import json
import math
from pathlib import Path
import re
import struct

import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = ROOT / 'house-plan/_reconstruction/cellar-2019-layout.json'
VIEWER = ROOT / '3d-models/9E71_3d_viewer_offline.html'
OUTPUT = ROOT / '.asset-work/cellar-2019-model'

FT = 0.3048
CEILING_M = 2.44          # about 8 ft, from the kitchen photographs
DOOR_HEAD_M = 2.18        # 86 in kitchen door head, from the kitchen photographs
WINDOW_SILL_M, WINDOW_HEAD_M = 1.3, 2.1
EXTERIOR_WALL_M = 1.4 * FT
PARTITION_HALF_M = 0.06   # rooms that share an edge get a 0.12 m partition
CUT_DEPTH_M = 0.5         # each side of a door line
TILE_M = 9 * 0.0254
TILED_ROOMS = {'CORRIDOR', 'KITCHEN', 'PANTRY', 'STAIR-LOBBY', 'EAST-LEG', 'SERVICE-ENTRY'}

FLOOR_COLOURS = {'confirmed': (0.86, 0.85, 0.82), 'probable': (0.82, 0.80, 0.76),
                 'approximate': (0.85, 0.76, 0.62), 'unseen': (0.70, 0.74, 0.80)}
WALL_COLOUR = (0.93, 0.93, 0.91)
FIXTURE_COLOURS = {'counter': (0.62, 0.64, 0.66), 'lift': (0.45, 0.47, 0.50), 'stair': (0.36, 0.46, 0.62),
                   'landing': (0.36, 0.46, 0.62), 'appliance': (0.70, 0.72, 0.74), 'tall': (0.66, 0.68, 0.70),
                   'hood': (0.74, 0.76, 0.78), 'table': (0.78, 0.80, 0.81), 'hatch': (0.80, 0.82, 0.84)}
WHITE_FINISH = (0.93, 0.93, 0.90)
NO_COLLISION = {'hood', 'hatch'}   # above head height, or flush with a wall
FIXTURE_HEIGHTS = {'counter': 0.9, 'lift': CEILING_M, 'stair': CEILING_M}
TALL_COUNTERS = {'LOCKERS': 1.9, 'WASHERS': 1.0}


def fixture_height(item):
    """Top of a fixture in metres: height_ft when the layout gives it, else a default for the kind."""
    if 'height_ft' in item:
        return item['height_ft'] * FT
    return TALL_COUNTERS.get(item['id'], FIXTURE_HEIGHTS.get(item['kind'], 0.9))
ART_COLOURS = {'ART-STREAKS': (0.08, 0.08, 0.09), 'ART-CAGES': (0.55, 0.43, 0.30), 'ART-WHITE': (0.97, 0.96, 0.92),
               'ART-BLUE-DOORS': (0.42, 0.58, 0.62), 'ART-EMBROIDERY': (0.78, 0.66, 0.38), 'ART-ROBE': (0.55, 0.55, 0.55)}


def plan_point(x_ft, y_ft, depth_ft):
    """Layout feet (y south from the rear wall) to plan metres (y north from the street wall)."""
    return x_ft * FT, (depth_ft - y_ft) * FT


def plan_polygon(points, depth_ft):
    return orient(Polygon([plan_point(x, y, depth_ft) for x, y in points]).buffer(0), 1.0)


def polygons(geometry):
    if geometry.is_empty:
        return []
    if geometry.geom_type == 'Polygon':
        return [geometry]
    return [g for g in getattr(geometry, 'geoms', []) if g.geom_type == 'Polygon' and g.area > 1e-6]


class Mesh:
    """Flat-shaded triangles in world metres: x east, y up, z = -plan y."""

    def __init__(self, name, kind, colour, opacity=1.0, tiles=False):
        self.name, self.kind, self.colour, self.opacity, self.tiles = name, kind, colour, opacity, tiles
        self.positions, self.normals = [], []

    def triangle(self, a, b, c, normal):
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if sum(n[i] * normal[i] for i in range(3)) < 0:
            b, c = c, b
        for p in (a, b, c):
            self.positions.extend(p)
            self.normals.extend(normal)

    def cap(self, polygon, height, up):
        for tri in shapely.constrained_delaunay_triangles(polygon).geoms:
            pts = list(tri.exterior.coords)[:3]
            self.triangle(*[(x, height, -y) for x, y in pts], (0, 1 if up else -1, 0))

    def prism(self, polygon, bottom, top, caps=True):
        polygon = orient(polygon, 1.0)
        if caps:
            self.cap(polygon, top, True)
            self.cap(polygon, bottom, False)
        for ring in [polygon.exterior, *polygon.interiors]:
            pts = list(ring.coords)
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                length = math.hypot(x1 - x0, y1 - y0)
                if length < 1e-6:
                    continue
                normal = ((y1 - y0) / length, 0, (x1 - x0) / length)  # outward (dy, -dx) in plan, z = -y
                a, b, c, d = (x0, bottom, -y0), (x1, bottom, -y1), (x1, top, -y1), (x0, top, -y0)
                self.triangle(a, b, c, normal)
                self.triangle(a, c, d, normal)

    @property
    def empty(self):
        return not self.positions


def opening_line(item, depth_ft):
    x1, y1, x2, y2 = item['at']
    return LineString([plan_point(x1, y1, depth_ft), plan_point(x2, y2, depth_ft)])


def build(layout):
    wide_ft, depth_ft = layout['interior_ft']
    interior = box(0, 0, wide_ft * FT, depth_ft * FT)
    rooms = [(r, plan_polygon(r['polygon'], depth_ft)) for r in layout['rooms']]
    clear = unary_union([p.buffer(-PARTITION_HALF_M, join_style='mitre') for _, p in rooms])
    solid = interior.buffer(EXTERIOR_WALL_M, join_style='mitre').difference(clear)

    cuts = []
    for item in layout['doors']:
        line = opening_line(item, depth_ft)
        cut = line.buffer(CUT_DEPTH_M, cap_style='flat')
        window = item.get('kind') == 'window'
        cuts.append((item, cut.intersection(solid), window))
    walls_full = solid.difference(unary_union([c for _, c, _ in cuts]))

    meshes = []
    walls = Mesh('Walls', 'wall', WALL_COLOUR)
    for p in polygons(walls_full):
        walls.prism(p, 0, CEILING_M)
    for item, piece, window in cuts:
        for p in polygons(piece):
            walls.prism(p, WINDOW_HEAD_M if window else DOOR_HEAD_M, CEILING_M)
            if window:
                walls.prism(p, 0, WINDOW_SILL_M)
    meshes.append(walls)

    for room, poly in rooms:
        floor = Mesh(f"Floor {room['id']}", 'floor', FLOOR_COLOURS[room['confidence']], tiles=room['id'] in TILED_ROOMS)
        floor.cap(poly, 0, True)
        meshes.append(floor)
    # A door through a thick wall needs a floor in its reveal, or the walker sees a drop there.
    thresholds = Mesh('Door thresholds', 'floor', (0.55, 0.55, 0.56))
    for item, piece, window in cuts:
        if not window:
            for p in polygons(piece):
                thresholds.cap(orient(p, 1.0), 0, True)
    meshes.append(thresholds)

    for item in layout['fixtures']:
        x0, y0, x1, y1 = item['rect']
        rect = plan_polygon([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], depth_ft)
        kind = item['kind']
        height = fixture_height(item)
        colour = WHITE_FINISH if item.get('finish') == 'white' else FIXTURE_COLOURS.get(kind, (0.6, 0.6, 0.6))
        mesh = Mesh(item['name'], 'fixture', colour)
        if kind == 'stair' and 'rises' in item:
            # Visual steps only: risers - 1 treads in the rectangle; the last riser steps onto the landing.
            risers = item.get('risers', 10)
            treads = risers - 1
            for i in range(treads):
                t0, t1 = i / treads, (i + 1) / treads
                if item['rises'] in ('west', 'east'):
                    a, b = (x1 - (x1 - x0) * t1, x1 - (x1 - x0) * t0) if item['rises'] == 'west' \
                        else (x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1)
                    pts = [[a, y0], [b, y0], [b, y1], [a, y1]]
                else:
                    a, b = (y1 - (y1 - y0) * t1, y1 - (y1 - y0) * t0) if item['rises'] == 'north' \
                        else (y0 + (y1 - y0) * t0, y0 + (y1 - y0) * t1)
                    pts = [[x0, a], [x1, a], [x1, b], [x0, b]]
                mesh.prism(plan_polygon(pts, depth_ft), 0, height * (i + 1) / risers)
        elif kind == 'stair':
            # Visual steps only. The flight direction is not recorded, so the steps rise along the long side.
            bx0, by0, bx1, by1 = rect.bounds
            along_x = (bx1 - bx0) >= (by1 - by0)
            count = 10
            for i in range(count):
                t0, t1 = i / count, (i + 1) / count
                step = (box(bx0 + (bx1 - bx0) * t0, by0, bx0 + (bx1 - bx0) * t1, by1) if along_x
                        else box(bx0, by0 + (by1 - by0) * t0, bx1, by0 + (by1 - by0) * t1))
                mesh.prism(step, 0, height * (i + 1) / count)
        else:
            mesh.prism(rect, item.get('bottom_ft', 0) * FT, height)
        meshes.append(mesh)

    corridor = next(p for r, p in rooms if r['id'] == 'CORRIDOR')
    corridor_mid_x = sum(corridor.bounds[0::2]) / 2
    for item in layout['wall_art']:
        line = opening_line(item, depth_ft)
        (ax, ay), (bx, by) = line.coords
        if abs(ax - bx) < 1e-6:
            sign = 1 if ax < corridor_mid_x else -1
            face = ax + sign * PARTITION_HALF_M
            panel = box(min(face, face + sign * .03), min(ay, by), max(face, face + sign * .03), max(ay, by))
        else:
            sign = 1 if ay < corridor.centroid.y else -1
            face = ay + sign * PARTITION_HALF_M
            panel = box(min(ax, bx), min(face, face + sign * .03), max(ax, bx), max(face, face + sign * .03))
        mesh = Mesh(item['name'], 'art', ART_COLOURS.get(item['id'], (0.7, 0.3, 0.5)))
        mesh.prism(panel, 0.75, 2.1)
        meshes.append(mesh)

    # Collision: every vertical face of a wall or a fixture, as [ax, ay, bx, by, bottom, top] in plan metres.
    segments = []
    def add_segments(geometry, bottom, top):
        for p in polygons(geometry):
            for ring in [p.exterior, *p.interiors]:
                pts = list(ring.coords)
                for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                    if math.hypot(x1 - x0, y1 - y0) > .01:
                        segments.append([round(v, 4) for v in (x0, y0, x1, y1)] + [bottom, top])
    add_segments(walls_full, 0, CEILING_M)
    for item, piece, window in cuts:
        add_segments(piece, DOOR_HEAD_M if not window else 0, CEILING_M)
    for item in layout['fixtures']:
        if item['kind'] in NO_COLLISION:
            continue
        x0, y0, x1, y1 = item['rect']
        rect = plan_polygon([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], depth_ft)
        add_segments(rect, 0, fixture_height(item))

    spaces = []
    for room, poly in rooms:
        spaces.append({'id': room['id'], 'label': room['name'], 'confidence': room['confidence'],
                       'polygons': [{'e': [list(map(lambda v: round(v, 4), c)) for c in poly.exterior.coords],
                                     'h': [[list(c) for c in r.coords] for r in poly.interiors]}],
                       'label_at': list(plan_point(*room['label_at'], depth_ft)) if room.get('label_at')
                       else [poly.representative_point().x, poly.representative_point().y]})
    sx, sy = plan_point(26.3, 45, depth_ft)
    if not corridor.buffer(-.3).contains(shapely.Point(sx, sy)):
        raise ValueError('The VR start point is not inside the corridor')
    return {'meshes': meshes, 'segments': segments, 'spaces': spaces,
            'bounds': [round(v, 4) for v in interior.bounds], 'ceiling_m': CEILING_M,
            'spawn': {'x': round(sx, 4), 'y': round(sy, 4), 'yaw': 0.0}}


def write_glb(meshes, path):
    """A minimal glTF 2.0 binary: one node and one material per mesh, flat normals, no textures."""
    gltf = {'asset': {'version': '2.0', 'generator': 'tools/build_cellar_2019_model.py'},
            'scene': 0, 'scenes': [{'name': 'Cellar 2019 (reconstruction)', 'nodes': []}],
            'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': [], 'buffers': []}
    blob = bytearray()
    for mesh in meshes:
        if mesh.empty:
            continue
        count = len(mesh.positions) // 3
        for data, kind in ((mesh.positions, 'POSITION'), (mesh.normals, 'NORMAL')):
            raw = struct.pack(f'<{len(data)}f', *data)
            gltf['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw), 'target': 34962})
            blob += raw
            while len(blob) % 4:
                blob += b'\0'
            accessor = {'bufferView': len(gltf['bufferViews']) - 1, 'componentType': 5126, 'count': count, 'type': 'VEC3'}
            if kind == 'POSITION':
                xs, ys, zs = data[0::3], data[1::3], data[2::3]
                accessor.update(min=[min(xs), min(ys), min(zs)], max=[max(xs), max(ys), max(zs)])
            gltf['accessors'].append(accessor)
        r, g, b = mesh.colour
        material = {'name': mesh.name, 'pbrMetallicRoughness': {'baseColorFactor': [r, g, b, mesh.opacity],
                                                                'metallicFactor': 0, 'roughnessFactor': .9}}
        if mesh.kind == 'floor':
            material['doubleSided'] = False
        gltf['materials'].append(material)
        n = len(gltf['accessors'])
        gltf['meshes'].append({'name': mesh.name, 'primitives': [
            {'attributes': {'POSITION': n - 2, 'NORMAL': n - 1}, 'material': len(gltf['materials']) - 1}]})
        gltf['nodes'].append({'name': mesh.name, 'mesh': len(gltf['meshes']) - 1})
        gltf['scenes'][0]['nodes'].append(len(gltf['nodes']) - 1)
    gltf['buffers'].append({'byteLength': len(blob)})
    text = json.dumps(gltf, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(blob))
    out += struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)
    path.write_bytes(out)


def embedded_three():
    scripts = re.findall(r'<script[^>]*>(.*?)</script>', VIEWER.read_text(encoding='utf-8'), re.S)
    if len(scripts) != 3 or 'THREE' not in scripts[0] or 'OrbitControls' not in scripts[1]:
        raise ValueError('Embedded Three.js assets were not found in the offline viewer')
    return scripts[0], scripts[1]


def safe_script(text):
    return text.replace('</script', '<\\/script')


def write_page(model, layout, path):
    three, orbit = embedded_three()
    walk_js = (ROOT / 'tools/building-walk.js').read_text(encoding='utf-8')
    xr_js = (ROOT / 'tools/building-xr.js').read_text(encoding='utf-8')
    data = {'title': layout['title'], 'status': layout['status'], 'bounds': model['bounds'],
            'ceiling_m': model['ceiling_m'], 'spawn': model['spawn'], 'spaces': model['spaces'],
            'segments': model['segments'], 'tile_m': TILE_M,
            'meshes': [{'name': m.name, 'kind': m.kind, 'colour': m.colour, 'opacity': m.opacity, 'tiles': m.tiles,
                        'positions': base64.b64encode(struct.pack(f'<{len(m.positions)}f', *m.positions)).decode(),
                        'normals': base64.b64encode(struct.pack(f'<{len(m.normals)}f', *m.normals)).decode()}
                       for m in model['meshes'] if not m.empty]}
    template = (ROOT / 'tools/cellar-2019-model.html').read_text(encoding='utf-8')
    page = (template.replace('/*THREE*/', safe_script(three)).replace('/*ORBIT*/', safe_script(orbit))
            .replace('/*WALK*/', safe_script(walk_js)).replace('/*XR*/', safe_script(xr_js))
            .replace('/*DATA*/null', safe_script(json.dumps(data, separators=(',', ':')))))
    path.write_text(page, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--output', type=Path, default=OUTPUT, help='output directory')
    args = parser.parse_args()
    layout = json.loads(LAYOUT.read_text(encoding='utf-8'))
    model = build(layout)
    args.output.mkdir(parents=True, exist_ok=True)
    write_glb(model['meshes'], args.output / 'cellar-2019.glb')
    write_page(model, layout, args.output / 'index.html')
    triangles = sum(len(m.positions) // 9 for m in model['meshes'])
    print(f"Built {args.output / 'cellar-2019.glb'} and {args.output / 'index.html'}: "
          f"{len(model['meshes'])} meshes, {triangles} triangles, {len(model['segments'])} collision faces.")


if __name__ == '__main__':
    main()
