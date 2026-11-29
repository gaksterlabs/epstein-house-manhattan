# Asset acquisition and provenance

## Architecture and scope

This is a static file-based application, not a bundled web framework. `index.html` links to the floor directories, `_3D-models` and root geometry JSON. The standalone viewer embeds Three.js, its meshes and navigation data. It does not load EFTA photographs as textures. Keep the existing relative directory layout.

`assets/manifest.json` (schema 1) is the version-controlled acquisition specification. It contains seven reviewed floor-plan sheets, their archive-relative paths, pinned PDF and image sizes/SHA-256, embedded selectors, dimensions, exact RGB hashes, lossless rotations, descriptions and usage. It separately records 31 original/unproven authoring assets. Acquisition refuses unreviewed or withdrawn entries. Nothing in the numbered candidate range is automatically enumerated for download.

The local audit is `.asset-work/audit/baseline.json`: all 1,561 pre-existing files with sizes and SHA-256. It is deliberately not a publication manifest. Do not convert filename-based guesses into provenance. The remaining 1,491 EFTA reference images (1,505 minus the 14 reviewed raw/rotated images) and three out-of-range PDFs remain local pending review.

The manifest records `publication_status: availability_unverified` until a live official check establishes current availability. This is emitted in every CLI result; successful offline verification does not silently promote it to active. Known withdrawals/disabled entries are rejected.

The [EFTA file catalogue](efta-catalog.md) records exact filenames for all 85 existing reference folders. Its [JSON snapshot](../assets/efta-catalog.json) separates the 21 current acquisition targets from the complete 1,515-file layout. It is a folder-placement reference; acquisition sources, transformations and verification continue to come from `assets/manifest.json`.

## Installation

Use the Python environment and prerequisites in the README. Only DOJ acquisition needs Playwright; extraction/transforms and image verification need Pillow. Inspection of manifest targets with `--dry-run` needs only Python. The implementation was tested on Windows with Python 3.12.14, Pillow 12.0.0 and Poppler 26.09.0. Paths use `pathlib`; commands work on POSIX after replacing executable/path separators. Include the Poppler binary directory on PATH or set `--pdfimages "path\to\pdfimages.exe"`. Do not use a page renderer in its place.

## Providers and commands

```cmd
python tools\setup_assets.py --source local --archive "path\to\archive"
python tools\setup_assets.py --source doj --download-dir "path\to\downloads"
python tools\setup_assets.py --source cache --cache "path\to\cache"
python tools\setup_assets.py --offline --archive "path\to\archive"
python tools\setup_assets.py --verify
python tools\setup_assets.py --dry-run
python tools\setup_assets.py --report
```

Use the virtual environment's Python in these examples. `--root` chooses the destination project root, not an archive root. Relative user-supplied paths follow the terminal working directory; default project/manifest paths follow the script's project directory. No drive letters are baked into application or acquisition code.

The local provider recursively indexes filenames regardless of archive structure, preserves original archive paths in provenance, and hashes every matching duplicate before choosing a copy. A mismatched duplicate is an error, even if another duplicate is correct. The cache provider searches configured local roots and installed PDF target directories without any network. `--source doj` first reuses valid local files, opening a browser only for missing documents. A conflict never triggers an online replacement. To test the live source, use a fresh `--root` and fresh cache/download directory.

Providers return validated PDF paths. Additional legitimate providers can implement `get(document)` (or an async adapter like DOJ) and feed the same `prepare` function. They must honour pins and review/withdrawal status. There is no automatic mirror or fallback after an official error. Offline verification asserts a historical pinned snapshot only; it cannot establish that a document remains officially published today.

## DOJ age verification and network behaviour

The [official Data Set 1 listing](https://www.justice.gov/epstein/doj-disclosures/data-set-1-files) links to PDFs under `https://www.justice.gov/epstein/files/DataSet%201/`. Following its first document link confirmed that pattern and the age-verification redirect. Individual reviewed PDF availability must still be checked using a legitimately verified session.

The provider launches a **visible** temporary Chrome browser at the official site. Complete the prompt yourself, then press Enter in the terminal. It neither clicks age buttons nor inserts age cookies. The browser context's [`request` API shares its cookie jar](https://playwright.dev/python/docs/api/class-apirequestcontext). That documented capability is distinct from proving that DOJ accepts these requests: the live test status is recorded in the verification report. Browser cookies/profiles are not saved to the repository.

On an expired-session/verification response, the provider navigates the visible page back to verification and waits for you again, up to two further prompts per document. A fresh marker-file handshake (`--manual-signal`) is available for a supervised desktop session; creating a marker is acknowledgement after human browser interaction, not verification itself. Never pre-create the marker. A stale marker is rejected. Close/cancel the terminal to cancel; verified completed files remain reusable.

Defaults are one document at a time, at least two seconds between global request starts, and three retries with exponential backoff for transport failures, HTTP 429 and selected 5xx responses. `--concurrency 1..4`, `--interval >=2` and `--retries 0..5` are configurable. Retry-After is respected; waits over 60 seconds end the run with `retry_later`. Access denials stop rather than triggering evasion. No broad crawler or dataset-range download exists.

PDF signature, EOF, exact size and SHA-256 must all match. HTTP 200 HTML is rejected. Response classes include `verification_page`, `html_response`, `invalid_pdf`, `access_failure`, `missing_official_document` (404/410; possible withdrawal, not proof of why), `checksum_mismatch`, and `modified_document`. A changed official file requires a reviewed manifest update, never a silent replacement.

Range downloads use 1 MiB chunks, Content-Range validation, ETag (strong) or Last-Modified validators and If-Range. Verified checkpoints have `.part` and `.part.json` files; inconsistent/untrusted partials are preserved and rejected. Unsupported ranges fall back to a full response validated against the original pin. An interruption while a chunk is in flight may require that chunk again; an inconsistent checkpoint requires moving it aside manually. Actual DOJ range support is unproven unless recorded in the live report. Playwright buffers each response body; no streaming-memory guarantee is claimed.

## Extraction, rotations and original work

For each required page, preparation runs the equivalent of:

```cmd
pdfimages -f 1 -l 1 -all -png input.pdf EFTA00000771-p0001
```

Selectors are **1-based page** and **0-based image index within that page's extraction**, including separate mask slots. Multiple selectors per page are supported. `-all` preserves native JPEG/JPX/JBIG2 outputs; `-png` stores decoded Flate images losslessly. Only pinned selected outputs are installed; masks needed by future assets must be added as explicit selectors/companions and reviewed. No selected sheet has a mask. Page rendering is not embedded-image extraction and is never used as a substitute.

All seven existing `EFTA########.png` images are byte-identical to the selected Poppler output. `EFTA########-000.png` is a historical edited filename, **not** proof of unmodified extraction. Six are a 270-degree counterclockwise (90-degree clockwise) RGB rotation. The first floor uses zero rotation. Existing paletted PNGs contain old timestamp metadata. The manifest preserves their exact legacy hashes and separately pins deterministic new RGB PNGs and equal RGB pixels. New output uses Pillow PNG, RGB, compression level 6, no inherited timestamps. No lossy conversion, resampling or invented correction is applied. A conflicting existing file is preserved even if its pixels happen to look similar.

There is no evidence of cropping, perspective correction, colour adjustment, texture atlases or photo-texture bindings in the supplied application/GLB/DAE. Their generation is not fabricated. Geometry, SVG/JSON tracing, trace-check JPEGs and all Visio/stencil/DOCX work remain retained because a complete deterministic authoring process was not supplied. `tools/embed_walk_data.py` can refresh only the viewer's navigation polygons from the preserved JSON; it does not rebuild meshes. A photograph-textured reconstruction is an unresolved modelling dependency.

## Clean-checkout reconstruction and tests

The following creates a local review candidate from the explicit allowlist in `tools/stage_checkout.py`; it does not publish and includes the catalogue alongside retained assets:

```cmd
python tools\stage_checkout.py
python tools\stage_checkout.py --stage .asset-work\clean-checkout
python .asset-work\clean-checkout\tools\setup_assets.py --source local --archive "path\to\archive"
python .asset-work\clean-checkout\tools\setup_assets.py --verify
node --test .asset-work\clean-checkout\tests\index.test.cjs .asset-work\clean-checkout\tests\walkthrough.test.cjs
node .asset-work\clean-checkout\tests\browser-smoke.cjs
```

Activate the project's virtual environment first, or substitute its Python executable. In a real clone, install dependencies there first. A fully prepared offline installation needs the retained checkout plus pinned PDFs in a cache/archive. Extraction tools are still needed when only PDFs are cached. A standalone copied viewer needs none of these reference assets.

```cmd
python -m unittest discover -s tests -p test_asset_pipeline.py -v
node --test tests\index.test.cjs tests\walkthrough.test.cjs
node tests\browser-smoke.cjs
```

Generated smoke previews go under `.asset-work/browser-previews`. Automated tests use synthetic invalid PDFs, mocked HTTP responses and temporary directories; live archive/Poppler and browser checks are recorded separately. `--verify` validates required acquired/generated assets. Retained authoring hashes are checked by the tests and staging command. Dry-run/report/verify never create logs or directories.

## Troubleshooting and adding assets

- `missing_document`: supply an archive/cache containing the exact named PDF, or use DOJ. Every failing ID is reported; exit code 1 means incomplete/invalid work.
- `missing_tool`: put Poppler on PATH or supply `--pdfimages`. Poppler versions/PNG libraries can change bytes; do not relax checksums to suppress a mismatch.
- `existing_file_conflict` / `checksum_mismatch`: the file is preserved. Investigate it and move it aside yourself if appropriate; there is no overwrite flag.
- `modified_document` / `missing_official_document`: stop and review official publication state. Do not use an old cache as an unannounced substitute.
- `html_response` / `access_failure`: inspect the visible browser/site response and site restrictions. Do not repeat blocked requests with fabricated state.
- `atomic_write_unavailable`: destination filesystem must support exclusive hard links (for example NTFS or ext4). Choose a supported filesystem; the pipeline will not fall back to a potentially destructive overwrite.
- `partial_conflict`: keep the partial for inspection, then explicitly move it outside the configured download directory to restart.

To add a source, first review the complete document and all selected imagery for architectural relevance, sensitive/private content and current official availability. Establish source relationships using PDF inspection and exact hashes, not similar filenames. Run `pdfimages -list`; record page, selector, encoding/mask companions, dimensions and target usage. Prove any transform against existing pixels; otherwise retain the original and flag uncertainty. Pin the generated bytes with the documented toolchain. Update the manifest, tests, audit, version/changelog and rights review. The current builder intentionally contains only the seven reviewed sheets and creates a new file with exclusive mode:

```cmd
python tools\build_asset_manifest.py --archive "path\to\archive" --output .asset-work\manifest-candidate.json
```

Review its diff before replacing the manifest. It refuses byte/pixel relationships that cannot be proven. Keep authoring and third-party rights separate, and follow the publication checklist before making any repository public.
