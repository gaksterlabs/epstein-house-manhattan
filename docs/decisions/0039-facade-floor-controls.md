# 0039: Integrate facade sections with the floor controls

Date: 2026-12-17. Status: accepted. Revises the display restrictions in 0038.

The owner expected to separate floors and use Cutaway with the exterior enabled.
The initial facade implementation disabled these controls and hid the interiors,
which prevented comparing the external shell with the room reconstruction.

Split the independent photographic geometry at the drawing-level slab undersides.
Assign each piece to its floor, retaining its global coordinates, and apply the
same display offset as that floor. Keep roof decks with the floor they support.
Use a separate world-space clipping plane for each section at the existing 1.1 m
cutaway height; clip meshes and surface seams together. Cut sections remain open
without extra generated caps. Return complete facade sections when Cutaway is off.

Keep the interior assembly and its controls available. Preserve every checkbox
choice when toggling the facade or navigating. Individual above-ground floors
show their own shell section; basement views have no invented exterior. Source
plans hide the facade. Fit the visible interior and facade bounds together.

Exterior scene schema 1.1.0 adds floor-keyed pieces while retaining the original
unsplit geometry and existing input formats. Tests check masonry conservation,
slab ownership, slope slicing, per-floor offsets/clipping and control independence.
Source geometry, room elevations, annotations and frozen published reviews remain
unchanged. Rear/roof uncertainty from the photographic study still applies.
