"""Replay the provisional registration of the owner's labelled Cellar drawing."""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / 'house-plan/_spatial-reference/cellar-historic-reference.json'


def rebuild():
    record = json.loads(RECORD.read_text(encoding='utf-8'))
    frame = record['coordinate_frame']
    source, trace = ROOT / record['source_image'], ROOT / frame['trace_image']
    for path, expected in [(source, record['source_image_sha256']), (trace, frame['trace_sha256'])]:
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f'{path.name} changed; review registration before rebuilding')
    with Image.open(trace) as image:
        if list(image.size) != frame['dimensions_px']:
            raise ValueError('CELLAR coordinate frame dimensions changed')
    with Image.open(source) as image:
        if list(image.size) != record['source_dimensions_px']:
            raise ValueError('Unexpected source dimensions')
        # Output trace coordinates -> original source pixels; one resampling.
        coefficients = sum(record['trace_to_source_homography'], [])[:8]
        aligned = image.convert('RGB').transform(tuple(frame['dimensions_px']),
            Image.Transform.PERSPECTIVE, coefficients, Image.Resampling.BICUBIC, fillcolor='white')
    destination = ROOT / record['editor_image']
    aligned.save(destination, optimize=True)
    if hashlib.sha256(destination.read_bytes()).hexdigest() != record['editor_image_sha256']:
        raise ValueError('Rebuilt image differs from the reviewed output; inspect before use')
    print(f'Prepared {destination.relative_to(ROOT)} ({aligned.width} x {aligned.height})')


if __name__ == '__main__':
    rebuild()
