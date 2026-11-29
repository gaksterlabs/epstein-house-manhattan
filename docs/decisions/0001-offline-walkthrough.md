# 0001: Self-contained walkthrough over the existing traced model

- Date: 2026-11-28
- Status: Accepted

## Context

The supplied HTML already embeds Three.js r128, OrbitControls, seven floor meshes and their presentation controls. The traced JSON supplies room/search-zone polygons. Interior door openings are absent, and several slabs contain shaft/stair voids. The requested outcome is a portable human-height walkthrough with keyboard floor changes and a current zone indicator.

## Decision

Extend the existing HTML with first-person camera controls, keeping all dependencies and navigation data embedded. Use the original plan coordinates in feet, converting the 1.65 m eye height to feet and mapping plan north to rendering -Z. Follow the existing entrance slabs and shallow steps.

Use point-in-polygon membership in the original traced room boundaries for the zone indicator. Preserve repeated and empty codes. Never assign a nearest zone to a corridor or missing trace. Store a compact embedded copy of these boundaries, refreshed from the source JSON by `tools/embed_walk_data.py`.

Constrain movement to supported floor surfaces and maintain a 0.6 ft body margin at slab edges and voids. Subdivide movement into steps no longer than 0.2 ft so a long input interval cannot tunnel across a shaft. Permit passage through partitions because the model has no interior doors; explain this in the interface and fade walls while the camera is inside them. Do not invent doorway locations.

Show the current floor at its original elevation with full wall height and no spread. Save and restore orbit camera state; preserve the user's visibility, wall-height and spread settings. Use keyboard floor changes and safe relocation rather than introducing speculative stairs or lifts. Keep the GLB/DAE exports unchanged.

## Consequences

The viewer still works directly from a single local HTML file. Walking enables inspection of the traced spaces, but does not validate circulation routes or source-plan accuracy. Search zones may cover multiple rooms. The missing ceilings, furniture and doors remain limitations of the original reconstruction.

Pure geometry functions can be verified in Node without WebGL. A separate hidden Chromium test exercises the complete rendering and interaction flow using a temporary instrumented page, avoiding production debug hooks or third-party test dependencies.
