# Floor and ceiling dimensions from the architectural PDFs

Recorded 2026-12-02. Status: visually checked drawing readings and derived calculations; pending adoption into the vertical model.

The architectural sections give explicit finished-floor elevations, allowing floor-to-floor heights to be calculated directly. Interior elevations also give room-specific ceiling levels and opening/trim details. These findings provide a stronger basis for vertical reconstruction while the owner continues placing doors and other features in the existing plan editor.

The versioned [evidence record](../house-plan/_room-evidence/vertical-dimensions.json), schema 1.0.0, retains exact readings in inches, metric conversions, source PDF SHA256 checksums, one-based PDF page positions, stamped EFTA page IDs and pending mapping decisions. It is evidence for a future adapter update; the running editor and model do not consume this file automatically.

## First PDF floor and structural levels

[EFTA00258225.pdf](../house-plan/_Other-floorplans/EFTA00258225.pdf) contains 26 pages. [PDF page 4](../house-plan/_Other-floorplans/EFTA00258225.pdf#page=4), stamped **EFTA00258228**, is a section fragment showing the ground, second and third floors. [PDF page 5](../house-plan/_Other-floorplans/EFTA00258225.pdf#page=5), stamped **EFTA00258229**, is longitudinal section **A-203** and supplies the higher floor levels. Fractions below were checked visually against the drawings rather than accepted from OCR.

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

[EFTA00258277.pdf](../house-plan/_Other-floorplans/EFTA00258277.pdf) contains 31 pages of cover material, interior elevations and construction details. Its window/door depictions, trim dimensions and ceiling annotations can constrain specific features once their drawing rooms/types are matched to the photographed condition. No universal opening height has been derived.

[PDF page 8](../house-plan/_Other-floorplans/EFTA00258277.pdf#page=8), stamped **EFTA00258284**, sheet **A-275**, shows a ground-floor vestibule with finished floor at **5 ft** and ceiling underside at **18 ft**: a **13 ft / 3.9624 m** clear height. [PDF page 9](../house-plan/_Other-floorplans/EFTA00258277.pdf#page=9), stamped **EFTA00258285**, repeats those levels for another ground-floor vestibule elevation.

For comparison, the first PDF's page 4 Entry Hall section has floor at **5 ft** and ceiling underside at **19 ft 9 in**, giving **14 ft 9 in / 4.4958 m** clear height. Ceiling heights therefore need room-specific assignments. Neither example has been assigned to Room A.

## Adoption into the reconstruction

The readings describe renovation design drawings; their correspondence to the photographed configuration needs checking. The next vertical modelling change should:

1. Confirm drawing-to-project floor and room mappings, including local ceiling changes.
2. Reconcile sidewalk, lowered entrance, main floor and legacy model datums together.
3. Introduce the drawing-derived floor schedule with source provenance, keeping ceiling and opening heights separate.
4. Preserve earlier snapshots and explicitly handle any spatial-review basis changes rather than silently rewriting saved annotations.

The Room A preview's 2.9 m wall height, 2.1 m door height and 0.8/2.3 m window sill/head settings remain display estimates until corresponding details are mapped. Native-pixel door/camera placements can continue independently. See the [pilot report](room-reconstruction-pilot.md) and [coordinate conventions](../house-plan/_spatial-reference/coordinate-system.md).
