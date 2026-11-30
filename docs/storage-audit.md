# Storage audit - 2026-11-29

Historical seven-sheet scope and pre-reorganization paths. See [the current installation report](installation-report.md) for the 2.0.0 full-collection specification and measurements.

Sizes are decimal bytes/MB (1 MB = 1,000,000 bytes). Initial inventory excludes no existing project files. New virtual environments, test staging and caches are excluded from comparisons. Full per-file checksums are retained locally at `.asset-work/audit/baseline.json`; they are not acquisition/publication inputs.

## Original snapshot

| Category | Files | Bytes | MB |
| --- | ---: | ---: | ---: |
| Original project total | 1,561 | 1,418,651,343 | 1,418.65 |
| DOJ-named PDFs | 10 | 37,109,299 | 37.11 |
| EFTA reference PNGs, extracted or edited (filename evidence) | 1,505 | 1,290,934,561 | 1,290.93 |
| Original/unproven authoring assets retained | 31 | 89,524,411 | 89.52 |
| Existing application, docs, tests and other small files | 15 | 1,083,072 | 1.08 |
| Generated photograph textures bound to supplied models | 0 | 0 | 0 |

The image category includes seven raw floor-plan extractions (8,161,603 bytes), seven legacy lossless edits (3,794,955 bytes), and 1,491 other references (1,278,978,003 bytes). Only the seven raw/edited pairs have proven extraction/transformation mappings. Other filenames suggest extraction, but do not prove that every image is unedited or reproducible. They are left untouched and excluded from the initial publication candidate pending review.

The PDF category consists of seven reviewed Data Set 1 floor plans (3,812,401 bytes) and three `_Other-floorplans` PDFs (33,296,898 bytes) outside the candidate range. All existing PDFs remain locally. Archive discovery found the seven required PDFs recursively and proved identical checksums; the manifest records their actual relative paths. The 1-1498 range was never treated as a required download list.

The 89.52 MB retained category is an **upper bound for irreplaceable/unproven work**, not a claim of original ownership or legal clearance: traced SVG/JSON, GLB/DAE exports, six trace-check JPEGs, Visio versions/stencils and DOCX. Reproducible regeneration of those complete artefacts has not been established, so none are discarded. The two model exports contain no texture image references. No photograph texture atlas or texture generator was found. The largest retained file is `Visio/Epstein.vsdx` (45,957,361 bytes); all retained work needs publication review.

## Candidate checkout and installation

| Measure | Estimated size |
| --- | ---: |
| Candidate clean GitHub checkout, including all retained authoring work | About 90.6 MB |
| Required installation PDF download | 3,812,401 bytes (3.81 MB) |
| Required raw extracted images | 8,161,603 bytes (8.16 MB) |
| Regenerated lossless rotated/reference PNGs | 8,156,268 bytes (8.16 MB) |
| Generated model textures | 0 bytes |
| Fully reconstructed reviewed application (no duplicate download cache) | About 110.7 MB |
| Default DOJ cache adds a second PDF copy | 3,812,401 bytes (3.81 MB) |

The exact allowlist total is printed by `python tools\stage_checkout.py`; it changes slightly with documentation/code edits. Reconstructed assets add exactly 20,130,272 bytes to that candidate. Installation estimates exclude Python, Poppler, browser and virtual environment packages, Git metadata and generated test previews/logs. Dependency transfer size varies by platform and installed browser. No Git LFS or compression savings are assumed.

New RGB PNGs are larger than their paletted, timestamp-bearing legacy edits, but retain identical pixels and avoid quantization or any lossy recompression. Existing smaller PNGs remain valid and are never replaced. A future encoding optimization would need a separately pinned and verified transformation.

The estimate is roughly a 92% reduction for the reviewed functioning application, **not** a full rebuild of the entire original reference collection or a new photograph-textured environment. Adding reviewed photographs/texture bindings later will change installation size. Further reducing the retained authoring work requires an explicit publication-scope/rights decision; no such removal has been performed.

## Git state and preservation

`git status` reports that this directory is not a Git repository; no `.git` was found in the parent chain. There is no tracking/history to optimize here, and no Git operations were performed. Ignore rules cannot untrack files in any future repository. See the publication checklist for the separate approval boundary.

Acquisition caches and generated references are ignored, originals remain on disk, and an explicit allowlist stages a local review candidate. Preservation is verified against baseline SHA-256 after work, excluding documented source/docs/test edits; the result is recorded in the reproducibility report. No unreviewed reference imagery is loaded into the manifest or published by any script.
