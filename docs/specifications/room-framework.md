# Room Extraction and Spatial Reference Framework

## 1. Project context

This repository is an evidence-based 3D reconstruction of the Herbert N. Straus House, located at 9 East 71st Street, Manhattan, New York.

The ultimate objective is to reconstruct the interior of the house as an accurately proportioned, textured 3D model using:

- Architectural floorplans.
- Existing SVG floorplan traces.
- Photographic evidence from the publicly released EFTA documents.
- Architectural features identifiable across multiple photographs.
- Estimated photographic camera positions and orientations.
- Perspective-corrected photographic textures.

The immediate objective is to establish a reproducible room extraction pipeline and a consistent spatial reference framework that will underpin subsequent stages of the reconstruction.

## 2. Initial repository discovery

Project root:

`L:\EPSTEIN\epstein-house-manhattan`

Primary floorplan source directory:

`house-plan\_base-floorplans\`

Source image pattern:

`*_trace_check.jpg`

Before implementing anything:

- Read existing AGENTS.md, README.md and relevant project documentation.
- Inspect the repository structure.
- Identify all available floorplans, corresponding SVG traces and original architectural drawings.
- Understand the existing floor naming conventions.
- Identify any existing geometry, coordinate systems, scaling information or room identifiers.
- Determine how the existing SVG traces are structured.
- Determine whether room boundaries are represented as closed polygons or SVG paths.
- Reuse existing project components wherever practical.

Do not introduce a competing architectural model or coordinate convention unnecessarily.

Do not modify the original source assets.

## 3. Standard building orientation

All existing base floorplan source images have a common orientation, with East 71st Street at the bottom of the image.

The following building-relative orientation shall be adopted:

| Floorplan direction | Geographic direction | Approximate true bearing | Description |
|---|---|---:|---|
| Top | NE | 030° | Rear of building |
| Right | SE | 120° | Side of building |
| Bottom | SW | 210° | East 71st Street frontage |
| Left | NW | 300° | Side of building |

These bearings are approximate and must be configurable at project level rather than hardcoded throughout the application.

All room extracts must retain their original floorplan orientation.

Do not automatically rotate, mirror or otherwise reorient rooms for presentation purposes.

## 4. Common coordinate systems

Establish explicit coordinate systems for the project.

### 4.1 Source image coordinates

- Origin: top-left corner of the source image.
- Positive X: right.
- Positive Y: down.
- Units: pixels.
- Original image dimensions must be preserved in metadata.

### 4.2 Building-local coordinates

Adopt a right-handed, Z-up coordinate system:

- Positive X: SE, across the building.
- Positive Y: NE, towards the rear.
- Positive Z: vertically upwards.
- Units: metres, where reliable scale information is available.

Proposed building origin:

The front-left (southwestern/northwestern sides' intersection) corner of the principal building footprint, at first-floor finished floor elevation.

The first-floor finished floor elevation shall provisionally be Z = 0.

Basement and cellar elevations will consequently have negative Z values.

Inspect existing project geometry before adopting this origin. If a suitable coordinate system already exists, reconcile the proposed convention with it and document the decision.

### 4.3 Coordinate transformations

Provide explicit transformations between:

- Source image pixel coordinates.
- SVG viewBox coordinates.
- Cropped room image coordinates.
- Floor-local coordinates.
- Building-local coordinates.
- Geographic bearing.

Do not assume that separate floorplan scans have identical scales, offsets or alignments.

Store the transformation parameters for each floor independently.

Where scale or alignment cannot be established reliably, retain pixel-based coordinates and mark the metric transformation as unresolved.

## 5. Room extraction pipeline

Develop a reusable utility to process every `*_trace_check.jpg` file in the base floorplan directory.

Each alphabetically labelled room should be extracted as an independent asset.

For example, the first floor contains rooms labelled A through I.

Room extraction should preferentially use existing SVG geometry as the authoritative extraction mask, where appropriate.

### Extraction priority

1. Existing explicitly identified SVG room polygons.
2. Existing closed SVG paths that can be associated with room identifiers.
3. Manually defined polygon masks stored as structured metadata.
4. Assisted detection of room boundaries from trace-check images, subject to human verification.

Do not silently accept automatically inferred boundaries as verified geometry.

Support:

- Rectangular rooms.
- Irregular polygonal rooms.
- Circular rooms.
- Curved walls.
- Alcoves.
- Bay windows.
- Recesses.
- Rooms containing internal structural features.
- Rooms with multiple disconnected mask components, if necessary.

Use actual room boundary masks rather than simple rectangular image crops.

Preserve architectural features including:

- Doorways and door swing annotations.
- Windows.
- Fireplaces.
- Columns.
- Stairs.
- Built-in cabinetry.
- Wall recesses.
- Relevant architectural annotations.

Where the precise boundary is uncertain, flag the room for manual review.

## 6. Room output assets

For each room, generate the following assets where the corresponding source information exists:

### Original architectural plan

`{room_id}_plan.png`

The original architectural drawing cropped to the room.

### Trace-check image

`{room_id}_trace.png`

The trace-check source image cropped to the room.

### Room geometry

`{room_id}_geometry.svg`

An isolated SVG representation of the room geometry.

### Room mask

`{room_id}_mask.png`

A binary mask representing the room boundary.

### Context image

`{room_id}_context.png`

A rectangular crop with configurable surrounding context, showing adjacent walls, doorways and neighbouring spaces where useful.

All corresponding room assets should use a common bounding box and coordinate frame, except where an explicitly documented context margin is applied.

Requirements:

- Preserve native source resolution.
- Do not resample unnecessarily.
- Use transparent PNG backgrounds outside room masks.
- Preserve the original orientation.
- Do not introduce AI-generated architectural details.
- Record all crop offsets.
- Ensure that each room can be repositioned precisely into its parent floorplan.

Only produce assets supported by available source material.

## 7. Directory structure

The following is a proposed structure, subject to reconciliation with existing repository conventions:

```
house-plan/
    _base-floorplans/

    _room-extracts/
        manifest.json

        cellar/
            rooms.json

        basement/
            rooms.json

        floor1/
            rooms.json

            A/
                F1-A_plan.png
                F1-A_trace.png
                F1-A_geometry.svg
                F1-A_mask.png
                F1-A_context.png
                room.json

            B/
                ...

        floor2/
            ...

    _spatial-reference/
        building.json
        floors.json
        coordinate-system.md

    _photo-matches/
        ...

    _textures/
        ...

    _review/
        ...
```

Generated assets should be clearly distinguished from primary-source assets.

Consider whether generated room extracts should be committed to Git or reproducibly generated during project setup, particularly given the existing repository's source asset size.

## 8. Room identifiers

Assign each room a stable, globally unique identifier.

Examples:

- `CELLAR-A`
- `BASEMENT-A`
- `F1-A`
- `F1-B`
- `F2-A`

Adapt these examples to existing project conventions where necessary.

The alphabetical room labels on the source drawings must be preserved.

Do not assume that the same alphabetical label on different floors refers to the same functional space.

Maintain a distinction between:

- Source room label.
- Stable room identifier.
- Known historical room name.
- Inferred room function.
- Alternative names.
- Room identification confidence.

For example, a room may eventually be identified as a library, but its stable room identifier should not change as a consequence.

## 9. Room metadata

Create a machine-readable metadata record for every extracted room.

The following illustrates the desired structure:

```json
{
  "room_id": "F1-F",
  "floor_id": "F1",
  "source_label": "F",
  "room_name": null,
  "room_function": null,
  "source": {
    "trace_image": null,
    "original_image": null,
    "geometry_svg": null,
    "efta_document_id": null,
    "sha256": null
  },
  "source_image_dimensions_px": null,
  "bounding_box_px": null,
  "polygon_px": [],
  "coordinate_transform_id": null,
  "orientation": {
    "top": "NE",
    "right": "SE",
    "bottom": "SW",
    "left": "NW"
  },
  "dimensions_m": null,
  "floor_elevation_m": null,
  "ceiling_height_m": null,
  "walls": [],
  "architectural_features": [],
  "adjacent_rooms": [],
  "photographs": [],
  "provenance": [],
  "review_status": "unreviewed",
  "confidence": "unverified",
  "notes": []
}
```

This is an illustrative schema rather than a rigid requirement.

Consider JSON Schema validation and explicit schema versioning.

Unknown information must remain null or explicitly unresolved rather than being fabricated.

## 10. Wall and architectural feature identifiers

Establish stable identifiers for individual walls, wall segments and architectural features.

A preliminary directional wall naming convention might be:

- `F1-F-NE-01`
- `F1-F-NE-02`
- `F1-F-SE-01`
- `F1-F-SW-01`
- `F1-F-NW-01`

For irregular rooms, multiple segments may occupy the same directional category.

For curved walls, support angular ranges, curves or parametric segments rather than imposing artificial straight walls.

Explicitly distinguish:

- Wall location relative to the room.
- Wall surface inward-facing normal.
- Wall surface outward-facing normal.
- Geographic bearing.
- Camera viewing direction.

These are not interchangeable.

Stable wall identifiers should not change merely because the estimated geographic bearing is refined.

Architectural feature identifiers should support:

- Doors.
- Windows.
- Fireplaces.
- Columns.
- Alcoves.
- Stairs.
- Ceiling features.
- Permanent fixtures.

These features will eventually act as matching landmarks for photographic evidence.

## 11. Room extraction review interface

Provide a lightweight local web interface, or extend an existing project interface if appropriate.

The interface should facilitate efficient review of room extraction quality.

Provide:

- Floor selector.
- Room selector.
- Full-floorplan viewer.
- Room boundary overlays.
- Extracted room preview.
- Toggle between original drawing, trace-check image, geometry and mask.
- Zoom and pan.
- Room identifiers.
- Directional orientation indicators.
- Bounding-box and polygon coordinates.
- Review status.
- Validation warnings.

Where practical, support manual correction of room polygons.

Suggested review statuses:

- Unreviewed.
- Automatically extracted.
- Needs correction.
- Manually corrected.
- Verified.

Manual corrections must be persisted separately from generated outputs so that regeneration does not discard human-reviewed geometry.

Include a contact sheet for each floor showing every room extract in its original orientation.

## 12. Future photographic classification framework

The room extraction pipeline is intended to support subsequent classification of EFTA photographic evidence.

Do not attempt to classify the entire EFTA photographic collection during this implementation phase.

However, establish an extensible data model capable of supporting:

- EFTA document identifier.
- Image identifier and source page.
- Original source URL.
- Image checksum.
- Candidate floor.
- Candidate rooms.
- Confirmed room.
- Visible walls.
- Matched architectural features.
- Estimated camera position.
- Camera viewing bearing.
- Camera yaw, pitch and roll.
- Camera field of view.
- Matching rationale.
- Identification confidence.
- Human review status.

Support multiple candidate room matches rather than forcing premature classification.

Separate camera orientation relative to the building from true geographic bearing.

Store both observed evidence and inferred interpretations.

## 13. Future camera orientation visualisation

The eventual review interface should be able to show a photograph's estimated camera position and direction of view overlaid on the corresponding room plan.

Conceptually, this will include:

- Camera position marker.
- Viewing direction arrow.
- Horizontal field-of-view cone.
- Visible walls.
- Matched architectural landmarks.
- Position and orientation uncertainty.

The underlying data model should accommodate this functionality, even if the complete photographic matching interface is deferred.

## 14. Future 3D texture reconstruction

The extracted room geometry will eventually be used as a constraint for reconstructing interior surfaces.

Ensure that the architecture can later accommodate:

- Wall surface identifiers.
- Floor surfaces.
- Ceiling surfaces.
- UV coordinates.
- Camera projection matrices.
- Perspective correction.
- Image homographies.
- Texture projection.
- Occlusion masks.
- Photographic texture blending.
- Texture coverage maps.
- Multiple photographic sources per surface.

Preserve photographic provenance so that each reconstructed surface can ultimately be traced back to its source photographs.

Explicitly distinguish:

- Verified architectural geometry.
- Photographically documented appearance.
- Inferred geometry.
- Inferred appearance.
- Unknown or undocumented surfaces.

The reconstruction must not present speculative details as established historical facts.

## 15. Implementation requirements

Prefer deterministic, reproducible processing.

Consider suitable libraries such as:

- Pillow for raster image manipulation.
- OpenCV for image analysis and geometric transformations.
- Shapely for polygon operations.
- SVG parsing and rendering libraries appropriate to the existing stack.
- Existing repository geometry and rendering components.

Do not introduce unnecessary dependencies.

Provide a command-line interface supporting operations equivalent to:

```
rooms extract --all
rooms extract --floor floor1
rooms extract --room F1-F
rooms validate --all
rooms contact-sheet --floor floor1
rooms review
```

These commands are illustrative; adopt conventions appropriate to the existing project.

Requirements:

- Idempotent processing.
- Deterministic output.
- Source checksum tracking.
- Incremental regeneration.
- Structured logging.
- Clear validation errors.
- Preservation of manual corrections.
- Non-destructive processing of source files.
- Compatibility with the existing Windows development environment.
- No unnecessary dependence on network access.

## 16. Validation and testing

Implement tests covering:

- Rectangular polygon extraction.
- Irregular polygon extraction.
- Circular and curved room extraction.
- Transparent background generation.
- SVG coordinate transformations.
- Crop offset preservation.
- Image dimension preservation.
- Pixel-to-building coordinate transformations.
- Geographic bearing conversion.
- Stable room identifiers.
- Metadata schema validation.
- Preservation of manually corrected boundaries.

Generate a validation overlay demonstrating that all extracted room masks can be repositioned accurately into their original parent floorplan.

Also detect:

- Missing room identifiers.
- Duplicate identifiers.
- Invalid polygons.
- Unexpected room overlaps.
- Room geometry outside source bounds.
- Missing corresponding source assets.
- Unresolved coordinate transformations.

Produce a processing report identifying successful extractions, warnings and rooms requiring manual intervention.

## 17. Implementation phases

### Phase 1 — Discovery and design

Inspect existing project assets and implementation.

Determine:

- Available floorplans.
- Available SVG traces.
- Existing room geometry.
- Existing coordinate systems.
- Source image resolution and alignment.
- Whether the SVG traces can drive room extraction directly.

Document the findings and proposed implementation.

### Phase 2 — First-floor pilot

Implement the extraction pipeline for the first floor, initially covering rooms A through I.

Generate:

- Individual room extracts.
- Room masks.
- Room metadata.
- Isolated geometry where available.
- Contact sheet.
- Full-floorplan validation overlay.

Use the first floor to establish and validate the conventions before processing the other floors.

### Phase 3 — Review interface

Implement the room extraction review interface.

Ensure that uncertain boundaries can be identified and corrected efficiently.

### Phase 4 — All-floor processing

Once the first-floor pipeline has been reviewed and validated, extend processing to all available floorplans.

### Phase 5 — Photographic matching preparation

Establish the metadata structures and interfaces necessary to support EFTA photograph classification and camera orientation estimation.

## 18. Immediate deliverables

Begin with repository discovery and the first-floor pilot.

Deliver:

1. Repository discovery findings.
2. Architecture and implementation plan.
3. Documented spatial coordinate conventions.
4. Room extraction utility.
5. First-floor room extracts A through I, subject to source validation.
6. Room metadata and validation schemas.
7. First-floor contact sheet.
8. Full-floorplan reconstruction overlay.
9. Automated tests.
10. Updated project documentation.
11. A list of unresolved architectural or source-data issues.

Pause for review after the first-floor pilot, before undertaking bulk extraction of the remaining floors.

Do not commit or push changes without explicit approval.

The governing principle throughout this project is reproducible, evidence-based reconstruction with traceable provenance. Never silently substitute inferred architectural details for documented evidence.