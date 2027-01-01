"""Re-pin a floor's saved annotations after its base plan image is redrawn in the same frame.

Use this only when the new trace image keeps the same pixel frame (same size, same
feet-to-pixel mapping), for example after `prepare_cellar_2019_plan.py --editor-base`.
Saved pixel positions are kept; only the frame checksum is updated. The annotation
database is backed up first, and each change is a normal revision that can be restored.
The building study's pinned checksum for the floor (building.json level_studies) is
updated to match.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

from review_annotations import AnnotationStore

ROOT = Path(__file__).resolve().parents[1]


def repin(floor_key, root=ROOT, database=None):
    floors = json.loads((root / 'house-plan/_spatial-reference/floors.json').read_text(encoding='utf-8'))['floors']
    floor = next(f for f in floors if f['key'] == floor_key)
    trace = root / floor['trace_image']
    checksum = hashlib.sha256(trace.read_bytes()).hexdigest()
    with Image.open(trace) as image:
        size = list(image.size)
    store = AnnotationStore(root, database)
    backup = store.backup(daily=False)
    with store.connect() as db:
        rows = db.execute('SELECT kind, annotation_id, revision, payload FROM annotations WHERE floor_key=? AND deleted=0',
                          (floor_key,)).fetchall()
    moved = 0
    for row in rows:
        data = json.loads(row['payload'])
        frame = data.get('frame', {})
        if frame.get('trace_sha256') == checksum:
            continue
        if frame.get('dimensions_px') != size:
            raise ValueError(f"{row['annotation_id']}: saved in a {frame.get('dimensions_px')} frame, not {size}; re-pinning would move it")
        data.pop('frame', None)
        data.pop('object_id', None)
        data['frame_sha256'] = checksum
        store.write({'kind': row['kind'], 'annotation_id': row['annotation_id'],
                     'expected_revision': row['revision'], 'data': data})
        moved += 1
    building = root / 'house-plan/_reconstruction/building.json'
    text = building.read_text(encoding='utf-8')
    study = json.loads(text).get('level_studies', {}).get(floor_key)
    if study and study.get('trace_sha256') not in (None, checksum):
        old = f'"trace_sha256": "{study["trace_sha256"]}"'
        if text.count(old) != 1:
            raise ValueError('Could not find a unique building-study checksum to update')
        building.write_text(text.replace(old, f'"trace_sha256": "{checksum}"'), encoding='utf-8', newline='\n')
    return {'floor': floor_key, 'trace_sha256': checksum, 'repinned': moved, 'backup': backup}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--floor', required=True)
    parser.add_argument('--annotations-db', type=Path)
    args = parser.parse_args()
    print(json.dumps(repin(args.floor, database=args.annotations_db)))
