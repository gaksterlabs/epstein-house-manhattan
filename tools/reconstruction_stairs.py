"""Explicit, evidence-labelled grand-stair geometry in the room's native frame."""
import math

from shapely.geometry import LineString, Polygon, box


def build_staircase(spec, adapter, boundary, objects):
    # Imported here to keep the room builder's optional extension independent.
    from reconstruct_room import FT, finite, serialize_polygons

    rise = spec['rise_m']
    flights = spec['flights']
    counts = [f['risers'] for f in flights]
    if (not finite([rise, spec['rail_height_m'], spec['slab_thickness_m'], spec['footprint_tolerance_px']])
            or min(rise, spec['rail_height_m'], spec['slab_thickness_m']) <= 0
            or spec['footprint_tolerance_px'] < 0 or len(spec['turn_landings_px']) != 2
            or len(flights) != 3 or any(type(n) is not int or n < 2 for n in counts)):
        raise ValueError('Invalid three-flight stair dimensions')
    if set(spec['source_ids']) != {f['source_id'] for f in flights}:
        raise ValueError('Every flight must bind to a selected stair annotation')
    for aid in spec['source_ids']:
        if aid not in objects or objects[aid]['data']['shape_type'] != 'stairs':
            raise ValueError('Missing selected stair footprint')
    step_rise = rise / sum(counts)
    steps, solids, rails, routes, flight_reports = [], [], [], [], []
    height = 0

    def solid(label, polygon, low, high, style='wood'):
        if not polygon.is_valid or polygon.area <= 0 or not boundary.buffer(.01).covers(polygon):
            raise ValueError('Stair or landing footprint escapes the room')
        solids.append({'label': label, 'bottom_m': low, 'top_m': high,
                       'style': style, 'polygons': serialize_polygons(polygon, adapter)})

    def rail(points):
        rails.append([[*adapter.plan(p[:2]), p[2]] for p in points])

    for index, flight in enumerate(flights):
        a, b, width = flight['start_px'], flight['end_px'], flight['width_px']
        if not finite([*a, *b, width]) or width <= 0 or math.dist(a, b) <= 0:
            raise ValueError('Invalid stair flight footprint')
        length = math.dist(a, b)
        u = [(b[i] - a[i]) / length for i in (0, 1)]
        normal = [-u[1], u[0]]
        def xy(t, side):
            return [a[i] + (b[i] - a[i]) * t + side * width / 2 * normal[i] for i in (0, 1)]
        footprint = Polygon([xy(0, -1), xy(1, -1), xy(1, 1), xy(0, 1)])
        source = Polygon(objects[flight['source_id']]['data']['points_px'])
        # Small explicit reconciliation of three independently drawn rectangles.
        if footprint.hausdorff_distance(source) > spec['footprint_tolerance_px']:
            raise ValueError('Stair flight no longer agrees with its saved footprint')
        if not boundary.covers(footprint):
            raise ValueError('Flight escapes the room')
        bottom = height
        top = bottom + counts[index] * step_rise
        routes.append(footprint)
        for n in range(counts[index]):
            t0, t1 = n / counts[index], (n + 1) / counts[index]
            h0, h1 = bottom + n * step_rise, bottom + (n + 1) * step_rise
            ring = [xy(t0, -1), xy(t1, -1), xy(t1, 1), xy(t0, 1)]
            # A closed wedge gives a stepped top and a continuous sloping soffit.
            vertices = [[*adapter.plan(p), h1] for p in ring]
            vertices += [[*adapter.plan(p), h - .18] for p, h in zip(ring, [h0, h1, h1, h0])]
            steps.append({'flight': index, 'number': n + 1, 'vertices': vertices})
            # Thin overhanging tread/nosing, distinct from the riser below it.
            nose = Polygon([xy(max(0, t0 - .006), -1), xy(t1, -1), xy(t1, 1), xy(max(0, t0 - .006), 1)])
            if index == 0 and n < 2:
                # Modest rounded starting steps, seen in EFTA00000053.
                nose = nose.buffer(3 - n, join_style='round').intersection(boundary.buffer(-9))
            solid('Tread', nose, h1 - .032, h1)
        # Inner rail: slope spans floor/landing elevations, with individual balusters.
        edge = flight['inner_side']
        if edge not in (-1, 1):
            raise ValueError('Invalid inner rail edge')
        rail([[*xy(0, edge), bottom], [*xy(1, edge), top]])
        flight_reports.append({'source_id': flight['source_id'], 'risers_estimated': counts[index],
                               'bottom_m': bottom, 'top_m': top,
                               'footprint_adjustment_px': footprint.hausdorff_distance(source),
                               'going_m': math.dist(adapter.plan(a), adapter.plan(b)) * FT / counts[index]})
        height = top
        if index < 2:
            landing = spec['turn_landings_px'][index]
            polygon = box(*landing)
            solid('Turning landing', polygon, height - .18, height)
            next_start = flights[index + 1]['start_px']
            if not polygon.buffer(.01).covers(LineString([b, next_start])):
                raise ValueError('Flights are disconnected at a turning landing')

    upper = box(*spec['upper_landing_px'])
    solid('Floor 2 landing', upper, rise - spec['slab_thickness_m'], rise)
    if not upper.buffer(.01).covers(LineString([flights[-1]['end_px'], spec['arrival_px']])):
        raise ValueError('Final flight does not meet the floor 2 landing')
    # The upper floor consists of the landing only. The stair and central well
    # stay open; never place an uncut room-size slab behind this surface.
    opening = boundary.difference(upper)
    for route in routes:
        if upper.intersection(route).area > .01:
            raise ValueError('Upper slab obstructs the stair route')
    rail([[*p, rise] for p in spec['upper_guard_px']])
    return {'id': 'GRAND-STAIR', 'label': 'Grand staircase to floor 2', 'type': 'stairs',
            'confidence': 'possible', 'revision': None, 'photo_ids': spec['photo_ids'],
            'notes': spec['interpretation'], 'rise_m': rise,
            'rail_height_m': spec['rail_height_m'], 'steps': steps, 'solids': solids, 'rails': rails,
            'upper_landing': serialize_polygons(upper, adapter),
            'opening': serialize_polygons(opening, adapter),
            'summary': {'system_id': 'GRAND-STAIR', 'from': 'F1', 'to': 'F2', 'rise_m': rise,
                        'risers_estimated': sum(counts), 'riser_height_m': step_rise,
                        'flights': flight_reports, 'turn_landings': 2,
                        'opening_area_m2': opening.area * (math.dist(adapter.plan([0, 0]), adapter.plan([1, 0])) * FT) ** 2,
                        'interpretation': spec['interpretation']}}
