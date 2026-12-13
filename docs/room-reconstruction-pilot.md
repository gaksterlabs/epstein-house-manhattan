# Room A reconstruction pilot

Latest saved-input refresh (2026-12-13): 42 selected objects, 61 camera estimates,
two typed closet shells and eight supported door/window openings. The owner's
replacement Closet_01 and added Closet_02 replace the deleted original closet;
Door_24 binds to the second closet's front. The deleted server-box object is
excluded. This refresh has no build warnings; individual estimated viewpoints
can still carry placement warnings. The initial-build figures below are retained
as the pilot's original validation record.

Date: 2026-12-02. Status: local trial implemented; owner visual review is next.

The Room A annotations now drive a separate inspectable 3D study. It displays the internal layout, generated openings, major furnishings/fixtures and original photographs with selectable estimated viewpoints. The owner can continue the first-floor door pass in the existing review editor; reconstruction reads a consistent snapshot and never writes to the live database.

## Build and open

From the project root with the existing room environment installed:

```cmd
.venv\Scripts\python tools\reconstruct_room.py
```

Open `.asset-work\room-a-reconstruction\index.html` in Chrome or Edge. No server restart is needed. The output remains local and uses the checkout's original photo paths. The original building viewer and GLB/DAE exports are unchanged.

The CLI prints the input snapshot hash. To reproduce that input, copy its relative snapshot path from `.asset-work\room-a-reconstruction\report.json` and pass it to `--snapshot`:

```cmd
.venv\Scripts\python tools\reconstruct_room.py --snapshot ".asset-work\room-a-reconstruction\snapshots\<SHA256>.json" --output .asset-work\room-a-replay
```

Replace `<SHA256>` with the reported hash. A normal build captures newer owner edits; replay uses the frozen input even while the live database continues changing. Room selection and interpretation settings are in `house-plan\_reconstruction\room-a.json`.

## What the annotations produced

The initial successful build consumes 41 selected Room A objects and 52 camera estimates from 56 associated photographs. It generates six door openings, one window opening, four internal wall runs from seven authored wall rectangles, an estimated perimeter and a closet shell. Twenty-seven object records receive display roles, with small movable details available through a toggle. Thirty-two of the 41 selected records link to photographic evidence.

Plan alignment shows the original trace, existing model walls, reconstruction walls and saved object/camera positions together. Four coordinate landmarks agree with the legacy adapter to floating-point precision; that agreement checks the transformation and is not evidence of survey accuracy.

The study provides a concrete use for the most valuable curation: internal partitions, room entrances, closet/bathroom details, the main desk/monitor arrangement and linked reference photographs. The original broad room outline alone did not provide these features. Major furnishings use schematic geometry; a room-identification plaque or ceiling hatch retains its explicit wall/ceiling role rather than automatically becoming a floor-standing box.

## Estimates and questions for review

The generated wall height is 2.9 m, door height 2.1 m and window sill/head heights 0.8/2.3 m. These are configurable display estimates. Source floor/vertical registration remains estimated. Photo viewpoints use 1.65 m camera height and zero pitch by default, plus the saved approximate XY, heading and illustrative horizontal cone angle.

The subsequent [architectural dimension findings](vertical-dimensions.md) provide drawing-based floor spacing and room-specific ceiling examples. They are preserved as source evidence pending datum and room mapping; they do not yet replace this preview's height assumptions or assign a vestibule/Entry Hall ceiling to Room A.

Opening markers project to their configured wall runs by approximately 2.5–14.6 cm in the initial build. `Door_04` has the largest offset, at the storage partition. The window clear span is shortened by 12 cm and 23 cm at the adjoining wall ends. Both adjustments are reconstruction interpretations and remain visible in the report; no owner marker was changed.

Six cameras lie outside the A outline and are retained. Separately, six viewpoints receive geometry/floor warnings and remain available for photo-only inspection. These sets need not be identical. Four photographs remain unplaced, including a document close-up; their availability does not depend on inventing a camera position.

Owner review should focus on whether the office partition, bathroom/storage connections and closet doors are represented sensibly, whether the main furnishings occupy the intended locations, and whether the projected storage door/window spans need interpretation changes. Approximate height/perspective can explain photographic mismatch; another exhaustive camera pass is not required to evaluate this trial.

## Verification

Release 2.7.0 verification passed 116 Python tests and 21 Node tests, including nine bulk-save behavior tests and the existing 12 index/walkthrough checks. The new Chromium workflow covers WebGL rendering, native pointer orbit, visible plan comparison, keyboard object/evidence selection, original-photo loading, exact estimated camera positions, horizontal/vertical field-of-view conversion, warned/unplaced photos and compact layout. Source staging is checked separately before release.

```cmd
.venv\Scripts\python -m unittest discover -s tests -p test_reconstruction.py
node tests\reconstruction-browser.cjs
node --test tests\walkthrough.test.cjs tests\index.test.cjs
```

The Python tests use synthetic sources and disposable SQLite stores; the Chromium workflow reads the generated frozen study. Browser screenshots are local under `.asset-work\browser-previews\room-a-*.png`.

## Next decision

Use the owner's visual review to correct material interpretation issues and record which annotation types required extra engineering. Then choose a small Room B or first-floor extension that tests reuse. The first-floor door pass may continue at any pace. Collision-aware navigation, calibrated cameras, realistic textures and building-wide reconstruction remain later increments.

This trial demonstrates data reuse; it does not yet establish the time saved on a second room. Engineering effort was not continuously timed, and database save timestamps cannot measure the owner's labour.
