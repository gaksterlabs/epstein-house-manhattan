# 0021: Optional EFTA visible-page PNG exports

Date: 2026-12-08. Status: accepted for the next EFTA tools release.

## Context

Many EFTA PDFs wrap photographs, but scanned emails and redacted documents can
also contain just one raster and an OCR layer. The owner chose exporting all
pages over attempting to infer which files originated as photographs.

## Decision

Add `--extract-images` only to `efta process`. Use pdfplumber's existing PDFium
renderer to produce full-colour 150-dpi PNGs of visible pages, including text,
redaction overlays, borders and EFTA marks. Do not export raw embedded objects or
claim to recover original photograph files. No additional runtime dependency is
required. Name each sibling PNG from its independently confirmed page stamp.

Represent each export as a separate plan, reporting the original page number.
Collect all plans before collision checks. Block a source's mutations if any of
its destinations conflict. Export before a filename change, recheck source hashes
and publish each staged PNG atomically with durable PREPARE/DONE journal events.
Stop later operations for a source on failure; retain already-published outputs
with their recorded results. The PDF rename/split operations remain available and
the switch is opt-in. Undo continues to restore filenames only.

## Consequences

Exports work equally for photographic and document pages. They retain the page
appearance rather than original image dimensions/compression. Every source still
passes normal process validation. Repeating an export requires resolving existing
PNG destinations. Each PNG is an independent transaction; neither the source's
set of exports nor the whole run has an automatic rollback.
