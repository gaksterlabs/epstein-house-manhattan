"""Identify stamps from page geometry, never from filenames or page sequence."""
from __future__ import annotations

from io import BytesIO
import re

import pdfplumber
from pypdf import PdfWriter

STAMP = re.compile(r"(?<![A-Za-z0-9])EFTA[ \t]*([0-9]{8})(?![A-Za-z0-9])")
FILENAME_ID = re.compile(r"(?<![A-Za-z0-9])EFTA([0-9]{1,8})(?![A-Za-z0-9])", re.I)


class ReviewRequired(ValueError):
    """Evidence is insufficient for an automatic change."""


def filename_id(stem: str):
    matches = list(FILENAME_ID.finditer(stem))
    # Also reject an additional malformed EFTA token rather than guessing.
    if len(matches) != 1 or len(re.findall("EFTA", stem, re.I)) != 1:
        raise ReviewRequired("Filename must contain exactly one recognisable EFTA identifier.")
    return matches[0]


def corrected_name(path, stamp: str) -> str:
    match = filename_id(path.stem)
    return path.stem[:match.start()] + stamp + path.stem[match.end():] + path.suffix


def require_visible_stamp(page, stamp: str):
    """Require matching visible PDF text, rather than trust an invisible OCR layer.

    Unsupported encodings/Form-only stamps deliberately require review. Geometry
    extraction remains authoritative; this second parser only vetoes doubtful
    text evidence. Render modes 3/7 and transparent graphics states are excluded.
    """
    box = page.cropbox
    left = float(box.left) + float(box.width) * 0.60
    upper = float(box.bottom) + float(box.height) * 0.15
    mode, opacity = 0, 1.0
    stack, visible = [], []

    def operand(operator, args, cm, tm):
        nonlocal mode, opacity
        if operator == b"q":
            stack.append((mode, opacity))
        elif operator == b"Q" and stack:
            mode, opacity = stack.pop()
        elif operator == b"Tr":
            mode = int(args[0])
        elif operator == b"gs":
            resources = page.get("/Resources", {})
            if hasattr(resources, "get_object"):
                resources = resources.get_object()
            states = resources.get("/ExtGState", {})
            if hasattr(states, "get_object"):
                states = states.get_object()
            state = states.get(args[0], {})
            if hasattr(state, "get_object"):
                state = state.get_object()
            # Conservatively exclude any partly transparent/soft-masked text.
            opacity = min(float(state.get("/ca", opacity)), float(state.get("/CA", opacity)))
            if state.get("/SMask", "/None") != "/None":
                opacity = 0
        elif operator in (b"Tj", b"TJ", b"'", b'"') and mode not in (3, 7) and opacity == 1:
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            if left <= x <= float(box.right) and float(box.bottom) <= y <= upper:
                values = args[0] if operator == b"TJ" else [args[-1]]
                visible.extend(value.decode("ascii") if isinstance(value, bytes) else str(value)
                               for value in values if isinstance(value, (bytes, str)))

    page.extract_text(visitor_operand_before=operand)
    matches = STAMP.findall("".join(visible))
    if matches != [stamp[4:]]:
        raise ReviewRequired("Stamp could not be confirmed as visible text; invisible OCR, "
                             "transparency or unsupported text encoding needs review.")


def read_stamp(page) -> str:
    """Read one complete stamp in the lower-right of the visible page.

    pdfplumber coordinates already incorporate MediaBox origins. Intersect with
    CropBox so a hidden off-page stamp cannot authorise a rename.
    """
    mx0, mt, mx1, mb = page.bbox
    cx0, ct, cx1, cb = page.cropbox or page.bbox
    x0, top, x1, bottom = max(mx0, cx0), max(mt, ct), min(mx1, cx1), min(mb, cb)
    if x1 <= x0 or bottom <= top:
        raise ReviewRequired("Invalid visible page bounds.")
    left = x0 + (x1 - x0) * 0.60
    upper = top + (bottom - top) * 0.85
    # within_bbox requires entire glyphs inside the region (crop clips glyphs).
    region = page.within_bbox((left, upper, x1, bottom))
    text = region.extract_text(x_tolerance=2, y_tolerance=3) or ""
    matches = list(STAMP.finditer(text))
    if len(matches) != 1 or len(re.findall("EFTA", text, re.I)) != 1:
        raise ReviewRequired("Expected one clear EFTA + eight-digit stamp in the lower-right; "
                             "missing, ambiguous or image-only text needs review.")
    return "EFTA" + matches[0][1]


def stamp_for_page(plumber_page, original_page) -> str:
    if not original_page.rotation:
        stamp = read_stamp(plumber_page)
        require_visible_stamp(original_page, stamp)
        return stamp
    # Remove only the viewer rotation in an in-memory analysis copy. The stored
    # content's lower-right stamp can then be read normally. Outputs retain the
    # original page's rotation and content streams.
    writer = PdfWriter()
    copy = writer.add_page(original_page)
    copy.rotation = 0
    data = BytesIO()
    writer.write(data)
    data.seek(0)
    with pdfplumber.open(data) as doc:
        stamp = read_stamp(doc.pages[0])
        require_visible_stamp(copy, stamp)
        return stamp
