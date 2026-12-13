# Blueprint source review

Reviewed 2026-12-12 for the next 3D reconstruction phase. The current local source
directory is `house-plan/_blueprints/`. It contains **five PDFs, 95 PDF pages and
95 corresponding page PNGs**. Every PDF page has exactly one PNG whose filename
begins with its stamped Bates ID; descriptive suffixes on two PNGs are preserved.

The versioned [inventory](../house-plan/_room-evidence/blueprints-inventory.json)
records each PDF's SHA256, size and page count, and each page's one-based PDF
position, Bates ID, exact PNG path, PNG SHA256 and dimensions. All PNGs passed
image integrity checks; every expected Bates ID was found in its PDF page text.
These checks establish catalogue coverage, not pixel equivalence between a PDF
render and its PNG.

## Complete collection

| PDF | Pages / Bates range | Contents seen in the visual overview |
| --- | --- | --- |
| [EFTA00257881](../house-plan/_blueprints/EFTA00257881.pdf) | 7 / EFTA00257881-00257887 | Marked basement and floors 6 through 1, with coloured room identifiers and investigation annotations. |
| [EFTA00258220](../house-plan/_blueprints/EFTA00258220.pdf) | 5 / EFTA00258220-00258224 | Architectural floor plans: second, fourth, third, sixth and fifth, respectively. |
| [EFTA00258225](../house-plan/_blueprints/EFTA00258225.pdf) | 26 / EFTA00258225-00258250 | Another fifth-floor plan, seventh floor and roof, building sections, cellar/subcellar sections, stairs and landings, kitchen/dining elevations, elevator vestibule and sitting-room details. |
| [EFTA00258251](../house-plan/_blueprints/EFTA00258251.pdf) | 26 / EFTA00258251-00258276 | Interior elevations: sitting room, master bedroom, pantry passage, bath/shower and vestibules, powder rooms, dressing passage, exercise room, guest suites and further room elevations. |
| [EFTA00258277](../house-plan/_blueprints/EFTA00258277.pdf) | 31 / EFTA00258277-00258307 | Two administrative/cover pages, then staff-room, powder-room and vestibule elevations, further room elevations, notes/legend, stair detail, master-bathroom and joinery/fixture details, and staff-room elevations. |

All 95 pages were visually reviewed through labelled contact sheets, with PDF
text used to help locate labels. This is a source-discovery pass, not a complete
dimension transcription or identification of each drawing room with an editor
room. The administrative pages are included in the count. Poor OCR, drawing
revisions and handwritten amendments need visual checking before measurements
are adopted.

## Useful reconstruction references

| Bates page(s) | PDF position(s) | Next use |
| --- | --- | --- |
| [EFTA00258226](../house-plan/_blueprints/EFTA00258226.png), [EFTA00258227](../house-plan/_blueprints/EFTA00258227.png) | EFTA00258225 pages 2-3 | Seventh-floor and roof layout, dimensions and relationship to upper building geometry. Existing editor frames remain independent until registered. |
| [EFTA00258228](../house-plan/_blueprints/EFTA00258228.png), [EFTA00258229](../house-plan/_blueprints/EFTA00258229.png) | EFTA00258225 pages 4-5 | Existing finished-floor, slab-top and ceiling readings in the [vertical evidence](vertical-dimensions.md). |
| [EFTA00258230](../house-plan/_blueprints/EFTA00258230.png) | EFTA00258225 page 6 | Upper building/roof sections and their continuation from the longitudinal section. Review before extending the vertical schedule to F7/roof. |
| [EFTA00258231](../house-plan/_blueprints/EFTA00258231.png) through [EFTA00258235](../house-plan/_blueprints/EFTA00258235.png) | EFTA00258225 pages 7-11 | Transverse sections and cellar/subcellar sections. These may constrain ceiling variations and lower-level elevations after datum reconciliation. |
| [EFTA00258236](../house-plan/_blueprints/EFTA00258236.png) through [EFTA00258241](../house-plan/_blueprints/EFTA00258241.png) | EFTA00258225 pages 12-17 | Stair sections, mechanical-access section, landing details and octagonal stair plans. Compare with authored stair connections and photographs before generating flights. |
| [EFTA00258254](../house-plan/_blueprints/EFTA00258254-Master%20Bathroom%20Area%20-%20Bathtub%20and%20Shower%20Elevation.png), [EFTA00258255](../house-plan/_blueprints/EFTA00258255-Master%20Bathroom%20-%20Shower%20Interior%20Elevation.png) | EFTA00258251 pages 4-5 | Bath/shower geometry and elevations. Match drawing room and photographed condition before adopting dimensions. |
| [EFTA00258284](../house-plan/_blueprints/EFTA00258284.png), [EFTA00258285](../house-plan/_blueprints/EFTA00258285.png) | EFTA00258277 pages 8-9 | Existing ground-floor vestibule ceiling examples. |
| [EFTA00258300](../house-plan/_blueprints/EFTA00258300.png) | EFTA00258277 page 24 | Further stair section, plan and detail information. |
| [EFTA00258301](../house-plan/_blueprints/EFTA00258301.png) through [EFTA00258306](../house-plan/_blueprints/EFTA00258306.png) | EFTA00258277 pages 25-30 | Master-bathroom elevations and detailed sections, fixture surrounds and joinery. |

## Effect on the 3D plan

The previous vertical note cited only two of these five PDFs. The full collection
provides more material for stair geometry, upper/lower-level alignment and
room-specific openings and ceilings than that note alone suggests. Use these
drawings alongside the owner's current boundaries, wall/door/open-space markers
and photographs. Design drawings and marked revisions still need reconciliation
with the target photographed condition.

The two PDFs already used for vertical measurements match their recorded SHA256
checksums at the new location. Their evidence paths and documentation links have
been corrected, with direct Bates-page PNG links added. Existing dimension
values, floor adapters, annotation coordinates and generated 3D models are
unchanged. Additional dimension extraction and room matching remain future work.
