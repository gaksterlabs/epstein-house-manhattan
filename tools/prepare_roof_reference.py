"""Rebuild the roof level's pixel frame from the owner-supplied native PNG."""
import hashlib
import io
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def rebuild(root=ROOT):
    record = json.loads((root / 'house-plan/_spatial-reference/roof-editor-reference.json').read_text(encoding='utf-8'))
    source = root / record['source_image']
    if hashlib.sha256(source.read_bytes()).hexdigest() != record['source_image_sha256']:
        raise ValueError('Source image hash mismatch; review before changing the saved frame')
    with Image.open(source) as original:
        if list(original.size) != record['native_dimensions_px']:
            raise ValueError('Unexpected native image dimensions')
        image = original.convert('RGB').crop(tuple(record['native_crop_box_px'])).transpose(Image.Transpose.ROTATE_270)
    if list(image.size) != record['coordinate_frame']['dimensions_px']:
        raise ValueError('Unexpected output frame dimensions')
    output = io.BytesIO()
    image.save(output, format='PNG', optimize=True)
    if hashlib.sha256(output.getvalue()).hexdigest() != record['coordinate_frame']['sha256']:
        raise ValueError('Rebuilt frame hash differs; preserve the existing frame and review explicitly')
    destination = root / record['editor_image']
    destination.write_bytes(output.getvalue())
    print(f'Prepared {destination.relative_to(root)} ({image.width} x {image.height})')


if __name__ == '__main__':
    rebuild()
