# Addendum 01 — Source Authority, Architectural Uncertainty and Room Identification

This addendum supplements the previously supplied Room Extraction and Spatial Reference Framework specification.

Where a conflict exists, the requirements in this addendum take precedence.

## 1. Available floorplan source assets

The following paired source assets are available in `house-plan/_base-floorplans/`:

| Level | Vector source | Raster reference |
|---|---|---|
| Cellar | cellar_plan.svg | cellar_trace_check.jpg |
| Floor 1 | floor1_plan.svg | floor1_trace_check.jpg |
| Floor 2 | floor2_plan.svg | floor2_trace_check.jpg |
| Floor 3 | floor3_plan.svg | floor3_trace_check.jpg |
| Floor 4 | floor4_plan.svg | floor4_trace_check.jpg |
| Floor 5 | floor5_plan.svg | floor5_trace_check.jpg |
| Floor 6 | floor6_plan.svg | floor6_trace_check.jpg |

These assets are already present within the repository.

The trace-check images contain the original architectural drawings, handwritten room identifiers and overlaid traced geometry.

All source floorplans share the same general orientation, with East 71st Street at the bottom.

## 2. Source authority

Different sources are authoritative for different aspects of the reconstruction.

### 2.1 SVG files

The SVG files are the preferred source for:

- Alphabetical room identifiers.
- Room boundary geometry.
- Existing traced polygons.
- Building footprint geometry.
- Existing spatial classifications.

Where a room identifier is explicitly available in the SVG, use that identifier rather than attempting to recognise the handwritten label in the raster image.

The SVG geometry represents the current state of the tracing effort, not necessarily a complete or independently verified architectural survey.

### 2.2 Trace-check JPG files

The trace-check images are the preferred existing visual reference for:

- Original architectural annotations.
- Door locations.
- Door swing symbology.
- Window locations.
- Architectural dimensions.
- Fireplaces.
- Staircases.
- Built-in cabinetry.
- Internal partitions.
- Historical room descriptions.
- Other architectural details not yet represented in the SVG.

However, the source resolution is poor.

Many architectural details are difficult to distinguish, even during manual human inspection.

Do not assume that the absence of a discernible feature in a trace-check image means that the feature did not exist.

### 2.3 Human-reviewed annotations

The project owner is currently reviewing printed copies of the architectural plans and manually annotating architectural features.

These annotations have not yet been scanned or incorporated into the repository.

The implementation must anticipate their future availability.

Do not require these annotations to be available before implementing room extraction.

### 2.4 EFTA photographs

The EFTA photographs provide additional evidence of:

- Room identities.
- Physical room labels.
- Doors and windows.
- Internal architectural features.
- Historical room appearance.
- Furnishings.
- Modifications to the original architectural layout.

The room labels confirmed through photographic evidence have informed the identifiers used in the existing SVG files.

## 3. Alphabetical room identification

The handwritten room identifiers visible in the original drawings were not consistently written in the same orientation.

Some identifiers are rotated by approximately 90 or 180 degrees.

Consequently, visual interpretation and OCR are unreliable.

For example, a capital H may resemble a capital I when viewed at a different angle or in a low-resolution scan.

Double-letter identifiers are also present.

Examples include:

- AA
- BB
- CC
- DD
- EE
- FF
- GG
- HH
- II
- JJ
- KK
- LL
- MM
- NN
- OO

These examples are not an authoritative enumeration of every room identifier. Discover the actual identifiers from the SVG source files.

### Mandatory requirements

- Source room identifiers from the SVG wherever explicitly available.
- Do not automatically derive identifiers using OCR.
- Do not silently reinterpret a room identifier.
- Do not renumber rooms.
- Do not replace double-letter identifiers with generated sequential identifiers.
- Do not assume labels must be contiguous.
- Do not assume that a repeated identifier is a data-entry error.
- Flag any conflict between source identifiers for human review.

If a room identifier is not available in the SVG, mark it as unresolved rather than guessing.

## 4. Logical rooms versus physical spaces

Inspection of the reference floorplans indicates that a single alphabetical identifier may apply to multiple physical spaces.

For example, a room identifier might encompass:

- A primary room.
- An ensuite bathroom.
- A dressing room.
- A closet.
- An anteroom.
- A connecting space.
- Multiple adjacent or disconnected areas.

Do not assume that every alphabetical room identifier corresponds to exactly one closed polygon.

Introduce a distinction between:

### Logical room group

The original alphabetical designation used in the source material.

Example:

`F5-BB`

### Physical space

An individual spatial component associated with that designation.

Examples:

- `F5-BB-01`
- `F5-BB-02`
- `F5-BB-03`

The original alphabetical identifier must remain unchanged.

Component suffixes are internal project identifiers and must not be represented as original EFTA room labels.

Support:

- One logical room containing one physical space.
- One logical room containing multiple physical spaces.
- Connected and disconnected polygons.
- Physical spaces without an alphabetical identifier.
- Spaces whose classification remains unresolved.

Generate both individual physical-space extracts and combined logical-room extracts where appropriate.

This is particularly important when matching EFTA photographs that may have been classified using a shared alphabetical designation.

## 5. Unlabelled architectural spaces

Not every enclosed or traced area has an alphabetical room identifier.

The floorplans also contain features such as:

- Corridors.
- Entrance halls.
- Landings.
- Stairwells.
- Service staircases.
- Elevator shafts.
- Closets.
- Utility spaces.
- Lightwells.
- Voids.
- Areas potentially open to the floor below.

Retain these areas as distinct spatial entities where supported by the SVG geometry.

Do not assign invented alphabetical room labels.

Use a separate internal identifier convention, for example:

- `F1-UNLABELLED-001`
- `F2-UNLABELLED-003`

Allow an architectural classification to be attached subsequently.

Do not automatically interpret every closed polygon as a habitable room.

In particular, distinguish between:

- Occupied floor area.
- Vertical circulation.
- Structural elements.
- Elevator shafts.
- Voids.
- Open-to-below areas.
- Roof areas.
- Exterior spaces.
- Unknown areas.

Incorrect classification of a void as a solid floor would introduce significant errors into the eventual 3D reconstruction.

## 6. Architectural feature uncertainty

The current architectural reference images are insufficiently clear to guarantee reliable automatic identification of all doors, windows, partitions and other features.

The implementation must support architectural uncertainty as a first-class concept.

Do not invent, complete or automatically regularise architectural details merely because a conventional building layout would suggest their presence.

For every architectural feature, support:

- Feature identifier.
- Feature type.
- Associated floor.
- Associated room or physical space.
- Geometry.
- Source reference.
- Interpretation method.
- Confidence.
- Review status.
- Supporting evidence.
- Alternative interpretations.
- Notes.

Suggested interpretation methods:

- Existing SVG geometry.
- Manual interpretation.
- Architectural drawing interpretation.
- Photographic corroboration.
- Automated detection.
- Geometric inference.

Suggested confidence classifications:

- Unknown.
- Possible.
- Probable.
- Confirmed.
- Conflicting evidence.

Confidence and review status must be separate attributes.

A manually reviewed feature is not necessarily a confirmed feature.

## 7. Doorway interpretation

Doorways are particularly important because they will be used both for spatial connectivity and photographic matching.

The architectural drawings may represent doors using:

- Door leaf lines.
- Swing arcs.
- Openings in walls.
- Double-door symbology.
- Sliding-door symbology.
- Recessed doorway configurations.
- Other historical architectural drafting conventions.

The poor source resolution may make it impossible to determine reliably:

- Whether a door exists.
- The exact opening width.
- The hinge position.
- The direction of swing.
- The door type.
- Whether the door remained present during the period documented by the EFTA photographs.

The data model must allow these attributes to remain independently unresolved.

An approximate doorway location may be known even where the door's swing direction remains unknown.

Do not require complete architectural information before registering a feature.

## 8. Future manually annotated floorplans

The project owner is currently annotating printed copies of the source floorplans.

Anticipate receiving scanned copies of these documents in a later implementation phase.

Establish a non-destructive ingestion and registration process capable of accommodating:

- Different scan resolutions.
- Rotation.
- Translation.
- Scaling.
- Cropping.
- Skew.
- Perspective distortion.
- Handwritten annotations.
- Different paper margins.
- Potentially non-uniform scan distortion.

Allow manual selection of corresponding architectural control points between the existing floorplan and the newly scanned annotation.

Suitable control points may include:

- Building footprint corners.
- Structural wall intersections.
- Stairwell corners.
- Elevator shaft corners.
- Permanent architectural landmarks.

Store the registration transformation and its residual alignment error.

Do not overwrite existing source images with registered or corrected copies.

Preserve the original annotated scan as a separate evidence asset.

## 9. Architectural feature review layer

Maintain architectural feature annotations independently of the current room boundary geometry.

Provide a mechanism for adding, reviewing and correcting architectural features without requiring the original floorplan or SVG to be regenerated.

The review interface should eventually support:

- Drawing doorway locations.
- Identifying door openings.
- Setting hinge positions.
- Setting swing directions.
- Drawing windows.
- Drawing internal partitions.
- Identifying fireplaces.
- Identifying columns.
- Adding architectural landmarks.
- Attaching supporting EFTA photograph references.
- Recording uncertainty.
- Recording competing interpretations.

Allow annotations to be positioned over either the raster floorplan or SVG geometry.

All annotations must be stored in the common floor coordinate system.

## 10. Source image enhancement

Non-destructive image enhancement may be useful when interpreting the existing architectural drawings.

Consider optional viewing modes for:

- Grayscale.
- Contrast enhancement.
- Adaptive thresholding.
- Brightness adjustment.
- Sharpening.
- Colour-channel isolation.
- Inversion.
- Magnification.
- Overlay opacity adjustment.

These enhancements are aids to human interpretation only.

Do not:

- Replace original source images with enhanced versions.
- Treat interpolated pixels as recovered architectural evidence.
- Use generative AI upscaling to establish architectural geometry.
- Automatically invent missing lines, doors or other features.
- Present reconstructed visual details as original evidence.

Where possible, provide a means to inspect the original image alongside the enhanced representation.

## 11. Room extraction revisions

Room extraction must not depend on complete architectural feature identification.

The existing SVG geometry and room identifiers should be sufficient to begin creating room-level reference images.

The room extraction process and the architectural annotation process must be independently executable.

Consider generating the following assets for each logical room:

- `{room_id}_trace.png`
- `{room_id}_geometry.svg`
- `{room_id}_mask.png`
- `{room_id}_context.png`
- `{room_id}_annotated.png`, where annotation data exists
- `room.json`

Where a logical room contains multiple physical spaces, generate additional component-level assets.

Preserve the original orientation in every image.

Support optional orientation indicators in derived presentation assets, but do not burn them into the original evidence images.

## 12. Historical architectural differences

The original architectural drawings and the EFTA photographs may represent different periods in the building's history.

Do not assume that all architectural features documented on the drawings necessarily existed when the EFTA photographs were taken.

The building may have undergone:

- Renovations.
- Changes to internal partitions.
- Doorway alterations.
- Changes in room function.
- Changes to cabinetry.
- Changes to fixtures.
- Other architectural modifications.

Where photographic evidence conflicts with an architectural drawing, preserve both observations.

Support temporal qualifiers where available.

The eventual 3D model should distinguish between historical architectural design and the physical configuration supported by the target photographic evidence.

## 13. Revised implementation priorities

The immediate priority remains:

1. Inspect the existing SVG files and determine their actual structure.
2. Extract room identifiers directly from the SVG.
3. Associate those identifiers with existing traced geometry.
4. Identify repeated identifiers and possible multi-space logical room groups.
5. Implement deterministic room extraction.
6. Generate first-floor room reference images.
7. Generate room metadata.
8. Generate validation overlays and contact sheets.
9. Document unresolved architectural features.
10. Prepare for future ingestion of manually annotated floorplans.

Do not delay room extraction because doorways, windows or other architectural features cannot yet be reliably identified.

Do not undertake a speculative architectural reconstruction to compensate for missing information.

The room extraction pipeline is primarily intended to establish a reliable spatial reference catalogue for subsequent EFTA photographic matching.

Architectural enrichment, photographic orientation estimation and textured 3D reconstruction will proceed incrementally as additional evidence becomes available.

## 14. Additional acceptance criteria

The implementation must demonstrate that:

- Room identifiers are obtained from the SVG rather than guessed from handwritten raster labels.
- Double-letter identifiers are correctly retained.
- Repeated identifiers can be represented without collisions.
- Multiple physical spaces can be associated with a logical room group.
- Unlabelled spaces are not silently discarded.
- Unresolved architectural features do not prevent room extraction.
- Existing source assets remain unchanged.
- Manual corrections survive regeneration.
- Future annotated floorplan scans can be incorporated without redesigning the core room model.
- Every architectural interpretation can be traced to supporting evidence.

Review these additional requirements against the original specification and revise the implementation plan accordingly.

Document any conflicts or limitations discovered in the actual repository before proceeding.