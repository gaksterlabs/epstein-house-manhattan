# 0028: Orient a floor display without changing saved source coordinates

Date: 2026-12-13. Status: Accepted.

Subcellar was introduced in its native landscape scan frame. The owner identifies
the service-stair and elevator core against the **F1 ground-floor plan**, which
supports a 90-degree clockwise orientation with East 71st Street at the bottom.
The Cellar/B1 reference is uncertain and is not an orientation reference.

Keep the native Subcellar PNG/SVG, dimensions, hashes, saved boundaries,
annotations and coverings unchanged. Add optional
`display_rotation_clockwise_deg` to floor configuration, outside `FRAME_KEYS`.
The review API reads it from current configuration; omitted values mean zero.

The shared display transform composes the floor's base orientation with the
user's viewing rotation. Rotation controls show the additional viewing angle;
Reset returns to the floor's aligned default, and switching floors preserves
that additional angle. Pointer mapping, drawing, screen-direction controls and
saved geometry continue to use the existing source frame. Fit and orientation
labels use the aligned rectangle. Compass/cardinal and East 71st Street markers
therefore match the corrected view, including the piping comparison layer.

The structural preview carries this display angle into its independent source
plan view, leaving native overlay coordinates and metric geometry unchanged.
The orientation record names F1 and the architectural landmarks as its evidence.
This establishes the displayed orientation, not scale, metric registration,
floor elevations or measured stair geometry. No Cellar frame is changed.
