"""Estimated service stair fitted in building metres; editor evidence stays intact."""
import copy
import math

from shapely.affinity import affine_transform, rotate, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

from reconstruct_room import serialize_polygons


def geometry(values):
    return unary_union([Polygon(p['e'], p['h']) for p in values])


def placed(spec, g):
    """Apply one frozen XY pose to treads, landings, openings and enclosure."""
    return translate(rotate(g, spec.get('rotation_deg', 0), origin=(0, 0)), *spec['center_m'])


def placed_point(spec, point):
    return list(placed(spec, Point(point)).coords)[0]


def landing_guard(spec, far=False, z=0):
    x = spec['width_m']/2-spec['flight_width_m']
    y = (spec['length_m']/2-spec['flight_width_m'])*(1 if far else -1)
    return [[*placed_point(spec, p), z] for p in [(-x,y),(x,y)]]


def plan(spec):
    width, length, lane = spec['width_m'], spec['length_m'], spec['flight_width_m']
    if not (0 < lane <= width / 3 + 1e-9 and length > 2 * lane):
        raise ValueError('Invalid service stair envelope or flight width')
    outer = box(-width/2, -length/2, width/2, length/2)
    well = box(-width/2+lane, -length/2+lane, width/2-lane, length/2-lane)
    near = box(well.bounds[0], outer.bounds[1], well.bounds[2], well.bounds[1])
    far = box(well.bounds[0], well.bounds[3], well.bounds[2], outer.bounds[3])
    outer, well, near, far = [placed(spec, g) for g in (outer, well, near, far)]
    return dict(envelope=outer, well=well, near=near, far=far,
                opening=outer.difference(near))


def enclosure(spec):
    p = plan(spec)
    # An estimated access gap, aligned with the full-width floor landing.
    width, length = spec['width_m'], spec['length_m']
    gap = p['near'].buffer(.02).intersection(placed(spec, box(-width, -length, width, -length/2+.02)))
    return p['envelope'].boundary.difference(gap).buffer(spec['wall_thickness_m']/2, cap_style='flat')


def fitted_access(spec, fit_m):
    """Clear the estimated enclosure at an adjacent fitted landing."""
    x0, _, x1, y1 = fit_m
    _, _, _, rear = plan(spec)['envelope'].bounds
    half_wall = spec['wall_thickness_m'] / 2
    return box(x0, rear - half_wall - .01, x1, max(y1, rear + half_wall) + .01)


def access_connector(spec, floor):
    """Bridge only the short registration gap to an explicitly named corridor."""
    sid = spec.get('access_space_ids', {}).get(floor['key'])
    corridor = next((s for s in floor['spaces'] if s['id'] == sid), None)
    if not corridor:
        return Polygon(), None
    start = placed_point(spec, (0, -spec['length_m']/2))
    ahead = placed_point(spec, (0, -spec['length_m']/2-1.2))
    ray = LineString([start, ahead])
    hit = ray.intersection(geometry(corridor['polygons']))
    if hit.is_empty:
        return Polygon(), dict(space_id=sid, status='Corridor does not meet the estimated access axis; review required.')
    end = nearest_points(Point(start), hit)[1]
    distance = Point(start).distance(end)
    if distance < .005:
        return Polygon(), dict(space_id=sid, status='Access edge meets saved corridor.', gap_m=0)
    dx, dy = (ahead[0]-start[0])/1.2, (ahead[1]-start[1])/1.2
    bridge = LineString([(start[0]-dx*.02,start[1]-dy*.02),
                         (end.x+dx*.12,end.y+dy*.12)]).buffer(spec['flight_width_m']/2, cap_style='flat')
    return bridge, dict(space_id=sid, status='Estimated level connector across the registration gap.', gap_m=distance)


def access_lobby(spec, floor, core_space_id):
    """The saved room just outside the landing gap, or an empty polygon.

    The estimated enclosure can overlap the saved service corridor or lobby that leads to the stair. That room
    is open floor, so enclosure walls inside it are left out and the corridor reaches the landing.
    """
    door = Point(placed_point(spec, (0, -spec['length_m']/2 - .2)))
    for s in floor['spaces']:
        if s['id'] != core_space_id and geometry(s['polygons']).contains(door):
            return geometry(s['polygons'])
    return Polygon()


def clear_passages(floor, rects, head_m=2.1):
    """Clear walls below door height inside explicit plan rectangles and lay floor there. Returns the cleared area."""
    cut = unary_union([box(*r) for r in rects])
    walls = []
    for w in floor['walls']:
        g = geometry(w['polygons'])
        if w['bottom_m'] >= head_m or not g.intersects(cut):
            walls.append(w)
            continue
        rest = g.difference(cut)
        if not rest.is_empty:
            walls.append({**w, 'polygons': serialize_polygons(rest)})
        if w['top_m'] > head_m:
            walls.append({**w, 'bottom_m': head_m, 'polygons': serialize_polygons(g.intersection(cut))})
    floor['walls'] = walls
    floor['floor'] = serialize_polygons(geometry(floor['floor']).union(cut).difference(geometry(floor['voids'])))
    return cut


def flight_treads(spec, count, corners, reverse=False):
    """Two quarter-turn winder groups joined by a straight run; no plan gaps."""
    width, length, lane = spec['width_m'], spec['length_m'], spec['flight_width_m']
    straight = count - 2 * corners
    if type(count) is not int or corners < 1 or straight < 1:
        raise ValueError('Service flight needs straight and turning risers')
    x, y = width/2-lane, length/2-lane
    pieces = []
    def corner(center, a, b):
        angles = [a + (b-a)*i/8 for i in range(9)]
        # Intersect the square corner with a radial wedge: perimeter stays square.
        wedge = Polygon([center, *[(center[0]+lane*2*math.cos(math.radians(t)),
                                    center[1]+lane*2*math.sin(math.radians(t))) for t in angles]])
        quadrant = box(x, -length/2, width/2, -y) if center[1] < 0 else box(x, y, width/2, length/2)
        mid = math.radians((a+b)/2)
        return wedge.intersection(quadrant), [center[0]+lane/2*math.cos(mid), center[1]+lane/2*math.sin(mid)], [center[0]+.045*math.cos(mid), center[1]+.045*math.sin(mid)]
    for i in range(corners):
        pieces.append(corner((x, -y), 270+90*i/corners, 270+90*(i+1)/corners))
    for i in range(straight):
        a, b = -y+2*y*i/straight, -y+2*y*(i+1)/straight
        pieces.append((box(x, a, width/2, b), [x+lane/2, (a+b)/2], [x+.045, (a+b)/2]))
    for i in range(corners):
        pieces.append(corner((x, y), 90*i/corners, 90*(i+1)/corners))
    return [(placed(spec, rotate(g, 180, origin=(0, 0)) if reverse else g),
             placed_point(spec, [-u,-v] if reverse else [u,v]),
             placed_point(spec, [-r,-s] if reverse else [r,s]))
            for g, (u, v), (r, s) in pieces]


def build_stair(spec, key, elevations, *, fit_m=None):
    level = spec['levels'][key]
    target = level.get('target')
    if not target:
        guard = landing_guard(spec)
        return dict(id='SERVICE-STAIRS-'+key, label='Provisional upper service arrival', type='stairs',
                    status=spec['upper_termination_note'], notes=spec['interpretation'], photo_ids=level.get('photo_ids', []),
                    rail_height_m=spec['rail_height_m'], solids=[], rails=[guard], flights=[], samples=[])
    rise = elevations[target]-elevations[key]
    counts = level['risers']
    if len(counts) not in (2, 4) or rise <= 0:
        raise ValueError('Invalid service connection or flight count')
    riser = rise/sum(counts)
    if not .12 <= riser <= .21:
        raise ValueError('Service riser estimate outside study range')
    solids, rails, flights, samples = [], [], [], []
    p = plan(spec)
    x0, y0, x1, y1 = p['envelope'].bounds

    def fit(g):
        if fit_m is None:
            return g
        # Transform the complete stair plan together so the turning treads,
        # rails and landings share their edges.
        a, b, c, d = fit_m
        sx, sy = (c - a) / (x1 - x0), (d - b) / (y1 - y0)
        return affine_transform(g, [sx, 0, 0, sy, a - sx*x0, b - sy*y0])

    def fitted_point(point):
        return list(fit(Point(point)).coords[0]) if fit_m is not None else point

    def solid(label, g, bottom, top, style):
        solids.append(dict(label=label, polygons=serialize_polygons(fit(g)), bottom_m=bottom, top_m=top, style=style))
    bottom = 0
    for j, count in enumerate(counts):
        landing = p['near'] if j % 2 == 0 else p['far']
        solid('Floor landing' if j == 0 else 'Intermediate landing', landing, bottom-.18, bottom, 'carpet')
        rails.append([[*fitted_point(point[:2]), bottom]
                      for point in landing_guard(spec, bool(j % 2), bottom)])
        top = bottom+count*riser
        points = []
        for i, (g, walk, rail) in enumerate(flight_treads(spec, count, level['corner_risers'], bool(j % 2))):
            z = bottom+(i+1)*riser
            solid('Closed riser / soffit', g, z-riser-spec['soffit_m'], z-.025, 'riser')
            solid('Carpet tread', g, z-.025, z, 'carpet')
            points.append([*fitted_point(rail), z])
            samples.append(dict(point=fitted_point(walk), z_m=z, flight=j+1))
        rails.append(points)
        flights.append(dict(risers=count, bottom_m=bottom, top_m=top, riser_height_m=riser,
                            corner_risers=level['corner_risers'], straight_risers=count-2*level['corner_risers']))
        bottom = top
    solid('Upper floor landing', p['near'], rise-.18, rise, 'carpet')
    return dict(id='SERVICE-STAIRS-'+key, label=f'Service stairs · {key} to {target}', type='stairs',
                status='Photo-led estimate; flight counts authorized by owner, dimensions and risers estimated',
                notes=spec['interpretation'], photo_ids=level.get('photo_ids', []), rail_height_m=spec['rail_height_m'],
                solids=solids, rails=rails, flights=flights, samples=samples, rise_m=rise, top_m=rise, target_floor=target)


def attach_stairs(floors, spec):
    if not spec:
        return
    p = plan(spec)
    envelope, opening = p['envelope'], p['opening']
    elevations = {f['key']: f['elevation_m'] for f in floors}
    coordinated = {f['key']: f['geometry_review']['stair_envelope_m']
                   for f in floors if 'geometry_review' in f}
    arriving = {spec['levels'][key]['target']: fit for key, fit in coordinated.items() if key in spec['levels']}
    for f in floors:
        if f['key'] not in spec['levels'] or not f['metric']:
            continue
        target = spec['levels'][f['key']].get('target')
        if target and target not in elevations:
            f['warnings'].append(f'Service connection to {target} omitted: upper level absent from this snapshot.')
            continue
        core = next(s for s in f['stairs'] if s['system'] == 'service')
        source = next(s for s in f['spaces'] if s['id'] == core['space_id'])
        stair = build_stair(spec, f['key'], elevations, fit_m=coordinated.get(f['key'], coordinated.get(target)))
        f['service_staircase'] = stair
        f['counts'].update(service_flights=len(stair['flights']), service_risers=sum(r['risers'] for r in stair['flights']))
        height = stair.get('top_m', spec['arrival_wall_height_m'])
        f['vertical_bounds_m'][1] = max(f['vertical_bounds_m'][1], height+spec['rail_height_m'])
        if f['key'] in coordinated:
            review = f['geometry_review']
            landing = geometry(review['stair_landing'])
            hole = geometry(review['stair_opening'])
            fit = box(*coordinated[f['key']])
            if not fit.is_valid or not hole.intersects(fit) or not landing.intersects(fit):
                raise ValueError('Floor 5 stair fit must meet the reviewed opening and landing')
            core.update(polygons=review['stair_opening'], point=list(hole.centroid.coords[0]), opening=True,
                        status='A-106 slab opening with estimated service flights')
            original = geometry(source['polygons'])
            f['service_fit'] = dict(envelope_m=list(fit.bounds), source_bounds_m=list(original.bounds),
                                    outside_saved_region_m2=fit.difference(original).area,
                                    removed_preview_wall_area_m2=0, source_outline=source['polygons'],
                                    rotation_deg=spec.get('rotation_deg', 0), access_connector=[],
                                    note='Fitted flight estimate at the A-106 slab opening and landing.')
            continue
        old = geometry(core['polygons'])
        connector, access = access_connector(spec, f)
        other_voids = geometry(f['voids']).difference(old)
        cut = Polygon() if f['key'] == 'subcellar' else opening
        void = other_voids.union(cut)
        slab = geometry(f['floor']).union(old).union(envelope).union(connector).difference(void)
        f['floor'] = serialize_polygons(slab)
        f['voids'] = serialize_polygons(void)
        for s in f['spaces']:
            s['surface_polygons'] = serialize_polygons(geometry(s['polygons']).intersection(slab))
        for layer in f.get('floor_surfaces', []):
            layer['polygons'] = serialize_polygons(geometry(layer['polygons']).intersection(slab))
        for layer in f.get('slabs', []):
            layer['polygons'] = serialize_polygons(geometry(layer['polygons']).union(old).union(envelope).union(connector).difference(void))
        mask = envelope.buffer(spec['wall_thickness_m']/2+.005)
        removed_walls = 0
        walls = []
        for w in f['walls']:
            g = geometry(w['polygons'])
            removed_walls += g.intersection(mask).area
            remaining = g.difference(mask)
            if not connector.is_empty and w['bottom_m'] < 2.1:
                walls.append({**w, 'top_m': min(w['top_m'],2.1),
                              'polygons': serialize_polygons(remaining.difference(connector.buffer(.03)))})
                if w['top_m'] > 2.1:
                    walls.append({**w, 'bottom_m': 2.1, 'polygons': serialize_polygons(remaining)})
            else:
                walls.append({**w, 'polygons': serialize_polygons(remaining)})
        f['walls'] = walls
        fitted = coordinated.get(target) or arriving.get(f['key'])
        access_cut = fitted_access(spec, fitted) if fitted else Polygon()
        lobby = access_lobby(spec, f, core['space_id'])
        f['walls'].append(dict(bottom_m=0, top_m=height,
                               polygons=serialize_polygons(enclosure(spec).difference(access_cut).difference(lobby))))
        core.update(polygons=serialize_polygons(cut), point=spec['center_m'], opening=not cut.is_empty,
                    status='Estimated service route; floor landing retained')
        original = geometry(source['polygons'])
        f['service_fit'] = dict(envelope_m=list(envelope.bounds), source_bounds_m=list(original.bounds),
                                outside_saved_region_m2=envelope.difference(original).area,
                                removed_preview_wall_area_m2=removed_walls,
                                source_outline=source['polygons'],
                                rotation_deg=spec.get('rotation_deg',0),
                                access=access, access_connector=serialize_polygons(connector),
                                note='Estimated common envelope; saved source regions and authored coordinates unchanged.')
        if fitted:
            f['service_fit']['adjacent_landing_access'] = serialize_polygons(access_cut)
        if not lobby.is_empty:
            f['service_fit']['open_to_lobby'] = serialize_polygons(enclosure(spec).intersection(lobby))
        if rects := spec.get('access_passages_m', {}).get(f['key']):
            cut = clear_passages(f, rects)
            f['service_fit']['estimated_passages'] = serialize_polygons(cut)
            f['warnings'].append(f'Service stair access: {len(rects)} estimated passage(s) cleared to 2.1 m; review against the plans.')
        f['warnings'].append(f"Service stair estimate extends {f['service_fit']['outside_saved_region_m2']:.2f} m² beyond the saved region; compare the source outline.")
        if not spec['levels'][f['key']].get('target'):
            f['warnings'].append(spec['upper_termination_note'])
        if access:
            f['warnings'].append('Service corridor access: '+access['status'])
        f['bounds'] = list(geometry(f['floor']).bounds)
    check_headroom(floors, spec)


def check_headroom(floors, spec):
    """Sample vertical clearance against every service solid and landing/slab."""
    overhead = []
    selected = [f for f in floors if f.get('service_staircase')]
    if not selected:
        return
    for f in floors:
        if not f['metric']:
            continue
        z = f['elevation_m']
        for s in f.get('service_staircase', {}).get('solids', []):
            overhead.append((geometry(s['polygons']), z+s['bottom_m'], z+s['top_m']))
        for slab in f.get('slabs', [dict(polygons=f['floor'], bottom_m=-f['slab_thickness_m'], top_m=0)]):
            overhead.append((geometry(slab['polygons']), z+slab['bottom_m'], z+slab['top_m']))
    for f in selected:
        checks = []
        for s in f['service_staircase']['samples']:
            point = Point(s['point'])
            z = f['elevation_m']+s['z_m']
            heights = [low-z for g, low, high in overhead if low > z+.05 and g.contains(point)]
            if heights:
                checks.append(min(heights))
        f['service_fit']['sampled_clearance_m'] = min(checks) if checks else None
        f['service_fit']['headroom_status'] = 'Sampled service solids/slabs only; beams, utilities and roof access unverified.'


def focused_scene(scene, spec):
    result = copy.deepcopy(scene)
    result.update(title='Service stairs · Subcellar to provisional upper arrival', focused_stair='service',
                  notes=[spec['interpretation'], spec['upper_termination_note'], *spec['uncertainties']])
    result['floors'] = [f for f in result['floors'] if f['key'] in spec['levels']]
    p = plan(spec)
    for f in result['floors']:
        f.pop('detail', None)
        f.pop('spiral_staircase', None)
        f.pop('slabs', None)
        if review := f.get('geometry_review'):
            cut = geometry(review['stair_opening'])
            scope = box(*cut.union(geometry(review['stair_landing'])).buffer(.2).bounds)
            f['bounds'] = list(scope.bounds)
            f['floor'] = serialize_polygons(geometry(f['floor']).intersection(scope))
            f['voids'] = review['stair_opening']
            f['walls'] = [dict(w, polygons=serialize_polygons(geometry(w['polygons']).intersection(scope)))
                          for w in f['walls']]
        else:
            connector = geometry(f['service_fit'].get('access_connector', []))
            f['bounds'] = list(p['envelope'].union(connector).buffer(.25).bounds)
            cut = Polygon() if f['key'] == 'subcellar' else p['opening']
            f['floor'] = serialize_polygons(p['envelope'].union(connector).difference(cut))
            f['voids'] = serialize_polygons(cut)
            access = geometry(f['service_fit'].get('adjacent_landing_access', []))
            f['walls'] = [dict(bottom_m=0, top_m=f['service_staircase'].get('top_m', spec['arrival_wall_height_m']),
                               polygons=serialize_polygons(enclosure(spec).difference(access)))]
        f['spaces'] = []; f['floor_surfaces'] = []; f['objects'] = []; f['openings'] = []; f['closets'] = []; f['cameras'] = []
        f['stairs'] = [s for s in f['stairs'] if s['system'] == 'service']
    return result
