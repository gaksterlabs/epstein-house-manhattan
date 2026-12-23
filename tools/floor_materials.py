"""Top-down floor materials for the 3D previews.

Each floor-covering snip is a perspective photograph. This module renders a
seamless plan-view tile that keeps the snip's colour and pattern, then places it
in plan metres so the 3D renderer supplies the perspective. Materials are
approximate visual references, not verified finishes or dimensions.
"""
import argparse
import base64
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
COVERINGS = 'house-plan/_floor-coverings/floor-coverings.json'
MATERIALS = 'house-plan/_floor-coverings/floor-materials.json'
TEXTURES = 'house-plan/_floor-coverings/materials'
EXTERIOR = 'house-plan/_reconstruction/exterior-materials.json'
EXTERIOR_TEXTURES = 'house-plan/_reconstruction/exterior-materials'
SUPERSAMPLE = 2
FT = .3048
HALL_SPACE = 'F1-D-01'  # Its texture replaces the entry hall's modelled floor insets.


def digest(value):
    return hashlib.sha256(value).hexdigest()


def rgb(value):
    value = value.lstrip('#')
    return np.array([int(value[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64) / 255


def hexcolor(value):
    return '#%02x%02x%02x' % tuple(int(round(min(1, max(0, v)) * 255)) for v in value)


# ---------------------------------------------------------------- texture engine
class Canvas:
    """Periodic unit square sampled at pixel centres. Every helper tiles."""

    def __init__(self, size, seed):
        self.n = size * SUPERSAMPLE
        self.rng = np.random.default_rng(seed)
        axis = (np.arange(self.n) + .5) / self.n
        self.u, self.v = np.meshgrid(axis, axis)
        self.ix, self.iy = np.meshgrid(np.arange(self.n), np.arange(self.n))

    def noise(self, beta=2.0, stretch=(1, 1), low=1, high=None):
        """Periodic fractal noise in [-1, 1]; `stretch` elongates features along x/y."""
        n = self.n
        fx = np.fft.fftfreq(n)[None, :] * n * stretch[0]
        fy = np.fft.fftfreq(n)[:, None] * n * stretch[1]
        radius = np.hypot(fx, fy)
        amplitude = np.where(radius >= low, 1 / np.maximum(radius, 1e-9) ** (beta / 2), 0)
        if high:
            amplitude = np.where(radius <= high, amplitude, 0)
        phase = np.exp(2j * np.pi * self.rng.random((n, n)))
        field = np.real(np.fft.ifft2(amplitude * phase))
        field -= field.mean()
        return field / (np.abs(field).max() or 1)

    def white(self):
        return self.rng.random((self.n, self.n)) * 2 - 1

    def finish(self, image):
        n = self.n // SUPERSAMPLE
        image = np.clip(image, 0, 1).reshape(n, SUPERSAMPLE, n, SUPERSAMPLE, 3).mean(axis=(1, 3))
        return Image.fromarray((image * 255 + .5).astype(np.uint8), 'RGB')


def fill(c, color):
    return np.ones((c.n, c.n, 3)) * rgb(color)


def mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


def shade(image, amount):
    return image * (1 + amount)[..., None]


def wrap(t):
    """Distance from the nearest integer."""
    return np.abs((t + .5) % 1 - .5)


def edge(distance, width, soft):
    """1 inside `width` of a feature, with an antialiased falloff."""
    return np.clip((width - distance) / soft + .5, 0, 1)


def pile(c, image, mottle=.05, speckle=.03, beta=2.2):
    """Carpet, concrete or sheet-flooring surface variation."""
    return shade(image, mottle * c.noise(beta, low=1, high=24) + speckle * c.white())


def plain(c, p):
    return pile(c, fill(c, p['color']), p.get('mottle', .05), p.get('speckle', .03), p.get('beta', 2.2))


def rib(c, p):
    """Ribbed carpet: parallel cords across v."""
    profile = .5 - .5 * np.cos(2 * np.pi * c.v * p['ribs'])
    image = mix(fill(c, p['dark']), fill(c, p['color']), profile ** p.get('sharp', 1.0))
    return pile(c, image, p.get('mottle', .03), p.get('speckle', .05))


def pinstripe(c, p):
    """Cut-pile field with fine lines and a dotted row between them."""
    image = fill(c, p['color'])
    soft = 1.5 / c.n
    line = edge(wrap(c.v * p['bands']) / p['bands'], p['line'] / 2, soft)
    dots = edge(wrap(c.v * p['bands'] + .5) / p['bands'], p['line'] * .45, soft) * (wrap(c.u * p['dots']) < .25)
    image = mix(image, fill(c, p['dark']), np.maximum(line * .9, dots * .7))
    return pile(c, image, p.get('mottle', .03), p.get('speckle', .04))


def weave(c, p):
    cell = (.5 + .5 * np.cos(2 * np.pi * c.u * p['count'])) * (.5 + .5 * np.cos(2 * np.pi * c.v * p['count']))
    return pile(c, mix(fill(c, p['dark']), fill(c, p['color']), cell), p.get('mottle', .04), p.get('speckle', .05))


def grid(c, p):
    """Square units separated by lines: tile and grout, or a carpet with a woven grid."""
    count = p['count']
    image = fill(c, p['color'])
    if p.get('tile_variation'):
        tone = c.rng.random((count, count)) * 2 - 1
        image = shade(image, p['tile_variation'] * tone[(c.v * count).astype(int) % count, (c.u * count).astype(int) % count])
    if p.get('emboss'):
        # Offset brick relief, as on the bedroom carpet.
        bricks = p['emboss']
        row = np.floor(c.v * bricks * 2)
        ridge = np.minimum(wrap(c.v * bricks * 2), wrap(c.u * bricks + row * .5)) * 2
        image = shade(image, p.get('emboss_depth', .05) * (np.clip(ridge * 6, 0, 1) - .6))
    soft = 1.5 / c.n
    line = np.maximum(edge(wrap(c.u * count) / count, p['line'] / 2, soft), edge(wrap(c.v * count) / count, p['line'] / 2, soft))
    image = mix(image, fill(c, p['line_color']), line * p.get('line_strength', 1))
    return pile(c, image, p.get('mottle', .03), p.get('speckle', .02))


def checker(c, p):
    count = p.get('count', 2)
    cell = ((np.floor(c.u * count) + np.floor(c.v * count)) % 2).astype(float)
    image = mix(fill(c, p['dark']), fill(c, p['color']), cell)
    soft = 1.5 / c.n
    joint = np.maximum(edge(wrap(c.u * count) / count, p.get('joint', .003), soft), edge(wrap(c.v * count) / count, p.get('joint', .003), soft))
    image = mix(image, fill(c, p.get('joint_color', '#55524c')), joint * .6)
    return pile(c, image, p.get('mottle', .05), p.get('speckle', .02))


def octagon(c, p):
    """Octagonal stone with small square insets set on the diagonal at each corner."""
    count = p.get('count', 2)
    image = fill(c, p['color'])
    tone = c.rng.random((count, count)) * 2 - 1
    image = shade(image, p.get('tile_variation', .03) * tone[(c.v * count).astype(int) % count, (c.u * count).astype(int) % count])
    image = shade(image, .05 * c.noise(2.6, low=1, high=12) + .02 * c.noise(1.2, stretch=(1, 3), low=6, high=60))
    soft = 1.5 / c.n
    du, dv = wrap(c.u * count) / count, wrap(c.v * count) / count
    joint = np.maximum(edge(du, p.get('joint', .0025), soft), edge(dv, p.get('joint', .0025), soft))
    image = mix(image, fill(c, p['joint_color']), joint * .7)
    inset = edge(du + dv, p['inset'], soft)
    image = mix(image, shade(fill(c, p['inset_color']), .08 * c.noise(2, low=2, high=40)), inset)
    return shade(image, .012 * c.white())


def grain(c, along, across, lines, fibre, seed_shift=0):
    """Wood figure from two periodic fields indexed along and across the grain."""
    n = c.n
    return fibre[(across * n * lines).astype(int) % n, (along * n + seed_shift).astype(int) % n]


def plank(c, p):
    """Boards or long tiles laid along u in `rows` courses."""
    rows, per_row = p['rows'], p['per_row']
    if p.get('figure') == 'stone':
        fibre = .7 * c.noise(2.4, low=1, high=30) + .3 * c.noise(1.2, low=20)
    else:
        fibre = .6 * c.noise(1.6, stretch=(.04, 1), low=2) + .4 * c.noise(2.4, stretch=(.25, 1), low=1, high=40)
    row = np.floor(c.v * rows).astype(int) % rows
    # Board ends: jittered per course, or a regular bond when `stagger` is set.
    if 'stagger' in p:
        starts = np.array([[(k + (r * p['stagger']) % 1) / per_row for k in range(per_row)] for r in range(rows)])
    else:
        starts = np.sort((np.arange(per_row)[None, :] + c.rng.random((rows, per_row)) * .7) / per_row + c.rng.random((rows, 1)), axis=1) % 1
    position = (c.u[..., None] - starts[row]) % 1
    board = position.argmin(axis=2)
    along_end = np.minimum(position.min(axis=2), (1 - position).min(axis=2))
    tone = c.rng.random((rows, per_row)) * 2 - 1
    shift = c.rng.integers(0, c.n, (rows, per_row))
    image = fill(c, p['color'])
    figure = fibre[(c.iy * p.get('grain_lines', 1) + shift[row, board] // 7) % c.n, (c.ix + shift[row, board]) % c.n]
    image = shade(image, p.get('variation', .08) * tone[row, board] + p.get('grain', .09) * figure)
    soft = 1.5 / c.n
    joint = np.maximum(edge(wrap(c.v * rows) / rows, p.get('joint', .002), soft), edge(along_end, p.get('joint', .002) * p.get('aspect', 1), soft))
    image = mix(image, fill(c, p['joint_color']), joint * p.get('joint_strength', .75))
    return shade(image, .012 * c.white())


def versailles(c, p):
    """Parquet de Versailles: framed panel with an interlaced diagonal lattice."""
    n = c.n
    fibre = .6 * c.noise(1.6, stretch=(.04, 1), low=2) + .4 * c.noise(2.4, stretch=(.25, 1), low=1, high=40)
    x, y = c.u - .5, c.v - .5
    frame = p.get('frame', .085)
    inner = .5 - frame
    s = math.sqrt(.5)
    a, b = (x + y) * s, (x - y) * s
    pitch = inner * 2 * s / p.get('cells', 3)
    ribbon = p.get('ribbon', .34)
    ka, kb = a / pitch, b / pitch
    on_a, on_b = wrap(ka) < ribbon / 2, wrap(kb) < ribbon / 2
    over = (np.round(ka) + np.round(kb)) % 2 == 0
    # piece id, grain direction (0 u, 1 v, 2 diagonal a, 3 diagonal b)
    direction = np.where((np.floor(ka) + np.floor(kb)) % 2 == 0, 2, 3)
    piece = np.floor(ka) * 31 + np.floor(kb) * 17
    use_a = on_a & (~on_b | over)
    use_b = on_b & ~use_a
    direction = np.where(use_a, 3, np.where(use_b, 2, direction))
    piece = np.where(use_a, np.round(ka) * 101 + 7, np.where(use_b, np.round(kb) * 211 + 13, piece))
    interior = (np.abs(x) < inner) & (np.abs(y) < inner)
    horizontal = np.abs(y) >= inner
    direction = np.where(interior, direction, np.where(horizontal, 0, 1))
    piece = np.where(interior, piece, np.where(horizontal, 1000 + (y > 0), 2000 + (x > 0)))
    table = c.rng.random(4096)
    key = piece.astype(int) % 4096
    tone = table[key] * 2 - 1
    offset = (table[(key * 7 + 3) % 4096] * n).astype(int)
    along = np.select([direction == 0, direction == 1, direction == 2], [x, y, a], b)
    across = np.select([direction == 0, direction == 1, direction == 2], [y, x, b], a)
    figure = fibre[((across + 1) * n * 1.7).astype(int) % n, (((along + 1) * n).astype(int) + offset) % n]
    image = shade(fill(c, p['color']), p.get('variation', .13) * tone + p.get('grain', .11) * figure)
    # Dark seams between pieces.
    soft = 1.5 / n
    seam = np.zeros_like(x)
    da, db = np.abs(wrap(ka) - ribbon / 2) * pitch, np.abs(wrap(kb) - ribbon / 2) * pitch
    seam = np.where(interior, np.maximum(np.where(~(on_b & ~over), edge(da, .002, soft), 0), np.where(~(on_a & over), edge(db, .002, soft), 0)), 0)
    border = np.maximum(edge(np.abs(np.abs(x) - inner), .002, soft) * (np.abs(y) < inner), edge(np.abs(np.abs(y) - inner), .002, soft))
    outer = np.maximum(edge(wrap(c.u), .002, soft), edge(wrap(c.v), .002, soft))
    image = mix(image, fill(c, p['joint_color']), np.maximum.reduce([seam, border, outer]) * .8)
    return shade(image, .012 * c.white())


def lattice(c, p):
    """Diagonal trellis carpet with a spot at each crossing."""
    count = p['count']
    image = pile(c, fill(c, p['color']), p.get('mottle', .04), p.get('speckle', .04))
    soft = 1.5 / c.n
    a, b = wrap((c.u + c.v) * count) / count, wrap((c.u - c.v) * count) / count
    line = np.maximum(edge(a * math.sqrt(.5), p['line'] / 2, soft), edge(b * math.sqrt(.5), p['line'] / 2, soft))
    spot = edge(np.hypot(a, b) * math.sqrt(.5), p['spot'], soft)
    return mix(image, fill(c, p['dark']), np.maximum(line * p.get('line_strength', .8), spot))


def damask(c, p):
    """Half-drop medallions joined by a lattice, in a looped pile."""
    image = fill(c, p['color'])
    soft = 2 / c.n
    motif = np.zeros_like(c.u)
    for cx, cy in ((0, 0), (.5, .5)):
        x, y = (c.u - cx + .5) % 1 - .5, (c.v - cy + .5) % 1 - .5
        r, theta = np.hypot(x, y), np.arctan2(y, x)
        lobe = .205 * (.78 + .22 * np.cos(4 * theta))
        ring = edge(np.abs(r - lobe), .022, soft)
        inner = edge(np.abs(r - lobe * .55), .012, soft)
        core = edge(np.abs(x) + np.abs(y), .045, soft)
        petals = edge(np.abs(r - .32), .012, soft) * (np.cos(4 * theta + np.pi) > .55)
        motif = np.maximum.reduce([motif, ring, inner, core, petals])
    link = edge(wrap(c.u + c.v), .012, soft) * (wrap(c.u - c.v) > .2) + edge(wrap(c.u - c.v), .012, soft) * (wrap(c.u + c.v) > .2)
    motif = np.maximum(motif, np.clip(link, 0, 1) * .7)
    texture = .75 + .25 * c.noise(1.0, low=30)
    image = mix(image, fill(c, p['motif']), motif * texture * p.get('strength', .85))
    return pile(c, image, p.get('mottle', .05), p.get('speckle', .04))


def keyfret(c, p):
    """Concentric diamond relief in a single-colour carpet."""
    x, y = wrap(c.u), wrap(c.v)
    distance = np.minimum(x + y, 1 - x - y) * 2
    ridge = np.cos(2 * np.pi * distance * p.get('rings', 5))
    image = shade(fill(c, p['color']), p.get('depth', .06) * np.clip(ridge * 2.2, -1, 1))
    return pile(c, image, p.get('mottle', .04), p.get('speckle', .03))


def scallop(c, p):
    """Overlapping arcs carved into a pale carpet."""
    count = p.get('count', 3)
    relief = np.zeros_like(c.u)
    for cx, cy in ((0, 0), (.5, .5)):
        x, y = (c.u * count - cx + .5) % 1 - .5, (c.v * count - cy + .5) % 1 - .5
        relief = np.maximum(relief, np.cos(2 * np.pi * np.hypot(x, y) * 3.2) * (np.hypot(x, y) < .55))
    image = shade(fill(c, p['color']), p.get('depth', .035) * np.clip(relief * 2, -1, 1))
    return pile(c, image, p.get('mottle', .03), p.get('speckle', .02))


def tartan(c, p):
    """Woven sett mirrored about its centre; warp and weft share the sequence."""
    sett = p['sett'] + p['sett'][::-1]
    total = sum(width for _, width in sett)
    edges = np.cumsum([0] + [width / total for _, width in sett])
    colors = np.array([rgb(p['colors'][name]) for name, _ in sett])

    def stripe(t):
        return colors[np.clip(np.searchsorted(edges, t % 1, side='right') - 1, 0, len(sett) - 1)]
    warp, weft = stripe(c.u), stripe(c.v)
    twill = ((c.ix + c.iy) // max(1, c.n // 256) % 2)[..., None]
    image = np.where(twill, warp * .62 + weft * .38, warp * .38 + weft * .62)
    return pile(c, image, p.get('mottle', .04), p.get('speckle', .04))


def persian(c, p):
    """All-over floral field: palmettes and rosettes on scrolling vines."""
    image = pile(c, fill(c, p['color']), .05, .04)
    soft = 2 / c.n
    salmon, cream, rust = fill(c, p['flower']), fill(c, p['light']), fill(c, p['accent'])
    for k in range(3):
        phase, amp = c.rng.random(), .05 + .03 * c.rng.random()
        for flip in (0, 1):
            s, t = (c.u, c.v) if flip else (c.v, c.u)
            curve = (k + .5) / 3 + amp * np.sin(2 * np.pi * (2 * s + phase)) + .5 * amp * np.sin(2 * np.pi * (5 * s + phase * 3))
            image = mix(image, salmon, edge(wrap(t - curve), .006, soft) * .85)
            leaf = edge(wrap(t - curve), .02, soft) * (wrap(s * 9 + phase) < .16)
            image = mix(image, cream, leaf * .7)
    count = 4
    for i in range(count):
        for j in range(count):
            cx = (i + .5 + .28 * (c.rng.random() - .5) + (j % 2) * .5) / count
            cy = (j + .5 + .28 * (c.rng.random() - .5)) / count
            big = (i + j) % 2 == 0
            radius = (.105 if big else .062) * (.9 + .2 * c.rng.random())
            x, y = (c.u - cx + .5) % 1 - .5, (c.v - cy + .5) % 1 - .5
            r, theta = np.hypot(x, y), np.arctan2(y, x) + c.rng.random() * 6.28
            petals = 8 if big else 5
            outline = radius * (.74 + .26 * np.cos(petals * theta))
            image = mix(image, salmon, edge(r - outline, 0, soft))
            image = mix(image, cream, edge(r - outline * .62, 0, soft) * (.9 if big else .6))
            image = mix(image, rust, edge(r - outline * .36, 0, soft))
            image = mix(image, fill(c, p['color']), edge(r, radius * .09, soft))
            if big:
                image = mix(image, rust, edge(np.abs(r - radius * 1.25), .004, soft) * (np.cos(petals * theta) < -.2) * .9)
    return shade(image, .03 * c.white())


def medallion(c, p):
    """Trellis with a spoked roundel at alternate crossings."""
    image = pile(c, fill(c, p['color']), .06, .04)
    soft = 1.5 / c.n
    dark = fill(c, p['dark'])
    a, b = wrap(c.u + c.v), wrap(c.u - c.v)
    image = mix(image, dark, np.maximum(edge(a * math.sqrt(.5), .007, soft), edge(b * math.sqrt(.5), .007, soft)) * .85)
    for cx, cy, scale in ((0, 0, 1), (.5, .5, 1), (.5, 0, .45), (0, .5, .45)):
        x, y = (c.u - cx + .5) % 1 - .5, (c.v - cy + .5) % 1 - .5
        r, theta = np.hypot(x, y), np.arctan2(y, x)
        radius = .12 * scale
        wheel = np.maximum.reduce([edge(np.abs(r - radius), .012 * scale + .003, soft), edge(r, radius * .28, soft),
                                   edge(np.abs(np.sin(4 * theta)) * r, .006, soft) * (r < radius)])
        image = mix(image, fill(c, p['color']), edge(r, radius, soft) * .6)
        image = mix(image, dark, wheel * .9)
    return image


def stone(c, p):
    """Veined stone; the figure runs on the diagonal."""
    n = c.n
    flow = c.noise(2.0, stretch=(.12, 1), low=1)
    fine = c.noise(1.3, stretch=(.2, 1), low=8)
    diagonal = lambda field: field[(c.iy + c.ix) % n, (c.ix - c.iy) % n]
    image = shade(fill(c, p['color']), p.get('contrast', .22) * diagonal(flow) + .10 * diagonal(fine) + .05 * c.noise(2.5, low=1, high=6))
    vein = np.clip(diagonal(c.noise(1.8, stretch=(.1, 1), low=3)) * 3 - 1.6, 0, 1)
    image = mix(image, fill(c, p['vein']), vein * .5)
    return shade(image, .02 * c.white())


PATTERNS = {f.__name__: f for f in (plain, rib, pinstripe, weave, grid, checker, octagon, plank, versailles, lattice,
                                    damask, keyfret, scallop, tartan, persian, medallion, stone)}


def render(material_id, material, size):
    canvas = Canvas(size, int(digest(material_id.encode())[:8], 16))
    return canvas.finish(PATTERNS[material['pattern']](canvas, material.get('params', {})))


def generate(root, only=None, catalog=MATERIALS, textures=TEXTURES):
    """Render every authored material and record its checksum and mean colour."""
    path = root / catalog
    data = json.loads(path.read_text(encoding='utf-8'))
    directory = root / textures
    directory.mkdir(parents=True, exist_ok=True)
    for material_id, material in data['materials'].items():
        if only and material_id not in only:
            continue
        image = render(material_id, material, data['texture_px'])
        buffer = io.BytesIO()
        # JPEG keeps the embedded previews small; chroma is not subsampled.
        image.save(buffer, 'JPEG', quality=90, subsampling=0, optimize=True)
        (directory / f'{material_id}.jpg').write_bytes(buffer.getvalue())
        material['texture'] = f'{textures}/{material_id}.jpg'
        material['sha256'] = digest(buffer.getvalue())
        material['average_color'] = hexcolor(np.asarray(image).reshape(-1, 3).mean(axis=0) / 255)
    path.write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode('utf-8'))
    return data


def contact_sheet(root, output, repeat=3, cell=384, catalog=MATERIALS):
    """Each material repeated, to check seams."""
    data = json.loads((root / catalog).read_text(encoding='utf-8'))
    from PIL import ImageDraw
    ids = sorted(data['materials'])
    columns = 6
    rows = -(-len(ids) // columns)
    sheet = Image.new('RGB', (columns * cell, rows * (cell + 26)), 'white')
    draw = ImageDraw.Draw(sheet)
    for index, material_id in enumerate(ids):
        tile = Image.open(root / data['materials'][material_id]['texture']).convert('RGB')
        step = cell // repeat
        tile = tile.resize((step, step), Image.LANCZOS)
        x, y = index % columns * cell, index // columns * (cell + 26)
        for i in range(repeat):
            for j in range(repeat):
                sheet.paste(tile, (x + i * step, y + 24 + j * step))
        size = data['materials'][material_id]['size_m']
        draw.text((x + 4, y + 6), f'{material_id}  {size[0]}x{size[1]} m', fill='black')
    sheet.save(output)


# ---------------------------------------------------------------- placement
def affine_from(function):
    """[a, b, c, d, e, f] with x' = a x + b y + c and y' = d x + e y + f."""
    o, x, y = function([0, 0]), function([1, 0]), function([0, 1])
    return [x[0] - o[0], y[0] - o[0], o[0], x[1] - o[1], y[1] - o[1], o[1]]


def affine_fit(source, target):
    """Least-squares affine from matching vertex lists."""
    source, target = np.asarray(source, float), np.asarray(target, float)
    design = np.column_stack([source, np.ones(len(source))])
    (a, b, c), residual_x = np.linalg.lstsq(design, target[:, 0], rcond=None)[:2]
    (d, e, f), residual_y = np.linalg.lstsq(design, target[:, 1], rcond=None)[:2]
    error = float(np.abs(design @ np.array([[a, d], [b, e], [c, f]]) - target).max())
    return [float(v) for v in (a, b, c, d, e, f)], error


def compose(outer, inner):
    a, b, c, d, e, f = outer
    g, h, i, j, k, l = inner
    return [a * g + b * j, a * h + b * k, a * i + b * l + c, d * g + e * j, d * h + e * k, d * i + e * l + f]


def invert(m):
    a, b, c, d, e, f = m
    det = a * e - b * d
    return [e / det, -b / det, (b * f - c * e) / det, -d / det, a / det, (c * d - a * f) / det]


def apply(m, point):
    return [m[0] * point[0] + m[1] * point[1] + m[2], m[3] * point[0] + m[4] * point[1] + m[5]]


def rotation(degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [c, -s, 0, s, c, 0]


def source_matrix(settings, width, height, bounds):
    """Pixel to image UV, following the editor's Stretch and Tile rules."""
    theta, ox, oy = settings.get('rotation_deg', 0), settings.get('offset_x_px', 0), settings.get('offset_y_px', 0)
    if settings.get('image_fit', 'tile') == 'stretch':
        x0, y0, x1, y1 = bounds
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        unrotate = compose([1, 0, cx, 0, 1, cy], compose(rotation(-theta), [1, 0, -ox - cx, 0, 1, -oy - cy]))
        return compose([1 / (x1 - x0), 0, -x0 / (x1 - x0), 0, 1 / (y1 - y0), -y0 / (y1 - y0)], unrotate), False
    scale = settings.get('tile_scale', 1)
    return compose([1 / (width * scale), 0, 0, 0, 1 / (height * scale), 0], compose(rotation(-theta), [1, 0, -ox, 0, 1, -oy])), True


def data_url(path):
    media = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}[path.suffix.lower()]
    return f'data:{media};base64,' + base64.b64encode(path.read_bytes()).decode('ascii')


def load(root):
    """Authored coverings and materials, or None when either file is absent."""
    coverings, materials = root / COVERINGS, root / MATERIALS
    if not coverings.is_file() or not materials.is_file():
        return None
    return json.loads(coverings.read_text(encoding='utf-8')), json.loads(materials.read_text(encoding='utf-8'))


def display_layers(root, floor_key, spaces, pixel_to_plan, units_per_m, clip=None, library=None, elevations=None):
    """Textured floor layers for one level of a preview.

    `spaces` maps a physical-space ID to its shapely geometry in native trace
    pixels. `pixel_to_plan` is the affine to preview plan units. The result holds
    polygons in plan units and a plan-to-UV matrix for each layer, with the
    embedded textures collected in `library`.
    """
    from shapely.affinity import affine_transform
    from shapely.geometry import box
    loaded = load(root)
    library = {} if library is None else library
    if loaded is None:
        return [], library
    coverings, catalog = loaded
    plan_to_pixel = invert(pixel_to_plan)
    shapely_matrix = [pixel_to_plan[i] for i in (0, 1, 3, 4, 2, 5)]
    traces = {}

    def current(record):
        frame = record['frame']
        if frame['trace_image'] not in traces:
            path = root / frame['trace_image']
            traces[frame['trace_image']] = digest(path.read_bytes()) if path.is_file() else None
        # A changed trace hides the covering, as in the editor.
        return traces[frame['trace_image']] in (None, frame['trace_sha256'])

    def polygons(geometry):
        from shapely.geometry import MultiPolygon, Polygon
        parts = [geometry] if isinstance(geometry, Polygon) else [g for g in getattr(geometry, 'geoms', []) if isinstance(g, (Polygon, MultiPolygon))]
        result = []
        for part in parts:
            for polygon in ([part] if isinstance(part, Polygon) else part.geoms):
                if polygon.area > .002 * units_per_m ** 2:
                    result.append({'e': [list(p) for p in polygon.exterior.coords[:-1]],
                                   'h': [[list(p) for p in ring.coords[:-1]] for ring in polygon.interiors]})
        return result

    def layer(record, region_px, bounds_px, order, label):
        asset_id = record.get('asset_id')
        if not asset_id or record.get('deleted') or not current(record) or record['space_id'] not in spaces:
            return None
        region = affine_transform(region_px, shapely_matrix)
        limit = clip.get(record['space_id']) if isinstance(clip, dict) else clip
        if limit is not None:
            region = region.intersection(limit)
        shapes = polygons(region)
        if not shapes:
            return None
        key = f"{record['floor_key']}/{record['space_id']}"
        choice = {**catalog['assets'].get(asset_id, {}), **(catalog['spaces'].get(record.get('area_id') or key, {}))}
        material_id = choice.get('material')
        asset = coverings['assets'][asset_id]
        if material_id and material_id != 'source':
            material = catalog['materials'][material_id]
            texture = root / material['texture']
            if material_id not in library:
                library[material_id] = {'url': data_url(texture), 'repeat': True, 'label': material['label'],
                                        'color': material['average_color'], 'size_m': material['size_m']}
            x0, y0, x1, y1 = region.bounds
            turn = choice.get('rotation_deg', 0)
            if material.get('orient') == 'long-axis' and 'rotation_deg' not in choice and (y1 - y0) > (x1 - x0):
                turn = 90
            width, height = material['size_m'][0] * units_per_m, material['size_m'][1] * units_per_m
            anchor = choice.get('anchor', [.5, .5])
            origin = [x0 + (x1 - x0) * anchor[0], y0 + (y1 - y0) * anchor[1]]
            matrix = compose([1 / width, 0, .5, 0, 1 / height, .5], compose(rotation(-turn), [1, 0, -origin[0], 0, 1, -origin[1]]))
            reference = material_id
        else:
            # No plan-view material yet: show the snip as the editor does.
            reference = 'source:' + asset_id
            to_uv, repeat = source_matrix(record['settings'], asset['width_px'], asset['height_px'], bounds_px)
            if reference not in library:
                library[reference] = {'url': data_url(root / asset['path']), 'repeat': repeat, 'label': 'Source image', 'color': None}
            # Image rows run downwards; texture V runs upwards.
            matrix = compose([1, 0, 0, 0, -1, 1], compose(to_uv, plan_to_pixel))
        result = {'space_id': record['space_id'], 'label': label, 'material': reference, 'polygons': shapes,
                  'matrix': [round(v, 9) for v in matrix], 'order': order, 'opacity': record['settings'].get('opacity', 1),
                  'source_asset': asset_id, 'confidence': record.get('provenance', {}).get('confidence') or 'speculative'}
        if elevations and record['space_id'] in elevations:
            result['elevation'] = elevations[record['space_id']]
        return result

    layers, ranks = [], {}
    for record in coverings['assignments'].values():
        if record['floor_key'] == floor_key and record['space_id'] in spaces:
            geometry = spaces[record['space_id']]
            item = layer(record, geometry, geometry.bounds, 0, 'Whole room covering')
            if item:
                layers.append(item)
    for record in coverings.get('areas', {}).values():
        if record['floor_key'] == floor_key and record['space_id'] in spaces:
            r = record['rect_px']
            bounds = (r['x'], r['y'], r['x'] + r['width'], r['y'] + r['height'])
            # Newer areas lie above older ones in the same room.
            rank = ranks.get(record['space_id'], 0) + 1
            item = layer(record, spaces[record['space_id']].intersection(box(*bounds)), bounds, rank, record.get('label') or 'Flooring area')
            if item:
                ranks[record['space_id']] = rank
                layers.append(item)
    return layers, library


def union(values):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    return unary_union([Polygon(p['e'], p['h']).buffer(0) for p in values])


def room_preview(root, bundle, scene, floor_key):
    """Coverings for a room or floor study, in building feet. Display data only."""
    if load(root) is None or not floor_key:
        return None
    from reconstruct_room import Adapter
    study = bundle if 'floor' in bundle else next(iter(bundle['studies'].values()))
    adapter = Adapter(study['floor'], study['building'])
    try:
        if scene.get('spaces'):
            spaces = {s['id']: union(s['source_polygons']) for s in scene['spaces']}
        else:
            # Room studies carry one boundary; read the current physical spaces for the split.
            import rooms
            floor = next(f for f in json.loads((root / 'house-plan/_spatial-reference/floors.json').read_text(encoding='utf-8'))['floors']
                         if f['key'] == floor_key)
            spaces = {s['space_id']: s['geometry'] for s in rooms.load_spaces(root, floor)[0]}
        layers, library = display_layers(root, floor_key, spaces, affine_from(adapter.plan), 1 / FT, clip=union(scene['room']))
    except (OSError, ValueError, KeyError, StopIteration) as exc:
        return {'materials': {}, 'layers': [], 'warning': f'Floor coverings not applied: {exc}'}
    result = {'materials': library, 'layers': layers, 'sources': provenance(root)}
    if any(l['space_id'] == HALL_SPACE for l in layers):
        result['hall_floor_covered'] = True
    return result


def building_preview(root, display):
    """Add coverings to every level of the building display data, in metres."""
    if load(root) is None:
        return
    library = {}
    for floor in display['floors']:
        source, target, spaces, clips, elevations = [], [], {}, {}, {}
        for space in floor.get('spaces', []):
            for a, b in zip(space['source_polygons'], space['polygons']):
                for ring_a, ring_b in [(a['e'], b['e']), *zip(a['h'], b['h'])]:
                    if len(ring_a) == len(ring_b):
                        source += ring_a
                        target += ring_b
            spaces[space['id']] = union(space['source_polygons'])
            clips[space['id']] = union(space.get('surface_polygons') or space['polygons'])
            if space.get('surface_elevation_m'):
                elevations[space['id']] = space['surface_elevation_m']
        if len(source) < 3:
            continue
        matrix, error = affine_fit(source, target)
        if error > .01:
            continue
        floor['floor_coverings'], _ = display_layers(root, floor['key'], spaces, matrix, 1, clip=clips, library=library, elevations=elevations)
        if floor.get('detail') and any(l['space_id'] == HALL_SPACE for l in floor['floor_coverings']):
            floor['detail']['hall_floor_covered'] = True
    display['floor_materials'] = library
    display['floor_covering_sources'] = provenance(root)


def exterior_preview(root, display):
    """Give exterior parts and the street their textures. Rules match a part label; the first match applies."""
    path = root / EXTERIOR
    facade = display.get('exterior_facade')
    if not facade or not path.is_file():
        return
    catalog = json.loads(path.read_text(encoding='utf-8'))
    library = {}

    def use(material_id):
        if material_id not in library:
            material = catalog['materials'][material_id]
            library[material_id] = {'url': data_url(root / material['texture']), 'size_m': material['size_m'],
                                    'label': material['label'], 'color': material['average_color']}
        return material_id

    for parts in (facade.get('floor_parts') or [], facade.get('parts') or []):
        for part in parts:
            rule = next((r for r in catalog['rules'] if part['label'].startswith(r['label'])
                         and r.get('color', part['color']) == part['color']), None)
            if rule:
                part['material'] = use(rule['material'])
    for material_id in catalog.get('street', []):
        use(material_id)
    display['exterior_materials'] = library
    display['exterior_material_sources'] = {EXTERIOR: digest(path.read_bytes())}


WALL_FINISHES = 'house-plan/_wall-finishes'


def wall_preview(root, display, width_m=1.5, max_px=512):
    """Draft wall finishes: floorN__ID__*.png matches space ID, or room group ID-NN; other names match room labels.

    Images are photo snips, so the tile width is nominal and the height keeps the aspect ratio.
    Unmatched images are skipped; the first image for a room wins.
    """
    folder = root / WALL_FINISHES
    if not folder.is_dir():
        return
    key = lambda text: ''.join(c for c in text.lower() if c.isalnum())
    library = {}
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in ('.png', '.jpg', '.jpeg', '.webp'):
            continue
        parts = path.stem.split('__')
        floor_key = parts[0] if len(parts) > 1 else None
        token = parts[1] if len(parts) > 1 else parts[0].removesuffix('_wall')
        name = key(token.split('-', 1)[1]) if floor_key and '-' in token else key(token)
        spaces = [s for f in display['floors'] if not floor_key or f['key'] == floor_key
                  for s in f.get('spaces', []) if 'wall_material' not in s]
        hits = [s for s in spaces if s['id'] == token or (s['id'].startswith(token + '-') and s['id'][len(token) + 1:].isdigit())]
        if not hits and len(name) >= 4:
            hits = [s for s in spaces if key(s.get('label') or '').startswith(name)]
        if not hits:
            continue
        image = Image.open(path).convert('RGB')
        image.thumbnail((max_px, max_px))
        buffer = io.BytesIO()
        image.save(buffer, 'JPEG', quality=80)
        library[path.stem] = {'url': 'data:image/jpeg;base64,' + base64.b64encode(buffer.getvalue()).decode('ascii'),
                              'size_m': [width_m, round(width_m * image.height / image.width, 3)]}
        for space in hits:
            space['wall_material'] = path.stem
    display['wall_materials'] = library


def provenance(root):
    """Checksums recorded with each preview build."""
    return {name: digest((root / name).read_bytes()) for name in (COVERINGS, MATERIALS) if (root / name).is_file()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--only', nargs='*', help='Material IDs to render; all when omitted')
    parser.add_argument('--sheet', type=Path, help='Write a repeat-check contact sheet to this path')
    parser.add_argument('--exterior', action='store_true', help='Render the facade and street materials instead of the floor materials')
    args = parser.parse_args()
    root = args.root.resolve()
    catalog, textures = (EXTERIOR, EXTERIOR_TEXTURES) if args.exterior else (MATERIALS, TEXTURES)
    data = generate(root, set(args.only) if args.only else None, catalog, textures)
    if args.sheet:
        contact_sheet(root, args.sheet, catalog=catalog)
    print(json.dumps({'materials': len(data['materials']), 'textures': textures}))


if __name__ == '__main__':
    main()
