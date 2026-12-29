"""Build the approximate Subcellar mechanical 3D preview.

Reads the hand-traced runs in house-plan/_reconstruction/subcellar-mechanical.json
and writes a self-contained subcellar-mechanical/index.html. The building preview
reuses the same trace through building_layer(). Plan positions come from
M-101 (ducts) and M-100 (piping); every height is an assumption.

    python tools/subcellar_mechanical.py
"""
import argparse
import base64
import io
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {'D': 'EFTA01223698.pdf', 'P': 'EFTA01223697.pdf'}
DEFAULT_FRAME = {'ducts': 'D', 'equipment': 'D', 'tanks': 'D', 'pipes': 'P'}
TRACE = 'house-plan/_reconstruction/subcellar-mechanical.json'
FT = .3048


def underlay(pdf, extent, offset):
    """Crop the drawing raster to the shared extent and return a JPEG data URL."""
    import fitz
    from PIL import Image
    doc = fitz.open(pdf)
    pix = fitz.Pixmap(doc, doc[0].get_images()[0][0])
    if pix.n > 3:
        pix = fitz.Pixmap(fitz.csRGB, pix)
    image = Image.open(io.BytesIO(pix.tobytes('png'))).convert('L')
    x0, y0, x1, y1 = extent
    dx, dy = offset
    crop = image.crop((x0 - dx, y0 - dy, x1 - dx, y1 - dy))
    crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
    out = io.BytesIO()
    crop.save(out, 'JPEG', quality=70)
    return 'data:image/jpeg;base64,' + base64.b64encode(out.getvalue()).decode()


def convert(scene):
    """Convert traced pixels to feet: x east along the drawing, y down the drawing, z up."""
    scale = scene['px_per_ft']
    ox, oy = scene['origin_px']

    def point(p, frame, z=None):
        dx, dy = scene['frame_offset_px'][frame]
        out = [round((p[0] + dx - ox) / scale, 2), round((p[1] + dy - oy) / scale, 2)]
        height = p[2] if len(p) > 2 else z
        return out + ([height] if height is not None else [])

    result = {k: scene[k] for k in ('title', 'note', 'systems', 'ceiling_ft')}
    x0, y0, x1, y1 = scene['extent_px']
    result['extent'] = [(x0 - ox) / scale, (y0 - oy) / scale, (x1 - ox) / scale, (y1 - oy) / scale]
    result['walls'] = [point(p, 'D') for p in scene['walls_px']]
    for kind in ('ducts', 'pipes'):
        result[kind] = []
        for run in scene[kind]:
            frame = run.get('frame', DEFAULT_FRAME[kind])
            item = {'id': run['id'], 'sys': run.get('sys', 'duct'),
                    'pts': [point(p, frame, run['z']) for p in run['pts']]}
            if kind == 'ducts':
                item['w'], item['h'] = run['size'][0] / 12, run['size'][1] / 12
            else:
                item['d'] = run['dia'] / 12
            result[kind].append(item)
    result['equipment'] = []
    for unit in scene['equipment']:
        frame = unit.get('frame', 'D')
        item = {'id': unit['id'], 'h': unit['h'], 'z': unit.get('z', 0), 'ghost': unit.get('ghost', False)}
        if 'diamond' in unit:
            cx, cy, r = unit['diamond']
            item['c'] = point([cx, cy], frame)
            item['size'] = [r * 2 ** 0.5 / scale, r * 2 ** 0.5 / scale]
            item['rot'] = 45
        else:
            bx0, by0, bx1, by1 = unit['box']
            item['c'] = point([(bx0 + bx1) / 2, (by0 + by1) / 2], frame)
            item['size'] = [(bx1 - bx0) / scale, (by1 - by0) / scale]
        result['equipment'].append(item)
    result['tanks'] = [{'id': t['id'], 'c': point(t['c'], t.get('frame', 'D')), 'r': t['r'] / scale,
                        'h': t['h'], 'z': t.get('z', 0)} for t in scene['tanks']]
    return result


def building_layer(trace, matrix, ceiling_m, warp=None):
    """Place the trace in building metres for the building preview.

    The trace is saved in the old cropped M-101 editor frame. `warp`, when
    given, is the forward model of the v2 rebase warp for the Subcellar
    (house-plan/_spatial-reference/v2-rebase/subcellar.json): it carries
    those points into the v2 frame. `matrix` is the Subcellar study's
    source_to_building transform from that frame. Heights are assumed and
    capped at the preview ceiling.
    """
    a, b, c, d, e, f = matrix
    unit = math.sqrt(abs(a * d - b * c))
    cx, cy = trace['editor_crop_origin_px']
    if warp is not None:
        from rebase_v2 import Warp
        warp = Warp(warp)

    def plan(p, frame):
        dx, dy = trace['frame_offset_px'][frame]
        x, y = p[0] + dx - cx, p[1] + dy - cy
        if warp is not None:
            x, y = warp.point([x, y])
        return [round(a * x + c * y + e, 3), round(b * x + d * y + f, 3)]

    def height(feet):
        return round(min(feet * FT, ceiling_m), 3)

    def runs(kind, prefix):
        out = []
        for index, run in enumerate(trace[kind], 1):
            frame = run.get('frame', DEFAULT_FRAME[kind])
            item = {'id': f'MECH-{prefix}-{index:02d}', 'label': run['id'], 'sys': run.get('sys', 'duct'),
                    'photo_ids': run.get('photo_ids', []),
                    'pts': [plan(p, frame) + [height(p[2] if len(p) > 2 else run['z'])] for p in run['pts']]}
            if kind == 'ducts':
                item['w_m'], item['h_m'] = round(run['size'][0] / 12 * FT, 3), round(run['size'][1] / 12 * FT, 3)
            else:
                item['d_m'] = round(run['dia'] / 12 * FT, 3)
            out.append(item)
        return out

    solids = []
    for index, unit_spec in enumerate(trace['equipment'], 1):
        frame = unit_spec.get('frame', 'D')
        if 'diamond' in unit_spec:
            x, y, r = unit_spec['diamond']
            ring = [[x - r, y], [x, y - r], [x + r, y], [x, y + r]]
        else:
            x0, y0, x1, y1 = unit_spec['box']
            ring = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
        bottom = unit_spec.get('z', 0)
        solids.append({'id': f'MECH-E-{index:02d}', 'label': unit_spec['id'], 'ghost': unit_spec.get('ghost', False),
                       'photo_ids': unit_spec.get('photo_ids', []),
                       'polygons': [{'e': [plan(p, frame) for p in ring], 'h': []}],
                       'bottom_m': height(bottom), 'top_m': height(bottom + unit_spec['h'])})
    for index, tank in enumerate(trace['tanks'], 1):
        frame = tank.get('frame', 'D')
        x, y = tank['c']
        ring = [[x + tank['r'] * math.cos(i * math.pi / 10), y + tank['r'] * math.sin(i * math.pi / 10)] for i in range(20)]
        bottom = tank.get('z', 0)
        solids.append({'id': f'MECH-T-{index:02d}', 'label': tank['id'], 'ghost': False,
                       'photo_ids': tank.get('photo_ids', []),
                       'polygons': [{'e': [plan(p, frame) for p in ring], 'h': []}],
                       'bottom_m': height(bottom), 'top_m': height(bottom + tank['h'])})
    ducts, pipes = runs('ducts', 'D'), runs('pipes', 'P')
    return {'label': trace['title'], 'note': trace['note'], 'systems': trace['systems'],
            'metres_per_source_px': round(unit, 6), 'ducts': ducts, 'pipes': pipes, 'solids': solids,
            'counts': {'ducts': len(ducts), 'pipes': len(pipes), 'equipment': len(solids)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--pdf-dir', type=Path, default=ROOT / 'docs/floorplans/efta-pdf')
    parser.add_argument('--output', type=Path, default=ROOT / 'subcellar-mechanical')
    args = parser.parse_args()
    scene = json.loads((ROOT / TRACE).read_text(encoding='utf-8'))
    data = convert(scene)
    data['underlays'] = {}
    for frame, name in SOURCES.items():
        pdf = args.pdf_dir / name
        if pdf.exists():
            data['underlays'][frame] = underlay(pdf, scene['extent_px'], scene['frame_offset_px'][frame])
        else:
            print(f'Underlay skipped; source not found: {pdf}')
    viewer = (ROOT / '3d-models/9E71_3d_viewer_offline.html').read_text(encoding='utf-8')
    scripts = re.findall(r'<script[^>]*>(.*?)</script>', viewer, re.S)
    if len(scripts) < 2 or 'THREE' not in scripts[0] or 'OrbitControls' not in scripts[1]:
        raise ValueError('Existing embedded Three.js assets were not found')
    template = (ROOT / 'tools/subcellar-mechanical.html').read_text(encoding='utf-8')
    page = (template.replace('/* EMBEDDED_LIBRARIES */', scripts[0] + '\n' + scripts[1])
            .replace('/* SCENE_DATA */', 'const SCENE = ' + json.dumps(data, separators=(',', ':')) + ';'))
    args.output.mkdir(parents=True, exist_ok=True)
    target = args.output / 'index.html'
    target.write_text(page, encoding='utf-8')
    print(f'Wrote {target} ({target.stat().st_size // 1024} KB): '
          f"{len(data['ducts'])} duct runs, {len(data['pipes'])} pipe runs, "
          f"{len(data['equipment']) + len(data['tanks'])} equipment items")


if __name__ == '__main__':
    main()
