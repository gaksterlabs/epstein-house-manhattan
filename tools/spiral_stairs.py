"""Drawing-led octagonal bedroom stair; all XY coordinates are building metres."""
import copy
import math

from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from reconstruct_room import serialize_polygons


def geometry(values):
    return unary_union([Polygon(p['e'], p['h']) for p in values])


def octagon(spec, apothem):
    cx, cy = spec['center_m']
    radius = apothem / math.cos(math.pi / 8)
    return Polygon([(cx + radius * math.cos(math.radians(22.5 + 45 * i)),
                     cy + radius * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)])


def edge_point(spec, apothem, angle):
    a = math.radians(angle)
    # Octagon faces have normals on the cardinal and diagonal axes.
    r = apothem / math.cos(a - round(a / (math.pi / 4)) * math.pi / 4)
    return [spec['center_m'][0] + r * math.cos(a), spec['center_m'][1] + r * math.sin(a)]


def sector(spec, start, end, inner=None, outer=None):
    inner = spec['inner_apothem_m'] if inner is None else inner
    outer = spec['outer_apothem_m'] if outer is None else outer
    # Include octagon vertices so landings/treads follow flat enclosing faces.
    angles = sorted({start, end, *[22.5 + 45 * n for n in range(-16, 33)
                                  if start < 22.5 + 45 * n < end]})
    return Polygon([edge_point(spec, outer, a) for a in angles]
                   + [edge_point(spec, inner, a) for a in reversed(angles)])


def layout(spec, key):
    if not spec or key not in spec['levels']:
        return None
    outer = octagon(spec, spec['outer_apothem_m'])
    well = octagon(spec, spec['inner_apothem_m'])
    landing = sector(spec, 157.5, 202.5)
    # Flights start on F2. With closed_base_well, the F2 floor under the well is solid.
    base = Polygon() if spec.get('closed_base_well') else well
    opening = base if key == 'floor2' else outer.difference(landing)
    return {'envelope': outer, 'well': well, 'landing': landing, 'opening': opening}


def enclosure_hosts(spec, key, thickness):
    """One perimeter, with a floor access gap; never radial segment walls."""
    outer = octagon(spec, spec['outer_apothem_m'] + thickness / 2)
    gap = sector(spec, *spec['levels'][key]['access_angles_deg'], inner=.01,
                 outer=spec['outer_apothem_m'] + thickness * 2).buffer(.02)
    boundary = outer.boundary.difference(gap)
    lines = [boundary] if boundary.geom_type == 'LineString' else list(boundary.geoms)
    return [{'id': f'SPIRAL-STAIR:{key}:edge-{i}', 'line': LineString([a, b]), 'thickness': thickness}
            for i, line in enumerate(lines) for a, b in zip(line.coords, list(line.coords)[1:])]


def build_stair(spec, key, elevations):
    """Flights are owned by their lower floor and land at exact schedule levels."""
    if key not in ('floor2', 'floor3'):
        return None
    level = spec['levels'][key]
    target = 'floor3' if key == 'floor2' else 'floor4'
    datum = elevations[key]
    low = max(0, level.get('base_elevation_inches', level['elevation_inches']) * .0254 - 1.524 - datum)
    mid = level['intermediate_elevation_inches'] * .0254 - 1.524 - datum
    high = elevations[target] - datum
    if not 0 <= low < mid < high:
        raise ValueError('Invalid spiral stair elevation sequence')
    solids, rails, flights = [], [], []

    def solid(label, polygon, bottom, top, style='wood'):
        solids.append({'label': label, 'polygons': serialize_polygons(polygon),
                       'bottom_m': bottom, 'top_m': top, 'style': style})

    def rail(start, end, bottom, top):
        angles = sorted({start, end, *[22.5 + 45 * n for n in range(16)
                                      if start < 22.5 + 45 * n < end]})
        # Densely sample heights for the baluster bases along the continuous rail.
        angles = sorted(set(angles + [start + (end - start) * i / 32 for i in range(33)]))
        rails.append([[*edge_point(spec, spec['inner_apothem_m'] + .035, a),
                       bottom + (top - bottom) * (a - start) / (end - start)] for a in angles])

    solid('Floor landing', sector(spec, 157.5, 202.5), low - .18, low)
    if low > .01:
        # Three short radial access steps from the F2 vestibule to the raised base.
        cx, cy = spec['center_m']; outer = spec['outer_apothem_m']
        for i in range(3):
            x0 = cx - outer - (3 - i) * .25
            p = Polygon([(x0, cy - .48), (x0 + .25, cy - .48),
                         (x0 + .25, cy + .48), (x0, cy + .48)])
            solid('F2 access step', p, 0, low * (i + 1) / 3)
    for start, end, bottom, top, count in [
            (202.5, 337.5, low, mid, level['risers'][0]),
            (382.5, 517.5, mid, high, level['risers'][1])]:
        if type(count) is not int or count < 2:
            raise ValueError('Invalid spiral riser count')
        for i in range(count):
            a = start + (end - start) * i / count
            b = start + (end - start) * (i + 1) / count
            z = bottom + (top - bottom) * (i + 1) / count
            # Thin treads with closed risers/soffit between consecutive elevations.
            solid('Winding tread', sector(spec, a, b), z - (top - bottom) / count - .13, z - .035, 'riser')
            solid('Tread cap', sector(spec, a, b), z - .035, z)
        rail(start, end, bottom, top)
        flights.append({'risers': count, 'bottom_m': bottom, 'top_m': top,
                        'riser_height_m': (top - bottom) / count,
                        'start_angle_deg': start, 'end_angle_deg': end})
    solid('Intermediate landing', sector(spec, 337.5, 382.5), mid - .18, mid)
    rail(337.5, 382.5, mid, mid)
    rail(157.5, 202.5, low, low)
    return {'id': f'SPIRAL-STAIR-{key}', 'label': f'Bedroom spiral stairs {key[-1]} to {target[-1]}',
            'type': 'stairs', 'status': 'Drawing-led reconstruction; XY, access pose and finishes estimated',
            'notes': spec['interpretation'], 'photo_ids': [], 'rail_height_m': spec['rail_height_m'],
            'solids': solids, 'rails': rails, 'flights': flights, 'rise_m': high,
            'target_floor': target, 'top_m': high, 'source_pages': spec['source_pages']}


def attach_stairs(floors, spec):
    if not spec:
        return
    elevations = {f['key']: f['elevation_m'] for f in floors}
    for f in floors:
        if f['key'] not in spec['levels'] or not f['metric']:
            continue
        stair = build_stair(spec, f['key'], elevations)
        if stair:
            f['spiral_staircase'] = stair
            f['vertical_bounds_m'][1] = max(f['vertical_bounds_m'][1], stair['top_m'] + spec['rail_height_m'])
            perimeter = enclosure_hosts(spec, f['key'], .18)
            f['walls'].append({'bottom_m': f['wall_height_m'], 'top_m': stair['top_m'],
                              'polygons': serialize_polygons(unary_union([
                                  h['line'].buffer(.09, cap_style='flat') for h in perimeter]))})
        else:
            f['spiral_staircase'] = {'id': 'SPIRAL-STAIR-floor4', 'label': 'Floor 4 spiral arrival',
                'type': 'stairs', 'notes': spec['interpretation'], 'photo_ids': [],
                'rail_height_m': spec['rail_height_m'], 'flights': [], 'solids': [],
                'rails': [[[*edge_point(spec, spec['inner_apothem_m'] + .035, a), 0]
                           for a in [157.5, 180, 202.5]]]}


def focused_scene(scene, spec):
    result = copy.deepcopy(scene)
    result['title'] = 'Bedroom spiral staircase · F2–F4'
    result['focused_stair'] = True
    result['notes'] = [spec['interpretation'], *spec['uncertainties']]
    result['floors'] = [f for f in result['floors'] if f['key'] in spec['levels']]
    crop = octagon(spec, spec['outer_apothem_m'] + .85)
    for f in result['floors']:
        f.pop('detail', None)
        f['bounds'] = list(crop.bounds)
        plan = layout(spec, f['key'])
        f['floor'] = serialize_polygons(plan['envelope'].difference(plan['opening']))
        f['voids'] = serialize_polygons(plan['opening'])
        perimeter = enclosure_hosts(spec, f['key'], .18)
        height = f.get('spiral_staircase', {}).get('top_m', f['wall_height_m'])
        f['walls'] = [{'bottom_m': 0, 'top_m': height, 'polygons': serialize_polygons(unary_union([
            h['line'].buffer(.09, cap_style='flat') for h in perimeter]))}]
        f['spaces'] = []
        f['floor_surfaces'] = []
        f['objects'] = []; f['openings'] = []; f['closets'] = []; f['cameras'] = []
        f['stairs'] = [s for s in f['stairs'] if s['system'] == 'spiral']
    return result
