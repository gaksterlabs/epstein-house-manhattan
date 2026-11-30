# 0004: Reuse traced zones with explicit spatial adapters

- Date: 2026-11-30
- Status: Accepted for pilot; architectural registration awaits human review

## Decision

Reuse the existing geometry JSON and source SVGs. Do not alter the viewer or exported meshes. Building-local coordinates are right-handed, metres, Z-up: +X SE (across), +Y NE (rear), +Z up. Keep the existing front-left building/property-line origin horizontally. First-floor main finished floor provisionally becomes Z=0. Legacy feet XYZ maps to `(0.3048*x, 0.3048*y, 0.3048*(z-9.5))`; the viewer's Y-up coordinates `(x,z,-y)` require the corresponding axis permutation. The lowered entry remains below the main first-floor reference; one floor elevation does not flatten that geometry.

Store approximate rear bearing 30° once in building configuration; derive other directions. Use per-floor affine SVG→image and image→floor-local transforms, with a separate floor→building transform. Unknown registrations stay null. Estimated metric transforms carry explicit status and provenance, never verified dimensions. Native rasters are cropped without resampling; an unregistered original photograph is referenced but produces no misleading aligned plan crop.

Logical room IDs follow existing SVG letters, prefixed F1 etc.; functions/names may change independently. Physical components have internal suffixes (-01 etc.) and unlabelled entities use UNLABELLED tokens with null source labels. Repeated source labels are grouped, never renumbered. Wall/surface/feature IDs use stable opaque sequence tokens rather than mutable bearings. Empty wall/feature arrays mean not catalogued, not absent. Photo/surface schemas separate observed evidence, inferred interpretations, coordinate frames, uncertainty and provenance. Existing folder associations are imported as owner-supplied placement assertions, and never taken as evidence of camera position. Owner-reported direct sign evidence records its reporting authority and review state.

Geometry corrections and review decisions are authored inputs outside generated outputs, bound to source/configuration checksums. Verified status requires a recorded reviewer and a note. Saving a changed boundary cannot silently retain verified status. Generated outputs never write their corrections back to source SVGs.

## Consequences

The first pilot preserves legacy model compatibility and documents discrepancies. Search zones are extraction units, not assertions about historical room use. Other floors remain inventoried but gated pending pilot review. Native pixel evidence survives even where metric or photograph registration is unresolved. SVG curve commands are preserved for unchanged boundaries; raster masks use a documented subpixel approximation.
