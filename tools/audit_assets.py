"""Read-only inventory; write reports only to an explicitly supplied directory."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

from asset_pipeline import sha256

EXCLUDED = {'.git', '.venv', '.asset-work', '.asset-cache', '__pycache__', 'node_modules'}


def category(p):
    if p.suffix.lower() == '.pdf':
        return 'doj_documents' if re.fullmatch(r'EFTA\d+\.pdf', p.name) else 'other_documents'
    if re.fullmatch(r'EFTA\d{8}-\d+\.png', p.name):
        return 'extracted_or_rotated_references'
    if re.fullmatch(r'EFTA\d{8}\.png', p.name):
        return 'extracted_floorplan_photographs'
    if p.suffix in {'.glb', '.dae', '.svg', '.json', '.vsdx', '.vssx', '.docx', '.jpg'} and p.parts[0] not in {'assets', 'docs'}:
        return 'original_or_unreproducible_work'
    return 'code_docs_and_other'


def inventory(root):
    rows = []
    for p in sorted(root.rglob('*')):
        relative = p.relative_to(root)
        if p.is_file() and not EXCLUDED.intersection(relative.parts):
            rows.append({'path': relative.as_posix(), 'size_bytes': p.stat().st_size,
                         'sha256': sha256(p), 'category': category(relative)})
    return rows


def summarize(rows):
    groups = defaultdict(lambda: {'files': 0, 'size_bytes': 0})
    for r in rows:
        groups[r['category']]['files'] += 1
        groups[r['category']]['size_bytes'] += r['size_bytes']
    return {'total_files': len(rows), 'total_bytes': sum(r['size_bytes'] for r in rows), 'categories': dict(groups)}


def compare_baseline(root, rows, allowed_changes=()):
    lost, changed = [], []
    for row in rows:
        p = root / row['path']
        if not p.is_file():
            lost.append(row['path'])
        elif row['path'] not in allowed_changes and sha256(p) != row['sha256']:
            changed.append(row['path'])
    return {'lost': lost, 'unexpected_changes': changed}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--baseline', type=Path)
    p.add_argument('--allow-change', action='append', default=[])
    a = p.parse_args()
    if a.baseline:
        summary = compare_baseline(a.root, json.loads(a.baseline.read_text()), a.allow_change)
    else:
        rows = inventory(a.root)
        summary = summarize(rows)
        a.output.mkdir(parents=True, exist_ok=True)
        target = a.output / 'inventory.json'
        with target.open('x', encoding='utf-8') as f:
            json.dump(rows, f, indent=2)
    a.output.mkdir(parents=True, exist_ok=True)
    with (a.output / 'summary.json').open('x', encoding='utf-8') as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))
