"""Package the eleven frozen 3D reviews for a versioned Git checkout."""
import argparse
import html
import json
from pathlib import Path
import re
import zipfile

from reconstruct_building import write as write_building
from reconstruct_room import digest, json_bytes, read_json, write_preview


STUDIES = ['building-reconstruction', 'floor1-reconstruction',
           *[f'room-{letter}-reconstruction' for letter in 'abcdefghi']]


def read_study(directory):
    scene = read_json(directory / 'scene.json')
    report = read_json(directory / 'report.json')
    snapshot = (directory / report['snapshot_path']).resolve()
    if not snapshot.is_relative_to(directory.resolve() / 'snapshots'):
        raise ValueError('Snapshot path escapes its study')
    raw = snapshot.read_bytes()
    expected = report.get('input_snapshot_sha256', report.get('snapshot_sha256'))
    if digest(raw) != expected or digest((directory / 'scene.json').read_bytes()) != report['scene_sha256']:
        raise ValueError(f'Stale scene or snapshot: {directory.name}')
    return scene, report, json.loads(raw)


def package(root, source, version):
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise ValueError('Use a stable Semantic Versioning release number')
    output = root / '3d-models/reviews' / version
    if output.exists():
        raise ValueError('Release review directory already exists; preserve it and choose a new version')
    # Validate every source before creating any release files.
    inputs = {slug: read_study(source / slug) for slug in STUDIES}
    output.mkdir(parents=True)
    entries = []
    archive_path = output / 'replay-inputs.zip'
    with zipfile.ZipFile(archive_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for slug, (scene, report, bundle) in inputs.items():
            destination = output / slug
            if slug == 'building-reconstruction':
                published = write_building(root, destination, bundle, scene, preview_catalog=STUDIES)
                title = 'Whole building · ten levels'
            else:
                # Keep the combined floor's additional build-source provenance.
                build_sources = report.get('build_sources', {})
                published = write_preview(root, destination, scene, report, bundle, preview_catalog=STUDIES)
                published['build_sources'].update(build_sources)
                (destination / 'report.json').write_bytes(json_bytes(published))
                title = 'Floor 1 · all rooms' if slug == 'floor1-reconstruction' else scene['title']
            frozen = destination / published['snapshot_path']
            member = frozen.relative_to(output).as_posix()
            info = zipfile.ZipInfo(member, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, frozen.read_bytes(), compresslevel=9)
            frozen.unlink()
            frozen.parent.rmdir()
            entries.append({'slug': slug, 'title': title, 'url': f'{slug}/index.html',
                            'snapshot_sha256': digest(json_bytes(bundle)), 'snapshot_archive_member': member})
    cards = ''.join(f'<a href="{e["url"]}"><strong>{html.escape(e["title"])}</strong><span>Open 3D review →</span></a>' for e in entries)
    page = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>3D reviews · {version}</title><style>body{{margin:0;background:#f6f5ef;color:#233f3b;font:16px/1.6 system-ui}}main{{max-width:1000px;margin:auto;padding:54px 28px}}h1{{font:48px Georgia,serif;margin:12px 0}}.eyebrow{{font-size:12px;letter-spacing:.16em;text-transform:uppercase}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin:30px 0}}.cards a{{padding:24px;background:white;border:1px solid #d4ded5;border-radius:10px;color:inherit;text-decoration:none}}.cards a:hover{{border-color:#397f82}}strong,span{{display:block}}span{{font-size:13px;color:#47726c;margin-top:14px}}p{{max-width:800px}}a{{color:#326b64}}</style><main>
<div class="eyebrow">9 East 71st Street · version {version}</div><h1>Explore the 3D reviews.</h1>
<p>The whole building, furnished first floor and nine individual room studies. Open any review in Chrome or Edge. The models and source-plan views work locally without a server.</p>
<div class="cards">{cards}</div><p>Dimensions, furnishings and camera views are reconstruction estimates. Added-level alignment is provisional; Cellar retains a conflicting historic elevator position. Subcellar is schematic, and roof slopes/access need refinement.</p>
<p>Original photograph links use the installed project reference collection. Follow the <a href="../../../README.md">project installation instructions</a> to restore those sources.</p>
<p><a href="README.md">Build and replay notes</a> · <a href="manifest.json">Checksums</a> · <a href="replay-inputs.zip">Frozen replay inputs</a></p></main></html>'''
    (output / 'index.html').write_bytes(page.encode('utf-8'))
    (output / 'README.md').write_bytes(f'''# 3D review bundle {version}

[Open all reviews](index.html). Eleven ready-to-open reviews include the ten-level
building, furnished first-floor overview and Rooms A–I. Embedded Three.js runs
offline in Chrome/Edge. Keep this directory in the checkout: source-plan images
and original photo URLs resolve to project files. Install the reference assets
using the project README for original photographs. Acquired EFTA photos and
working caches are not bundled here.

`manifest.json` pins every packaged file. `replay-inputs.zip` retains each exact
frozen input at the snapshot path recorded by its review's report. Extract it
into this directory to restore those JSON inputs. Rebuild into `.asset-work`,
preserving the published reviews. For example, from the project root:

```cmd
.venv\\Scripts\\python tools\\reconstruct_building.py --snapshot "3d-models/reviews/{version}/<building snapshot path>" --output .asset-work/building-replay
.venv\\Scripts\\python tools\\reconstruct_floor1.py --snapshot "3d-models/reviews/{version}/<floor1 snapshot path>" --output .asset-work/floor1-replay
```

The source references required for replay are pinned in each report/snapshot.
Room configs, wall/camera dimensions, provisional registrations and the Cellar
elevator discrepancy remain estimates as described in the project specifications.
The archive also includes the individual room inputs for standalone replay with
`tools/reconstruct_room.py --snapshot ... --output .asset-work/room-replay`.

To create a new version after rebuilding all working previews:
`.venv\\Scripts\\python tools\\package_3d_reviews.py --version <new-version>`.
Existing release directories are never overwritten.
'''.encode('utf-8'))
    files = [{'path': p.relative_to(output).as_posix(), 'sha256': digest(p.read_bytes()), 'size_bytes': p.stat().st_size}
             for p in sorted(output.rglob('*')) if p.is_file()]
    manifest = {'schema_version': '1.0.0', 'version': version, 'studies': entries, 'files': files,
                'photo_policy': 'Original photographs remain external project reference assets.',
                'packager_sha256': digest((root / 'tools/package_3d_reviews.py').read_bytes())}
    (output / 'manifest.json').write_bytes(json_bytes(manifest))
    (output.parent / 'index.html').write_bytes(f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={version}/index.html"><a href="{version}/index.html">Open 3D reviews {version}</a>\n'.encode())
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    result = package(root, root / '.asset-work', args.version)
    print(json.dumps({'version': result['version'], 'studies': len(result['studies']),
                      'files': len(result['files']), 'size_mb': round(sum(f['size_bytes'] for f in result['files']) / 1024**2, 2)}))


if __name__ == '__main__':
    main()
