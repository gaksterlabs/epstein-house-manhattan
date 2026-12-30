"""Build the Floor 7 overview and Rooms 7A to 7C.

Floor 7 comes from drawing A-108 in the DoJ release, not the FBI set. It has no
legacy model level and no metric editor frame, so its studies use the building
study's estimated frame (house-plan/_reconstruction/floor7.json).
"""
import reconstruct_floor_studies as studies


def capture_floor(root, database, annotations=None):
    return studies.capture_floor(root, database, 7, 'seventh', '7c', annotations)


def assemble_floor(root, bundle, *, structural=None):
    return studies.assemble_floor(root, bundle, 7, structural=structural)


def build_floor(root, output, bundle):
    return studies.build_floor(root, output, bundle, 7)


if __name__ == '__main__':
    studies.main(7, capture_floor, build_floor)
