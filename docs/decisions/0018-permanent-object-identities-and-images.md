# 0018: Permanent object IDs and database-backed reference images

Date: 2026-12-08. Status: accepted.

## Context

Object names change as the owner identifies furnishings. External notes need a short, permanent citation key. Each object also needs a single pasted screenshot with a small visible preview and an enlarged view from the Object Index. Existing internal annotation keys are already referenced by history, photo evidence and reconstruction configuration.

## Decision

Retain internal annotation keys and add `Object_####` public IDs through a SQLite `AUTOINCREMENT` registry. Allocate on first successful save; retain entries for deleted objects and inject the same identity into historical reads. Migration backs up the version-1 database and assigns IDs in original creation order without rewriting annotation/history rows. Export schema becomes 1.5.0 and database schema becomes 2. Reconstruction reads both database versions.

Store validated original image bytes and small thumbnails in a separate immutable database table keyed by SHA-256. The object saves only one optional hash using existing drafts, revisions, undo and conflict checks. This keeps images, IDs and their history together in SQLite backups; history-bearing JSON exports embed referenced original images. Imports are validated with the same helper used by floor-covering images. Object pastes are scoped to notes/reference controls, preserving plan paste behavior.

## Consequences

Renaming, deleting and restoring cannot renumber an object; duplicates get a separate number. SQLite backup/restore retains the whole identity/image state. Image history increases database/export size and is deliberately retained. The new database format requires the upgraded server; older servers refuse its version. Four digits are padding, so the sequence continues beyond 9999. IDs are scoped to the database lineage; restoring a past database backup also restores its historical sequence. See [the full contract](../specifications/object-references.md).
