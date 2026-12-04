# 0015: Rectangular flooring areas within physical rooms

- Date: 2026-12-04
- Status: Accepted; floor-covering schema 1.1.0, reads 1.0.0
- Extends: decision 0014

## Context

Some defined physical rooms include multiple materials, such as a tiled toilet section. Replacing or splitting the source room would disturb its existing spatial/evidence identity. The owner approved independent rectangular flooring patches over a room's base covering.

## Decision

Add an optional `areas` map to the existing portable floor-covering JSON. Each area has an opaque stable ID, immutable parent room/floor association, a mutable name, an axis-aligned native-pixel rectangle and the existing reusable asset/settings/provenance/frame fields. Each area has its own revision and deletion tombstone. A rectangle can be saved before assigning an image. Base-room save/remove operations preserve all areas; area operations preserve the base covering. Read schema 1.0.0 without rewriting; only successful writes advance the document to 1.1.0 and add the optional map.

Draw each area's repeating texture above base coverings using a rectangle clipped to the existing parent room path, with even-odd clipping for holes. Keep textures below all existing annotations and out of pointer hit testing. Newer areas render above older areas. An explicit flooring-area edit mode captures plan gestures before annotation handlers, with corner outlines/handles in a separate transient overlay. Finishing/hiding the mode restores ordinary plan interaction. Move/resize edits cannot alter room geometry or annotation records.

Reuse the existing image upload/paste/drop, asset deduplication, texture controls, optional provenance and atomic revision-checked autosaves. Source associations remain renderer-independent for later reuse. Report server capability separately from persisted schema so an updated page cannot send area edits to an older server that would interpret them as whole-room assignments.

## Consequences

Different materials can be represented within a physical room without adding architectural claims or changing identifiers. Rectangles follow the plan axes; texture rotation is independent. Polygonal areas, physical material scale and 3D texturing remain outside this change. Assets stay shared and are retained after area deletion. Existing whole-room files remain usable; no source-plan regeneration or migration command is required.
