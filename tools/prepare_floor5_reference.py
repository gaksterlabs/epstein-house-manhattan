"""Rebuild F5's aligned editor background from the supplied JPEG."""
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / 'house-plan/_spatial-reference/floor5-editor-reference.json'


def rebuild():
    record = json.loads(RECORD.read_text(encoding='utf-8'))
    source = ROOT / record['source_image']
    if hashlib.sha256(source.read_bytes()).hexdigest() != record['source_image_sha256']:
        raise ValueError('F5 reference image changed; review registration before rebuilding')
    frame = record['coordinate_frame']
    trace = ROOT / frame['trace_image']
    if hashlib.sha256(trace.read_bytes()).hexdigest() != frame['trace_sha256']:
        raise ValueError('F5 coordinate frame changed; review registration before rebuilding')
    with Image.open(trace) as trace_image:
        if list(trace_image.size) != frame['dimensions_px']:
            raise ValueError('F5 coordinate frame dimensions changed')
    with Image.open(source) as source_image:
        if list(source_image.size) != record['source_dimensions_px']:
            raise ValueError('Unexpected F5 reference image dimensions')
        bitmap = source_image.convert('RGB')
    # Pillow maps output trace pixels back to the source JPEG.
    coefficients = sum(record['trace_to_source_homography'], [])[:8]
    aligned = bitmap.transform(tuple(frame['dimensions_px']),
        Image.Transform.PERSPECTIVE, coefficients, Image.Resampling.BICUBIC, fillcolor='white')
    destination = ROOT / record['editor_image']
    aligned.save(destination, optimize=True)
    print(f'Prepared {destination.relative_to(ROOT)} ({aligned.width} x {aligned.height})')


if __name__ == '__main__':
    rebuild()
