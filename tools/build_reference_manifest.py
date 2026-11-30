"""Pin the complete local reference collection for reproducible acquisition.

Maintainer command; reads a reorganized reference checkout and PDF archives.
Does not copy images, change the reference checkout, or publish anything.
Extraction selectors are checked by running setup_assets.py against this manifest.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from copy import deepcopy
import json
from pathlib import Path
import re

from asset_pipeline import AssetError, CacheProvider, check_pdf, sha256
from build_asset_manifest import image_record


def build(reference: Path, archives: list[Path], plans: dict):
    groups = defaultdict(list)
    folders = defaultdict(list)
    for path in sorted((reference / 'house-plan').rglob('EFTA*')):
        if path.is_file() and re.fullmatch(r'EFTA\d{8}.*\.(png|pdf)', path.name):
            groups[path.name[:12]].append(path)
            folders[path.parent.relative_to(reference).as_posix()].append(path.name)
    provider = CacheProvider([*archives, reference / 'house-plan'])
    index = provider.discover()
    reviewed = {doc['id']: doc for doc in plans['documents']}
    documents = []
    for ident, paths in sorted(groups.items()):
        if ident in reviewed:
            documents.append(deepcopy(reviewed[ident]))
            continue
        candidates = index.get((ident + '.pdf').lower(), [])
        if not candidates:
            raise AssetError('missing_document', f'{ident}: source PDF not found')
        pdf = candidates[0]
        if 1 <= int(ident[4:]) <= 1498:
            dataset = 1
        elif ident in {'EFTA00257881', 'EFTA00258225', 'EFTA00258277'}:
            dataset = 8
        else:
            raise AssetError('invalid_manifest', f'{ident}: source dataset must be specified explicitly')
        target = next((p.relative_to(reference).as_posix() for p in paths if p.suffix == '.pdf'),
                      f'assets/pdfs/{ident}.pdf')
        doc = {'id': ident, 'dataset': dataset, 'filename': ident + '.pdf',
               'official_url': f'https://www.justice.gov/epstein/files/DataSet%20{dataset}/{ident}.pdf',
               'target': target, 'sha256': sha256(pdf), 'size_bytes': pdf.stat().st_size,
               'pages': [1], 'review_status': 'local_reference',
               'publication_status': 'availability_unverified',
               'official_availability': 'individual_live_check_pending',
               'extraction_mode': 'png', 'images': [], 'transforms': [],
               'usage': 'Local reference collection; acquisition does not approve redistribution.'}
        for candidate in candidates:
            check_pdf(candidate, doc)
        for path in paths:
            if path.suffix == '.png':
                item = image_record(path, path.relative_to(reference).as_posix())
                item.update({'page': 1, 'index': 0, 'extension': 'png'})
                doc['images'].append(item)
        documents.append(doc)
        if len(documents) % 100 == 0:
            print(f'Pinned {len(documents)}/{len(groups)} source documents', flush=True)
    manifest = {'schema_version': 2, 'project_version': '2.3.0',
                'scope': 'Complete explicitly catalogued local reference collection; not a publication licence.',
                'documents': documents, 'retained_assets': plans['retained_assets']}
    targets = sorted(item['target'] for doc in documents for item in [doc, *doc['images'], *doc['transforms']])
    catalog = {'schema_version': 1, 'snapshot_date': '2026-11-30',
               'description': 'Reorganized reference layout. All entries have pinned acquisition instructions.',
               'acquisition_manifest': 'assets/reference-manifest.json',
               'acquisition_targets': targets, 'folders': dict(folders)}
    return manifest, catalog


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--archive', type=Path, action='append', required=True)
    parser.add_argument('--plans', type=Path, default=Path(__file__).resolve().parents[1] / 'assets/manifest.json')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--catalog-output', type=Path, required=True)
    args = parser.parse_args()
    manifest, catalog = build(args.reference, args.archive, json.loads(args.plans.read_text(encoding='utf-8')))
    for path, data in ((args.output, manifest), (args.catalog_output, catalog)):
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(data, stream, indent=2)
            stream.write('\n')
    print(f'Pinned {len(manifest["documents"])} PDFs and {sum(len(d["images"]) + len(d["transforms"]) for d in manifest["documents"])} PNGs')
