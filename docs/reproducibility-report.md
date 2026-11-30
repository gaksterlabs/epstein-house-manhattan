# Reproducibility verification - 2026-11-29

Historical seven-sheet results. See [the 2.0.0 installation report](installation-report.md) for the full-collection scope and reorganized paths.

## Scope and environment

Windows, Python 3.12.14, Pillow 12.0.0, Playwright 1.56.0, Poppler pdfimages 26.09.0, Node.js and installed Chrome. The original snapshot contains 1,561 files / 1,418,651,343 bytes. This report separates local proof, mock transport tests and live official access; those are different kinds of evidence.

## Verified results

- **Read-only audit:** directory/file types, GLB JSON chunk and DAE references, source/test paths, local archive structure and Git state inspected before implementation. Model exports contain no embedded/external images or texture bindings; the viewer uses geometric materials and embedded navigation data.
- **Baseline:** all existing files hashed into ignored `.asset-work/audit/baseline.json` before application/docs/test changes. Original authored geometry, plans and source material are not rewritten by preparation.
- **Archive discovery:** all seven required PDFs discovered recursively in the existing local archive and verified against working-copy PDF SHA-256 and sizes. Archive-relative paths are recorded in the manifest; no machine-specific archive root is recorded there.
- **Content/extraction review:** seven floor-plan sheets were visually reviewed as architectural images. Poppler reports one selected embedded image per sheet, with no associated mask. No wider photograph corpus was visually approved.
- **Raw reproduction:** all seven selected PNGs reproduce existing `EFTA########.png` byte-for-byte. Poppler embedded extraction is used, not PDF page rendering.
- **Lossless edits:** six 90-degree clockwise rotations and one zero-degree transform match all existing edited PNGs in dimensions and every RGB pixel. New outputs have separate deterministic byte checksums; legacy palette/timestamp bytes are accepted only by their recorded exact hashes.
- **Isolated local installation:** `.asset-work/reconstructed` prepared seven documents and 14 images (21 files) from the archive; normal working assets were not used as destinations.
- **Repeat/offline:** a second staging run created zero files for all seven documents. Cache/offline execution and checksum verification passed for all staged assets. Working-copy verification also passed with the legacy image encodings unchanged.
- **Automated failures:** 23 Python tests passed for recursive/uppercase discovery, missing documents, duplicate conflicts, invalid signatures, HTML/gate responses, truncated PDFs, changed source pins, atomic/idempotent writes, unsafe paths, review restrictions, offline enforcement, read-only inspection, selected-page/mask-slot extraction, mocked official session renewal, request-context use, range/If-Range, unsupported-range full-response fallback, modified validators, untrusted partial preservation, stale manual signals, global stop after access denial and Retry-After/backoff handling.
- **Application baseline and repair:** baseline Node tests had 8 passes / 3 failures from obsolete asset/geometry directories. After relative-link corrections, all 11 Node tests passed without changing model geometry or navigation boundaries.

- **Clean checkout:** explicit allowlist produced a 55-file candidate of approximately 90.6 MB at `.asset-work/clean-checkout`. All original/unproven retained files matched their manifest hashes. Running the staged copy's own setup script reconstructed all 21 required external/generated assets from the archive. Verification and a zero-change offline repeat passed. The staged Python suite, all 11 staged Node tests and the real staged browser smoke passed using its own relative assets. Later provider/status hardening was rechecked in the final candidate described below.
- **Real browser:** Chrome/WebGL smoke passed for the working application and reconstructed candidate: 51 coded areas, seven floors, keyboard input, floor/zone navigation, eye height, orbit restoration, file-URL plans, format switching, zoom, PDF iframe and compact layout. Previews are under ignored `.asset-work/browser-previews` (or the candidate's matching subdirectory).
- **Preservation:** baseline comparison reported `lost: []` and `unexpected_changes: []` across all 1,561 original paths, allowing only seven documented application/docs/test edits. This includes unchanged hashes for every original PDF, reference image, geometry/Visio/tracing artefact and existing documentation preview. Raw inventory and preservation results remain under ignored `.asset-work`.
- **Final candidate:** `.asset-work/clean-final` staged the hardened implementation, unverified-publication status metadata and all retained work: 55 files / 90,578,677 bytes before external assets. It rebuilt all seven documents/14 images from the verified local cache; all 23 Python tests, 11 Node tests, checksum verification, zero-change offline repeat and real browser smoke passed there. Required external/generated files add 20,130,272 bytes (110,708,949 bytes before logs/previews; no duplicate download cache). Later report-only edits may change the checkout estimate by a few bytes.

## Live official provider

The [official DOJ listing](https://www.justice.gov/epstein/doj-disclosures/data-set-1-files) and a linked first PDF verified the `/epstein/files/DataSet%201/EFTA########.pdf` URL pattern. A direct request for the reviewed basement sheet returned an age-verification page rather than a PDF. HTTP 200 must not be treated as acquisition success.

A visible temporary Playwright Chrome session was launched for one reviewed sheet, EFTA00000771, **after** local-provider verification. The script waits for the human to complete the interaction. Successful `context.request` access, the PDF checksum and official range support are pending human verification/live results. Tests with mocked responses prove code paths only; they do not establish DOJ acceptance of the verified request context. No age prompt has been answered automatically, no cookie has been fabricated, and no mirror fallback is used.

## Unresolved dependencies and limits

1. Live, manually verified official acquisition remains pending until recorded above; individual reviewed-document availability must not be inferred from the verified URL convention. A 404/410 or changed checksum must stop source installation, not silently select an archive substitute.
2. The 1,491 remaining EFTA PNG references have unreviewed content/rights, uncertain editing/extraction histories and no established model bindings. They are preserved locally and excluded from the initial manifest/candidate publication. Three other local PDFs are outside the Data Set 1 range and also excluded.
3. No photograph-textured model or complete GLB/DAE/SVG mesh-authoring generator exists in the supplied project. The current geometry viewer can be reconstructed; a newly textured reconstruction cannot be promised from these files. Original exports and Visio/tracing work are retained unchanged.
4. Original code/modelling licence and publication rights/content review for retained Visio/DOCX/stencil/tracing artefacts are unresolved. Local retention/allowlisting is not redistribution approval.
5. Exact extraction bytes are proven for the recorded Windows Poppler toolchain. Other Poppler/PNG/zlib/Pillow builds may change bytes; the pipeline reports a mismatch rather than accepting unreviewed differences. Cross-platform execution is designed for but not empirically verified here.
6. Offline/cached use validates an explicit pinned snapshot; it does not perform a live withdrawal/redaction check. Any known withdrawal requires marking that manifest entry inactive before further installation. There is no automatic mirror or corpus search.

See [storage audit](storage-audit.md) for size accounting and [publication checklist](publication-checklist.md) for remaining approval/review actions. No existing artefacts were intentionally deleted, no tracked assets were removed, and no commits/history/push/publication operations were performed.
