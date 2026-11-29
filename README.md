# 9 East 71st Street model viewer

Version **1.3.0** adds a reproducible, manifest-driven asset pipeline to the local file index and keyboard walkthrough. Original SVG, JSON, GLB, DAE and Visio work is preserved. The supplied model uses geometric materials: it does not yet contain photograph textures.

## Rebuild assets after cloning

The self-contained 3D viewer opens without external assets. The file index additionally needs seven reviewed architectural floor-plan PDFs and their extracted/rotated images. Other local reference photographs are outside the reviewed publication scope.

The [EFTA file catalogue](docs/efta-catalog.md) lists the exact expected filenames in every reference folder, with a [JSON catalogue](assets/efta-catalog.json) for tooling. It distinguishes the 21 files produced by current acquisition from the complete 1,515-file reference layout.

Download the [EFTA image contact sheet](docs/efta-contact-sheet.pdf) (172 pages, approximately 38 MB) for thumbnails of all 1,505 images, exact filenames, folder bookmarks and a linked index. See [PDF visual reference](docs/efta-catalog.md#pdf-visual-reference) for rebuild instructions after fetching images.

Git preserves file bytes through `.gitattributes` so the manifest's pinned asset checksums remain valid across Windows checkouts.

Install **Python 3.12** (3.10+ syntax supported), **Poppler** (`pdfimages` on PATH), and **Chrome or Edge** for DOJ downloads. The tested extractor is Poppler **26.09.0**. Use a virtual environment; with `uv`, `uv venv --python 3.12` then `uv pip install -r requirements-assets.txt`, or with Python:

```cmd
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-assets.txt
```

Prefer an existing local archive (replace the example path with yours):

```cmd
.venv\Scripts\python tools\setup_assets.py --source local --archive "path\to\archive"
```

For official acquisition:

```cmd
.venv\Scripts\python tools\setup_assets.py --source doj
```

A visible browser opens. Complete the DOJ age verification yourself, then press Enter in the terminal. Sessions are temporary; scripts do not answer the prompt, fabricate cookies or save credentials. `--browser-channel msedge` selects Edge. For Playwright's bundled Chromium, first run `.venv\Scripts\python -m playwright install chromium`, then use `--browser-channel chromium`.

```cmd
.venv\Scripts\python tools\setup_assets.py --offline --cache "path\to\verified-pdfs"
.venv\Scripts\python tools\setup_assets.py --verify
.venv\Scripts\python tools\setup_assets.py --dry-run
.venv\Scripts\python tools\setup_assets.py --report
```

`--root` selects an isolated destination, `--download-dir` selects the DOJ PDF destination, and `--pdfimages` accepts an executable path. Default paths are relative to the project, independent of the current working directory. Inspection commands perform no writes or downloads; verification/report exit nonzero for missing or invalid files. Normal runs preserve different existing files and report conflicts. A second successful run creates no assets and makes no network requests.

See [asset pipeline](docs/asset-pipeline.md) for architecture, extraction, provenance, troubleshooting and adding assets; [storage audit](docs/storage-audit.md), [verification report](docs/reproducibility-report.md), and [publication checklist](docs/publication-checklist.md) for evidence and remaining review gates. No code/model licence has been selected. Third-party source rights are separate; public availability is not permission to redistribute every embedded photograph.

## File index

Open `index.html` as the starting page. Choose a floor, then switch between its SVG plan, trace-check image, upright source image and original PDF. Zoom image previews or use **Open full size** to open the selected file in a new tab. The basement has source images and a PDF, but no extracted SVG or trace-check image; the index shows its source image automatically.

Switch to **3D model & walkthrough** to use the embedded viewer. Switching back to plans preserves the viewer's camera and walkthrough position. Plan selection and 3D floor selection are independent: use the viewer's floor controls inside 3D. Model downloads and the traced geometry JSON are also linked in the sidebar. The standalone viewer includes a **File index** link back to this page.

Keep `index.html`, the viewer and their existing subdirectories together. The index works directly from disk without installation or a server. PDF previews depend on the browser's built-in PDF support; **Open full size** is also available.

## Open the viewer

Open `9E71_3d_viewer_offline.html` in a desktop browser with WebGL enabled. No installation, build, server or account is required. Geometry, JavaScript and navigation data are embedded in the HTML, so it can be copied and opened on its own. The existing Google Fonts stylesheet is optional; system fonts work offline.

Choose **Walk inside**. The camera starts on the first floor at an eye height of **1.65 metres / approximately 5 ft 5 in**, walking at 4.2 ft/s (1.28 m/s). The camera follows the existing lowered entrance and its steps.

| Control | Action |
| --- | --- |
| ↑ / ↓ or W / S | Walk forward / backward |
| ← / → | Turn left / right |
| A / D | Sidestep left / right |
| Drag the 3D view | Look around, including up / down |
| Page Up / Page Down or R / F | Move up / down one floor |
| Floor selector / floor buttons | Select any of the seven floors |
| Zone selector | Jump inside a letter-coded area on the current floor |
| Click floor map | Relocate to a valid floor area |
| Esc / Exit walk | Restore the previous orbit view |

The indicator displays the search-zone code containing your current position. Repeated letters are preserved: one search zone can include several spaces. **—** means no code was assigned at that position. The minimap shows the current position and direction, with the street at the bottom. The zone selector distinguishes separate polygons that share a code as “area 1”, “area 2”, etc.

## Model limits and configuration

The existing interior partitions have **no door openings**. Walkthrough therefore allows passage through partitions, briefly fading walls while the camera is inside them. This is an exploration aid, not a reconstruction of door locations or realistic routes. Floor outlines and existing shaft/void holes constrain movement with a small body margin. Unmodelled stairs/elevators are traversed using the floor controls; the roof is available in orbit mode only.

Floor changes preserve your plan position when it is safe; otherwise they choose a nearby supported point outside a wall. Walk mode shows the current floor at full wall height without floor spread. Leaving it restores the orbit camera, spread, wall-height settings, and floor visibility. Orbit preset buttons also exit walk mode.

Room boundaries and codes come from `9E71_all_floors_geometry.json`; they are not inferred from the nearest label. Untraced spaces remain unlabelled. The source drawings and tracing retain their original accuracy limitations, including the older basement layout and estimated elevations. See the viewer's estimate notes for details. This update does not alter the exported GLB/DAE geometry.

Navigation constants (`EYE_HEIGHT`, `RADIUS`, movement speed) and the walkthrough implementation are embedded in the viewer. After changing traced source polygons, refresh the embedded lookup data with Python 3:

```cmd
python tools\embed_walk_data.py
```

No third-party Python or Node packages are required. The script refreshes navigation boundaries only; it does not regenerate the original model meshes.

## Validation

With Node.js 22 or later:

```cmd
node --test tests\walkthrough.test.cjs
node --test tests\index.test.cjs
node tests\browser-smoke.cjs
```

The geometry tests cover embedded-script syntax, source-data fidelity, zone lookup, entrance height, floor-edge/shaft constraints, floor switching and arrival inside every coded polygon. The browser smoke test launches an isolated, hidden Chrome/Edge profile, checks actual WebGL rendering and keyboard events, visits all coded areas, verifies orbit restoration and compact layout, and writes desktop and compact previews to `.asset-work/browser-previews/walkthrough-preview.png` and `.asset-work/browser-previews/walkthrough-mobile-preview.png`. Set `CHROME_PATH` if the browser is installed elsewhere. Its temporary instrumented HTML and browser profile live under the OS temporary directory; the production viewer exposes no testing global.

Architecture rationale: `docs/decisions/0001-offline-walkthrough.md`.

Index tests check every file link and the source-sheet mapping. The browser smoke test also checks index previews, format switching, zoom, embedded PDFs, retained 3D iframe and compact layout. Index screenshots are written to `.asset-work/browser-previews/index-preview.png` and `.asset-work/browser-previews/index-mobile-preview.png`.
