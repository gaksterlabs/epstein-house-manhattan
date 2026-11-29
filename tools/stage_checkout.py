"""Assemble a review candidate from an explicit allowlist. Does not publish or run Git."""
import argparse
import json
from pathlib import Path

from asset_pipeline import AssetError, install_file, load_manifest, safe_path, sha256

SUPPORT = [
    '.gitattributes', '.gitignore', 'requirements-assets.txt', 'requirements-contact-sheet.txt', 'README.md', 'CHANGELOG.md',
    'index.html', '9E71_3d_viewer_offline.html', 'assets/manifest.json', 'assets/efta-catalog.json',
    'tools/asset_pipeline.py', 'tools/doj_provider.py', 'tools/setup_assets.py',
    'tools/audit_assets.py', 'tools/build_asset_manifest.py', 'tools/stage_checkout.py',
    'tools/embed_walk_data.py', 'tools/build_efta_contact_sheet.py',
    'tests/test_asset_pipeline.py', 'tests/test_contact_sheet.py', 'tests/index.test.cjs',
    'tests/walkthrough.test.cjs', 'tests/browser-smoke.cjs',
    'docs/asset-pipeline.md', 'docs/efta-catalog.md', 'docs/efta-contact-sheet.pdf',
    'docs/storage-audit.md', 'docs/reproducibility-report.md',
    'docs/publication-checklist.md', 'docs/decisions/0001-offline-walkthrough.md',
    'docs/decisions/0002-reproducible-assets.md',
]


def plan(root):
    manifest = load_manifest(root / 'assets/manifest.json')
    rows = list(manifest['retained_assets'])
    for name in SUPPORT:
        p = safe_path(root, name)
        rows.append({'target': name, 'sha256': sha256(p), 'size_bytes': p.stat().st_size})
    return rows


def stage(root, destination):
    if destination.resolve() == root.resolve() or (destination.exists() and any(destination.iterdir())):
        raise AssetError('staging_conflict', 'Use a new or empty staging directory')
    rows = plan(root)
    for item in rows:
        install_file(safe_path(root, item['target']), safe_path(destination, item['target']), item)
    return rows


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--stage', type=Path, help='Copy candidate checkout into a new/empty folder')
    a = p.parse_args()
    try:
        rows = stage(a.root, a.stage) if a.stage else plan(a.root)
        print(json.dumps({'files': len(rows), 'size_bytes': sum(r['size_bytes'] for r in rows),
                          'publication_approved': False, 'paths': [r['target'] for r in rows]}, indent=2))
    except (AssetError, OSError) as exc:
        p.exit(1, str(exc) + '\n')
