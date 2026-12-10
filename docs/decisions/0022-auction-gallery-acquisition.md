# 0022: Explicit auction gallery adapters and resumable original images

Date: 2026-12-09

Status: Accepted

## Context

Repeated model-driven auction browsing is costly for large research URL lists.
Most acquisition work is deterministic, but pages mix lot photos with unrelated
recommendations and several thumbnail variants. Research notes can contain uncertain
IDs and should not be converted into editor associations automatically.

## Decision

Add an independently versioned Python CLI under `cli/auction-images`, following
decision 0020. Its ordinary runtime makes no AI calls. Explicit site adapters
identify one requested lot and enumerate its gallery from embedded page state.
Do not crawl listing pages or use a global image scrape as a silent fallback.

The shared downloader retains original bytes, validates still images with Pillow,
records measured dimensions/provenance, and stores images by content hash within
readable per-source lot folders alongside their page and portable metadata. A
schema-versioned manifest checkpoints each photo; verified existing files allow
resumption without repeat downloads. Conflicting bytes are preserved and reported.
Capture page HTML for offline parser maintenance. Keep output caches out of Git.

HTTP is the default; isolated optional Playwright rendering is an explicit CLI
choice. Access failures, uncertain galleries and unsupported routes remain report
items. Source-list notes remain source-list notes; acquisition does not alter
Object IDs, photo associations or any room-editor data.

## Consequences

Adapters need occasional repairs as sites change. A new site normally needs only
discovery logic, synthetic fixtures and registration. Largest-source preference is
defined by the adapter and actual dimensions are reported; private master resolution
and completeness beyond the declared gallery cannot be guaranteed. Full output
format and commands are documented in the package README and adapter guide.
