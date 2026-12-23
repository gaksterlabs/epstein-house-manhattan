# 0062  A-106 opening hosts and cut comparison

Status implemented for Stage 4 and awaiting visual approval.

Bind a saved mark ID to a reviewed A-106 jamb pair and a stable wall source.
Check the mark against the jambs. The cut must cross one continuous host and
stay clear of other walls and cuts. Recheck the binding on every build.
Report existing plan gaps and unsupported marks without adding a lintel or
guessing the host. Use the existing study's provisional door head and window
head and sill as configurable defaults. Mark these dimensions provisional
in the viewer.

Preserve the Stage 3 meshes. Build separate cut variants by partitioning the
host footprint with the cut footprints, triangulating that plan subdivision,
and removing occupied volumes through each opening's height band. Keep only
exposed faces. Validate triangle orientations through paired edges, connectivity
and the accounted volume. If a host fails validation, retain its uncut mesh
and report affected marks. The viewport switches geometry at the current
camera and supports separate guides. Stage 5 will use the approved voids as
input for door and window models.

A reviewed drawing wall can explicitly extend an opening's host. The opening
must still cross one continuous wall component. Check the cut against the
combined approved footprints and retain the individual drawing runs.
