"""Deterministic, source-only perspective study; run with the project venv."""
from pathlib import Path
import json
import shutil
import hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
SOURCES = [
    Path(r'C:\Users\matth\AppData\Local\Temp\codex-file-preview-vUY5Ne\image(7).webp'),
    Path(r'C:\Users\matth\AppData\Local\Temp\codex-file-preview-8kDM04\image(6).webp'),
]
for src, name in zip(SOURCES, ['source-room.webp', 'source-closeup.webp']):
    dest = ROOT / name
    if not dest.exists():
        shutil.copyfile(src, dest)
room = Image.open(ROOT / 'source-room.webp').convert('RGB')
close = Image.open(ROOT / 'source-closeup.webp').convert('RGB')

def registration():
    a = room.convert('L')
    ref = np.asarray(close.convert('L').resize((30, 150)), dtype=float)
    best = []
    for x in range(363, 367):
        for y in range(27, 36):
            for w in range(53, 58):
                for h in range(390, 407):
                    v = np.asarray(a.crop((x, y, x+w, y+h)).resize((30, 150)), dtype=float)
                    best.append((float(np.mean((v-ref)**2)), x, y, w, h))
    return sorted(best)[:5]

def point(xy):
    return np.array([*xy, 1.0])

def line(a, b):
    return np.cross(point(a), point(b))

def norm(v):
    return v / np.linalg.norm(v)

def project(h, xy):
    q = h @ point(xy)
    return q[:2] / q[2]

def checker(size):
    y, x = np.indices((size[1], size[0]))
    a = np.where((x//18 + y//18) % 2, 210, 230).astype('uint8')
    return Image.fromarray(np.repeat(a[:, :, None], 3, axis=2))

def main():
    # Manually read image-plane controls, in room-photo pixels, TL/TR/BR/BL.
    quad = [(363, 0), (423, 0), (415, 423), (359, 450)]
    # The horizontal direction uses the visible picture base and a lower wall
    # moulding, assumed parallel and coplanar with the picture.
    trim = [(357, 529), (420, 484)]
    vh = np.cross(line(quad[3], quad[2]), line(*trim)); vh /= vh[2]
    vv = np.cross(line(quad[0], quad[3]), line(quad[1], quad[2])); vv /= vv[2]
    cx, cy = room.width / 2, room.height / 2
    f2 = -np.dot(vh[:2] - [cx, cy], vv[:2] - [cx, cy])
    assert f2 > 0
    f = np.sqrt(f2)
    k = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]])
    ki = np.linalg.inv(k)
    dh, dv = norm(ki @ vh), norm(ki @ vv)
    normal = norm(np.cross(dh, dv))
    h = np.stack([dh, dv, normal]) @ ki
    # Ensure image-right and image-down remain positive.
    if project(h, quad[2])[0] < project(h, quad[3])[0]: h[0] *= -1
    if project(h, quad[3])[1] < project(h, quad[0])[1]: h[1] *= -1
    mapped = np.array([project(h, q) for q in quad])
    lo, hi = mapped.min(axis=0), mapped.max(axis=0)
    scale = 1000 / (hi[1]-lo[1])
    s = np.array([[scale, 0, -scale*lo[0]], [0, scale, -scale*lo[1]], [0, 0, 1]])
    h = s @ h
    size = tuple(np.ceil((hi-lo)*scale).astype(int) + 1)
    inv = np.linalg.inv(h); inv /= inv[2, 2]
    coeff = tuple(inv.flatten()[:8])
    mask = Image.new('L', room.size)
    ImageDraw.Draw(mask).polygon(quad, fill=255)
    src = room.convert('RGBA'); src.putalpha(mask)
    # Resampling is the only pixel operation; never infer or repaint content.
    for name, filt in [('rectified-nearest.png', Image.Resampling.NEAREST),
                       ('rectified-smooth.png', Image.Resampling.BICUBIC)]:
        out = src.transform(size, Image.Transform.PERSPECTIVE, coeff, filt)
        out.save(ROOT/name)
    preview = checker(size)
    smooth = Image.open(ROOT/'rectified-smooth.png')
    preview.paste(smooth, (0, 0), smooth)
    preview.save(ROOT/'rectified-preview.png')
    # Validate projective constraints and source-pixel preservation.
    p = np.array([project(h, q) for q in quad])
    assert abs(p[2,1]-p[3,1]) < 1e-7
    assert abs(p[0,0]-p[3,0]) < 1e-7
    assert abs(p[1,0]-p[2,0]) < 1e-7
    assert abs(np.dot(dh, dv)) < 1e-10
    near = np.array(Image.open(ROOT/'rectified-nearest.png'))
    source_colors = set(map(tuple, np.array(room).reshape(-1, 3)))
    output_colors = set(map(tuple, near[near[:,:,3] == 255, :3]))
    assert output_colors <= source_colors
    source_array = np.array(room)
    mapped_pixel_checks = 0
    for yy in range(11, size[1]-11, 29):
        for xx in range(11, size[0]-11, 13):
            q = inv @ np.array([xx+.5, yy+.5, 1.])
            sx, sy = np.floor(q[:2]/q[2]).astype(int)
            if near[yy,xx,3] == 255 and 0 <= sx < room.width and 0 <= sy < room.height:
                assert np.array_equal(near[yy,xx,:3], source_array[sy,sx])
                mapped_pixel_checks += 1
    annotated = room.copy(); d = ImageDraw.Draw(annotated)
    d.line(quad+[quad[0]], fill='#00ffcc', width=2)
    d.line(trim, fill='#ffff00', width=3)
    for label, xy in zip(['A: photo cut', 'B: photo cut', 'C', 'D'], quad):
        d.ellipse((xy[0]-3,xy[1]-3,xy[0]+3,xy[1]+3), fill='#00ffcc')
        d.text((xy[0]+5, max(3,xy[1]-14)), label, fill='white', stroke_width=1, stroke_fill='black')
    annotated.save(ROOT/'geometry-controls.png')
    fontpath = Path(r'C:\Windows\Fonts\arial.ttf')
    font = ImageFont.truetype(str(fontpath), 19)
    small = ImageFont.truetype(str(fontpath), 15)
    panels = []
    for factor, title in [(0.75,'Narrower: width x 0.75'),(1,'Nominal geometry estimate'),(1.25,'Wider: width x 1.25')]:
        height=720; width=round(preview.width * height / preview.height * factor)
        panels.append((preview.resize((width,height),Image.Resampling.BICUBIC),title))
    width=sum(max(p.width, 260) for p,t in panels)+80
    sheet=Image.new('RGB',(width,855),'#f5f4f0'); d=ImageDraw.Draw(sheet)
    d.text((20,16),'Wall picture: source-only perspective estimates',font=font,fill='#202020')
    d.text((20,44),'Checkerboard = outside the photograph. Width variants illustrate uncertainty, not statistical bounds.',font=small,fill='#333333')
    x=20
    for panel,title in panels:
        cell=max(panel.width,260)
        d.text((x,78),title,font=small,fill='#202020')
        sheet.paste(panel,(x+(cell-panel.width)//2,107))
        x+=cell+20
    d.text((20,833),'No generated detail, retouching, sharpening, colour correction or missing-area fill.',font=small,fill='#333333')
    sheet.save(ROOT/'comparison.png')
    registration_result=registration()
    metadata={
        'source_sha256': {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'source-room.webp',ROOT/'source-closeup.webp']},
        'room_size':room.size, 'closeup_size':close.size,
        'quad_tl_tr_br_bl':quad, 'lower_moulding_segment':trim,
        'horizontal_vanishing_point':vh.tolist(),'vertical_vanishing_point':vv.tolist(),
        'assumed_principal_point':[cx,cy], 'conditional_focal_length_pixels':float(f),
        'room_to_output_homography':h.tolist(),'output_size':list(map(int,size)),
        'closeup_registration_candidates_mse_x_y_width_height':registration_result,
        'checks':['base horizontal','sides vertical','camera directions orthogonal','nearest output colours are exact source colours'],
        'exact_inverse_mapped_nearest_pixel_checks':mapped_pixel_checks,
        'assumptions':['flat rectangular picture','picture vertical','lower moulding parallel to picture base','square camera pixels','zero skew','principal point at photo centre','no lens distortion correction'],
        'limitations':['Top boundary is outside photograph; top two controls are cut-line intersections, not actual corners.','Vanishing points extrapolate short blurry edges; proportions are unstable.','Width factors 0.75 and 1.25 are illustrative, not confidence limits.','Closeup is consistent with a crop of the same view and supplies no independent camera geometry.','No recovery of obscured, blurred or reflected detail.'],
    }
    (ROOT/'geometry.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    print(json.dumps(metadata,indent=2))

if __name__ == '__main__':
    main()
