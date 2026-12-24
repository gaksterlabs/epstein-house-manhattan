
# Using Wall Textures


Files named with the full space ID from `room-ids.md` now match, and this includes the bedroom spiral stair. I added exact-ID matching in [floor_materials.py:711](tools/floor_materials.py:711).

- **Spiral stair:** the spiral stair has 17 sectors: Spiral-A to G on floor 2, H and K to O on floor 3, and P to S on floor 4. Each sector has wall faces in front of it, so its image goes on the stairwell walls.
- **Steps and treads:** these keep their wood colour. They are a separate model, not walls.
- **Naming:** use `floor3__F3-UNLABELLED-014__wall.png` for one sector. Any text after the second `__` is fine. For example, `floor3__F3-UNLABELLED-014__window-wall__detail.png` also matches.
- **Whole stair:** use one file with no floor prefix, such as `Spiral_wall.png`. It matches every room labelled "Spiral-…" on all three floors.
- **Both kinds of name:** if a group-code file and a full-ID file both cover a room, the full-ID file wins.
- **Coverage:** 167 of the 188 IDs in the list match. The 21 cellar IDs for the 2019 layout cannot match, because the 3D build uses the historical cellar layout.
- **Checks:** the build and the 32 building tests pass.
- **Not seen yet:** `_wall-finishes` has no spiral images yet, so I have not seen a spiral texture render.

After you add the images, rebuild and reload the page with Ctrl+F5:
#### Whole Building Rebuild
```powershell
.venv\Scripts\python tools\reconstruct_building.py
```
		
## Floor Specific Rebuild
```powershell
.venv\Scripts\python tools\reconstruct_floorN.py
```

The floor-only pages are made by a separate build and viewer, and I added the textures to the building preview only.

| | Building preview | Floor-only pages, for example `floor3-reconstruction` |
| --- | --- | --- |
| Build | `reconstruct_building.py` | `reconstruct_room.py` |
| Viewer | `building-preview.js` | `reconstruction-preview.js` |
| Wall code | `rebuildWalls`, which now calls `roomWalls` | [reconstruction-preview.js:40](tools/reconstruction-preview.js:40), which still uses the plain `palette.wall` |
| Units | Metres | Feet |

The floor pages have the data the method needs: `walls` and `spaces` with outlines.

**What the change needs:**
- **Build:** call `wall_preview` from `reconstruct_room.py` for that floor's spaces.
- **Viewer:** move `wallSide` and `roomWalls` into `floor-covering-materials.js`, which both viewers load. Then call them at [reconstruction-preview.js:40](tools/reconstruction-preview.js:40).
- **Units:** convert the tile size and the 0.3 m probe to feet.
- **Rebuild:** rebuild each floor page you want to see.

# Regenerating room ids 
I wrote [room_ids.py](tools/room_ids.py). It rebuilds [room-ids.md](house-plan/_wall-finishes/room-ids.md) from the live room data. Run it after you mark out or rename a room:

```powershell
.venv\Scripts\python tools\room_ids.py
```

- **Checked:** the new file has the same 188 rows as the hand-written one. The only new data is one name, `F4-UNLABELLED-002`, which is now "Stair hall; contains OPEN TO BELOW annotation".
- **Intro text:** the file now says that a script makes it. The cellar note now says that the 3D previews show only the historical IDs.
- **Sources:** room names come from `_room-names.json`, or from the space's source description when no saved name exists.
- **Errors:** if a floor's room data cannot be read, the file shows the error under that floor's heading and the script carries on.

# Advice for better textures

The cheapest gains come from better source images. The next gains come from three small code changes.

**Better source images (no code):**
- **Shoot or crop the wall face-on.** Remove the perspective with a perspective crop, for example in Photoshop. Angled snips look skewed when they repeat.
- **Crop to plain wall only.** Leave out furniture, ceiling, floor, doors and frames, or they repeat across the room.
- **Even out the lighting.** Photos have shadows and hot spots built in, and the 3D lighting adds its own. A flat, evenly lit crop looks cleaner.
- **Make each crop tile without seams.** Use an offset filter, then heal the seams. Without this, a grid of edges shows on long walls.
- **Name every room.** About 70% of wall faces stay plain now. Corridors, vestibules, stairs and closets need images too.

**Small code changes:**
1. **Use the real tile size.** Each image now covers 1.5 m of wall, whatever it shows. You could give a size in the file name, for example `…__wall__1.2x2.4m.png`. Then panels and wallpaper repeat at a true scale.
2. **Stretch full-height designs.** Panelling with a dado rail and cornice cannot repeat upward. One image stretched floor to ceiling, repeating only along the wall, would look much better.
3. **Make seamless tiles in the build.** `floor_materials.py` already does this for floor snips. The same step could run for wall images.
4. **Raise the resolution for fine patterns.** Images shrink to 512 px. For wallpaper, 1024 px looks sharper but makes the page larger.

**Later, if needed:**
- **One wall, one image:** a texture for a single wall, such as a fireplace wall or a mural, instead of one image per room.
- **Painting fix:** check why the Drawing Room painting went out of view. It may sit inside the textured wall face.

For the most effect with the least work, I suggest 1 and 2 together, at about 15 lines.