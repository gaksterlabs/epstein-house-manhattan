# Floor and ceiling dimensions from the architectural PDFs

Recorded 2026-12-02; source locations and complete blueprint collection reviewed 2026-12-12. Status: visually checked drawing readings and derived calculations; pending adoption into the vertical model.

The architectural sections give explicit finished-floor elevations, allowing floor-to-floor heights to be calculated directly. Interior elevations also give room-specific ceiling levels and opening/trim details. These findings provide a stronger basis for vertical reconstruction while the owner continues placing doors and other features in the existing plan editor.

The versioned [evidence record](../house-plan/_room-evidence/vertical-dimensions.json), schema 1.0.0, retains exact readings in inches, metric conversions, source PDF SHA256 checksums, one-based PDF page positions, stamped EFTA page IDs and pending mapping decisions. It is evidence for a future adapter update; the running editor and model do not consume this file automatically.

The current source directory is `house-plan/_blueprints/`. It contains five PDF sets and 95 matching Bates-named page PNGs. The [blueprint source review](blueprint-source-review.md) covers the complete collection, including additional floor plans, stair sections and interior details beyond the two PDFs used for the readings below. The two cited PDFs still match the original evidence checksums. Page-image links below use stamped Bates IDs; PDF page positions remain one-based.

## Complete owner-supplied elevation schedule

On 2026-12-13 the owner supplied the following complete schedule and identified
[EFTA00258225.pdf](../house-plan/_blueprints/EFTA00258225.pdf) as its source.
The [machine-readable schedule](../house-plan/_room-evidence/level-elevations.json)
retains the original feet/inches, exact signed inch totals, exact metre conversions,
source checksum, per-level stamped page IDs, one-based PDF page positions,
page-image paths and calculated offsets from the main ground-floor finish.
Ground through sixth agree with the previously checked readings below. The owner
also supplied the page references below; their PDF positions and image paths match
the blueprint inventory. This locator check does not independently re-read the
additional elevations. The schedule uses schema 1.1.0.

| Level | Source elevation | Elevation (m) | Relative to ground finish (m) | Source page image | PDF page |
| --- | --- | ---: | ---: | --- | ---: |
| Top Chimney | 108 ft 0 in | 32.918400 | 31.394400 | [EFTA00258227](../house-plan/_blueprints/EFTA00258227.png) | 3 |
| Roof | 105 ft 3 3/8 in | 32.089725 | 30.565725 | [EFTA00258227](../house-plan/_blueprints/EFTA00258227.png) | 3 |
| 7th | 94 ft 4 in | 28.752800 | 27.228800 | [EFTA00258226](../house-plan/_blueprints/EFTA00258226.png) | 2 |
| 6th | 82 ft 1 1/8 in | 25.022175 | 23.498175 | [EFTA00258229](../house-plan/_blueprints/EFTA00258229.png) | 5 |
| 5th | 70 ft 7 in | 21.513800 | 19.989800 | [EFTA00258229](../house-plan/_blueprints/EFTA00258229.png) | 5 |
| 4th | 57 ft 11 1/2 in | 17.665700 | 16.141700 | [EFTA00258229](../house-plan/_blueprints/EFTA00258229.png) | 5 |
| 3rd | 40 ft 11 3/4 in | 12.490450 | 10.966450 | [EFTA00258229](../house-plan/_blueprints/EFTA00258229.png) | 5 |
| 2nd | 21 ft 11 5/8 in | 6.696075 | 5.172075 | [EFTA00258228](../house-plan/_blueprints/EFTA00258228.png) | 4 |
| 1st/Ground | 5 ft 0 in | 1.524000 | 0.000000 | [EFTA00258228](../house-plan/_blueprints/EFTA00258228.png) | 4 |
| Cellar | -(7 ft 6 3/8 in) | -2.295525 | -3.819525 | [EFTA00258235](../house-plan/_blueprints/EFTA00258235.png) | 11 |
| Subcellar | -(17 ft 5 5/8 in) | -5.324475 | -6.848475 | [EFTA00258235](../house-plan/_blueprints/EFTA00258235.png) | 11 |

Conversion uses exactly **1 inch = 0.0254 m**. The leading minus applies to
the entire basement measurement. Source-datum elevations retain the supplied
zero; the previously reviewed section identifies sidewalk EL 0. Ground-relative
values subtract **1.524 m**, making the main ground-floor finish zero.
The retained decimal places express conversion precision, not survey accuracy.
These level elevations do not establish clear ceiling heights.

From 2026-12-14 the [ten-level structural study](specifications/building-reconstruction.md)
consumes this schedule through an explicit floor-key mapping in its configuration.
It calculates `(elevation_inches - 60) * 0.0254` for each level. The evidence
record's original pre-adoption status is retained as provenance. Active editor
transforms and the original viewer/GLB/DAE remain unchanged. Roof patches use
local slab-label offsets rather than assuming every roof surface equals the
Roof schedule datum. Room ceiling heights remain a separate modelling task.

## First PDF floor and structural levels

[EFTA00258225.pdf](../house-plan/_blueprints/EFTA00258225.pdf) contains 26 pages. [PDF page 4](../house-plan/_blueprints/EFTA00258225.pdf#page=4), stamped **EFTA00258228**, is a section fragment showing the ground, second and third floors. [PDF page 5](../house-plan/_blueprints/EFTA00258225.pdf#page=5), stamped **EFTA00258229**, is longitudinal section **A-203** and supplies the higher floor levels. Direct page images: [EFTA00258228](../house-plan/_blueprints/EFTA00258228.png) and [EFTA00258229](../house-plan/_blueprints/EFTA00258229.png). Fractions below were checked visually against the drawings rather than accepted from OCR.

| Drawing level | Top of finished floor | Top of structural slab | PDF page |
| --- | --- | --- | --- |
| Ground main floor | 5 ft 0 in | 4 ft 8 in | 4 |
| Second floor | 21 ft 11 5/8 in | 21 ft 7 5/8 in | 4 |
| Third floor | 40 ft 11 3/4 in | 40 ft 7 3/4 in | 4; repeated on 5 |
| Fourth floor | 57 ft 11 1/2 in | 57 ft 7 1/2 in | 5 |
| Fifth floor | 70 ft 7 in | 70 ft 3 in | 5 |
| Sixth floor | 82 ft 1 1/8 in | 81 ft 9 1/8 in | 5 |

The sixth-floor finished-floor label reads **82 ft 1 1/8 in**. The current viewer's uncertain reading was **81 ft 1 1/8 in**. The drawing supports correcting that reading when the complete vertical schedule is adopted.

The consistent four-inch finished-floor to structural-slab-top difference describes finish buildup. It does not establish the full structural slab thickness or the entire zone between a ceiling and the floor above.

### Derived floor to floor heights

Each value is the upper finished-floor elevation minus the lower finished-floor elevation. Metric values use exactly 0.0254 metres per inch; displayed values are rounded.

| Between drawing floors | Derived height | Approximate metres |
| --- | --- | --- |
| Ground to second | 16 ft 11 5/8 in | 5.172 |
| Second to third | 19 ft 0 1/8 in | 5.794 |
| Third to fourth | 16 ft 11 3/4 in | 5.175 |
| Fourth to fifth | 12 ft 7 1/2 in | 3.848 |
| Fifth to sixth | 11 ft 6 1/8 in | 3.508 |

### Datum and entrance levels

The same page 4 section identifies sidewalk at **0 ft**, the lowered entrance finish at **0 ft 4 in**, and the main ground-floor finish at **5 ft**. The existing building-local frame instead uses the first-floor main finish as provisional Z zero; the legacy viewer places that finish at 9.5 feet in its own frame. Absolute drawing elevations must therefore be rebased before being applied to either model frame.

If the drawing's ground floor is confirmed to map to project `floor1`, the candidate building-local elevation is `(drawing elevation in inches - 60) * 0.0254`. These candidate offsets are saved in the JSON as calculations, not active floor configuration. Cellar/subcellar sections on other sheets remain available for a separate reading and alignment review.

## Second PDF interior details and room ceilings

[EFTA00258277.pdf](../house-plan/_blueprints/EFTA00258277.pdf) contains 31 pages of cover material, interior elevations and construction details. Its window/door depictions, trim dimensions and ceiling annotations can constrain specific features once their drawing rooms/types are matched to the photographed condition. No universal opening height has been derived.

[PDF page 8](../house-plan/_blueprints/EFTA00258277.pdf#page=8), stamped **EFTA00258284**, sheet **A-275**, shows a ground-floor vestibule with finished floor at **5 ft** and ceiling underside at **18 ft**: a **13 ft / 3.9624 m** clear height. [PDF page 9](../house-plan/_blueprints/EFTA00258277.pdf#page=9), stamped **EFTA00258285**, repeats those levels for another ground-floor vestibule elevation.

Direct page images: [EFTA00258284](../house-plan/_blueprints/EFTA00258284.png) and [EFTA00258285](../house-plan/_blueprints/EFTA00258285.png).

For comparison, the first PDF's page 4 Entry Hall section has floor at **5 ft** and ceiling underside at **19 ft 9 in**, giving **14 ft 9 in / 4.4958 m** clear height. Ceiling heights therefore need room-specific assignments. Neither example has been assigned to Room A.

## Adoption into the reconstruction

The readings describe renovation design drawings; their correspondence to the photographed configuration needs checking. The next vertical modelling change should:

1. Confirm drawing-to-project floor and room mappings, including local ceiling changes.
2. Reconcile sidewalk, lowered entrance, main floor and legacy model datums together.
3. Introduce the drawing-derived floor schedule with source provenance, keeping ceiling and opening heights separate.
4. Preserve earlier snapshots and explicitly handle any spatial-review basis changes rather than silently rewriting saved annotations.

The Room A preview's 2.9 m wall height, 2.1 m door height and 0.8/2.3 m window sill/head settings remain display estimates until corresponding details are mapped. Native-pixel door/camera placements can continue independently. See the [pilot report](room-reconstruction-pilot.md) and [coordinate conventions](../house-plan/_spatial-reference/coordinate-system.md).
