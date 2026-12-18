"""Photo-led exterior study, separate from saved room and opening geometry."""
import math

from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from reconstruct_room import serialize_polygons


# Page 28 (EFTA01084341), in pixels of the 170 dpi reference render.
# Each opening is (left, right, sill, head). North elevation looks south,
# so its left side is the east side (maximum building X).
NORTH_ROWS = (
    (1425, 1280, ((640,688,1405,1350),(792,851,1429,1310),(914,972,1429,1310))),
    (1280, 1119, ((666,715,1259,1157),(792,851,1287,1153),(914,972,1287,1153))),
    (1119, 975, ((646,686,1114,1019),(729,770,1114,1019),(802,854,1114,1034),(921,974,1114,1034))),
    (975, 868, ((675,709,949,882),(782,816,949,882),(824,858,949,882),(909,944,949,882),(960,996,949,882))),
    (868, 770, ((644,679,850,788),(698,734,850,788),(782,815,850,788),
                 (824,859,850,788),(909,944,850,788),(960,996,850,788))),
    (770, 671, ((634,666,748,694),(701,733,748,694),(806,838,748,694),(909,940,748,694),(976,1008,748,694))),
    (671, 572, ((634,666,652,598),(701,733,652,598),(806,838,652,598),(909,940,652,598),(976,1008,652,598))),
)


def split_by_floor(parts, floors):
    """Slice the photographic envelope at slab undersides, without changing rooms."""
    levels = sorted((f for f in floors if f['metric']),
                    key=lambda f: f['elevation_m'])
    result = []

    def clip_surface(vertices, boundary, above):
        clipped = []
        for a, b in zip(vertices, vertices[1:]+vertices[:1]):
            inside_a = a[2] >= boundary if above else a[2] <= boundary
            inside_b = b[2] >= boundary if above else b[2] <= boundary
            if inside_a:
                clipped.append(a)
            if inside_a != inside_b:
                t = (boundary-a[2])/(b[2]-a[2])
                clipped.append([a[i]+t*(b[i]-a[i]) for i in range(3)])
        return clipped

    for i, floor in enumerate(levels):
        low = floor['elevation_m']-floor.get('slab_thickness_m', .18) if i else -1000
        high = levels[i+1]['elevation_m']-levels[i+1].get('slab_thickness_m', .18) if i+1 < len(levels) else 1000
        for part in parts:
            if part.get('floor_key'):
                if part['floor_key'] == floor['key']:
                    result.append(part.copy())
                continue
            piece = dict(part, floor_key=floor['key'])
            if part['plane'] == 'plan':
                bottom, top = max(low, part['bottom_m']), min(high, part['top_m'])
                if top-bottom < 1e-7:
                    continue
                piece.update(bottom_m=bottom, top_m=top)
            elif part['plane'] == 'surface':
                vertices = clip_surface(part['vertices_m'], low, True)
                vertices = clip_surface(vertices, high, False)
                if len(vertices) < 3 or max(v[2] for v in vertices)-min(v[2] for v in vertices) < 1e-7:
                    continue
                piece['vertices_m'] = vertices
            else:
                geometry = unary_union([Polygon(p['e'], p['h']) for p in part['polygons']])
                geometry = geometry.intersection(box(-10000, low, 10000, high))
                if geometry.area < 1e-9:
                    continue
                # Boundary-only contact must not leave line geometries in the export.
                if geometry.geom_type == 'GeometryCollection':
                    geometry = unary_union([g for g in geometry.geoms if g.geom_type in ('Polygon','MultiPolygon')])
                piece['polygons'] = serialize_polygons(geometry)
            result.append(piece)
    return result


def facade(floors, spec, street=None, entrance=None, street_doors=()):
    """Use registered envelope/elevations; photographic bay positions are estimates.

    street is the sidewalk level and entrance the street-door sill, both relative to the F1 finish.
    street_doors are small doors in the base of the street front, with their own sill and head levels.
    """
    if not spec:
        return None
    if spec.get('schema_version', '1.0.0') != '1.0.0':
        raise ValueError('Unsupported exterior facade configuration')
    levels = {f['key']: f for f in floors if f['metric']}
    if not all(f'floor{i}' in levels for i in range(1, 8)) or 'roof' not in levels:
        return None
    lower = [levels[f'floor{i}']['bounds'] for i in range(1, 7)]
    left = min(b[0] for b in lower) - .20
    right = max(b[2] for b in lower) + .20
    front = min(b[1] for b in lower) - .25
    rear = max(b[3] for b in lower) + .20
    width = right - left
    inspection = spec.get('inspection_report')
    z = {i: levels[f'floor{i}']['elevation_m'] for i in range(1, 8)}
    cap = levels['roof']['elevation_m']
    parts, windows = [], []
    stone, trim, slate, glass, iron = '#c9c1ae', '#e0d8c6', '#667077', '#33494c', '#454a45'

    def panel(plane, offset, geometry, color, depth=.12, name='Masonry'):
        if not geometry.is_empty:
            parts.append(dict(plane=plane, offset_m=offset, depth_m=depth,
                              polygons=serialize_polygons(geometry), color=color, label=name))

    def solid(geometry, bottom, top, color, name, floor_key=None):
        part = dict(plane='plan', bottom_m=bottom, top_m=top,
                    polygons=serialize_polygons(geometry), color=color, label=name)
        if floor_key:
            part['floor_key'] = floor_key
        parts.append(part)

    def arch(cx, bottom, w, top, fraction=1):
        radius = w / 2
        rise = min(radius*fraction, (top-bottom)*.8)
        spring = top - rise
        return Polygon([(cx-radius, bottom), (cx+radius, bottom), *[
            (cx+radius*math.cos(i*math.pi/20), spring+rise*math.sin(i*math.pi/20))
            for i in range(21)]])

    def opening(plane, offset, cx, bottom, w, top, arched=False, door=False,
                shallow=False, floor_key=None, vent=False):
        hole = arch(cx, bottom, w, top, .25 if shallow else 1) if arched else box(cx-w/2, bottom, cx+w/2, top)
        north = inspection and plane == 'rear'
        surround = hole.buffer(.07 if north else .16, join_style=2).difference(hole)
        panel(plane, offset+.025, surround, trim, .18, 'Stone opening surround')
        panel(plane, offset-.06, hole, '#674631' if door else glass, .035,
              'Exterior door' if door else 'Rear vent' if vent else 'Window glazing (estimated)')
        # Dark mullions and transoms remain geometric rather than photographic textures.
        bars = [box(cx-.035, bottom, cx+.035, top)]
        for t in (.33, .66):
            y = bottom+(top-bottom)*t
            bars.append(box(cx-w/2, y-.025, cx+w/2, y+.025))
        panel(plane, offset, unary_union(bars).intersection(hole), iron, .055, 'Window joinery')
        if north and not door and not vent:
            panel(plane, offset+.04, box(cx-w/2-.09, bottom-.09, cx+w/2+.09, bottom),
                  trim, .20, 'Rear limestone sill')
        windows.append(dict(plane=plane, center_m=cx, bottom_m=bottom, top_m=top,
                            width_m=w, arched=arched, door=door))
        if floor_key:
            windows[-1].update(floor_key=floor_key, vent=vent)
        return hole

    bays = [left+width*t for t in (.19, .5, .81)]
    holes = []
    for i in range(1, 5):
        rise = z[i+1]-z[i]
        for j, cx in enumerate(bays):
            bottom = z[i]+(.12 if i == 1 else .55)
            top = z[i]+rise*(.88 if i < 4 else .73)
            if i == 1 and j == 1 and entrance is not None:
                # The street door stands on the sunken entry landing.
                bottom, top = entrance, min(top, entrance+5.1)
            w = width*(.145 if i == 1 else .133)
            holes.append(opening('front', -front, cx, bottom, w, top,
                                 arched=i == 1, door=i == 1 and j == 1))
            if i in (2, 3):
                panel('front', -front+.05, box(cx-w/2-.29, top+.12, cx+w/2+.29, top+.30),
                      trim, .34, 'Projecting window hood')
    base = -.25 if street is None else min(-.25, street-.05)
    for door in street_doors if street is not None else ():
        # Service doors in the base course: a real void with a dark iron leaf set back in it.
        hole = box(door['center_m']-door['width_m']/2, door['bottom_m'], door['center_m']+door['width_m']/2, door['top_m'])
        panel('front', -front-.06, hole, '#1f2326', .035, 'Street service door')
        windows.append(dict(plane='front', center_m=door['center_m'], bottom_m=door['bottom_m'], top_m=door['top_m'],
                            width_m=door['width_m'], arched=False, door=True, service=True))
        holes.append(hole)
        base = min(base, door['bottom_m']-.05)
    panel('front', -front-.12, box(left, z[1]+base, right, z[5]).difference(unary_union(holes)),
          stone, .24, 'Three-bay limestone street facade')
    # Horizontal stone courses and corner rustication on the street elevation.
    for i in range(2, 6):
        panel('front', -front+.04, box(left-.14, z[i]-.23, right+.14, z[i]-.04), trim, .30, 'Stone string course')
    for n in range(math.ceil(base/.52) if street is not None else 0, int(z[4]/.52)):
        height = n*.52
        for a, b in ((left, left+.72), (right-.72, right)):
            panel('front', -front+.01, box(a, height, b, height+.46), '#bcb4a2', .06, 'Corner stone courses')
    # Entrance balcony and the long upper balustrade.
    for elevation, a, b, railing_height in ((z[2]-.18, bays[1]-1.7, bays[1]+1.7, .75),
                                           (z[4]-.18, left+.3, right-.3, .72)):
        solid(box(a-.16, front-.66, b+.16, front+.15), elevation-.15, elevation, trim, 'Balcony ledge')
        panel('front', -front+.55, box(a, elevation+railing_height, b, elevation+railing_height+.10),
              trim, .12, 'Balcony top rail')
        for n in range(int((b-a)/.20)+1):
            x = a+n*.20
            panel('front', -front+.55, box(x-.025, elevation, x+.025, elevation+railing_height),
                  iron if elevation < z[3] else trim, .07, 'Balcony baluster')
    if inspection:
        north_base = build_north_elevation(levels, z, cap, left, right, rear, panel, solid, opening)
    else:
        north_base = -.35
        rear_holes = []
        for i in range(1, 6):
            for t in (.13, .315, .5, .685, .87):
                rear_holes.append(opening('rear', rear, left+width*t, z[i]+.65,
                                          width*.085, z[i+1]-.7))
        panel('rear', rear-.16, box(left, -.25, right, z[6]).difference(unary_union(rear_holes)),
              '#a89d88', .24, 'Rear masonry and estimated openings')
        for i in range(2, 6):
            panel('rear', rear+.03, box(left, z[i]-.17, right, z[i]+.03), '#c0b49d', .20, 'Rear string course')
    # Blank party walls, with a gable profile beside the street mansard.
    setback = 1.45
    side = Polygon([(front, base), (rear, base), (rear, z[6]),
                    (front+setback, z[6]), (front, z[5])])
    panel('left', -left, side, '#b6ae9b', .20, 'Plain party wall')
    panel('right', right, side, '#b6ae9b', .20, 'Plain party wall')
    # Sloping slate front and three projecting arched dormers.
    parts.append(dict(plane='surface', color=slate, label='Slate mansard', vertices_m=[
        [left, front, z[5]], [right, front, z[5]],
        [right, front+setback, z[6]], [left, front+setback, z[6]]]))
    for cx in bays:
        w = width*.13
        bottom, top = z[5]+.32, z[6]-.45
        outline = arch(cx, bottom-.13, w+.4, top+.23)
        hole = opening('front', -front+.12, cx, bottom, w, top, arched=True)
        panel('front', -front+.07, outline.difference(hole), trim, .22, 'Arched mansard dormer')
        # Side cheeks extend to the slope; no window is cut into the interior study.
        for x in (cx-w/2-.15, cx+w/2+.15):
            panel('right', x, box(front+.18, bottom, front+setback, top-.3), slate, .10, 'Dormer cheek')
    # Front terrace and setback sixth floor, followed by a smaller rear roof volume.
    upper_front = front+3.35
    if inspection:
        # The F6 balcony is in front of the setback elevation, clear of the east court.
        solid(box(left, front+setback, right, upper_front+.12), z[6]-.18, z[6], '#b7b0a0', 'Sixth floor balcony deck')
        solid(box(left, front+setback, right, front+setback+.17), z[6], z[6]+.85, trim, 'Sixth floor balcony parapet')
    else:
        solid(box(left, front+setback, right, rear), z[6]-.18, z[6], '#b7b0a0', 'Terrace roof deck')
    top_bays = [left+width*t for t in (.16,.39,.61,.84)] if inspection else bays
    upper_holes = [opening('front', -upper_front, cx, z[6]+.15, width*(.095 if inspection else .115), z[7]-.55) for cx in top_bays]
    panel('front', -upper_front-.12, box(left, z[6], right, z[7]).difference(unary_union(upper_holes)),
          stone, .24, 'Setback terrace elevation')
    if inspection:
        build_inspection_roof(z, cap, left, right, front, rear, upper_front, panel, solid, parts)
    else:
        build_photo_roof(levels['roof'], z, cap, left, right, front, rear, upper_front, panel, solid, opening, parts)
    if street is None:
        solid(box(left-.12, front-.12, right+.12, rear+.12), -.35, -.25, '#a39b8c', 'Exterior plinth')
    else:
        # A base course at the sidewalk; a full plate here would cut through the Cellar.
        outline = box(left-.12, front-.12, right+.12, rear+.12)
        solid(outline.difference(outline.buffer(-.3, join_style=2)), street-.1, street+.3, '#a39b8c', 'Exterior plinth')
    slicing_floors = floors if inspection else [f for f in floors if f['key'] not in ('cellar','subcellar')]
    return dict(schema_version='1.1.0', status=spec['status'], sources=spec['sources'],
                notes=spec['notes'], parts=parts, floor_parts=split_by_floor(parts, slicing_floors), windows=windows,
                **({'inspection_report': inspection} if inspection else {}),
                bounds_m=[left-.7, north_base, -rear-(1.9 if inspection else .4), right+.7, cap+.25, -front+.8],
                basis='Registered F1–F6 envelope and drawing-schedule elevations. Front is minimum building Y. Exterior openings are independent estimates.')


def build_photo_roof(roof, z, cap, left, right, front, rear, upper_front, panel, solid, opening, parts):
    """Original roof interpretation for frozen snapshots without the inspection report."""
    stone, trim, iron = '#c9c1ae', '#e0d8c6', '#454a45'
    width = right-left
    for a, b in ((left, left+.42), (right-.42, right)):
        solid(box(a, front+.8, b, rear), z[6], z[7]+.55, stone, 'Raised side parapet')
    for side_name, offset in (('left', -left), ('right', right)):
        panel(side_name, offset, box(upper_front, z[6], rear, z[7]), '#b6ae9b', .20, 'Upper party wall')
    panel('rear', rear-.12, box(left, z[6], right, z[7]), '#a89d88', .24, 'Rear upper wall (approximate)')
    solid(box(left, upper_front, right, rear), z[7]-.18, z[7], '#b9b19e', 'Upper roof deck')
    # Keep the large light-court/skylight in its registered plan position.
    light = next((s for s in roof['spaces'] if 'light-court' in s['label'].lower()), None)
    light_bounds = Polygon(light['polygons'][0]['e']).bounds if light else (left+1, front+10, right-4, front+17)
    x, y, xx, yy = light_bounds
    rim = box(x, y, xx, yy).buffer(.12, join_style=2).difference(box(x, y, xx, yy))
    solid(rim, z[7], z[7]+.22, iron, 'Skylight curb')
    ridge = z[7]+1.1
    for verts in ([[x,y,z[7]+.22],[xx,y,z[7]+.22],[(x+xx)/2,(y+yy)/2,ridge]],
                  [[xx,y,z[7]+.22],[xx,yy,z[7]+.22],[(x+xx)/2,(y+yy)/2,ridge]],
                  [[xx,yy,z[7]+.22],[x,yy,z[7]+.22],[(x+xx)/2,(y+yy)/2,ridge]],
                  [[x,yy,z[7]+.22],[x,y,z[7]+.22],[(x+xx)/2,(y+yy)/2,ridge]]):
        parts.append(dict(plane='surface', vertices_m=verts, color='#78969b', label='Estimated hipped skylight'))
    # Roof extension is kept behind the light court instead of a full-height box.
    bulk_front = min(rear-3, yy+1)
    bulk_holes = [opening('front', -bulk_front, left+width*t, z[7]+.65, width*.075, cap-.55)
                  for t in (.18, .39, .61, .82)]
    panel('front', -bulk_front-.12, box(left, z[7], right, cap).difference(unary_union(bulk_holes)),
          stone, .24, 'Rear roof extension (approximate)')
    panel('rear', rear-.12, box(left, z[7], right, cap), stone, .24, 'Roof extension rear')
    panel('left', -left, box(bulk_front, z[7], rear, cap), stone, .20, 'Roof extension side')
    panel('right', right, box(bulk_front, z[7], rear, cap), stone, .20, 'Roof extension side')
    solid(box(left-.1, bulk_front-.1, right+.1, rear+.1), cap, cap+.18, trim, 'Roof extension coping')


def build_north_elevation(levels, z, cap, left, right, rear, panel, solid, opening):
    brick, trim = '#b4a48e', '#cdbfa8'
    def x(pixel):
        return right-(pixel-608)/(1033-608)*(right-left)

    holes = []
    for i, (datum, next_datum, row) in enumerate(NORTH_ROWS, 1):
        ceiling = z[i+1] if i < 7 else cap
        rise = ceiling-z[i]
        def height(pixel):
            # The faint lower portions occasionally straddle a datum in the scan.
            return z[i]+max(.025, min(.96, (datum-pixel)/(datum-next_datum)))*rise
        for j, (a, b, sill, head) in enumerate(row):
            holes.append(opening('rear', rear, (x(a)+x(b))/2, height(sill), x(a)-x(b),
                                 height(head), arched=i >= 6 or (i == 2 and j == 0),
                                 shallow=True, floor_key=f'floor{i}'))
    panel('rear', rear-.16, box(left, -.25, right, cap).difference(unary_union(holes)),
          brick, .24, 'North elevation brickwork')
    for elevation in (z[4]+.25, z[5]+.49, z[6]+.53, cap-.12):
        panel('rear', rear+.045, box(left, elevation-.11, right, elevation+.025), trim, .17, 'North elevation band')
    panel('rear', rear+.04, box(left, z[4]+.22, right, z[4]+.84), '#a59c8d', .10, 'Fourth-floor rear guard band')

    if not all(k in levels for k in ('cellar', 'subcellar')):
        return -.35
    cellar, subcellar = (levels[k]['elevation_m'] for k in ('cellar', 'subcellar'))
    # The lower wall returns and stair projection are inferred from the front-on elevation.
    for key, low, high, vents, door in (
            ('cellar', cellar, -.25, (802,854,905), (927,958)),
            ('subcellar', subcellar, cellar, (654,691,729,987), (771,797))):
        holes = [opening('rear', rear, x(px), low+(high-low)*.62, .73, low+(high-low)*.79,
                         floor_key=key, vent=True) for px in vents]
        a, b = door
        holes.append(opening('rear', rear, (x(a)+x(b))/2, low+.04, x(a)-x(b), min(high-.14, low+2.33),
                             door=True, floor_key=key))
        if key == 'cellar':
            holes.append(opening('rear', rear, x(982), low+.72, .96, low+2.44, floor_key=key))
        panel('rear', rear-.12, box(left, low-.05, right, high).difference(unary_union(holes)),
              brick, .22, f'North {key} wall')
    run_start, run_end = x(797), x(911)
    stair_front, stair_back = rear+.12, rear+1.48
    steps = math.ceil((cellar-subcellar)/.19)
    going = (run_start-run_end)/steps
    rise = (cellar-subcellar)/steps
    for i in range(steps):
        edge = run_start-i*going
        top = subcellar+(i+1)*rise
        solid(box(edge-going, stair_front, edge, stair_back), top-rise-.16, top,
              trim, 'North exterior stair tread', 'subcellar')
    for a, b, height, key in ((run_end-1.05, run_end, cellar, 'cellar'),
                              (run_start, run_start+.86, subcellar, 'subcellar')):
        solid(box(a, stair_front, b, stair_back), height-.20, height, trim, 'North exterior stair landing', key)
    return subcellar-.20


def build_inspection_roof(z, cap, left, right, front, rear, upper_front, panel, solid, parts):
    brick, trim, deck, metal = '#b4a48e', '#d7cbb4', '#b5afa2', '#485755'
    # Page 26 (EFTA01084339), 170 dpi. Bind the plan to the shell width and
    # rear wall, with the F6 balcony/setback as the street-end anchor.
    def xy(px, py):
        return (left+(px-555)/(1076-555)*(right-left),
                rear-(py-644)/(1400-644)*(rear-upper_front))

    def trace(*points):
        return Polygon([xy(*p) for p in points])

    def rect(a, b, c, d):
        return box(*xy(a, d), *xy(c, b))

    court = rect(936, 1021, 1076, 1164)
    west_bulkhead = trace((555,710),(896,710),(896,838),(858,838),(858,891),(555,891))
    east_rear_roof = trace((925,710),(1076,710),(1076,883),(925,883),(925,799),(895,799),(895,710))
    service = trace((912,885),(1076,885),(1076,1021),(912,1021))
    elevator = trace((912,1164),(1076,1164),(1076,1317),(912,1317))
    glazing = rect(555, 976, 870, 1207)
    main = cap-2.263775  # Same datum and main-roof offset as the registered roof study.
    roof_foot = box(left, upper_front, right, rear)
    panel('left', -left, box(upper_front, z[6], rear, main), brick, .20, 'West upper wall')
    east_wall = box(upper_front, z[6], rear, main).difference(
        box(court.bounds[1], z[7], court.bounds[3], main))
    panel('right', right, east_wall, brick, .20, 'East wall and court recess')
    panel('front', -upper_front-.08, box(left, z[7], right, main), brick, .16, 'Main roof front parapet base')
    roof_start = len(parts)
    # Open space above the recessed court is continuous to the east edge.
    solid(roof_foot.difference(unary_union([court, glazing])), main-.18, main, deck, 'Main roof and connecting strips')
    solid(court, z[7]-.13, z[7]+.012, '#9a9182', 'Recessed east court floor')
    # Two returns and an inset west cheek define the court between the bulkheads.
    cx, cy, _, cend = court.bounds
    solid(box(cx-.14, cy, cx, cend), z[7], main+.20, brick, 'East court inset wall')
    solid(box(cx, cy-.13, right, cy), z[7], main+.10, brick, 'East court south return')
    solid(box(cx, cend, right, cend+.13), z[7], main+.10, brick, 'East court north return')
    for footprint, top, label in (
            (west_bulkhead, cap-.33, 'Northwest roof bulkhead'),
            (east_rear_roof, cap-.36, 'Northeast roof volume'),
            (service, cap-.073, 'East court north bulkhead'),
            (elevator, cap-.073, 'East court south bulkhead')):
        solid(footprint, main-.03, top, brick, label)
        solid(footprint.buffer(.08, join_style=2), top, top+.12, trim, label+' coping')
    # Enclose the short rear roof strip with the upper rear wall and its inner face.
    rear_strip = box(left, xy(555,710)[1], right, rear)
    solid(rear_strip, cap-.29, cap-.12, deck, 'Rear upper roof strip')
    solid(box(left, upper_front+.02, left+.22, rear), main, main+.54, trim, 'West roof parapet')

    x0, y0, x1, y1 = glazing.bounds
    curb_top, ridge_top = main+.19, main+1.05
    solid(glazing.buffer(.105, join_style=2).difference(glazing), main-.07, curb_top, metal, 'Skylight curb')
    mid = (y0+y1)/2
    r0 = [x0+(x1-x0)*.36, mid, ridge_top]
    r1 = [x0+(x1-x0)*.64, mid, ridge_top]
    a, b, c, d = ([x0,y0,curb_top],[x1,y0,curb_top],[x1,y1,curb_top],[x0,y1,curb_top])
    for vertices in ([a,b,r1,r0], [b,c,r1], [c,d,r0,r1], [d,a,r0]):
        parts.append(dict(plane='surface', vertices_m=vertices, color='#78969b', label='Hipped skylight glazing'))
    # Subdivide the long slopes with slim ribs following the glazed planes.
    def point(a, b, t):
        return [a[i]+(b[i]-a[i])*t for i in range(3)]
    for e0, e1, t0, t1 in ((a,b,r0,r1),(d,c,r0,r1)):
        for t in (.125,.25,.375,.5,.625,.75,.875):
            vertices = [point(e0,e1,t-.005),point(e0,e1,t+.005),
                        point(t0,t1,t+.005),point(t0,t1,t-.005)]
            for v in vertices:
                v[2] += .014
            parts.append(dict(plane='surface', vertices_m=vertices, color=metal, label='Skylight glazing rib'))
    for part in parts[roof_start:]:
        part['floor_key'] = 'roof'
