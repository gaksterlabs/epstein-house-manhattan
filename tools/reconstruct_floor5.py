"""Build the furnished Floor 5 overview and Rooms AA–GG from saved evidence."""
import red_walls
import reconstruct_floor_studies as studies
from reconstruct_room import read_annotations


def capture_floor(root, database, annotations=None):
    annotations = read_annotations(database) if annotations is None else annotations
    bundle = studies.capture_floor(root, database, 5, 'fifth', 'ff', annotations, use_editor_image=True)
    from floor5_geometry import capture_geometry
    bundle['reviewed_geometry'] = capture_geometry(root, database, bundle)
    return bundle


def assemble_floor(root, bundle, *, structural=None):
    reviewed = 'reviewed_geometry' in bundle
    # The old passage reaches were fitted to the inferred shell. The reviewed
    # openings already define their own wall cuts and thresholds.
    # The review replaces the overview walls, so red markup goes on after it.
    skip = {'passage_reach_m', 'red_walls'} if reviewed else set()
    source = {k: v for k, v in bundle.items() if k not in skip}
    scene, report, rooms, room_reports = studies.assemble_floor(root, source, 5, structural=structural)
    if reviewed:
        from floor5_geometry import apply_geometry
        apply_geometry(scene, report, bundle)
        if bundle.get('red_walls'):
            red_walls.apply_floor(bundle, 'floor5', scene, report, rooms, room_reports)
            isolated = 'isolated from the main walking area'
            report['walk_connectivity'] = studies.walk_connectivity(scene)
            report['warnings'] = [w for w in report['warnings'] if isolated not in w] + [
                f'{sid}: {isolated}' for sid in report['walk_connectivity']['isolated']]
    return scene, report, rooms, room_reports


def build_floor(root, output, bundle):
    if 'reviewed_geometry' in bundle:
        from floor5_geometry import SOURCES
        return studies.build_floor(root, output, bundle, 5, assemble=assemble_floor, build_sources=SOURCES)
    return studies.build_floor(root, output, bundle, 5, assemble=assemble_floor)


if __name__ == '__main__':
    studies.main(5, capture_floor, build_floor)
