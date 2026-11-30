# 0005: Floor-scoped review dependencies and independent floor registration

- Date: 2026-11-30
- Status: Accepted for second-floor continuation; architectural review pending
- Extends: decision 0004 without changing the established coordinate frames or schema 1.0.0

## Context

The first pilot hashes the complete floors.json into every correction basis. Registering floor 2 would therefore stale unrelated first-floor reviews. Selected-floor extraction also replaces the manifest/report floor list, and the review regeneration route is limited to floor 1. These assumptions must be removed before adding another floor.

## Decision

Use pipeline version 1.1.0 with unchanged metadata schema 1.0.0. Compute correction checksums from a canonical floor-scoped payload: selected floor frame, building frame, SVG/trace source checksums and stable bindings. Operational enablement and other floors' registrations are excluded. Changes to the selected frame or source still require explicit reconciliation.

Legacy checksums are accepted only by an explicit migration command after verifying their source/configuration checksum and pinned geometry/labels. Retain original geometry, reviewer, notes, confidence/status and prior records in history; record old/new bases and legacy floors snapshot checksum. When a caller supplies an older floors.json snapshot, require the selected floor's frame to match the current one. Never treat a stale checksum as permission to silently rebase a correction. The actual first-floor correction list was empty at migration; its zero-record audit is retained.

Aggregate manifests and processing reports collect every completed floor, even when regenerating just one. No earlier floor's artifacts or reviews are rewritten by another floor's extraction. The review API operates only on explicitly enabled, registered floors; source uncertainties remain separate from application enablement.

Fit floor 2 independently to measured existing colored trace edges, using positive axis-aligned scales/translations and withheld check points. This avoids imposing unneeded rotation/skew from subpixel JPEG noise. Store measurements, fitting inputs, residuals and source hashes; do not label this as an independent architectural survey. Reuse the existing estimated XY feet grid through a metric adapter, while retaining an unresolved second-floor Z elevation.

## Consequences

Other floors can be registered sequentially without destroying valid first-floor corrections. First-floor metadata requires a one-time basis refresh; its trace/mask/context/SVG pixels and geometry remain unchanged. Existing unlabelled circulation and elevator outlines remain distinct, and no solid floor or doorway is inferred. Floor 2 is available for review; remaining floors retain their gates.
