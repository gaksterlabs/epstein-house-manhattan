"""Build the furnished Floor 5 overview and Rooms AA–GG from saved evidence."""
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
    source = {k: v for k, v in bundle.items() if k != 'passage_reach_m'} if reviewed else bundle
    scene, report, rooms, room_reports = studies.assemble_floor(root, source, 5, structural=structural)
    if reviewed:
        from floor5_geometry import apply_geometry
        apply_geometry(scene, report, bundle)
    return scene, report, rooms, room_reports


def build_floor(root, output, bundle):
    if 'reviewed_geometry' in bundle:
        from floor5_geometry import SOURCES
        return studies.build_floor(root, output, bundle, 5, assemble=assemble_floor, build_sources=SOURCES)
    return studies.build_floor(root, output, bundle, 5, assemble=assemble_floor)


if __name__ == '__main__':
    studies.main(5, capture_floor, build_floor)
