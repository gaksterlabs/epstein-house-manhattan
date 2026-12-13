"""Rebuild F1's aligned editor background from the owner's supplied PDF.

Install requirements-contact-sheet.txt in the room environment first. The PDF
remains local; the PNG and its registration record are versioned rebuild inputs.
"""
import hashlib
import json
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / 'house-plan/_spatial-reference/floor1-editor-reference.json'


def rebuild():
    record = json.loads(RECORD.read_text(encoding='utf-8'))
    source = ROOT / record['source_pdf']
    if hashlib.sha256(source.read_bytes()).hexdigest() != record['source_pdf_sha256']:
        raise ValueError('F1 reference PDF changed; review registration before rebuilding')
    trace = ROOT / record['coordinate_frame']['trace_image']
    if hashlib.sha256(trace.read_bytes()).hexdigest() != record['coordinate_frame']['trace_sha256']:
        raise ValueError('F1 coordinate frame changed; review registration before rebuilding')
    with Image.open(trace) as frame:
        if list(frame.size) != record['coordinate_frame']['dimensions_px']:
            raise ValueError('F1 coordinate frame dimensions changed')
    page = PdfReader(source).pages[record['page_number'] - 1]
    bitmap = page.images[record['embedded_image_index']].image.convert('RGB')
    if list(bitmap.size) != record['embedded_dimensions_px']:
        raise ValueError('Unexpected embedded image dimensions')
    angle = record['rotation_clockwise_deg']
    rotations = {0: None, 90: Image.Transpose.ROTATE_270,
                 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}
    if angle not in rotations:
        raise ValueError('Rotation must be 0, 90, 180 or 270 clockwise')
    upright = bitmap.transpose(rotations[angle]) if angle else bitmap
    # Pillow maps output pixels back to the upright input; no intermediate resize.
    coefficients = sum(record['trace_to_upright_homography'], [])[:8]
    aligned = upright.transform(tuple(record['coordinate_frame']['dimensions_px']),
        Image.Transform.PERSPECTIVE, coefficients, Image.Resampling.BICUBIC, fillcolor='white')
    destination = ROOT / record['editor_image']
    aligned.save(destination, optimize=True)
    print(f'Prepared {destination.relative_to(ROOT)} ({aligned.width} x {aligned.height})')


if __name__ == '__main__':
    rebuild()
