# 0050 Entry steps and street level

Accepted 2026-12-18. Extends decisions 0040, 0046 and 0048.

**Problem.** The Entry Hallway was a flat floor at the Floor 1 level, and the
exterior put the street just beneath the Floor 1 slab. The drawings and the
Entryway photographs show a street-level landing inside the doors and a flight
of limestone steps up to the Ground Floor.

**Evidence.**

- EFTA00258228, Despont longitudinal section: sidewalk EL 0 ft 0 in, Entry Hall
  1-15 floor EL 0 ft 4 in, steps, Ground Floor EL 5 ft 0 in.
- EFTA00258231, A-206 transverse section: Entry Hall finish floor EL 0 ft 8 in.
- EFTA00258300, A-291 Entry Hall section and stone details: finish floor
  EL 0 ft 8 in, limestone steps with 6 1/2 in risers and 12 in treads.
- Entryway photographs EFTA00000829, 853 and 858: full-width steps, a handrail
  on each side, a mat at the doors, side doors on the upper landing.
- The saved `Stairs_02` marker gives the plan extent of the steps.

**Decision.** The landing is 4 ft 4 in (1.3208 m) below the floor, from A-206
and A-291. Eight risers of 6 1/2 in make that height. The steps fill the saved
marker, so the going is about 0.33 m, not the drawn 12 in. The landing runs
from the marker to the street doors. The street doors start at the landing.
The sidewalk is 1.524 m below the Floor 1 finish, and the street front follows
it. `docs/vertical-dimensions.md` already recorded these levels.

**Model.** `entry_stairs` and `street_elevation_m` in
`house-plan/_reconstruction/building.json`. The Floor 1 assembly cuts the
floor and lowers the doors in the scene only. The building caps the Cellar
walls beneath the landing. Saved regions, markers, door records and the
Cellar study are unchanged. Snapshots without the two keys build as before.

**Limits.** Landing depth, lining walls, handrails, mat and door height are
estimates. EFTA00258228 gives EL 0 ft 4 in for the landing; the model uses the
two other sheets. The Cellar ceiling under the entry is not modelled. The rear
yard level is unchanged. Walk and photo viewpoints on the landing keep the
Floor 1 eye height.
