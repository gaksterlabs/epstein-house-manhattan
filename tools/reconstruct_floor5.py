"""Build the furnished Floor 5 overview and Rooms AA–GG from saved evidence."""
import reconstruct_floor_studies as studies
from reconstruct_room import read_annotations


def capture_floor(root, database, annotations=None):
    annotations = read_annotations(database) if annotations is None else annotations
    return studies.capture_floor(root, database, 5, 'fifth', 'ff', annotations, use_editor_image=True)


def assemble_floor(root, bundle, *, structural=None):
    return studies.assemble_floor(root, bundle, 5, structural=structural)


def build_floor(root, output, bundle):
    return studies.build_floor(root, output, bundle, 5)


if __name__ == '__main__':
    studies.main(5, capture_floor, build_floor)
