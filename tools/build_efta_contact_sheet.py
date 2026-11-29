"""Build a labelled PDF from catalogue images, without downloads or source edits."""
from __future__ import annotations

import argparse
from io import BytesIO
import json
import math
from pathlib import Path

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from asset_pipeline import AssetError, safe_path

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = landscape(A4)
MARGIN, GAP = 34, 13
INK = colors.HexColor('#182d43')
MUTED = colors.HexColor('#526476')
ACCENT = colors.HexColor('#237b9c')
LINE = colors.HexColor('#d5dfe6')


def caption_lines(text, width, size=8):
    """Wrap even filenames without spaces, preserving all characters."""
    lines = []
    while text:
        end = len(text)
        while end > 1 and stringWidth(text[:end], 'Helvetica', size) > width:
            end -= 1
        if end < len(text):
            split = text.rfind('-', 0, end)
            if split > end // 2:
                end = split + 1
        lines.append(text[:end])
        text = text[end:]
    return lines


def thumbnail(path):
    with Image.open(path) as source:
        image = source.convert('RGBA')
        image.thumbnail((580, 370), Image.Resampling.LANCZOS)
        rgb = Image.new('RGB', image.size, 'white')
        rgb.paste(image, mask=image.getchannel('A'))
        data = BytesIO()
        rgb.save(data, 'JPEG', quality=76, optimize=True)
    data.seek(0)
    return ImageReader(data), rgb.size


def footer(pdf, number, total, snapshot):
    pdf.setStrokeColor(LINE)
    pdf.line(MARGIN, 31, WIDTH - MARGIN, 31)
    pdf.setFillColor(MUTED)
    pdf.setFont('Helvetica', 7.5)
    pdf.drawString(MARGIN, 18, f'EFTA catalogue | Snapshot {snapshot} | Filenames follow the stored collection')
    pdf.drawRightString(WIDTH - MARGIN, 18, f'{number} / {total}')


def heading(pdf, title, subtitle):
    pdf.setFillColor(ACCENT)
    pdf.rect(0, HEIGHT - 7, WIDTH, 7, fill=1, stroke=0)
    pdf.setFont('Helvetica', 8)
    pdf.drawString(MARGIN, HEIGHT - 27, '9 EAST 71ST STREET / VISUAL CATALOGUE')
    pdf.setFillColor(INK)
    pdf.setFont('Helvetica-Bold', 22)
    pdf.drawString(MARGIN, HEIGHT - 53, title)
    pdf.setFillColor(MUTED)
    pdf.setFont('Helvetica', 9)
    pdf.drawString(MARGIN, HEIGHT - 70, subtitle)


def build(catalog_path, root, output, allow_missing=False):
    catalog = json.loads(Path(catalog_path).read_text(encoding='utf-8'))
    if catalog.get('schema_version') != 1:
        raise ValueError('Expected catalogue schema_version 1')
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError(f'Preserved existing output; choose a new --output path: {output}')
    groups, pdf_entries, missing = [], [], []
    seen = set()
    for folder, filenames in catalog['folders'].items():
        entries = []
        for name in filenames:
            if Path(name).name != name or '/' in name or '\\' in name:
                raise ValueError(f'Expected a filename, not a path: {name}')
            relative = f'{folder}/{name}'
            path = safe_path(root, relative)
            if relative in seen:
                raise ValueError(f'Duplicate catalogue path: {relative}')
            seen.add(relative)
            if path == output:
                raise ValueError('Output must not replace a catalogue source')
            if name.lower().endswith('.png'):
                entries.append((name, path))
                if not path.is_file():
                    missing.append(relative)
            elif name.lower().endswith('.pdf'):
                pdf_entries.append(relative)
        if entries:
            groups.append((folder, entries))
    if not groups:
        raise ValueError('Catalogue contains no PNG images')
    if missing and not allow_missing:
        raise FileNotFoundError(f'{len(missing)} catalogue images are missing; first: {missing[0]}. '
                                'Fetch the images first or use --allow-missing for labelled placeholders.')
    images = sum(len(entries) for _, entries in groups)
    index_pages = math.ceil(len(groups) / 84)
    sheet_pages = sum(math.ceil(len(entries) / 12) for _, entries in groups)
    total = 1 + index_pages + sheet_pages
    snapshot = catalog.get('snapshot_date', 'unspecified')
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=(WIDTH, HEIGHT), pageCompression=1)
    pdf.setTitle('EFTA image contact sheets - 9 East 71st Street')
    pdf.setAuthor('epstein-house-manhattan')
    pdf.setSubject('Folder and filename reference for assets/efta-catalog.json')
    heading(pdf, 'EFTA image contact sheets', 'A folder-by-folder companion to the EFTA file catalogue')
    metrics = [(f'{images:,}', 'catalogued images'), (str(len(groups)), 'image folders'),
               (str(sheet_pages), 'contact-sheet pages')]
    for i, (value, label) in enumerate(metrics):
        x = MARGIN + i * 145
        pdf.setFillColor(colors.HexColor('#eff4f7'))
        pdf.roundRect(x, HEIGHT - 170, 132, 66, 5, fill=1, stroke=0)
        pdf.setFillColor(INK)
        pdf.setFont('Helvetica-Bold', 26)
        pdf.drawString(x + 12, HEIGHT - 135, value)
        pdf.setFillColor(MUTED)
        pdf.setFont('Helvetica', 9)
        pdf.drawString(x + 12, HEIGHT - 153, label)
    notes = [
        'Use the linked folder index or PDF bookmarks to find a location.',
        'Each caption preserves the complete catalogue filename.',
        'Thumbnails preserve the stored orientation and aspect ratio.',
        'PNG images are shown once each, including raw/edited variants.',
        'Folder labels record the existing organisation of the collection.',
        'The full reference collection extends beyond current acquisition.',
        f'{images - len(missing):,} images available; {len(missing):,} missing placeholders.',
    ]
    pdf.setFillColor(INK)
    pdf.setFont('Helvetica-Bold', 12)
    pdf.drawString(MARGIN, HEIGHT - 209, 'How to use this reference')
    pdf.setFont('Helvetica', 10)
    for i, line in enumerate(notes):
        pdf.drawString(MARGIN, HEIGHT - 234 - i * 21, line)
    pdf.setFillColor(MUTED)
    pdf.setFont('Helvetica', 8)
    pdf.drawString(MARGIN, 77, 'Source: assets/efta-catalog.json. Thumbnails are navigation references, not full-resolution reproductions.')
    pdf.setFillColor(INK)
    pdf.setFont('Helvetica-Bold', 11)
    pdf.drawString(505, HEIGHT - 113, f'PDF entries ({len(pdf_entries)}; not thumbnailed)')
    pdf.setFont('Helvetica', 8)
    for i, relative in enumerate(pdf_entries):
        pdf.drawString(505, HEIGHT - 137 - i * 17, relative)
    footer(pdf, 1, total, snapshot)
    pdf.showPage()
    page_numbers, next_page = [], 2 + index_pages
    for _, entries in groups:
        page_numbers.append(next_page)
        next_page += math.ceil(len(entries) / 12)
    for index in range(index_pages):
        heading(pdf, 'Folder index', 'Click a folder to open its first sheet. Columns show image count and starting page.')
        subset = groups[index * 84:(index + 1) * 84]
        for i, (folder, entries) in enumerate(subset):
            column, row = divmod(i, 42)
            x = MARGIN + column * 399
            y = HEIGHT - 105 - row * 10.5
            pdf.setFillColor(INK)
            pdf.setFont('Helvetica', 8)
            pdf.drawString(x, y, folder + '/')
            pdf.setFillColor(MUTED)
            pdf.drawRightString(x + 310, y, str(len(entries)))
            pdf.drawRightString(x + 370, y, str(page_numbers[index * 84 + i]))
            pdf.linkRect('', f'folder_{index * 84 + i}', (x, y - 2, x + 375, y + 9), relative=0, thickness=0)
        footer(pdf, 2 + index, total, snapshot)
        pdf.showPage()
    card_width = (WIDTH - 2 * MARGIN - 3 * GAP) / 4
    card_height = (HEIGHT - 131 - 2 * GAP) / 3
    current_page = 2 + index_pages
    for group_index, (folder, entries) in enumerate(groups):
        for start in range(0, len(entries), 12):
            if start == 0:
                pdf.bookmarkPage(f'folder_{group_index}')
                pdf.addOutlineEntry(folder + '/', f'folder_{group_index}', level=0)
            heading(pdf, folder + '/', f'Images {start + 1}-{min(start + 12, len(entries))} of {len(entries)} | Exact filenames below each image')
            for slot, (name, path) in enumerate(entries[start:start + 12]):
                row, column = divmod(slot, 4)
                x = MARGIN + column * (card_width + GAP)
                y = HEIGHT - 90 - (row + 1) * card_height - row * GAP
                pdf.setStrokeColor(LINE)
                pdf.setFillColor(colors.white)
                pdf.roundRect(x, y, card_width, card_height, 3, fill=1, stroke=1)
                image_width, image_height = card_width - 14, card_height - 38
                if path.is_file():
                    reader, (w, h) = thumbnail(path)
                    scale = min(image_width / w, image_height / h)
                    pdf.drawImage(reader, x + (card_width - w * scale) / 2,
                                  y + 31 + (image_height - h * scale) / 2,
                                  width=w * scale, height=h * scale)
                else:
                    pdf.setFillColor(MUTED)
                    pdf.setFont('Helvetica', 11)
                    pdf.drawCentredString(x + card_width / 2, y + card_height / 2, 'Not fetched')
                pdf.setFillColor(INK)
                pdf.setFont('Helvetica', 8)
                lines = caption_lines(name, card_width - 16)
                if len(lines) > 2:
                    raise ValueError(f'Filename exceeds the two-line caption area: {name}')
                for line_index, line in enumerate(lines):
                    pdf.drawString(x + 8, y + 19 - line_index * 10, line)
            footer(pdf, current_page, total, snapshot)
            pdf.showPage()
            current_page += 1
    pdf.save()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('xb') as stream:
        stream.write(buffer.getvalue())
    return {'output': str(output), 'images': images, 'missing': len(missing),
            'folders': len(groups), 'pages': total, 'size_bytes': output.stat().st_size}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT, help='Root containing fetched catalogue images')
    parser.add_argument('--catalog', type=Path, default=ROOT / 'assets/efta-catalog.json')
    parser.add_argument('--output', type=Path, default=ROOT / 'output/pdf/efta-contact-sheet.pdf')
    parser.add_argument('--allow-missing', action='store_true', help='Show explicit placeholders for missing PNGs')
    args = parser.parse_args(argv)
    try:
        print(json.dumps(build(args.catalog, args.root, args.output, args.allow_missing)))
        return 0
    except (AssetError, OSError, ValueError) as exc:
        parser.exit(1, str(exc) + '\n')


if __name__ == '__main__':
    main()
