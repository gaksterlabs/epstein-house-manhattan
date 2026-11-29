# 0002: Reviewed external sources with preserved original work

- Date: 2026-11-29
- Status: Accepted

## Context

The project is a static HTML/Three.js viewer with embedded geometry and separately exported GLB/DAE, manually traced SVG/JSON, Visio authoring files and a large EFTA reference collection. There is no application build, photograph-textured mesh or original mesh-export generator. Several older application/test links point at directories absent from the current layout. There is no Git repository in this directory or its parents.

## Decision

Keep the original layout and fix relative links. Preserve every existing source/authoring file. Use a Python CLI and JSON manifest, with optional Pillow/Playwright dependencies and external Poppler. Limit acquisition to seven visually reviewed architectural sheets EFTA00000771-777 already used by the file index. Unreviewed photographs and out-of-range documents are not manifest entries or publication inputs.

Providers return a validated, pinned PDF path; preparation is provider-independent. Local archive and cache providers recursively discover files and reject ambiguous/mismatched duplicates. The official provider uses a visible, temporary Playwright browser and its shared request context after human verification. Never automate the age interaction, replace a changed official document with an archive copy, or infer availability from HTTP 200. Respect access denials and Retry-After. Offline use proves only a pinned local snapshot, not current DOJ availability.

Use Poppler embedded-image extraction, not page rendering. All seven raw PNGs match existing files byte-for-byte. RGB rotations match existing edited PNGs pixel-for-pixel; their old palette/timestamp encodings are recorded as accepted legacy hashes. New PNGs have deterministic RGB encoding, checksum and dimensions; existing legacy bytes are preserved. No other photographic edits or texture relationships are assumed.

Use checksum validation before same-filesystem temporary writes and exclusive atomic hard-link creation. A different existing target is always a conflict; there is no overwrite switch. Preserve untrusted/inconsistent download partials for investigation. Provider-specific retries and manual verification do not leak into preparation.

Retain GLB/DAE, SVG/JSON, traces and Visio/DOCX/stencils because their complete authoring process cannot be established. Their presence in a local publication candidate is not legal/content approval. Use an explicit allowlist for staging; `.gitignore` is defence against accidental acquisition/caches, not publication approval.

## Consequences

A small reviewed installation can be reconstructed and verified independently, while the 1.42 GB original collection remains intact. Geometry/source authoring remains reviewable in Git. The initial checkout is still about 90 MB because it retains unproven authoring work; further reductions require explicit decisions about publication scope and ownership. Git history, licence choices and publication are left to the owner. Live DOJ request/range support is an empirical check, not an architectural assumption.
