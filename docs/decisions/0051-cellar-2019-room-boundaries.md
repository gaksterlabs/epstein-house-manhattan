# 0051. Use the reconstructed 2019 room boundaries in Cellar review

The FBI-marked plan represents the Cellar before the Despont reconstruction.
The 2019 layout changes the positions, uses and number of rooms. Floor
coverings and other authored records depend on the historical physical space IDs.

The reconstructed plan is the default Cellar layer. It uses the room
polygons and frame transform in the 2019 layout JSON and extracts masks and
crops from its aligned drawing. Its physical space IDs use the
`CELLAR-2019-` prefix. Both plans share the trace frame and the logical FBI
room groups JJ–OO.

Room extracts, geometry corrections and new boundary assignments are scoped to
the selected boundary set. The historical layers retain the existing files,
physical IDs, and floor coverings. Shared camera and object placements retain
their existing pixel coordinates. Reassigning a covering or repositioning a
saved wall requires an authored review.

The room basis for the reconstruction includes the layout JSON checksum. A
later change to the source polygons requires reconciling saved 2019 corrections
against the new source. Historical source checksums and correction bases
continue to use the original trace.
