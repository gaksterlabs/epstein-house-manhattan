"""Maintainer command: rebuild ONLY the seven visually reviewed architectural sheets.

Writes a new manifest, never overwrites an existing manifest. Review the diff before
replacing the version-controlled file. pdfimages output is independently pinned.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from asset_pipeline import LocalArchiveProvider, sha256

FOLDERS = ['house-plan/' + name for name in ['Cellar', '1st', '2nd', '3rd', '4th', '5th', '6th']]


def image_record(path, target):
    from PIL import Image
    with Image.open(path) as im:
        return {'target': target, 'sha256': sha256(path), 'size_bytes': path.stat().st_size,
                'dimensions': list(im.size), 'rgb_sha256': hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()}


def build(root, archive, pdfimages):
    from PIL import Image, __version__
    docs = []
    local = LocalArchiveProvider([archive])
    for i, folder in enumerate(FOLDERS):
        ident = f'EFTA{771 + i:08d}'
        pdf = root / folder / (ident + '.pdf')
        doc = {'id': ident, 'dataset': 1, 'filename': pdf.name,
               'official_url': f'https://www.justice.gov/epstein/files/DataSet%201/{pdf.name}',
               'target': f'{folder}/{pdf.name}', 'sha256': sha256(pdf), 'size_bytes': pdf.stat().st_size,
               'pages': [1], 'review_status': 'architectural_reviewed', 'publication_status': 'availability_unverified',
               'official_availability': 'manual_verified_download_pending',
               'description': f'{"Basement" if i == 0 else str(i) + " floor"} architectural floor-plan photograph',
               'usage': 'File-index plan/source/PDF previews; source for preserved manual tracing. Not a model texture.',
               'provenance_notes': ['Visually reviewed architectural sheet on 2026-11-29.',
                                    'Local PDF and recursively discovered archive PDF have identical SHA-256.',
                                    'Official URL pattern verified against DOJ listing; individual availability requires a live verified session.',
                                    'Public access does not grant redistribution rights. No legal licence determination made.']}
        found = local.get(doc)
        doc['archive_relative_path'] = found.relative_to(archive).as_posix()
        with tempfile.TemporaryDirectory(prefix='manifest-images-') as directory:
            prefix = Path(directory) / ident
            listing = subprocess.run([pdfimages, '-list', str(pdf)], check=True, capture_output=True, text=True).stdout
            doc['pdfimages_list'] = listing.splitlines()[2:]
            subprocess.run([pdfimages, '-f', '1', '-l', '1', '-all', '-png', str(pdf), str(prefix)], check=True, capture_output=True)
            extracted = Path(str(prefix) + '-000.png')
            target = f'{folder}/{ident}.png'
            item = image_record(extracted, target)
            item.update({'page': 1, 'index': 0, 'extension': 'png', 'embedded_identifier': 'page=1,image=0,object=8:0',
                         'mask_handling': 'No mask reported for this image; pdfimages mask slots are separate selectors.'})
            if extracted.read_bytes() != (root / target).read_bytes():
                raise ValueError(f'{ident}: existing extraction is not byte-identical')
            doc['images'] = [item]
            generated = Path(directory) / 'rotated.png'
            angle = 0 if i == 1 else 270
            with Image.open(extracted) as im:
                im.convert('RGB').rotate(angle, expand=True).save(generated, format='PNG', compress_level=6)
            target = f'{folder}/{ident}-000.png'
            transformed = image_record(generated, target)
            old = image_record(root / target, target)
            if transformed['rgb_sha256'] != old['rgb_sha256'] or transformed['dimensions'] != old['dimensions']:
                raise ValueError(f'{ident}: existing rotated image has unproven edits')
            transformed.update({'source': item['target'], 'operation': 'rotate_rgb_png', 'degrees_ccw': angle,
                                'encoding': {'format': 'PNG', 'mode': 'RGB', 'compress_level': 6, 'pillow_version': __version__},
                                'accepted_legacy_sha256': [old['sha256']], 'legacy_size_bytes': old['size_bytes'],
                                'note': 'Lossless RGB equality proven. Legacy PNG contains variable timestamp/palette metadata; preserve existing bytes.'})
            doc['transforms'] = [transformed]
            doc['derived_texture_paths'] = []
        docs.append(doc)
    retained = []
    for p in sorted(root.rglob('*')):
        rel = p.relative_to(root)
        if not p.is_file() or any(x in {'.venv', '.asset-work', '.asset-cache', '__pycache__', '.git'} for x in rel.parts):
            continue
        if (p.suffix.lower() in {'.svg', '.jpg', '.glb', '.dae', '.vsdx', '.vssx', '.docx'}
                and rel.parts[0] != 'docs') or rel.as_posix() == 'house-plan/9E71_all_floors_geometry.json':
            retained.append({'target': rel.as_posix(), 'sha256': sha256(p), 'size_bytes': p.stat().st_size,
                             'reason': 'Original or unproven authoring process; keep byte-for-byte.',
                             'publication_review': 'rights_and_content_review_required'})
    return {'schema_version': 1, 'project_version': '2.5.0', 'review_date': '2026-11-29',
            'scope': 'Seven reviewed architectural floor-plan photographs. Other local references are not approved publication inputs.',
            'documents': docs, 'retained_assets': retained,
            'unresolved': ['Other EFTA reference photographs: content, rights, actual use and extraction mapping unreviewed.',
                           'Three _Other-floorplans PDFs are outside Data Set 1 candidate range; retained locally, excluded from acquisition.',
                           'No photograph-textured model or reproducible model mesh exporter exists in the supplied project.',
                           'Visio/stencil/DOCX and tracing artefacts require rights/content review before publication.',
                           'Official verified-session PDF request and range support must be tested manually.']}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--archive', type=Path, required=True)
    p.add_argument('--pdfimages', default='pdfimages')
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    manifest = build(args.root, args.archive, args.pdfimages)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2)
        f.write('\n')
    print(f'Wrote {len(manifest["documents"])} documents and {len(manifest["retained_assets"])} retained assets')
