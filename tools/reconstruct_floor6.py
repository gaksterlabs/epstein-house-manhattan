"""Build the furnished Floor 6 overview and Rooms HH and II from saved evidence."""
import reconstruct_floor_studies as studies
from floor6_walls import build_wall_review
from reconstruct_room import read_annotations
from rooms import read_json, safe, sha


def capture_floor(root, database, annotations=None):
    annotations = read_annotations(database) if annotations is None else annotations
    bundle = studies.capture_floor(root, database, 6, 'sixth', 'ii', annotations)
    capture_wall_review(root,bundle)
    return bundle


def capture_wall_review(root, bundle):
    path = 'house-plan/_reconstruction/floor6-interior-a107.json'
    source_path = safe(root,path)
    source_hash = sha(source_path)
    source = read_json(source_path)
    alignment_path = safe(root,source['alignment'])
    alignment_hash = sha(alignment_path)
    alignment = read_json(alignment_path)
    refs = bundle['reference_files']
    if (source['floor_key']!='floor6' or alignment['floor_key']!='floor6'
            or source['editor_image_sha256']!=refs[source['editor_image']]
            or source['editor_image_sha256']!=alignment['editor_image_sha256']
            or source_hash!=sha(source_path) or alignment_hash!=sha(alignment_path)):
        raise ValueError('Floor 6 wall samples need the reviewed A-107 editor frame')
    refs.update({path:source_hash,source['alignment']:alignment_hash})
    bundle['interior_wall_review'] = dict(source,clear_areas_px=[f['trace_px'] for f in alignment['features']])


def assemble_floor(root, bundle, *, structural=None):
    scene, report, rooms, room_reports = studies.assemble_floor(root, bundle, 6, structural=structural)
    if bundle.get('interior_wall_review'):
        scene['interior_wall_review'] = build_wall_review(bundle)
    return scene, report, rooms, room_reports


def build_floor(root, output, bundle):
    return studies.build_floor(root, output, bundle, 6)


if __name__ == '__main__':
    studies.main(6, capture_floor, build_floor)
