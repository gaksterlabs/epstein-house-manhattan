# Fresh-checkout installation — 2026-11-30

## Baseline and corrections

The public checkout was initially clean. Its documented installer acquired only seven architectural PDFs and 14 PNGs, despite a catalogue of 1,515 reference files covering 1,501 source IDs. The supplied reorganized checkout contains all 1,515 entries with unchanged filenames under `house-plan`; its models/viewer live in `3d-models`.

Version 2.0.0 adopts that layout, pins the full collection, and defaults setup/verification to 1,501 PDFs and 1,505 PNGs (3,006 targets). `--scope plans` preserves the smaller installation. Model/geometry bytes are preserved; application paths and viewer return links are updated. Root HTML entry points redirect to the relocated application.

## Environment and evidence

- Fresh `.venv`: CPython 3.12.16 installed with uv; dependencies from the pinned requirements files.
- Poppler 26.09.0, Pillow 12.0.0 and Playwright 1.56.0; installed Chrome and Node.js 24.22.1.
- Windows package discovery confirmed Poppler `26.09.0-0` is available; the README pins that exact winget package instead of silently installing a newer extractor.
- **Real DOJ installation:** after the owner completed age verification, all seven original configured sheets downloaded from DOJ, matched their PDF pins and generated the 14 expected images. No local archive was supplied for that test.
- **Specification:** full manifest contains 1,501 distinct PDFs and 1,505 PNG targets. Catalogue includes every original reference filename and renamed corridor image.
- **Automated tests:** 37 Python tests (31 acquisition/provider and six contact-sheet tests) and 12 Node tests passed. Coverage includes bounded concurrent local preparation, full default scope, repeatable archives, reference PNG extraction, preserved descriptive filenames, schema/pin/withdrawal validation, compatibility redirects, cancellation when the browser driver disconnects, and existing provider/navigation behaviour.
- **Browser smoke:** real hidden Chrome/WebGL passed keyboard navigation through 51 coded areas, seven floors, orbit restoration, compact layouts, the root index redirect, file previews, zoom, PDF embedding and the retained model iframe.
- **Clean checkout:** explicit staging copied 69 source/authoring files (130,720,781 bytes at that checkpoint), without acquired PDFs/PNGs, environments or caches. Its own installer rebuilt all 21 plan assets using the seven PDFs downloaded from DOJ; checksum verification passed. Later source/documentation edits may change staging size slightly.
- **Full reconstruction:** the expanded installer completed all 1,501 document entries from the supplied local PDF archives, extracting images rather than copying the existing PNGs. All 1,501 PDFs and 1,505 PNGs are present, totaling 1,956,176,549 asset bytes. All 1,515 reference paths in 85 folders are present, with no PDF/PNG targets outside the manifest. Every preparation event succeeded or reused an already valid result; no extraction/checksum error was reported.
- **Complete verification:** `setup_assets.py --verify` verified all 1,501 documents and every derived image, with no errors.
- **Offline repeat:** `setup_assets.py --offline --concurrency 4` reported all 1,501 documents unchanged, zero created files and no errors.
- **Preservation/publication boundary:** source archives and the supplied reorganized checkout were read only. Geometry JSON and both model exports match their original Git bytes. Acquired PDFs/PNGs and uv caches are ignored, and none appear among untracked publication inputs. No commit or push was made.

A separate full installation from DOJ is being tested in ignored `.asset-work/fresh-doj-install`, with no supplied archive or existing download cache. It requires human age verification before downloads begin. Until that run completes, full network acquisition is unproven; the complete reconstruction above uses local archives. Offline reconstruction does not establish current availability of every official document.
