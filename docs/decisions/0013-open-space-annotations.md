# 0013: Rectangular open-space annotations

- Date: 2026-12-03
- Status: Accepted; annotation/export schema 1.4.0, unchanged SQLite schema version 1
- Extends: decisions 0008, 0010 and 0012

## Decision

Add `open_space` to the plan-object shape types for photo-supported passages and clear areas where the original plan appears solid. Store four ordered, unclosed rectangle vertices in native trace pixels. Reuse rectangle drawing, rotation, constrained resizing, duplication, names, photo links, confidence, notes and saved history. Default names use `OpenSpace_01`; shortcut 0 selects the tool. Placement focuses the name field with its suggested name selected.

Use a pale white `#ffffffd9` fill with a dashed teal `#007f86` outline. This visually softens solid-looking source marks while retaining an explicit annotation boundary. Render authored walls first, open spaces next, and furnishings/door/window symbols above them so those objects remain visible and selectable. Keep source images and room boundaries intact.

Preserve the existing SQLite `furnishing` kind and `furnishings` export collection. Export schema 1.4.0 advertises the additional shape without rewriting existing data or requiring a database migration. Restart running review servers to load the expanded validator. Reconstruction accepts schema 1.3.0 and 1.4.0 snapshots and retains selected open-space records as plan evidence, excluding them from solid display geometry.

## Consequences

Owners can record an open passage separately from a furnishing, solid wall or door swing. The annotation does not imply a floor void or open-to-below area, and does not yet define an opening height, wall binding or 3D cut. Those require explicit reconstruction decisions. Photo links preserve the evidence behind the interpretation.
