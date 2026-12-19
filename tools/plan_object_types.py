"""Plan-object classifications shared by the editor and reconstruction."""

ANNOTATION_EXPORT_VERSION = '1.11.0'
FURNISHING_FOOTPRINT_TYPES = {
    'curtain', 'lamp', 'table', 'side_table', 'picture_painting', 'shower_bath',
    'chair_single', 'chair_couch', 'sculpture', 'cabinet', 'bed', 'telephone', 'fireplace', 'mirror',
}
RECTANGLE_TYPES = FURNISHING_FOOTPRINT_TYPES | {
    'rectangle', 'wall', 'open_space', 'toilet', 'sink', 'bidet', 'stairs', 'closet', 'benchtop',
}
PLAN_OBJECT_TYPES = RECTANGLE_TYPES | {'polygon', 'wall_polygon', 'door', 'window'}
BENCHTOP_ITEM_TYPES = FURNISHING_FOOTPRINT_TYPES | {'rectangle', 'polygon'}
