# 0070  Floor 7 room studies

- Date: 2026-12-30
- Status: Accepted
- Extends: decisions 0044 (Floor 6 room studies) and 0069

## Context

Floor 7 comes from drawing A-108 in EFTA00258226, found later in the DoJ
release. The FBI photographs and room letters do not cover it. The owner still
wants Floor 7 treated like Floors 1 to 6: its own overview page and button,
room pages, and furniture added through the editor.

Floor 7 differs from the other floors in two ways:

- It has no legacy model level. The room builder needed one for its slab and
  its alignment checks.
- `floors.json` has no metric adapter for it. The building view places it with
  a provisional study in `building.json` (`level_studies.floor7`). Adding a
  metric adapter to `floors.json` would change the source basis, so every saved
  Floor 7 boundary and correction would need a migration.

## Decision

1. Floor 7 rooms use added labels 7A to 7C (`added_room_labels` in
   `floors.json`). A digit first means "outside the FBI set".
2. `house-plan/_reconstruction/floor7.json` sets `legacy_model: false` and
   `building_registration: true`. `tools/reconstruct_floor7.py` builds the
   page with the shared floor-study builder.
3. With `building_registration`, a room study takes its frame from the
   building study for that floor, after it checks the trace checksum. It pins
   `building.json` in its reference checksums. The page and the building view
   therefore use the same frame. The editor frame stays native.
4. Without a legacy level, a room study uses its own outline as its supported
   floor. It has no legacy boundary comparison.
5. The building build includes `floor7_study` when it is present. Older
   building snapshots without it still replay.
6. The red-wall extractor gets `passage_zones_px`: boxes with no doors. On
   Floor 7 they stop the greenhouse highlight edge and the white lining lines
   in the rear wall from becoming doors. The light-court and front-terrace bands
   are cleared from the red walls and built as 1.05 m parapets.

## Consequences

- Floor 7 has a page, a **Floor 7** button on every preview, and room pages
  for 7A, 7B and 7C.
- The Floor 7 scale and position stay provisional, as in the building study.
- Some saved Floor 7 doors and open-space markers sit up to 0.5 ft off the
  red-wall gaps. The build reports them as warnings. Move them in the editor
  to clear the warnings.
