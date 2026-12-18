# Room floor covering reference layer

- Specification version: 1.2.0
- Request received: 2026-12-04
- Updated: 2026-12-05, optional single-image stretching
- Data schema: [floor-coverings.schema.json](../../schemas/floor-coverings.schema.json), 1.2.0 (reads 1.0.0/1.1.0)
- Usage and limits: [Floor covering references](../floor-coverings.md)

## Requirements

1. Assign a still screenshot/image to an existing physical room through native Ctrl+V, upload or drag/drop. Preview, replace, remove and reuse project images. Preserve text input and existing editing operations.
2. Stretch the supplied image by default for new coverings, with optional tiling, within existing room geometry, supporting irregular polygons, holes and disconnected components. Keep images anchored in native floor coordinates through zoom and pan. Render below all existing object, boundary, label, annotation and handle overlays, with no mouse hit targets.
3. Add an independent Floor Coverings visibility control and global 0%–100% opacity. T may toggle the layer under the editor's established shortcut rules. Hiding it must retain assignments and leave existing rectangles editable.
4. Provide immediate per-room tile scale, rotation, opacity and X/Y offset changes, rendering reset, replacement and removal.
5. Persist original image bytes as project-managed, relative-path assets; deduplicate identical supplied bytes and associate assignments with stable floor/physical-space IDs. Keep portable versioned configuration separate from generated outputs and private annotation storage. Existing projects must load without a migration.
6. Accept optional EFTA document/image ID, source filename, notes and Confirmed/Probable/Speculative identification confidence. Treat every sample as an approximate source-image reference, not independently verified architectural evidence.
7. Keep assets and associations independent of the 2D SVG implementation for future reconstruction use. Do not implement new 3D behavior.
8. Do not change, reposition, replace or regenerate source blueprints, room geometry/IDs, existing rectangles or annotations.
9. Allow rectangular flooring areas within a physical room for sections with different materials. Each area has independent image/settings/provenance, can be drawn, selected, moved, corner-resized and removed, and is clipped to its parent room above the base covering. Preserve stable parent IDs and original geometry. Area editing must be explicit and leave existing annotation operations available outside that mode.
10. Offer Tile and Stretch per room/area, defaulting to Stretch for new coverings and Reset rendering. Stretch maps one image to the room's axis-aligned bounds (including all components) or the area's rectangle, changing image proportions as needed and retaining the original geometry/hole clipping. Rotate around the image centre and apply offsets within the fixed clip, allowing uncovered edges. Ignore but retain tile scale in Stretch. Missing `image_fit` in existing saved data means Tile; subsequent saves that omit it retain the saved mode. Save the choice with existing revision checks, retaining it after reload/restart.

11. Added 2026-12-18, replacing the 3D limit in requirement 7 for previews only. Show each room and area covering in the room, floor and building 3D previews as a plan-view material that keeps the snip's colour and pattern, at a real size in plan metres. Map materials by snip in a catalogue separate from the editor data. Keep aerial roof snips and one-off designs as their own image. Leave the editor, saved assignments, snip images, scene data and frozen snapshots unchanged. See [decision 0045](../decisions/0045-plan-view-floor-materials.md).

## Acceptance and verification

The primary path is Windows Snipping Tool → select physical room → Ctrl+V → stretched clipped image, with Tile available for repetition. Native browser tests verify that path, independent layer/room opacity, transformations, existing object editing, source provenance and server-restart durability. Rasterized SVG checks cover repetition, irregular clipping, holes and disconnected components. Disposable-project Python tests verify original-byte preservation, reuse, stable IDs/frames, backward-compatible empty state, settings validation, stale revision rejection, isolated storage and unchanged source bytes. User documentation and ADR 0014 record persistence, evidence limitations and sharing conventions.

Stretch coverage additionally rasterizes single-image room/area fills with non-square bounds and nonzero origins, checks holes/disconnected components and fixed area clipping, switches back to the retained tile scale, verifies zoom/pan stability, persistence and reset, and rejects unknown fit modes without writing data. ADR 0016 records fit semantics and schema compatibility.
