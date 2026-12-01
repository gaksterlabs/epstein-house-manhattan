# 0007: Shared photo collections and connections outside room geometry

- Date: 2026-12-01
- Status: Accepted; pipeline 1.3.0, project release 2.6.0
- Extends: decisions 0004–0006; existing room/evidence schema 1.0.0 remains compatible

## Context

Owner-organized photographs include general floor areas, exterior/entryway collections, a grand stairwell and mezzanine, directional service-stair folders, a spiral staircase and Subcellar photographs. Room-label-only associations cannot express these groups. Previously an unlabelled-space selection showed every candidate photograph on its floor, which could imply a more specific association than was established. The owner supplied physical-space mappings, up/down folder context and an annotated cellar crop on 2026-12-01.

## Decision

Keep original room IDs, SVG boundaries, coordinate frames, correction bases and imported logical-group associations. Store photo collections, physical-space references, shared stair systems, adjacent-level connections and unplanned reference levels in a separate authored `house-plan/_room-evidence/collections.json`, validated with schema 1.0.0 in `schemas/collections.schema.json`. Pipeline 1.3.0 adds optional photo `collection_memberships` and room `photograph_collection_ids`; earlier schema-1.0.0 records remain valid.

Every membership states its scope: physical-space reference, whole-system reference, connection, building, level, floor context or unlocated. Owner identification of a photographed space does not set the camera-containing room, visible-space identities or camera pose. A directional folder describes an owner-associated traversal/view context between two levels; it does not solve a true bearing, establish photograph order or fix a camera to either landing. Opposite-direction folders share one connection. Parent collection aggregation deduplicates photographs and preserves source-folder subgroups. Authored per-image overrides retain precedence.

Floor catch-alls preserve non-room folder placement, including filename-based room references and unresolved designations such as cellar PP. They are reference collections with null geometry. They do not subtract room outlines from a raster rectangle or convert uncovered areas into rooms, slabs or navigation surfaces.

Subcellar and Roof are reference levels with null floorplan, elevation and geometry. The owner-supplied cellar service-stair crop retains its exact bytes, checksum and approximate red rectangle in the crop's own pixels. Its transform into the cellar trace remains null. No physical stair ID or registered polygon is manufactured from the crop. The old SVG descriptions are retained alongside the owner's grand/spiral/service-stair identifications.

## Consequences

The review page can browse collections separately from selected room geometry, filter original folders, highlight existing linked regions and follow connections. It hides room editing while a collection is selected and labels the plan's actual scope. Unmapped physical-space selections explicitly show general floor references rather than all room photographs. Whole-system and connection photos remain visibly broader than a particular component.

This supplies documented connectivity for later camera localization and 3D reconstruction. Metric inter-floor registration, openings, heights, stair meshes, collision surfaces, texture projection and headset navigation require further evidence and modelling. Connectivity alone is not traversability. No bulk photographic recognition or camera solving is introduced.
