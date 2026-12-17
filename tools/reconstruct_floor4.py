"""Build the furnished Floor 4 overview and Rooms W–Z from saved evidence."""
import reconstruct_floor_studies as studies
from reconstruct_room import read_annotations


def capture_floor(root, database, annotations=None):
    annotations = read_annotations(database) if annotations is None else annotations
    return studies.capture_floor(root, database, 4, 'fourth', 'y', annotations)


def assemble_floor(root, bundle, *, structural=None):
    return studies.assemble_floor(root, bundle, 4, structural=structural)


def build_floor(root, output, bundle):
    return studies.build_floor(root, output, bundle, 4)


if __name__ == '__main__':
    studies.main(4, capture_floor, build_floor)
