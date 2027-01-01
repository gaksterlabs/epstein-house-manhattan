# Facade comparison: Cycle 7 inspection report and current 3D study

Version 1.1.0. Reviewed 2026-12-17; height section updated 2026-12-30. This compares the inspection report with the
original photo-based facade. The [inspection-based revision](../decisions/0040-inspection-report-facade.md)
implements the north elevation, rooftop bulkheads and east court.

## Sources and scope

- [ARC, P.C., Facade Inspection Report: Cycle 7, dated 20 October 2010](../__unsorted-new/EFTA01084314.pdf), 33 PDF pages, Bates EFTA01084314-EFTA01084346.
- [Current facade generator](../../tools/building_facade.py), exterior scene schema 1.1.0.
- Current generated building scene, snapshot `b8e53db5842b395bd47bbd4091e9ac0b0897919a5c5fc47fa8a143eaa7aeeb2f`.
- [Existing drawing elevation schedule](../../house-plan/_room-evidence/level-elevations.json).
- [NYC DCP 3-D Building Model, 2014, extract for this house](../../3d-models/reviews/nyc_3dmodel_mn08/README.md), added 2026-12-30 for the height conflict.

Page numbers below are one-based PDF page numbers, which agree with the printed
report page numbers. Relevant pages were rendered and visually inspected in
addition to extracting text. OCR is unreliable for drawing labels and checkboxes.
Recommendations and other instructions printed in the source describe the 2010
inspection; they are evidence to assess, not instructions to change this project.

The report provides much stronger evidence for the rear and rooftop configuration
than the satellite images used for the initial exterior. Its reference drawings
are condition-survey schematics, not fully dimensioned construction elevations.
Appendix 8, page 33, explicitly calls dimensions approximate and does not guarantee
the building-history information. Do not treat this report as a current condition
assessment or replace drawing elevations with its summary height without resolving
the conflict described below.

## Useful page locator

| PDF page | Bates page | Evidence |
| --- | --- | --- |
| 2 | EFTA01084315 | Seven storeys; about 50 x 92 ft; street limestone and off-street beige brick; balconies/terrace; wooden French and double-casement windows; no fire escapes |
| 4 | EFTA01084317 | Seven storeys; summary height 120 ft; approximate 50 x 92 ft plan |
| 13 | EFTA01084326 | Street photograph |
| 14-20 | EFTA01084327-EFTA01084333 | Brick, limestone, copings, flashing, lintel, window and joint detail photographs |
| 26 | EFTA01084339 | Roof plan: skylight, multiple bulkheads, east court and front balconies |
| 27 | EFTA01084340 | South/street elevation, with grade and floor labels |
| 28 | EFTA01084341 | North/rear elevation, including Cellar, Subcellar and exterior stairs |
| 29 | EFTA01084342 | West elevation and adjoining-building context |
| 30 | EFTA01084343 | East elevation, court recess and adjoining-building context |
| 31 | EFTA01084344 | East courtyard elevation |
| 33 | EFTA01084346 | Limits of the inspection and approximate dimensions |

The report uses south/north for street/rear. These identify the corresponding
faces; they do not by themselves revise the project's approximate true-bearing
settings or its saved spatial adapters.

## Comparison

| Element | Report evidence | Current approximation | Assessment |
| --- | --- | --- | --- |
| Overall footprint | About 50 x 92 ft, pages 2 and 4 | Exterior masonry envelope about 50.53 x 92.28 ft, excluding projecting trim | Good approximate agreement. Do not confuse the larger camera-framing bounds with the masonry footprint. |
| Storeys | Seven above-ground storeys, page 2; rear also labels Cellar and Subcellar, page 28 | F1-F7, two basements and a separately selectable roof | Broadly consistent; ten viewer levels are not ten above-ground storeys. |
| Street front | Three main bays, arched ground openings, cornices, balcony/rail details and three mansard dormers, pages 13 and 27 | Same principal visual arrangement, with simplified proportions and ornament | Broad shape is supported. Carving, cornice profiles, entrance details, sash divisions and balcony geometry remain schematic. |
| Setback front | Four openings between the sixth- and seventh-floor markers, page 27; balconies at F2/F4/F6 and seventh-floor terrace described on page 2 | Three openings in the F6 setback face; a separate estimated rear roof extension has four front-facing openings | The F6 opening count is wrong. The additional bulkhead window row is an independent guess, not a substitute for the four documented F6 openings. Balcony and terrace footprints need alignment with the roof plan. |
| Rear windows | Unequal sizes, grouped openings and offset positions, page 28; two upper rows of smaller windows with shaped heads | Five regularly spaced windows at each of F1-F5; blank F6 and upper rear extension | Substantial mismatch. The upper two window rows are missing and the lower pattern is too regular. |
| Rear base | Cellar/Subcellar openings, doors, vents and an exterior stair between the lower levels, page 28 | Photographic shell ends at a shallow F1 plinth; basement structural studies exist separately | The basement rooms being present does not reconstruct this external rear elevation or its stairs. |
| Materials and joinery | Limestone street front; beige brick elsewhere; wood French and double-casement windows of varying sizes, page 2, supported by detail photos | Flat stone-like front/sides and brown rear, generic mullions and repeated rectangular surrounds | Front material family is broadly right. Off-street brickwork, mortar joints, limestone sills and distinct window types are missing. |
| Roof geometry | Main roof, several individually outlined bulkheads, side court and connecting areas, page 26 | Broad continuous deck areas, raised side walls and one large estimated rear extension; existing structural roof objects remain visible | Too simplified and partly conflicting. The exterior deck can conceal the court/open-to-below area already represented in the structural roof study. |
| Skylight | Rectangular hipped/panelled glazing with an elongated central top/ridge feature, page 26 | Four triangular panels meeting at one central apex | Approximate plan placement is plausible; the pyramidal shape and sparse framing do not match the drawing. Pitch/height still need other evidence. |
| Side elevations | Predominantly party-wall surfaces, stepped roof profiles, adjoining buildings and an east court, pages 29-31 | Broad blank walls without the documented court recess and detailed roof profile | Blank lower side walls are a reasonable first simplification. The east court and upper silhouettes need correction. Hatched adjoining buildings are context, not additional house geometry. |
| Grade | Street elevation distinguishes grade from F1; rear labels both basement levels, pages 27-28 | Exterior starts only 0.35 m below F1; current optional street plane is also near the F1 slab | Exterior base/grade is illustrative and does not yet reproduce the documented changes of level. |

### Rear opening count for a future tracing pass

Counting distinct principal window openings, rather than individual leaves or
panes, the north schematic appears to show the following from F1 upward:

| Level | Principal openings | Difference from current shell |
| --- | ---: | --- |
| F1 | 3 | Current five are too uniform; one small opening and two taller ones are drawn. |
| F2 | 3 | Unequal sizes and positions. |
| F3 | 4 | Two narrower/taller and two broader/lower openings. |
| F4 | 5 | Count alone agrees; grouping and dimensions do not. |
| F5 | 6 | Several narrow adjacent openings, not five evenly spaced bays. |
| F6 | 5 | Entire row missing from current exterior. |
| F7 | 5 | Entire row missing from current exterior. |

These are visual counts from page 28, not verified dimensions or proposed changes
to saved room openings. Confirm each opening against the floor plans before
binding it to a room. Rear doors/vents below F1 are additional features.

## Height conflict requiring reconciliation

**Update, 2026-12-30:** the NYC 2014 3-D Building Model explains the 120 ft.
In that model, the rear bulkheads reach 120.7 to 120.9 ft and the main roof is
110.0 ft. So the report's 120 ft measures the top of the rear bulkheads, not
the main roof. The model keeps the drawing schedule. A gap of about 4.7 ft
between the NYC main roof and the schedule roof is still open, and the NYC
model's zero datum is unverified. See
[ADR 0071](../decisions/0071-nyc-3d-model-roof-heights.md) and the
[NYC model extract](../../3d-models/reviews/nyc_3dmodel_mn08/README.md).
The original 2026-12-17 analysis follows.

The inspection summary on page 4 states 120 ft. The existing drawing schedule
records roof EL 105 ft 3 3/8 in and chimney EL 108 ft, with ground main finish at
EL 5 ft and sidewalk at EL 0. The facade roof coping currently reaches about
100.87 ft above F1, or 105.87 ft above that sidewalk datum. The source does not
explain what its 120 ft measures or provide a dimension chain to reconcile it.

The shell is therefore about 14.1 ft lower than the report's summary value if
both are interpreted above the same grade datum, but this is a source conflict,
not evidence that the entire building should simply be stretched. Preserve the
schedule until source sections/datums establish the reason for the discrepancy.

## Recommended next model pass

1. Trace the north elevation, including unequal windows, both upper rows and the
   lower rear doors/vents/exterior stairs. Keep traced exterior candidates separate
   from authored room openings until each is matched to a floor plan.
2. Align the roof envelope to page 26: separate bulkheads, open east court,
   connecting roof strips, terraces and the documented front opening count.
3. Replace the pointed skylight with the drawn hipped form and panel framing;
   retain estimated height/pitch where the source does not dimension them.
4. Add off-street beige brickwork and refine limestone sills, window types and
   front balcony/cornice details using the close-up photographs.
5. Resolve grade and the remaining 4.7 ft roof-height gap against the existing
   section drawings before changing floor elevations or the street datum. The
   120 ft value itself is explained by ADR 0071.

The model and saved annotations have not been revised as part of this review.
