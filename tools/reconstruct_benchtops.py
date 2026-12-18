"""Estimated cabinet, worktop and sink geometry in building metres."""

import math

from shapely.affinity import affine_transform
from shapely.geometry import box
from shapely.ops import unary_union


WORKTOP_HEIGHT = .92
WORKTOP_BOTTOM = .88
BASIN_BOTTOM = .74
CABINET = '#ded9c9'
DOORS = '#ebe5d6'
STONE = '#8f9694'
STEEL = '#afbfc4'


def benchtop_feature(annotation_id, data, geometry):
    return {'id': annotation_id, 'label': data['label'], 'type': data['shape_type'], 'g': geometry,
            **{key: data[key] for key in ('upper_cupboards', 'on_benchtop') if key in data}}


def cabinet_footprints(footprint):
    """Use the long sides of the saved run for simple fitted door panels."""
    corners = list(footprint.minimum_rotated_rectangle.exterior.coords)[:-1]
    lengths = [math.dist(corners[i], corners[(i + 1) % 4]) for i in range(4)]
    i = max(range(4), key=lengths.__getitem__)
    a, b, c = (corners[(i + j) % 4] for j in range(3))
    length, depth = lengths[i], lengths[(i + 1) % 4]
    matrix = [(b[0] - a[0]) / length, (c[0] - b[0]) / depth,
              (b[1] - a[1]) / length, (c[1] - b[1]) / depth, *a]
    return length, depth, matrix


def cabinet_parts(footprint, bottom, top, kind):
    length, depth, matrix = cabinet_footprints(footprint)
    inset = min(.025, depth * .1, length * .1)
    body = footprint.buffer(-inset, join_style='mitre')
    parts = [part(kind, body, bottom, top, CABINET)]
    count = min(24, max(1, round(length / .55)))
    spacing = length / count
    gap = min(.005, spacing * .05)
    for index in range(count):
        start, end = index * spacing + gap, (index + 1) * spacing - gap
        for edge in (inset, depth - inset):
            panel = affine_transform(box(start, edge - inset / 2, end, edge + inset / 2), matrix)
            parts.append(part(kind + '_door', panel.intersection(footprint), bottom + .012, top - .012, DOORS))
    return parts


def part(kind, geometry, bottom, top, color):
    return {'kind': kind, 'g': geometry, 'bottom_m': bottom, 'top_m': top, 'color': color}


def build_benchtops(features, wall_height):
    """Return estimated solids for benchtops and their unambiguous attachments."""
    benches = {o['id']: o for o in features if o['type'] == 'benchtop'}
    interiors = {key: bench['g'].buffer(-.008, join_style='mitre') for key, bench in benches.items()}
    sinks = {key: [] for key in benches}
    model, warnings = {}, []
    for obj in features:
        sink = obj['type'] == 'sink'
        if not sink and not obj.get('on_benchtop'):
            continue
        g = obj['g']
        hosts = [key for key, interior in interiors.items() if interior.covers(g)]
        if len(hosts) != 1:
            if not sink or any(bench['g'].intersects(g) for bench in benches.values()):
                warnings.append(f"{obj['label']}: needs one benchtop enclosing its entire footprint.")
            continue
        host, = hosts
        if sink:
            sinks[host].append(obj)
        else:
            model[obj['id']] = {'benchtop_id': host, 'fixture_parts': [
                part('countertop_item', g, WORKTOP_HEIGHT, WORKTOP_HEIGHT + .18, '#718985')]}

    for key, bench in benches.items():
        openings = []
        for sink in sinks[key]:
            g = sink['g']
            if any(other is not sink and other['g'].intersection(g).area > 1e-8 for other in sinks[key]):
                warnings.append(f"{sink['label']}: overlaps another sink on {bench['label']}.")
                continue
            margin = min(.035, g.minimum_clearance / 8)
            outer = g.buffer(-margin / 2).buffer(margin / 4, quad_segs=6)
            bowl = outer.buffer(-margin, quad_segs=6)
            openings.append(outer)
            drain = bowl.centroid.buffer(min(.018, margin / 2), quad_segs=8)
            model[sink['id']] = {'benchtop_id': key, 'fixture_parts': [
                part('sink_floor', bowl, BASIN_BOTTOM, BASIN_BOTTOM + .016, STEEL),
                part('sink_rim', outer.difference(bowl), WORKTOP_HEIGHT, WORKTOP_HEIGHT + .008, STEEL),
                part('sink_wall', outer.difference(bowl), BASIN_BOTTOM, WORKTOP_HEIGHT, STEEL),
                part('sink_drain', drain, BASIN_BOTTOM + .016, BASIN_BOTTOM + .02, '#536568'),
            ]}

        footprint = bench['g']
        _, depth, _ = cabinet_footprints(footprint)
        plinth = footprint.buffer(-min(.065, depth * .15, footprint.minimum_clearance * .2), join_style='mitre')
        cutouts = unary_union(openings)
        parts = [part('plinth', plinth, 0, .10, '#a5a094')]
        for panel in cabinet_parts(footprint, .10, WORKTOP_BOTTOM, 'base_cupboard'):
            if not cutouts.is_empty:
                parts.append({**panel, 'top_m': BASIN_BOTTOM})
                panel = {**panel, 'bottom_m': BASIN_BOTTOM, 'g': panel['g'].difference(cutouts)}
            parts.append(panel)
        parts.append(part('worktop', footprint.difference(cutouts), WORKTOP_BOTTOM, WORKTOP_HEIGHT, STONE))
        if bench.get('upper_cupboards') and wall_height >= 1.55:
            length, depth, matrix = cabinet_footprints(footprint)
            upper_depth = min(depth * .65, .36)
            upper = affine_transform(box(0, (depth - upper_depth) / 2, length, (depth + upper_depth) / 2), matrix)
            parts.extend(cabinet_parts(upper.intersection(footprint), 1.45, min(2.20, wall_height), 'upper_cupboard'))
        elif bench.get('upper_cupboards'):
            warnings.append(f"{bench['label']}: insufficient estimated height for upper cupboards.")
        model[key] = {'fixture_parts': [p for p in parts if p['g'].area > 0]}
    return model, warnings
