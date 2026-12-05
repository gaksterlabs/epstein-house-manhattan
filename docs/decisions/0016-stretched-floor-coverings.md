# 0016: Optional stretched floor-covering images

- Date: 2026-12-05
- Status: Accepted; floor-covering schema 1.2.0, reads 1.0.0/1.1.0
- Extends: decisions 0014 and 0015

## Context

Some flooring references represent a complete room or section rather than a repeating sample. The owner requested stretching the applied image as an alternative to tiling.

## Decision

Add an optional `settings.image_fit` choice, `tile` or `stretch`, for each room/area. Following the owner's default preference, new coverings explicitly use Stretch. Missing values in existing saved records use Tile, preserving their appearance. If a save omits fit, keep the previous mode (Tile for legacy records) or use Stretch for a new record. The schema's absent-field default remains Tile for compatibility with saved data. Validate the choice on save; successful writes advance the document to 1.2.0. Reads never rewrite older files or existing assignments. Report server support separately so the page can disable the new control until the server is restarted.

In Stretch, render one SVG image with independent width/height fitting the axis-aligned bounds of the entire room geometry, including disconnected components, or the area's explicit rectangle. Use `preserveAspectRatio="none"`. Clip through the unchanged even-odd room path, with an additional fixed rectangle clip for areas. Rotate the image around its centre, then translate it by existing offsets; opacity continues to multiply layer opacity. Rotation/offsets may reveal unfilled edges. Keep tile scale stored but disable its control in Stretch. Switching back restores it; Reset rendering returns all settings to the Stretch defaults.

## Consequences

Room identity, geometry, original image bytes, existing layering and annotation behavior stay intact. Stretch can distort source proportions and remains an approximate visual reference. No dependencies or 3D behavior are added. Raster tests verify single-image rendering, independent dimension fitting, clipping and stable zoom/pan; persistence tests cover both modes and older settings without `image_fit`.
