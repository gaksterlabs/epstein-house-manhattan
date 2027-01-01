# NYC 3-D Building Model, 2014: 9 East 71st Street

These files hold 9 East 71st Street, cut from the New York City Department of
City Planning (DCP) 3-D Building Model. The model shows every building present
in 2014. DCP made it from an aerial survey, and it includes simplified roof
shapes. DCP publishes it as Rhino `.3dm` files, one per community district.
This extract comes from `NYC_3DModel_MN08.3dm` (Manhattan Community District 8).

Use it as height evidence for the exterior. Don't use it as measured geometry.
See [ADR 0071](../../../docs/decisions/0071-nyc-3d-model-roof-heights.md).

## Source

- **Dataset:** NYC Department of City Planning, *NYC 3-D Building Model*, 2014
  aerial survey, file `NYC_3DModel_MN08.3dm`.
- **Download page:** the former page,
  `https://www.nyc.gov/site/planning/data-maps/open-data/dwn-nyc-3d-model-download.page`,
  showed only a "page has moved" notice on 2026-12-30. The new location is
  unverified.
- **Extracted:** 2026-12-29. The source `.3dm` is not stored in this project.

## Files

| File | Contents | SHA-256 |
| --- | --- | --- |
| `9E71-2014.glb` | The house only: exterior walls and 7 roof surfaces | `d407ab5e0dcb906b135efcd9f456f1e521ea848e5baea4d814081823174c33a5` |
| `9E71-Block-2014.glb` | The house with its neighbours on the block | `d43e974ebe504451a5925494e3677e00671ea2f628c2ea16e16e1c1d06acf6f4` |
| `9E71-2014.html` | Offline viewer with House, Block and Roof views | `fb9ca65d26f6962bc8cfee1b633d07fd2d22087f7293fbe4b03c099d8f69376c` |

The GLB files use metres, with Y up. The extraction moved the building's
lowest point to Y = 0 and centred the footprint on X and Z. +Z points to the
street (south), and +X points east.

## Heights in the house model

Heights are measured from the model's Y = 0.

| Height | Extent | Reading |
| --- | --- | --- |
| 28.10 m (92.2 ft) | Front strip, 2.4 m deep, full width | Front step |
| 29.87 m (98.0 ft) | Next strip back, 2.4 m deep, full width | Front step |
| 33.53 m (110.0 ft) | Centre of the building, full width | Main roof |
| 29.26 m (96.0 ft) | East side, 4.6 × 4.5 m | East court |
| 36.04 m (118.2 ft) | East side, south of the court, 4.8 × 3.8 m | Bulkhead |
| 36.79 m (120.7 ft) | Rear 8.05 m, full width | Rear bulkhead block |
| 36.86 m (120.9 ft) | East side, north of the court, 4.6 × 3.9 m | Bulkhead, highest point |

The readings match the bulkheads, court and main roof on the 2010 roof plan
(EFTA01084314, page 26). The meaning of the two front steps is unverified.

The footprint is 14.83 × 27.89 m (48.7 × 91.5 ft). DCP simplified the
geometry, so this footprint doesn't replace the project's 50.53 × 92.28 ft
masonry envelope.

## Limits

- **Datum:** Y = 0 is the lowest point of this extract. DCP models usually
  start buildings at ground level, but this is unverified here. The source
  `.3dm` keeps absolute elevations and can settle it.
- **Accuracy:** an aerial survey records the top surfaces it sees, such as
  parapets and copings. It doesn't record structural slab levels.
- **Date:** the survey shows the building in 2014.
