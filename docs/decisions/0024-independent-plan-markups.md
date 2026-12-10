# 0024 — Independent research graphics in the annotation store

Date: 2026-12-10

Status: Accepted

## Context

Research notes and graphics must cross room boundaries without becoming plan
objects, moving cameras, changing architectural definitions or altering floor
coverings. The editor already provides native trace coordinates, a rotated SVG
content group, revision-checked drafts, bulk save, portable exports and backups.

## Decision

Add a separate `markup` persistence kind and client module, with a topmost SVG
layer inside the existing content transform. Reuse the common draft and commit
pipeline without entering camera/furnishing selection. Exclusive annotation
pointer handlers intercept before the existing object handlers, and entering
annotation mode clears the active architectural kind. An annotation tool cannot
interrupt an unfinished architectural gesture. Visibility and locking remain
independent local controls. Styling preferences are browser-local; object styles
are saved in the project database.

Store native endpoints for lines/arrows, unrotated boxes plus rotation for box
shapes, and a separate native target for callouts. This keeps endpoint dragging
and callout text/target movement independent across zoom and display rotation.
Maintain a bounded markup edit history across commits on the current floor;
persist all changes through the existing revision log. No room association or
building-footprint clipping applies.

Database version 4 transactionally widens the annotations table kind constraint;
all old rows are copied verbatim and auxiliary/history tables are preserved.
Existing version 1–3 databases receive a verified backup before migration. Export
1.7.0 adds a `markups` collection and includes their revisions in existing history.

## Consequences

Existing projects load with no graphics and preserve existing authored data.
No new database, save endpoint or coordinate conversion framework is required.
The UI deliberately requires the annotation Select tool for editing graphics.
Undo/redo is current-floor session state; saved revisions and backups survive
restart. Browser tests use disposable annotation storage and compare underlying
research state before and after annotation editing.
