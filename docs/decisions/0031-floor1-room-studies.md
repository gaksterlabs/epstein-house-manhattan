# 0031: Floor 1 room studies and shared overview

Date: 2026-12-14. Status: accepted for local previews.

## Context

A/B/D had dedicated room studies, while C/E/F/G/H/I and the shared floor spaces
needed furnishing and opening review. The source room outlines are approximate:
some doorway reveals and window bays lie outside them. Current authored
corrections must take precedence over old legacy geometry. Building-only
footprints do not supply heights or fitted-furniture details.

## Decision

Add explicit reconstruction configs for the six remaining rooms and selected
shared fittings. Reuse the offline room viewer and snapshot contract. Optional
`space_ids` reads current saved physical geometry; optional shell extensions,
opening return hosts and object footprint cutouts remain separate from authored
records. Runtime furnishing geometry follows configured display roles rather
than classifying source labels. An optional furnishing module supplies reusable
schematic models for vanities, tables, chairs, kitchen fittings, cupboards and
coat rails without adding dependencies or photo textures.

Build all nine rooms from one frozen annotation transaction. The master floor
snapshot stores that annotation/history payload once, with frozen configs and
physical geometry. It has its own version 1.0.0 kind and replay command. Room
snapshot formats remain compatible. Check source hashes around capture so
concurrent saves fail explicitly instead of producing mixed plan geometry.

The overview replaces shared structural walls within dedicated room areas with
those rooms' detailed hosts, unions the resulting height layers, retains the
elevator opening and adds selected shared furnishings and candidate openings.
Keep the grand-stair geometry and local hall bounds separate so its decoration,
gallery and inspection views do not expand across the full floor. Link the
overview and individual studies with local file navigation and room labels.

## Consequences

The owner can rebuild/open all F1 studies with one Windows launcher and review
each room beside its photos. Room I's approximately 20 cm legacy discrepancy
remains visible while the authored correction is retained. Shared-space
partitions, heights and materials remain estimates; this is not a surveyed shell
or constrained walkthrough. Detailed service and lowered-entry stair flights
remain outside this pass. No annotation, camera, spatial adapter, source file or
original building export is modified.
