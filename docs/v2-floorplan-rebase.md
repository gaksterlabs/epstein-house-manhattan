# V2 floor plan re-base

Status: phase 3 (data migration) on branch `feat/v2-floorplan-rebase`. The
live annotation database is unchanged until the owner approves the swap.

## What changed

Every level now uses one shared frame: the straightened v2 plans in
`house-plan/_base-floorplans-v2/`.

| Property | Value |
| --- | --- |
| Frame size | 1,600 × 2,800 px for every level |
| Scale | 24 px per ft |
| Footprint (50 ft × 92 ft 2 in) | x 199.5–1399.5 px, y 391.5 (rear) – 2603.5 px (street) |
| Master plan per floor | The FBI-markup plan, without guides (`9E71-*-fbimarkup-noguides.png`, or the only plan for Cellar, Subcellar, F7 and Roof) |
| Overlays | Every other plan, such as unmarked, demolition and air-conditioning plans. Display only. |
| Guides | `Guides-template.png`, drawn over any plan with the ruler button, **Show measurement guides** |

Saved positions always use the master plan. Overlays never move saved data.

## How the data moved

`tools/rebase_v2.py` measured a warp for each level and moved every saved
coordinate through it.

1. **Warp.** SIFT features matched the old editor image (which was registered
   into the old trace frame) to the v2 master plan. The model is a homography
   plus a smoothed residual grid. On 20% of matches held out from the fit, the
   median error is 0.1–0.4 px and the 95th percentile is 1.6 px or less (under
   1 in). The warps are in `house-plan/_spatial-reference/v2-rebase/`, with
   their hold-out errors.
2. **Metric model.** SVG → metres is unchanged exactly. `svg_to_source` is
   refitted from the warped registration points, and `source_to_floor` is
   recomputed so that their composition equals the old one. Saved pixels
   therefore map to the same metres as before, to within the warp residual.
   Old frame rotations (up to 0.9° on F6) are removed.
3. **Rooms.** Every room outline is now explicit in the v2 frame. Corrections
   and authored boundaries were warped. SVG-derived outlines were warped into
   new corrections by reviewer `v2-rebase`, with their review status kept.
   SVG files and their stable bindings are unchanged.
4. **Straight edges (snap).** The old photos had small rotations that varied
   across each sheet (up to about 1°). A plain warp would tilt every drawn
   vertical or horizontal edge and open small gaps between walls, doors and
   rooms that met before. Each floor therefore has a *snap*, stored with its
   warp as `rectilinear_snap`:
   - Every axis-aligned edge of rooms, walls, doors and fittings stays
     axis-aligned.
   - Edges that were within 1 px of each other, with touching spans, move by
     one shared shift, so they stay flush with the same gap.
   - Other points (cameras, slanted lines, polygon vertices) take the nearby
     edges' straightening, weighted by inverse distance and fading out by
     8 ft. A door keeps its gap to the wall beside it.
   - The largest change from the plain warp is 6.2 px (about 3 in), on a short
     F2 edge in the long front-wall line. Most floors stay under 4 px.
5. **Annotations.** Cameras, objects and markups, including every revision in
   the history, moved through the snap. Camera headings and cone lengths
   follow the local rotation and scale. Rotated rectangles keep their angle.
6. **Structured specs.** A staircase, a room study or a street door holds exact
   relations between its own points (shared flight ends, touching landings).
   Each such group moves through one axis-aligned fit of the snap over its
   extent. A group whose fit strays more than 2 px from the snap moves point
   by point instead. Flight widths scale across their flight.
7. **Other data.** Floor coverings, `_reconstruction/*` trace-pixel fields,
   level-study landmarks, the Cellar 2019 layout frame, registration files and
   the F5 A-106 calibration pairs (trace side only) moved through the same
   snaps. Sheet-pixel data (A-106, A-107 sheets) and SVG units are unchanged.
8. **Legacy model.** The old 3D viewer model was fitted to the old trace. When
   a room study loads it, its room outlines, wall bands and landmark targets
   now pass through the old adapter, the snap and the new adapter. Comparisons
   with it therefore measure the same thing as before. Its idealised
   50 × 92.5 ft slab is not moved.
9. **File layout.** JSON files keep their original layout and line endings.
   Only changed values differ.
10. **Frame records.** Each level has `v2-rebase/<level>-frame.json`. It pins
    the master plan's SHA-256 and the frame size. The legacy
    `*-editor-reference.json` recipes are unchanged: they still describe how the
    old editor images were made. Files that named a reference for its frame
    (`floor6-alignment.json`) now name the frame record.
11. **Tolerance adjustments.** Two authored tolerances sat exactly on their
    limit, and the straightening moved them past it by under 1 mm. The tool
    records each change in its report (`adjustments`):
    - `room-f.json` `display_estimates.binding_tolerance_m`: 0.34 → 0.35 m.
      Door 19 sat 0.3 px inside its wall binding and is now 0.02 px outside.
    - `floor2.json` `grand_stair_landing.passage_extension_m`: 0.25 → 0.26 m.
      The Room D gallery passage now falls 0.4 mm short of the floor without it.
    - `room-u.json`: the partition ends are re-fitted to the snapped room
      outline (0.582 and 1.112 m).

## Adding an overlay

Add an entry to the floor's `editor_layers` in
`house-plan/_spatial-reference/floors.json`. The image must be 1,600 × 2,800 px
and aligned to the footprint guide.

```json
{"id": "electrical", "label": "Electrical plan (overlay)", "kind": "overlay",
 "image": "house-plan/_base-floorplans-v2/9E71-2nd-electrical-noguides.png",
 "note": "Display-only overlay on the FBI-marked master plan."}
```

To offer it automatically on the next migration run, add it to `OVERLAYS` in
`tools/rebase_v2.py` as well.

## Replacing a master plan image

Annotations pin the SHA-256 of the master plan. A re-export of the same plan
with different bytes makes saved data read as stale. Keep master plan files
unchanged once data is saved against them. Ask for a frame re-bind if a master
plan must change.

## Known limits

- The metric model keeps the old per-floor scale. The v2 plans are more
  accurate (for example, the old F5 frame was about 7% too deep). Adopting the
  true 24 px per ft scale is a separate, later step with its own 3D review.
- The Cellar 2019 layout keeps its old feet → pixel fit (now 23.6 × 22.7 px per
  ft). It moves to 24 px per ft with the step above.
- The F2 front wall sits about 0.6–0.9 ft behind F1 and F3 on the v2 plans.
  This is unverified.
- The F5 A-106 calibration moved a little. Check RMS went from 3.10 to 3.45 px
  and the largest check error from 7.2 to 10.0 px. Control RMS improved from
  2.59 to 2.40 px. The snap fits better than the plain warp (3.61 px).
- The F5 frame skew reads 1.11° at the canvas corners and 0.88° over the
  footprint.
- The F6-to-F5 alignment offsets moved by 4.5 cm or less: lift 6.5 → 11.0 cm,
  stair 23.9 → 20.4 cm, court 27.0 → 27.9 cm. The terrace setback moved
  2.29 → 2.31 m. The tests record the old values beside the new ones.
- Revision history moved with the snap. An old revision restored from before
  the migration's backup would sit in the old frame.

## Subcellar plant trace (2026-12-29)

The rebase did not move `house-plan/_reconstruction/subcellar-mechanical.json`. Its
points stay in the old cropped M-101 editor frame. Without a fix, the building view
placed the plant rotated and squeezed into one corner. `building.json`
`subcellar_mechanical.warp` now names `v2-rebase/subcellar.json`, and
`subcellar_mechanical.building_layer` sends each point through that forward warp
before the Subcellar registration. The trace file and its editor are unchanged.
