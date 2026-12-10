# 0023 — Reuse photo overrides for room reassignment

Date: 2026-12-10

Status: Accepted

## Context

The owner needs to correct EFTA room assignments, usually within one floor.
The extraction pipeline already overlays authored photograph overrides on
catalogue folder/filename associations. Camera estimates and object links live
independently in the annotation database. Moving source files would disturb
the asset catalogue, provenance and acquisition manifest.

## Decision

The review editor saves room changes to the existing photograph override JSON,
replacing room/collection associations while retaining all unrelated evidence.
Optional room-assignment metadata in that file records revisions, audit history
and undo stack references. Writes validate the prospective catalogue before
atomically replacing the authored file. Expected revisions reject stale tabs.

The live review state rebuilds and caches its photo/collection catalogue using
the same importer as extraction, invalidating on input changes. Room photo IDs
are derived for the live response. Saves refresh client indexes without
reloading geometry or annotation drafts. Full extraction remains the explicit
operation for updating exported room artifacts.

## Consequences

Existing hand-authored overrides continue to work. Undo can restore an earlier
override or the original imported placement after restart or regeneration.
No source-image moves or annotation database migration are needed. A first
state read or reassignment validates the full photo catalogue; later state
reads reuse the cached result. Browser mutation tests isolate the override file.
