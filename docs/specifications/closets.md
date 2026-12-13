# Closet annotations and reconstruction

Version 1.0.0. Added 2026-12-13; application next minor after 2.18.0.

`closet` is an explicit rectangular plan-object type for a hollow built-in closet
or cupboard. It shares furniture's Plan objects visibility and unlocked move,
rotate and rectangular resize gestures. It is not inferred from names or notes.
Irregular closets and room-sized walk-in closet boundaries are outside this
initial fixture type; retain those as existing polygons/room boundaries.

## Authoring and conversion

**Draw closet** drags opposite corners of its outer footprint and draws a distinct
plan symbol. Doors remain separate ordinary door records, positioned across
their closed openings on the footprint perimeter. Existing hinge, swing and
single/double-leaf controls apply. Photos showing inside can link to either
the closet or its doors. Notes describe interior details and uncertainty; no
particular wording is required to classify the fixture.

Select an existing furnishing rectangle, open **Photo and annotations** if the
reference pane is showing thumbnails/index, and choose **Footprint type → Closet /
built-in cupboard**, then save. Converting back to Furnishing rectangle is also
supported. Conversion changes only `shape_type`: preserve annotation/public IDs,
geometry, name, reference image, notes, photo links and confidence. It is one
undoable draft edit and uses ordinary optimistic saving, backups, history and
restoration. Other object types cannot be converted through this control.
No saved object is automatically converted or renamed.

Annotation export schema **1.8.0** adds `closet`; SQLite schema remains **4**.
Existing records require no rewrite. Restart the review server and refresh the
page before drawing/converting. Older snapshots remain readable by both builders.

## Building reconstruction

On registered metric floors, each typed closet generates side/back/front panels
inside its footprint and a top panel, leaving the interior hollow. Height is an
estimated 2.4 m capped at the preview wall height; panel thickness is estimated
6 cm, reduced for unusually small footprints. These are display assumptions,
not dimensions recovered from text or photographs. Cutaway clips the shell and
doors with other preview geometry, exposing the interior. Built-in shells remain
visible with the architecture even while the preview's optional furniture
footprints are hidden. The editor's Plan objects toggle controls its closet
annotations. On unregistered floors the annotation remains plan-only.

Each door may be associated with one nearby, parallel closet panel within the
existing preview opening tolerance (30 cm / 18 degrees in current configuration).
Its whole projected span must fit the edge, allowing 3 cm at endpoints. The
nearest qualifying panel is proposed; candidates within 2 cm of the best distance
remain unresolved. The report includes the proposed closet ID and panel host ID.
This is a geometric candidate, not a reviewed parent relationship.

Only doors associated with a given closet cut its shell; an opening cut must
retain the other panels and a lintel. Existing building walls are cut separately.
Open-space markers do not erase closet panels. Missing or ambiguous door matches
remain visible for review; closets with no matched doors produce warnings.
No floor/slab void is introduced. Door leaves use the saved hinge/swing settings
and an illustrative 75 degree open pose. Detailed shelves, materials and
photo-specific door poses are future reconstruction work.

The dedicated Room A study retains reviewed door bindings and also creates shells
for additional explicitly selected typed closets. The primary closet retains the
legacy `closet-front` host name; additional panels use `closet-<object ID>-front`
and corresponding side/back names. Door cuts clear overlapping panels within
the same closet, leaving other closets and unrelated walls intact. No spatial
containment rule silently expands the study's selected objects. The building-wide
generator uses the typed geometry without needing room-specific configuration.

## Verification

```bat
.venv\Scripts\python -m unittest discover -s tests -p test_review_annotations.py
.venv\Scripts\python -m unittest discover -s tests -p test_building_reconstruction.py
.venv\Scripts\python -m unittest discover -s tests -p test_reconstruction.py
node --test tests\duplicate-object.test.cjs tests\plan-object-controls.test.cjs
node tests\review-annotations-browser.cjs --closet-only
```

The disposable editor workflow checks native drawing, rotation/resizing,
conversion/undo, stable identity/evidence, save/restart and history restoration.
Independent geometry cases check a hollow interior, door clearance, retained
panels/lintel/top, paired open leaves, rotation, ambiguous/overwide spans and
unregistered floors. Owner data remains unchanged by these checks.
