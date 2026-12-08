"""Rebuild the seventh floor's native pixel frame from its local source PDF."""
import hashlib
import io
import json
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def rebuild(root=ROOT):
    record = json.loads((root / 'house-plan/_spatial-reference/floor7-editor-reference.json').read_text(encoding='utf-8'))
    source = root / record['source_pdf']
    if hashlib.sha256(source.read_bytes()).hexdigest() != record['source_pdf_sha256']:
        raise ValueError('Source PDF hash mismatch; review before changing the saved frame')
    image = PdfReader(source).pages[record['source_page'] - 1].images[record['embedded_image_index']].image.convert('RGB')
    if list(image.size) != record['native_dimensions_px']:
        raise ValueError('Unexpected native image dimensions')
    # Exact crop and quarter-turn: no resampling, perspective warp or upscaling.
    image = image.crop(tuple(record['native_crop_box_px'])).transpose(Image.Transpose.ROTATE_270)
    if list(image.size) != record['coordinate_frame']['dimensions_px']:
        raise ValueError('Unexpected output frame dimensions')
    destination = root / record['editor_image']
    output = io.BytesIO()
    image.save(output, format='PNG', optimize=True)
    if hashlib.sha256(output.getvalue()).hexdigest() != record['coordinate_frame']['sha256']:
        raise ValueError('Rebuilt frame hash differs; preserve the existing frame and review explicitly')
    destination.write_bytes(output.getvalue())
    print(f'Prepared {destination.relative_to(root)} ({image.width} x {image.height})')


if __name__ == '__main__':
    rebuild()
