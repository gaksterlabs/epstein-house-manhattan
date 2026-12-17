"""Draw the reconstructed 2019 Cellar plan from its authored layout record.

Outputs, both under house-plan/_base-floorplans/:
- cellar_2019_plan.png: true-scale sheet with title, legend and scale bar;
- cellar_2019_aligned.png: the same plan in the saved 1400 x 2450 Cellar
  annotation frame, for the review editor's plan-layer selector.

The layout is a reconstruction from photographs and partial drawings, not a
survey. Edit house-plan/_reconstruction/cellar-2019-layout.json and rerun.
"""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = ROOT / 'house-plan/_reconstruction/cellar-2019-layout.json'
SHEET = ROOT / 'house-plan/_base-floorplans/cellar_2019_plan.png'
ALIGNED = ROOT / 'house-plan/_base-floorplans/cellar_2019_aligned.png'

INK = (20, 28, 40)
SOFT = (110, 120, 135)
FILL = {'confirmed': (255, 255, 255), 'probable': (250, 250, 244),
        'approximate': (255, 245, 225), 'unseen': (232, 236, 242)}
ART = (170, 60, 120)
FONT_FILES = ['arial.ttf', 'DejaVuSans.ttf', 'LiberationSans-Regular.ttf']
BOLD_FILES = ['arialbd.ttf', 'DejaVuSans-Bold.ttf', 'LiberationSans-Bold.ttf']


def font(size, bold=False):
    for name in (BOLD_FILES if bold else FONT_FILES):
        try:
            return ImageFont.truetype(name, max(6, int(round(size))))
        except OSError:
            continue
    return ImageFont.load_default()


class Frame:
    """Feet-to-pixel mapping with independent axis scales."""

    def __init__(self, origin, scale):
        self.ox, self.oy = origin
        self.sx, self.sy = scale
        self.unit = (self.sx + self.sy) / 2

    def pt(self, x, y):
        return (self.ox + self.sx * x, self.oy + self.sy * y)

    def pts(self, polygon):
        return [self.pt(x, y) for x, y in polygon]


def dashed(draw, a, b, fill, width, dash, gap):
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    if length == 0:
        return
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    at = 0.0
    while at < length:
        end = min(length, at + dash)
        draw.line([(a[0] + ux * at, a[1] + uy * at), (a[0] + ux * end, a[1] + uy * end)],
                  fill=fill, width=width)
        at = end + gap


def outline(draw, frame, polygon, confidence, solid_width):
    points = frame.pts(polygon)
    for a, b in zip(points, points[1:] + points[:1]):
        if confidence in ('confirmed', 'probable'):
            draw.line([a, b], fill=INK, width=solid_width)
        else:
            dashed(draw, a, b, SOFT, max(2, solid_width // 2), frame.unit * 0.55, frame.unit * 0.4)


def centroid(polygon):
    area = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        cross = x1 * y2 - x2 * y1
        area += cross
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross
    return (cx / (3 * area), cy / (3 * area))


def bounds(polygon):
    xs, ys = [p[0] for p in polygon], [p[1] for p in polygon]
    return min(xs), min(ys), max(xs), max(ys)


def wrap(draw, text, face, width):
    lines, line = [], ''
    for word in text.split():
        trial = (line + ' ' + word).strip()
        if draw.textlength(trial, font=face) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + ([line] if line else [])


def label(draw, frame, at, width_ft, title, sub, size):
    """Centred, wrapped label; shrinks until it fits the available width."""
    width = max(frame.sx * width_ft - 26, 30)
    while True:
        head, small = font(size, True), font(size * 0.78)
        rows = [(row, head) for row in wrap(draw, title, head, width)]
        rows += [(row, small) for row in (wrap(draw, sub, small, width) if sub else [])]
        widest = max(draw.textlength(row, font=face) for row, face in rows)
        if widest <= width or size <= 7:
            break
        size -= 1
    heights = [face.size * 1.18 for _, face in rows]
    x, y = frame.pt(*at)
    y -= sum(heights) / 2
    for (row, face), height in zip(rows, heights):
        draw.text((x - draw.textlength(row, font=face) / 2, y), row, font=face,
                  fill=INK if face is head else SOFT)
        y += height


def door(draw, frame, item, wall):
    x1, y1, x2, y2 = item['at']
    a, b = frame.pt(x1, y1), frame.pt(x2, y2)
    kind = item['kind']
    if kind == 'window':
        draw.line([a, b], fill=(255, 255, 255), width=wall + 6)
        draw.line([a, b], fill=(60, 130, 200), width=max(3, wall // 2))
        return
    draw.line([a, b], fill=(255, 255, 255), width=wall + 8)
    if kind == 'opening':
        return
    colour = INK if item['confidence'] in ('confirmed', 'probable') else SOFT
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    nx, ny = -uy, ux
    leaves = [(a, length / 2), (b, length / 2)] if kind == 'double' else [(a, length)]
    for hinge, reach in leaves:
        sign = 1 if hinge is a else -1
        flip = -1 if item.get('flip') else 1
        tip = (hinge[0] + nx * flip * reach * 0.94 + ux * sign * reach * 0.34,
               hinge[1] + ny * flip * reach * 0.94 + uy * sign * reach * 0.34)
        draw.line([hinge, tip], fill=colour, width=max(2, wall // 3))
    for end in (a, b):
        draw.ellipse([end[0] - 3, end[1] - 3, end[0] + 3, end[1] + 3], fill=colour)


def fixture(draw, frame, item, size):
    x1, y1, x2, y2 = item['rect']
    a, b = frame.pt(x1, y1), frame.pt(x2, y2)
    colour = INK if item['confidence'] in ('confirmed', 'probable') else SOFT
    kind = item['kind']
    if kind == 'counter':
        draw.rectangle([a, b], fill=(226, 230, 236), outline=colour, width=2)
    else:
        draw.rectangle([a, b], fill=(244, 246, 250), outline=colour, width=3)
    if kind == 'lift':
        draw.line([a, b], fill=colour, width=2)
        draw.line([(a[0], b[1]), (b[0], a[1])], fill=colour, width=2)
    if kind == 'stair':
        wide = (x2 - x1) >= (y2 - y1)
        steps = max(4, int(round((x2 - x1 if wide else y2 - y1) / 0.95)))
        for index in range(1, steps):
            t = index / steps
            if wide:
                x = a[0] + (b[0] - a[0]) * t
                draw.line([(x, a[1]), (x, b[1])], fill=colour, width=1)
            else:
                y = a[1] + (b[1] - a[1]) * t
                draw.line([(a[0], y), (b[0], y)], fill=colour, width=1)
    face = font(size * 0.72)
    text = item['name']
    middle = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    rows = wrap(draw, text, face, max(abs(b[0] - a[0]) - 6, 34))
    y = middle[1] - len(rows) * face.size * 0.58
    for row in rows:
        w = draw.textlength(row, font=face)
        draw.rectangle([middle[0] - w / 2 - 2, y, middle[0] + w / 2 + 2, y + face.size * 1.1],
                       fill=(255, 255, 255))
        draw.text((middle[0] - w / 2, y), row, font=face, fill=INK)
        y += face.size * 1.15


def draw_plan(draw, frame, layout, text_size):
    wide, deep = layout['interior_ft']
    wall = max(4, int(round(frame.unit * 0.3)))
    shell = max(8, int(round(frame.unit * 0.75)))
    order = {'unseen': 0, 'approximate': 1, 'probable': 2, 'confirmed': 3}
    rooms = sorted(layout['rooms'], key=lambda room: order[room['confidence']])
    for room in rooms:
        draw.polygon(frame.pts(room['polygon']), fill=FILL[room['confidence']])
    for part in layout['partitions']:
        outline(draw, frame, part['polygon'], 'approximate', wall)
    for room in rooms:
        outline(draw, frame, room['polygon'], room['confidence'], wall)
    half = shell / 2
    a, b = frame.pt(0, 0), frame.pt(wide, deep)
    draw.rectangle([a[0] - half, a[1] - half, b[0] + half, b[1] + half], outline=INK, width=shell)
    for item in layout['doors']:
        on_shell = item['at'][1] in (0, deep) and item['at'][3] in (0, deep)
        door(draw, frame, item, shell if on_shell else wall)
    for item in layout['fixtures']:
        fixture(draw, frame, item, text_size)
    for art in layout['wall_art']:
        x1, y1, x2, y2 = art['at']
        inward = 0.22 if x1 <= 23 else -0.22
        draw.line([frame.pt(x1 + inward, y1), frame.pt(x2 + inward, y2)], fill=ART,
                  width=max(3, wall // 2))
    for room in layout['rooms']:
        x1, y1, x2, y2 = bounds(room['polygon'])
        at = room.get('label_at') or centroid(room['polygon'])
        codes = ' · '.join(part for part in [
            f"FBI {room['fbi']}" if room['fbi'] else '',
            f"1989: {room['despont']}" if room['despont'] else ''] if part)
        if room['id'] == 'CORRIDOR':
            continue
        label(draw, frame, at, min(x2 - x1, 14), room['name'], codes, text_size)
    for part in layout['partitions']:
        x1, y1, x2, y2 = bounds(part['polygon'])
        label(draw, frame, part.get('label_at') or centroid(part['polygon']), x2 - x1,
              part['name'], '', text_size * 0.8)


def vertical_text(image, text, face, centre, fill):
    probe = ImageDraw.Draw(image)
    width = int(probe.textlength(text, font=face)) + 8
    tile = Image.new('RGBA', (width, int(face.size * 1.4)), (255, 255, 255, 0))
    ImageDraw.Draw(tile).text((4, 0), text, font=face, fill=fill)
    tile = tile.rotate(90, expand=True)
    image.paste(tile, (int(centre[0] - tile.width / 2), int(centre[1] - tile.height / 2)), tile)


def corridor_label(image, frame, layout, size):
    vertical_text(image, 'SERVICE CORRIDOR  ·  FBI Hallway  ·  1989: 0-02', font(size, True),
                  frame.pt(25.5, 49), INK)


def render_aligned(layout):
    record = layout['trace_frame']
    image = Image.new('RGB', tuple(record['dimensions_px']), 'white')
    draw = ImageDraw.Draw(image)
    frame = Frame(record['origin_px'], record['px_per_ft'])
    draw_plan(draw, frame, layout, 17)
    corridor_label(image, frame, layout, 17)
    draw.text((66, 8), 'CELLAR · 2019 CONDITION · RECONSTRUCTED FROM PHOTOGRAPHS AND 1989-91 SECTIONS',
              font=font(17, True), fill=INK)
    draw.text((66, 30), 'Not a survey. Dashed or tinted = uncertain. North (rear areaway) at top. '
              'Street door area below the bottom wall is not drawn.', font=font(13), fill=SOFT)
    return image


def render_sheet(layout):
    scale, margin, side = 34, 110, 760
    wide, deep = layout['interior_ft']
    size = (int(wide * scale + margin * 2 + side), int(deep * scale + margin * 2 + 120))
    image = Image.new('RGB', size, 'white')
    draw = ImageDraw.Draw(image)
    frame = Frame((margin, margin + 90), (scale, scale))
    draw.text((margin, 28), layout['title'], font=font(40, True), fill=INK)
    draw.text((margin, 80), layout['status'] + '  North (rear areaway) at top; East 71st Street at bottom.',
              font=font(22), fill=SOFT)
    draw_plan(draw, frame, layout, 21)
    corridor_label(image, frame, layout, 21)
    x = margin + wide * scale + 70
    y = margin + 90
    draw.text((x, y), 'Legend', font=font(30, True), fill=INK)
    y += 54
    for key, text in layout['confidence_levels'].items():
        draw.rectangle([x, y, x + 54, y + 34], fill=FILL[key])
        if key in ('confirmed', 'probable'):
            draw.rectangle([x, y, x + 54, y + 34], outline=INK, width=5)
        else:
            for a, b in [((x, y), (x + 54, y)), ((x + 54, y), (x + 54, y + 34)),
                         ((x + 54, y + 34), (x, y + 34)), ((x, y + 34), (x, y))]:
                dashed(draw, a, b, SOFT, 3, 12, 8)
        draw.text((x + 70, y - 4), key.capitalize(), font=font(22, True), fill=INK)
        row_y = y + 24
        for row in wrap(draw, text, font(18), side - 150):
            draw.text((x + 70, row_y), row, font=font(18), fill=SOFT)
            row_y += 22
        y = row_y + 22
    draw.line([(x, y + 12), (x + 54, y + 12)], fill=ART, width=6)
    draw.text((x + 70, y - 2), 'Wall artwork (photo landmark)', font=font(20), fill=INK)
    y += 48
    draw.line([(x, y + 12), (x + 54, y + 12)], fill=(60, 130, 200), width=6)
    draw.text((x + 70, y - 2), 'Window', font=font(20), fill=INK)
    y += 70
    draw.text((x, y), 'Wall artworks', font=font(24, True), fill=INK)
    y += 38
    for art in layout['wall_art']:
        side_name = 'west wall' if art['at'][0] <= 23 else 'east wall'
        for row in wrap(draw, f"{art['name']} ({side_name}): {', '.join(art['evidence'])}",
                        font(17), side - 80):
            draw.text((x, y), row, font=font(17), fill=SOFT)
            y += 21
        y += 6
    y += 34
    draw.text((x, y), 'Basis', font=font(24, True), fill=INK)
    y += 38
    for entry in layout['basis']:
        for row in wrap(draw, '• ' + entry, font(17), side - 80):
            draw.text((x, y), row, font=font(17), fill=SOFT)
            y += 21
        y += 8
    bar_y = frame.pt(0, deep)[1] + 60
    left = frame.pt(0, 0)[0]
    for index in range(4):
        draw.rectangle([left + index * 5 * scale, bar_y, left + (index + 1) * 5 * scale, bar_y + 12],
                       fill=INK if index % 2 == 0 else 'white', outline=INK)
        draw.text((left + index * 5 * scale - 6, bar_y + 18), f'{index * 5}', font=font(18), fill=INK)
    draw.text((left + 20 * scale - 6, bar_y + 18), '20 ft', font=font(18), fill=INK)
    top = frame.pt(wide, 0)
    draw.line([(top[0] + 34, top[1] + 70), (top[0] + 34, top[1] + 6)], fill=INK, width=4)
    draw.polygon([(top[0] + 34, top[1] - 8), (top[0] + 24, top[1] + 16), (top[0] + 44, top[1] + 16)], fill=INK)
    draw.text((top[0] + 25, top[1] + 74), 'N', font=font(24, True), fill=INK)
    return image


def rebuild():
    layout = json.loads(LAYOUT.read_text(encoding='utf-8'))
    for path, image in [(SHEET, render_sheet(layout)), (ALIGNED, render_aligned(layout))]:
        image.save(path, optimize=True)
        print(f'Prepared {path.relative_to(ROOT)} ({image.width} x {image.height})')


if __name__ == '__main__':
    rebuild()
