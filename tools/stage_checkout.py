"""Assemble a review candidate from an explicit allowlist. Does not publish or run Git."""
import argparse
import json
from pathlib import Path

from asset_pipeline import AssetError, install_file, load_manifest, safe_path, sha256

SUPPORT = [
    'AGENTS.md',
    '.gitattributes', '.gitignore', 'requirements-assets.txt', 'requirements-contact-sheet.txt', 'README.md', 'CHANGELOG.md',
    'index.html', '9E71_3d_viewer_offline.html', 'house-plan/index.html', 'start-server.cmd',
    'house-plan/navigate-architectural-diagrams.md',
    '3d-models/9E71_3d_viewer_offline.html', 'assets/manifest.json',
    'assets/reference-manifest.json', 'assets/efta-catalog.json',
    'tools/asset_pipeline.py', 'tools/doj_provider.py', 'tools/setup_assets.py',
    'tools/audit_assets.py', 'tools/build_asset_manifest.py', 'tools/stage_checkout.py',
    'tools/embed_walk_data.py', 'tools/build_efta_contact_sheet.py', 'tools/build_reference_manifest.py',
    'tests/test_asset_pipeline.py', 'tests/test_contact_sheet.py', 'tests/index.test.cjs',
    'tests/walkthrough.test.cjs', 'tests/browser-smoke.cjs',
    'docs/asset-pipeline.md', 'docs/efta-catalog.md', 'docs/efta-contact-sheet.pdf',
    'docs/storage-audit.md', 'docs/reproducibility-report.md', 'docs/installation-report.md',
    'docs/publication-checklist.md', 'docs/decisions/0001-offline-walkthrough.md',
    'docs/decisions/0002-reproducible-assets.md',
    'docs/decisions/0003-complete-reference-acquisition.md',
    'requirements-rooms.txt', 'schemas/room.schema.json', 'schemas/evidence.schema.json',
    'tools/rooms.py', 'tools/room_geometry.py', 'tools/room_review.py',
    'tools/review_catalog.py', 'tools/review-catalog.html', 'tests/test_review_catalog.py',
    'docs/specifications/review-catalog.md', 'docs/decisions/0025-html-review-catalog.md',
    'tools/room_boundaries.py', 'tools/room-boundaries.js', 'docs/base-boundaries.md',
    'tools/room-labels.js',
    'tools/room_names.py', 'docs/specifications/room-names.md',
    'tools/room-review.html', 'tools/register_plan_scan.py',
    'tests/test_rooms.py', 'tests/rooms-browser-smoke.cjs',
    'docs/decisions/0004-room-spatial-reference.md', 'docs/room-extraction-discovery.md',
    'docs/room-extraction.md', 'docs/room-pilot-report.md', 'docs/room-continuation-plan.md',
    'docs/specifications/README.md', 'docs/specifications/room-framework.md',
    'docs/specifications/addendum-01.md', 'docs/specifications/addendum-02.md',
    'house-plan/_spatial-reference/building.json', 'house-plan/_spatial-reference/floors.json',
    'house-plan/_spatial-reference/subcellar-spaces.json',
    'house-plan/_spatial-reference/subcellar-editor-reference.json',
    'house-plan/_spatial-reference/subcellar-piping-reference.json',
    'house-plan/_base-floorplans/subcellar_plan.svg',
    'house-plan/_base-floorplans/subcellar_editor_base.png',
    'house-plan/_base-floorplans/subcellar_piping_aligned.png',
    'house-plan/_base-floorplans/subcellar_piping_source.png',
    'tools/prepare_subcellar_reference.py', 'tests/test_prepare_subcellar_reference.py',
    'docs/room-subcellar-report.md',
    'house-plan/_spatial-reference/subcellar-orientation.json',
    'docs/decisions/0028-floor-display-orientation.md',
    'house-plan/_room-evidence/estate-manual-levels.json', 'docs/estate-manual-levels.md',
    'house-plan/_spatial-reference/floor1-spaces.json', 'house-plan/_spatial-reference/coordinate-system.md',
    'house-plan/_spatial-reference/floor1-editor-reference.json',
    'house-plan/_base-floorplans/floor1_editor_base.png', 'tools/prepare_floor1_reference.py',
    'tests/test_prepare_floor1_reference.py',
    'house-plan/_room-corrections/floor1.json', 'house-plan/_room-evidence/features.json',
    'house-plan/_room-evidence/photograph-overrides.json',
    'house-plan/_spatial-reference/floor2-spaces.json',
    'house-plan/_spatial-reference/floor2-registration.json',
    'house-plan/_spatial-reference/floor2-editor-reference.json',
    'house-plan/_base-floorplans/floor2_editor_base.png', 'tools/prepare_floor2_reference.py',
    'house-plan/_room-corrections/floor2.json',
    'docs/decisions/0005-floor-scoped-review-and-registration.md', 'docs/room-floor2-report.md',
    'house-plan/_spatial-reference/floor3-spaces.json',
    'house-plan/_spatial-reference/floor3-registration.json',
    'house-plan/_spatial-reference/floor3-editor-reference.json',
    'house-plan/_base-floorplans/floor3_editor_base.png', 'tools/prepare_floor3_reference.py',
    'house-plan/_room-corrections/floor3.json', 'docs/room-floor3-report.md',
    'house-plan/_spatial-reference/floor4-spaces.json',
    'house-plan/_spatial-reference/floor4-registration.json',
    'house-plan/_spatial-reference/floor4-editor-reference.json',
    'house-plan/_base-floorplans/floor4_editor_base.png', 'tools/prepare_floor4_reference.py',
    'house-plan/_room-corrections/floor4.json', 'docs/room-floor4-report.md',
    'docs/decisions/0006-source-overlap-observations.md',
    'tools/room_collections.py', 'tools/room-collections.js', 'schemas/collections.schema.json',
    'tests/test_room_collections.py', 'house-plan/_room-evidence/collections.json',
    'house-plan/_room-evidence/owner-annotations/cellar-service-stairs.png',
    'docs/room-shared-spaces.md', 'docs/decisions/0007-shared-photo-collections.md',
    'tools/review_annotations.py', 'tools/plan_object_types.py', 'tools/image_assets.py', 'tools/room-annotations.js',
    'tools/plan-markups.js', 'tools/photo_assignments.py', 'tools/photo-assignments.js',
    'tests/plan-markups-browser.cjs', 'tests/photo-assignments.test.cjs',
    'docs/specifications/plan-markups.md', 'docs/decisions/0024-independent-plan-markups.md',
    'docs/decisions/0023-photo-room-reassignment.md',
    'tools/room-review.css', 'tools/review-actions.js', 'tests/review-layout-browser.cjs', 'tests/reference-paste-firefox.cjs',
    'tests/object-index.test.cjs', 'tests/floor-photo-count.test.cjs',
    'docs/specifications/object-references.md', 'docs/decisions/0018-permanent-object-identities-and-images.md',
    'docs/specifications/room-review-interface.md', 'docs/decisions/0017-compact-review-workspace.md',
    'tools/floor_coverings.py', 'tools/floor-coverings.js', 'schemas/floor-coverings.schema.json',
    'tests/test_floor_coverings.py', 'tests/floor-coverings-browser.cjs',
    'docs/floor-coverings.md', 'docs/specifications/floor-coverings.md',
    'docs/decisions/0014-floor-covering-references.md',
    'docs/decisions/0015-rectangular-flooring-areas.md',
    'docs/decisions/0016-stretched-floor-coverings.md',
    'tests/test_review_annotations.py', 'tests/review-annotations-browser.cjs',
    'tests/save-all-annotations.test.cjs',
    'tests/duplicate-object.test.cjs', 'docs/decisions/0013-open-space-annotations.md',
    'tests/plan-object-controls.test.cjs', 'docs/decisions/0027-plan-object-editing-controls.md',
    'docs/room-annotation-editor.md', 'docs/decisions/0008-sqlite-review-annotations.md',
    'docs/specifications/benchtops.md', 'docs/decisions/0046-typed-benchtops.md',
    'docs/decisions/0058-furnishing-footprint-types.md',
    'docs/decisions/0009-door-window-annotations.md',
    'tools/reconstruct_room.py', 'tools/reconstruct_benchtops.py', 'tools/reconstruction-preview.html', 'tools/reconstruction-preview.js',
    'tools/reconstruct_building.py', 'tools/building-preview.html', 'tools/building-preview.js',
    'tools/building-walk.js', 'tests/building-walk.test.cjs', 'tests/building-walk-browser.cjs',
    'tools/building-xr.js', 'tests/building-xr.test.cjs', 'tests/building-vr-browser.cjs',
    'tools/serve_vr_preview.py', 'tests/test_serve_vr_preview.py', '3d-models/preview-vr.cmd',
    'docs/house-vr.md', 'docs/house-vr-plan.md',
    'tools/package_vr_beta.py', 'tests/test_package_vr_beta.py',
    'docs/house-vr-beta/README.md', 'docs/house-vr-beta/CHANGES.md',
    'tools/building_issues.py', 'tools/building-issues.js', 'tests/test_building_issues.py', 'tests/building-issues-browser.cjs',
    'docs/decisions/0054-building-issue-reports.md',
    'docs/decisions/0055-grand-stair-gallery-passages.md',
    'docs/decisions/0056-floor1-walk-passages.md',
    'tools/reconstruct_floor1.py', 'tools/reconstruction_stairs.py', 'tools/reconstruction-furnishings.js',
    'tools/reconstruction-geometry.js',
    'tools/preview_navigation.py', 'tests/test_preview_navigation.py',
    'tools/service_stairs.py', 'tests/test_service_stairs.py', 'tests/service-stair-browser.cjs',
    '3d-models/preview-service-stairs.cmd', 'docs/decisions/0037-service-stair-study.md',
    'docs/floorplans/stairs-reconstruction/service-stair-build.md',
    'docs/floorplans/stairs-reconstruction/service-stair-assessment.md',
    'tools/reconstruct_floor3.py', 'tests/test_floor3_reconstruction.py', '3d-models/preview-floor3.cmd',
    'tools/reconstruct_floor2.py', 'tests/test_floor2_reconstruction.py', '3d-models/preview-floor2.cmd',
    'docs/floor2-reconstruction.md', 'docs/decisions/0041-floor2-room-studies.md',
    'tools/reconstruct_floor4.py', 'tests/test_floor4_reconstruction.py', '3d-models/preview-floor4.cmd',
    'docs/floor4-reconstruction.md', 'docs/decisions/0042-floor4-room-studies.md',
    'tools/reconstruct_floor5.py', 'tools/reconstruct_floor_studies.py',
    'tests/test_floor5_reconstruction.py', '3d-models/preview-floor5.cmd',
    'docs/floor5-reconstruction.md', 'docs/decisions/0043-floor5-room-studies.md',
    'tools/reconstruct_floor6.py', 'tests/test_floor6_reconstruction.py', '3d-models/preview-floor6.cmd',
    'docs/floor6-reconstruction.md', 'docs/decisions/0044-floor6-room-studies.md',
    'tools/reconstruct_floor7.py', 'tests/test_floor7_reconstruction.py', '3d-models/preview-floor7.cmd',
    'docs/floor7-reconstruction.md', 'docs/decisions/0070-floor7-room-studies.md',
    'tools/floor_materials.py', 'tools/floor-covering-materials.js', 'tests/test_floor_materials.py',
    'house-plan/_floor-coverings/floor-materials.json', 'house-plan/_reconstruction/exterior-materials.json',
    'docs/decisions/0045-plan-view-floor-materials.md',
    'docs/decisions/0046-building-outside-view-and-level-controls.md',
    'tools/spiral_stairs.py', 'tests/test_spiral_stairs.py', 'tests/spiral-stair-browser.cjs',
    '3d-models/preview-spiral-stairs.cmd', 'docs/stairs-reconstruction/bedroom-spiral.md',
    'docs/decisions/0036-bedroom-spiral-stair.md',
    'docs/floor3-reconstruction.md', 'docs/decisions/0035-floor3-room-studies.md',
    'tools/package_3d_reviews.py', 'tests/test_package_3d_reviews.py',
    'tests/test_floor1_reconstruction.py', 'tests/test_reconstruction_stairs.py',
    '3d-models/preview-floor1.cmd', '3d-models/preview-room-d.cmd', '3d-models/reviews/index.html',
    'docs/floor1-reconstruction.md', 'docs/room-d-reconstruction.md', 'docs/3d-review-release.md',
    'docs/decisions/0030-room-d-grand-stair.md', 'docs/decisions/0031-floor1-room-studies.md',
    'docs/decisions/0032-ten-level-building-study.md',
    'docs/decisions/0033-versioned-3d-review-bundles.md',
    'docs/decisions/0034-building-detailed-floor1.md',
    'house-plan/_room-evidence/level-elevations.json',
    'house-plan/_review-snapshots/README.md',
    'house-plan/_review-snapshots/2.19.0/annotations.sqlite3',
    'house-plan/_review-snapshots/2.19.0/annotations.json',
    'house-plan/_review-snapshots/2.19.0/snapshot.json',
    'tests/test_building_reconstruction.py', 'tests/building-reconstruction-browser.cjs',
    '3d-models/preview-current.cmd', 'house-plan/_reconstruction/building.json',
    'docs/specifications/building-reconstruction.md', 'docs/decisions/0026-building-structural-preview.md',
    'docs/3d-next-stage-plan.md',
    'docs/stairs-reconstruction/README.md',
    'docs/stairs-reconstruction/service-stairs_image-assignment-refs.png',
    'docs/stairs-reconstruction/spiral-stairs_image-assignment-refs.jpg',
    'docs/stairs-reconstruction/service-&-spiral-stairs_working.vsdx',
    'docs/blueprint-source-review.md', 'house-plan/_room-evidence/blueprints-inventory.json',
    'tests/test_reconstruction.py', 'tests/reconstruction-browser.cjs',
    'house-plan/_reconstruction/room-a.json', 'docs/room-reconstruction-plan.md',
    'house-plan/_reconstruction/room-b.json', 'docs/room-b-reconstruction.md',
    '3d-models/preview-room-b.cmd',
    'docs/room-reconstruction-pilot.md', 'docs/specifications/room-reconstruction.md',
    'docs/vertical-dimensions.md', 'house-plan/_room-evidence/vertical-dimensions.json',
    'docs/decisions/0010-wall-annotations.md', 'docs/decisions/0011-plan-fixture-symbols.md',
    'docs/decisions/0012-room-a-reconstruction-pilot.md',
    'house-plan/_spatial-reference/floor5-spaces.json',
    'house-plan/_spatial-reference/floor5-registration.json',
    'house-plan/_spatial-reference/floor5-editor-reference.json',
    'house-plan/_base-floorplans/floor5_editor_base.png', 'house-plan/_base-floorplans/floor5_editor_source.jpg',
    'house-plan/_base-floorplans/floor5_editor_base_v2.png',
    'tools/prepare_floor5_reference.py', 'docs/decisions/0019-editor-background-coordinate-frame.md',
    'house-plan/_room-corrections/floor5.json', 'docs/room-floor5-report.md',
    'house-plan/_spatial-reference/floor6-spaces.json',
    'house-plan/_spatial-reference/floor6-registration.json',
    'house-plan/_spatial-reference/floor6-editor-reference.json',
    'house-plan/_base-floorplans/floor6_editor_base.png', 'tools/prepare_floor6_reference.py',
    'house-plan/_room-corrections/floor6.json', 'docs/room-floor6-report.md',
    'house-plan/_spatial-reference/floor7-spaces.json',
    'house-plan/_room-corrections/floor7.json',
    'house-plan/_spatial-reference/floor7-editor-reference.json',
    'house-plan/_base-floorplans/floor7_editor_base.png',
    'house-plan/_base-floorplans/floor7_plan.svg', 'tools/prepare_floor7_reference.py',
    'docs/room-floor7-report.md',
    'house-plan/_spatial-reference/roof-spaces.json',
    'house-plan/_spatial-reference/roof-editor-reference.json',
    'house-plan/_base-floorplans/roof_editor_base.png',
    'house-plan/_base-floorplans/roof_plan.svg', 'tools/prepare_roof_reference.py',
    'docs/room-roof-report.md',
    'house-plan/_spatial-reference/cellar-spaces.json',
    'house-plan/_spatial-reference/cellar-registration.json',
    'house-plan/_spatial-reference/cellar-editor-reference.json',
    'house-plan/_base-floorplans/cellar_editor_base.png', 'tools/prepare_cellar_reference.py',
    'house-plan/_base-floorplans/cellar_historic_source.png',
    'house-plan/_base-floorplans/cellar_historic_aligned.png',
    'house-plan/_spatial-reference/cellar-historic-reference.json',
    'tools/prepare_cellar_alternative.py',
    'house-plan/_base-floorplans/cellar_2019_plan.png',
    'house-plan/_base-floorplans/cellar_2019_aligned.png',
    'house-plan/_reconstruction/cellar-2019-layout.json',
    'tools/prepare_cellar_2019_plan.py', 'docs/cellar-layout-review.md',
    'docs/decisions/0045-cellar-2019-room-boundaries.md',
    'house-plan/_room-corrections/cellar.json', 'docs/room-cellar-report.md',
    'tools/rebase_v2.py', 'tools/json_preserve.py', 'docs/v2-floorplan-rebase.md',
]
SUPPORT += [f'house-plan/_reconstruction/{name}.json' for name in
            ['floor1', 'room-c', 'room-d', 'room-e', 'room-f', 'room-g', 'room-h', 'room-i', 'floor2', 'floor4', 'floor5', 'floor6',
             'floor3', 'room-p', 'room-q', 'room-r', 'room-s', 'room-t', 'room-u', 'room-v']]
SUPPORT += [f'house-plan/_base-floorplans/{floor}_{suffix}'
            for floor in ['cellar', 'floor1', 'floor2', 'floor3', 'floor4', 'floor5', 'floor6']
            for suffix in ['plan.svg', 'trace_check.jpg']]
SUPPORT += [f'docs/_other-floorplans/EFTA00258{page}.pdf'
            for page in [236, 237, 238, 239, 240, 241, 243, 244, 245, 248]]


def plan(root):
    manifest = load_manifest(root / 'assets/manifest.json')
    rows = list(manifest['retained_assets'])
    for name in SUPPORT:
        p = safe_path(root, name)
        rows.append({'target': name, 'sha256': sha256(p), 'size_bytes': p.stat().st_size})
    for catalog in sorted(root.glob('3d-models/reviews/*/manifest.json')):
        rows.append({'target': catalog.relative_to(root).as_posix(), 'sha256': sha256(catalog), 'size_bytes': catalog.stat().st_size})
        for item in json.loads(catalog.read_text(encoding='utf-8'))['files']:
            p = safe_path(catalog.parent, item['path'])
            if sha256(p) != item['sha256'] or p.stat().st_size != item['size_bytes']:
                raise AssetError('release_checksum', f'Released review changed: {p.name}')
            rows.append({'target': p.relative_to(root).as_posix(), 'sha256': item['sha256'], 'size_bytes': item['size_bytes']})
    # Preserve authored additions and corrections on every floor, including new levels.
    for directory in ('_room-boundaries', '_room-corrections'):
        for p in sorted((root/'house-plan'/directory).glob('*.json')):
            name=p.relative_to(root).as_posix()
            if name not in SUPPORT:
                rows.append({'target':name,'sha256':sha256(p),'size_bytes':p.stat().st_size})
    # Rendered plan-view textures for the 3D previews; snips and assignments stay a separate review.
    for directory in ('_floor-coverings/materials', '_reconstruction/exterior-materials'):
        for p in sorted((root/'house-plan'/directory).glob('*.jpg')):
            rows.append({'target':p.relative_to(root).as_posix(),'sha256':sha256(p),'size_bytes':p.stat().st_size})
    # The v2 master plans, overlays and guides that floors.json names, and the stored v2 warps.
    floors=json.loads((root/'house-plan/_spatial-reference/floors.json').read_text(encoding='utf-8'))['floors']
    images={f[k] for f in floors for k in ('trace_image','editor_image','guides_image') if f.get(k)}
    images|={layer[k] for f in floors for layer in f.get('editor_layers',[]) for k in ('image','original_image') if layer.get(k)}
    extra=sorted(n for n in images if n not in SUPPORT and n.startswith('house-plan/'))
    extra+=sorted(p.relative_to(root).as_posix() for p in (root/'house-plan/_spatial-reference/v2-rebase').glob('*.json'))
    listed={r['target'] for r in rows}
    for name in extra:
        if name not in listed:
            p=safe_path(root,name); listed.add(name)
            rows.append({'target':name,'sha256':sha256(p),'size_bytes':p.stat().st_size})
    names=root/'house-plan/_room-names.json'
    if names.exists():
        rows.append({'target':names.relative_to(root).as_posix(),'sha256':sha256(names),'size_bytes':names.stat().st_size})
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
