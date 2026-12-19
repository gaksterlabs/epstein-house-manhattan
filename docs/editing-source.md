# Editing the source on Windows

Use **Command Prompt** (CMD) from the project root. The room editor runs straight
from source. The 3D previews need a Python build because each output HTML file
contains a copy of the JavaScript and scene data. Neither needs `npm install`,
an npm build, or a separate Python compilation step.

[Add a keyboard shortcut](#add-a-keyboard-shortcut) · [Build 3D previews](#build-3d-previews) · [Set up a fresh checkout](#set-up-a-fresh-checkout) · [Tests and troubleshooting](#tests-and-troubleshooting)

## Start here on this PC

```cmd
cd /d L:\EPSTEIN\epstein-house-manhattan
git status --short
start-server.cmd
```

1. If the review server is already running, reuse it. Otherwise leave that window open. Open [the editor on Floor 1](http://127.0.0.1:8765/?floor=floor1) in Chrome or Edge.
2. Open the project folder in your code editor. Use a second CMD window in the same folder for builds and tests.
3. **Save any browser drafts before reloading.** Save the source file, then press **Ctrl+F5** in the browser. For server-side Python changes, first stop the server with **Ctrl+C** in its window and run `start-server.cmd` again.
4. For a first edit, try the [plan rotation shortcut](#add-a-keyboard-shortcut). It changes only your view.

### Protect work already in progress

- Check `git status` before editing. A file can already contain unpublished work. Make a copy of that file under `.asset-work\` before experimenting, or use your editor's local history. `git restore` can wipe earlier edits too. A Git branch alone does not back up uncommitted files.
- In the editor, expand **Project annotation storage and backups** and choose **Create database backup** after saving. Git ignores the live `house-plan\_review-data\annotations.sqlite3` and its backups. Unsaved browser drafts are outside the backup.
- Boundaries, corrections, names, photo assignments and coverings live in separate files under `house-plan\`. Review changes there separately. Keep `_review-data`, `_review-snapshots` and `_floor-coverings` intact when cleaning up builds.

### Try saves in a scratch session

For experiments with new objects, use this **instead of** the normal launcher.
The first run starts with a separate empty annotation database. Later runs
reuse it. Paste the commands into CMD with each `^` at the end of its line.

```cmd
if not exist .asset-work\practice mkdir .asset-work\practice
if not exist .asset-work\practice\photos.json copy house-plan\_room-evidence\photograph-overrides.json .asset-work\practice\photos.json
start-server.cmd --port 8766 ^
  --annotations-db .asset-work\practice\annotations.sqlite3 ^
  --floor-coverings-dir .asset-work\practice\coverings ^
  --room-names-file .asset-work\practice\names.json ^
  --photo-overrides-file .asset-work\practice\photos.json
```

Open [the practice editor on port 8766](http://127.0.0.1:8766/). These options
redirect annotations, coverings, names and photo assignments. **Saving base
boundaries or corrections still changes project files**, and regeneration still
writes the shared extracts. Use a separate checkout for those experiments.
Changing only the port leaves all storage shared.

## Find the code to edit

Press **F12** and use the element picker (**Ctrl+Shift+C**) to find a control's
`id`. Search the `tools` folder for that exact string. For example, run
`findstr /n /c:"plan-rotate-right" tools\room-review.html tools\*.js`.
Keep the file's existing encoding and line endings. Avoid reformatting whole
HTML files, especially those with embedded scripts.

| What you want to change | Start here | See the result |
| --- | --- | --- |
| Editor layout, buttons, plan zoom and rotation | [room-review.html](../tools/room-review.html) including its inline script, [room-review.css](../tools/room-review.css), [review-actions.js](../tools/review-actions.js) for icons and labels | Reload the editor |
| Camera, object drawing, selection, undo, saving, shortcuts | [room-annotations.js](../tools/room-annotations.js). Search for `initializeAnnotationEditor`, `syncAnnotationUI` or `renderAnnotationOverlays` | Reload the editor |
| Markups, room outlines and floor finishes | [plan-markups.js](../tools/plan-markups.js), [room-boundaries.js](../tools/room-boundaries.js), [floor-coverings.js](../tools/floor-coverings.js) | Reload the editor |
| Labels, photo groups and reassignment | [room-labels.js](../tools/room-labels.js), [room-collections.js](../tools/room-collections.js), [photo-assignments.js](../tools/photo-assignments.js) | Reload the editor |
| HTTP requests, validation and persistence | [rooms.py](../tools/rooms.py) dispatches commands, [room_review.py](../tools/room_review.py) handles routes, [review_annotations.py](../tools/review_annotations.py) owns annotation storage | Restart the server and reload |
| Whole building and walk mode | [reconstruct_building.py](../tools/reconstruct_building.py), [building-preview.html](../tools/building-preview.html), [building-preview.js](../tools/building-preview.js), [building-walk.js](../tools/building-walk.js) | Rebuild the building |
| Floor and room studies | `tools\reconstruct_floor1.py` through `reconstruct_floor6.py`, [reconstruct_room.py](../tools/reconstruct_room.py), `tools\reconstruction-preview.html` and `.js` | Rebuild that floor or room |
| Shared 3D shapes and materials | `tools\reconstruction-geometry.js`, `reconstruction-furnishings.js`, `floor-covering-materials.js` | Rebuild each affected preview |
| Floor 5 calibration, slab and exterior | `tools\calibration.html`, `.css`, `.js`, `plan_calibration.py`, `slab_geometry.py`, `exterior_geometry.py` | Rebuild calibration |
| Standalone file index and original walkthrough | [house-plan/index.html](../house-plan/index.html) and [3d-models/9E71_3d_viewer_offline.html](../3d-models/9E71_3d_viewer_offline.html). The two root HTML files redirect here | Open from disk and refresh |

To trace a save, follow `load()` in `room-review.html` from `GET /api/state` to
`initializeAnnotationEditor()`. Then search for `/api/editor/save` in the client
and in `do_POST` in `room_review.py`. The server passes the request to
`AnnotationStore.write()`. If you add a new editor script, include it in the
HTML in dependency order **and** add its exact URL to the `/tools/` allowlist
in `do_GET`. Otherwise the server returns 404.

## Add a keyboard shortcut

In the editor, focus the plan and press **?** for the current shortcuts. The
toolbar bindings live in [room-annotations.js](../tools/room-annotations.js).
The quickest way to add one is to trigger a button that already works.

### Example — Q and E rotate the plan

1. In `tools\room-review.html`, find `plan-rotate-left` and `plan-rotate-right`. Their `onclick` handlers call `rotatePlan()` in 15° steps. This rotates the view and leaves saved coordinates alone.
2. In `tools\room-annotations.js`, find `const TOOLBAR_SHORTCUTS = [`. Insert these two **entries inside the array**, just above the existing `fit` entry. Keep the trailing commas.

```js
  {key: 'q', label: 'Q', id: 'plan-rotate-left'},
  {key: 'e', label: 'E', id: 'plan-rotate-right'},
```

3. Save the file. Run `node --check tools\room-annotations.js` if Node is installed. Reload the editor, choose **Pan** with **V**, and click the plan. **Q** should subtract 15° and **E** should return to the starting angle. At 0° the display wraps to 345° and back to 0°.
4. Open **?** and check both rows. Close it, hover over each button and check the tooltip. Try holding a key, typing in a text field and pressing a key with help open. Only a fresh press in the workspace should rotate the plan.
5. To undo this example, remove just those two entries, save and reload. The example is optional and the keys are unassigned in the current editor.

`initializeToolbarShortcuts()` builds the help list, tooltips and
`aria-keyshortcuts` from the array. `toolbarKeyDown()` finds the first matching
entry and clicks its control. Use an existing, unique HTML `id` without `#`.
A missing ID can break initialization. A disabled control or an already pressed
tool will not be clicked again. For a new action, first add a button and wire
its click handler, then give the button a key.

### Pick a key without breaking another action

- `key` is lowercase, `label` is what users see, and optional `name` overrides the control's accessible label in help. `aliases` accepts extra key values, as in the zoom-in entry.
- For a modifier combination, follow the existing `mod+s` or `mod+shift+s` entry, including its `aria` value. `mod` means Ctrl on Windows or Command on macOS. Plain **Shift+letter** matches the same letter unless handled explicitly. Alt bypasses the toolbar.
- Check the special cases in `toolbarKeyDown()` for **R / Shift+R** and **Page Up / Page Down**. Check `annotationKeyDown()` for movement, rotation, Enter, Delete and Escape, and `alignmentKeyDown()` for **Alt+Numpad**. The toolbar listens on the document before plan-level handlers, so assigning **W** there can steal movement.
- Search `plan-markups.js`, `room-boundaries.js` and `floor-coverings.js` for `keydown` before reusing a key. Keep typing, dialog, gesture and repeat checks intact. For custom behavior outside the array, add a help row in `initializeToolbarShortcuts()` and update the [editor documentation](room-annotation-editor.md).

### Shortcuts in the 3D views

The building uses `bindings` in `tools\building-walk.js`. For example, adding
`KeyI:'ahead',` inside that object gives physical **I** the same movement as
**W**. Keep the existing key-up and window-blur handling so movement stops.
**F** and **M** are handled in `tools\building-preview.js`. Arrow travel outside
walk mode uses `createKeyTravel()` in `tools\reconstruction-geometry.js`.
Update `walkHint` in `tools\building-preview.js` and rebuild the building.
The original offline viewer has its own inline `keydown` handler near
`walk.keys` in `3d-models/9E71_3d_viewer_offline.html`.

## Build 3D previews

Save changes in the editor first. The builders read saved data, including
`house-plan\_reconstruction\` settings and the default annotation database.
They cannot see drafts in a tab. **Edit the files in `tools\`.** The next build
overwrites generated HTML under `.asset-work\`. The published copies under
`3d-models\reviews\` stay frozen.

For the current building, run the following in the second CMD window.

```cmd
.venv\Scripts\python.exe tools\reconstruct_building.py
```

Wait for the printed preview path. With the server running, open or refresh
[the working building](http://127.0.0.1:8765/.asset-work/building-reconstruction/index.html).
Use the served page for issue reporting. For a quick offline look,
`3d-models\preview-current.cmd` **rebuilds and opens** the building.
`start-review-and-preview.cmd` only builds it **if missing**, so running
that launcher again can leave you looking at old code.

| Target | Run from the root | Open under `.asset-work\` |
| --- | --- | --- |
| Building, including service and spiral stair previews | `.venv\Scripts\python.exe tools\reconstruct_building.py` | `building-reconstruction\index.html` |
| Floor 5 and its individual rooms | `.venv\Scripts\python.exe tools\reconstruct_floor5.py` | `floor5-reconstruction\index.html` |
| Room A alone | `.venv\Scripts\python.exe tools\reconstruct_room.py` | `room-a-reconstruction\index.html` |
| Floor 5 calibration, slab and exterior | `.venv\Scripts\python.exe tools\inspect_calibration.py` | `floor5-calibration\index.html` |

For Floors 1–6, change the number in both the floor command and output path,
or run the corresponding `3d-models\preview-floor5.cmd` launcher. Calibration
has its own `3d-models\inspect-floor5.cmd` launcher. A floor build does not
refresh the combined building. Rebuild both if you use both views.

- **Keep a test build separate** — Run `.venv\Scripts\python.exe tools\reconstruct_floor5.py --output .asset-work\practice` and open `.asset-work\practice\floor5-reconstruction\index.html` from disk. This changes only the output folder. For a floor build with alternative data, `--database` must point to a database containing the objects named in that floor's configuration. The empty practice database is for editor tests. The whole-building script reads the default database unless replaying a snapshot.
- **Diagnosing a build** — For a building, floor or room, check `report.json` beside `index.html` for warnings, `scene.json` for generated geometry and `snapshots\` for the captured inputs. If geometry is wrong in the scene, check the saved data and Python builder. If the scene is correct, check the JavaScript renderer and visibility controls. Calibration writes `calibration.json` instead.
- **Original offline walkthrough** — Only after changing traced polygons in `house-plan\9E71_all_floors_geometry.json`, run `.venv\Scripts\python.exe tools\embed_walk_data.py`. It rewrites the navigation block in the tracked offline HTML. It leaves the GLB and DAE meshes alone. Preserve the embedded Three.js and OrbitControls scripts, which the other builders also read.

## Set up a fresh checkout

Skip this section if your existing editor works. Use Git LFS, `uv`, Python 3.12
and Chrome or Edge. Node.js 22+ is useful for the JavaScript tests. On this PC
the project uses `.venv\Scripts\python.exe`, which may differ from `python` on
your PATH. No environment activation is needed.

1. In a new clone with Git LFS installed, run the following. Create the environment only if `.venv` is missing.

```cmd
git lfs pull
uv venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r requirements-rooms.txt
.venv\Scripts\python.exe --version
```

2. **Before starting the editor**, follow [Restore into a new checkout](../house-plan/_review-snapshots/README.md#restore-into-a-new-checkout) if you want the released annotations. Starting with no database creates an empty one. Never copy a release over live work.
3. For missing reference photographs or PDF assets, follow [Rebuild assets after cloning](../README.md#rebuild-assets-after-cloning). Check the [local archive notes](NOTES.md#local-efta-1-pdf-archive) before downloading. The asset and contact-sheet requirements are separate from the room environment.
4. Generate the room catalogue, validate it, then start the server.

```cmd
.venv\Scripts\python.exe tools\rooms.py extract --all
.venv\Scripts\python.exe tools\rooms.py validate --all
start-server.cmd
```

For a single floor, use `extract --floor floor5` and `validate --floor floor5`.
This regenerates files under `house-plan\_room-extracts\`. Skip extraction for
routine CSS, JavaScript and shortcut edits. Before changing trace coordinates,
read the [room extraction guide](room-extraction.md) and the
[coordinate-frame decision](decisions/0019-editor-background-coordinate-frame.md).

## Tests and troubleshooting

Choose the checks for the part you changed. The browser tests below use
Chrome or Edge. Set `CHROME_PATH` to the browser executable if it is installed
in a custom location. Run the 3D browser test after rebuilding the building.

| Change | CMD checks |
| --- | --- |
| Editor JavaScript | `node --check tools\room-annotations.js` then `node --test tests\plan-object-controls.test.cjs` |
| Toolbar bindings and help | `node tests\review-annotations-browser.cjs` uses a temporary database |
| Panels and floor navigation | `node tests\review-layout-browser.cjs` |
| Saved annotations | `.venv\Scripts\python.exe -m unittest discover -s tests -p "test_review_annotations.py"` |
| Building walk controls | `node --test tests\building-walk.test.cjs` then `node tests\building-walk-browser.cjs` |
| Calibration | `.venv\Scripts\python.exe -m unittest discover -s tests -p "test_plan_*.py"` |
| Standalone walkthrough and index | `node --test tests\walkthrough.test.cjs tests\index.test.cjs` |

If you keep **Q/E**, add a regression check in
[review-annotations-browser.cjs](../tests/review-annotations-browser.cjs)
just after the assertion containing `V selects pan`. The existing helpers
send keystrokes and read the page. The second key restores the original angle.

```js
    const initialAngle = await evaluate("$('plan-rotation').valueAsNumber");
    await key('q');
    assert.equal(await evaluate("$('plan-rotation').valueAsNumber"), (initialAngle + 345) % 360);
    await key('e');
    assert.equal(await evaluate("$('plan-rotation').valueAsNumber"), initialAngle);
```

| Symptom | What to check |
| --- | --- |
| Shortcut does nothing | Focus the plan, close dialogs and check **?**. In the F12 Console, try `document.activeElement.id` and `document.getElementById('plan-rotate-left').disabled`. Check for a duplicate key or an error during initialization. |
| Editor is blank or a file returns 404 | Use the printed `http://127.0.0.1` address. Check **F12 → Console** for the first error and **Network** for the failed URL. Check the server allowlist for new scripts. |
| Save fails after a restart | Keep the tab open and copy any unsaved notes or values first. The server issues a new session token on restart. Reload the page at the printed address before resuming edits. |
| Old 3D result | Check the tab's path, rebuild the correct target and reload. A failed build can leave the last successful HTML in place. |
| Missing module or missing catalogue | Check the Python path and install the room requirements into that environment. If `manifest.json` is missing, run the extraction step above. |

Before keeping a change, run `git status --short`, `git diff -- tools tests`
and `git diff --check`. Review untracked files separately. Keep generated files
and live data out of commits. For a user-visible change, update the relevant
[specification](specifications/README.md) and [Unreleased changelog](../CHANGELOG.md#unreleased).
The [EFTA](../cli/efta/README.md) and [auction image](../cli/auction-images/README.md)
utilities are separate Python projects with their own setup and tests.
