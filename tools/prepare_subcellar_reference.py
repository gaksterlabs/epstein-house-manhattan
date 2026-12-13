"""Rebuild the Subcellar frame and aligned piping comparison from local PDFs."""
import hashlib
import io
import json
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def native_image(root, record):
    source = root / record['source_pdf']
    if hashlib.sha256(source.read_bytes()).hexdigest() != record['source_pdf_sha256']:
        raise ValueError('Source PDF hash mismatch; review before changing the saved frame')
    image = PdfReader(source).pages[record['page_number'] - 1].images[record['embedded_image_index']].image.convert('RGB')
    if list(image.size) != record['embedded_dimensions_px']:
        raise ValueError('Unexpected native image dimensions')
    return image


def png_bytes(image):
    output = io.BytesIO()
    image.save(output, format='PNG', optimize=True)
    return output.getvalue()


def rebuild(root=ROOT):
    folder = root / 'house-plan/_spatial-reference'
    record = json.loads((folder / 'subcellar-editor-reference.json').read_text(encoding='utf-8'))
    piping = json.loads((folder / 'subcellar-piping-reference.json').read_text(encoding='utf-8'))
    # The new frame retains source orientation; an exact crop needs no resampling.
    base = native_image(root, record).crop(tuple(record['native_crop_box_px']))
    frame = record['coordinate_frame']
    if list(base.size) != frame['dimensions_px']:
        raise ValueError('Unexpected output frame dimensions')
    source = native_image(root, piping)
    coefficients = sum(piping['trace_to_upright_homography'], [])[:8]
    aligned = source.transform(base.size, Image.Transform.PERSPECTIVE,
                               coefficients, Image.Resampling.BICUBIC, fillcolor='white')
    outputs = [
        (record['editor_image'], png_bytes(base), frame['sha256']),
        (piping['editor_image'], png_bytes(aligned), piping['editor_image_sha256']),
        (piping['source_image'], png_bytes(source), piping['source_image_sha256']),
    ]
    # Check every result before touching the immutable frame or any comparison.
    for name, data, expected in outputs:
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f'Rebuilt image hash differs; preserve the saved frame: {name}')
    destination = root / record['editor_image']
    if destination.exists() and hashlib.sha256(destination.read_bytes()).hexdigest() != frame['sha256']:
        raise ValueError('Existing annotation frame changed; preserve it and review explicitly')
    for name, data, _ in outputs:
        (root / name).write_bytes(data)
        print(f'Prepared {name}')


if __name__ == '__main__':
    rebuild()
