# Stair reconstruction references

The [service stair reconstruction](service-stair-build.md) now implements the
owner-authorized mixed flight counts in current building and focused previews.
Amber source outlines, estimated plan-fit differences and sampled clearance
remain visible. The top arrival at F7 is provisional; roof-door height is unresolved.

The [service-stair photo and height assessment](service-stair-assessment.md)
checks the owner's proposed sequence against all 84 source photographs, current
core geometry and drawing elevations. Four repeated switchback flights are
plausible vertically on Ground–F4, but conflict with head clearance on shorter
storeys. Turning steps, plan fit and the roof-door elevation remain unresolved;
the assessment predates the owner-authorized estimated flight meshes.

The [bedroom spiral reconstruction](bedroom-spiral.md) now implements the F2–F4
system in current building/focused previews. The owner's lettered regions are
photo-mapping divisions and no longer generate inferred radial walls. Drawing
levels/counts constrain the flights; plan fit and fine details remain estimates.

Owner clarification recorded 2026-12-12. The house has **three distinct stair
systems**: grand stairwell, spiral staircase and service stairs. Each must be
considered across its connected floors. The separation of source photographs
into floor and direction folders is an artefact of the initial project file
organisation, not evidence that the stairs are disconnected architectural units.

## Owner's reference material

| System | Reference | Purpose |
| --- | --- | --- |
| Grand stairwell | Existing grand-stair/mezzanine photographs and plans | Shorter system; the owner did not need a separate photo-assignment sheet. |
| Spiral staircase | [Photo-assignment reference](spiral-stairs_image-assignment-refs.jpg) | Lettered photo details linked to octagonal plans and stair sections, helping relate panelwork, shelving, doorways and viewpoints across the stair. |
| Service stairs | [Photo-assignment reference](service-stairs_image-assignment-refs.png) | Photographs arranged against a continuous stair schematic from Subcellar to Roof, with floor/landing landmarks and gaps explicitly marked. |

The editable [Visio working file](service-%26-spiral-stairs_working.vsdx) is also
preserved here. The two image sheets were visually reviewed on 2026-12-12; the
Visio file is identified as the editable source, not separately interpreted.
These sheets record the owner's working photo associations and orientation
research. Preserve their labels, missing-photo placeholders and uncertainty
marks; they do not independently supply calibrated camera poses, surveyed
flight dimensions or measured tread counts.

The owner further clarified that the service-stair flight counts are a **guess**
derived from the number of photographs between floor labels and matching wall
features. Neither photo count nor schematic repetition establishes the number
of flights or intermediate landings. Resolve those from plans/sections and
photographs before building flight geometry. Tall storeys make a long route
plausible, but do not verify the guessed count.

## Existing catalogue connections

Retain the established system and connection IDs in
[`collections.json`](../../house-plan/_room-evidence/collections.json):

- `GRAND-STAIR`: F1 to the F2 mezzanine.
- `SPIRAL-STAIR`: F2-F3-F4, including the two inter-floor connections.
- `SERVICE-STAIRS`: the existing Subcellar-to-Roof connection chain. Its legacy
  F6-to-Roof record predates the independent F7 plan; the detailed upper route
  still needs reconciliation with that plan and the drawings.

These are the existing catalogue mappings, not new measurements inferred from
the schematic. See the [shared-space documentation](../room-shared-spaces.md)
for source-folder associations and physical-space references.

## Requirement for the next building model

Model each system continuously across its supported levels, including flights,
intermediate landings, floor landings and the surrounding stairwell volume.
**Generate the required openings through floor slabs and ceilings.** The owner
reports that the first model omitted these cavities; adding stair meshes alone
would leave the inter-floor route obstructed.

Distinguish the opening from the solid landing and adjacent floor: do not remove
an entire stair-region footprint indiscriminately. Reconcile opening extents,
flight alignment and headroom with plans, sections and photographs. The next
structural preview should show the stair voids even if detailed treads, railings,
materials and constrained walkthrough navigation follow later.

Use the [blueprint source review](../blueprint-source-review.md) to locate stair
sections, landing details and vertical evidence. No annotation, source-folder
layout, camera assignment or generated model is changed by this note.
