# Floor 7 reconstruction

Floor 7 follows drawing A-108 in EFTA00258226, from the DoJ release. The FBI
photographs do not cover this floor. Its rooms use added labels with a digit
first, so they never match an FBI room letter:

| Room | Spaces | Use |
| --- | --- | --- |
| 7A | F7-ADDED-04 | Storage |
| 7B | F7-ADDED-05 | Mechanical equipment room (east) |
| 7C | F7-ADDED-06 | Mechanical equipment room (west) |

The corridor (F7-ADDED-02), roof terrace (F7-ADDED-03) and copper roof
(F7-ADDED-08) are shared spaces. The service stairs (F7-ADDED-01) and elevator
bulkhead (F7-ADDED-07) are structural.

## Build

Double-click `3d-models\preview-floor7.cmd`, or run:

```cmd
.venv\Scripts\python.exe tools\reconstruct_floor7.py
.venv\Scripts\python.exe -m unittest discover -s tests -p test_floor7_reconstruction.py
```

Then rebuild the building with `tools\reconstruct_building.py`, or run
`build-floors.cmd` for every floor and the building.

## Frame and evidence

- The plan has no metric frame in `floors.json`. The page uses the building
  study's estimated frame (`level_studies.floor7` in
  `house-plan/_reconstruction/building.json`), so the page and the building
  view line up. See [decision 0070](decisions/0070-floor7-room-studies.md).
- Walls follow the red wall plan `9E71-7th-redwall-guides.png`, extracted to
  `house-plan/_reconstruction/floor7-redwalls.json`. Five doors and nine
  windows (five rear windows and four louvres) come from the plan.
- The light court is open to below. Its edges, the party wall beside the
  terrace and the front of the terrace are estimated 1.05 m parapets.
- The gap between the proposed greenhouse and the corridor is an open passage.

## Add furniture

Draw objects in the editor on Floor 7, then add each object's ID and display
role to its study in `house-plan/_reconstruction/floor7.json`, as on Floor 6.
Rebuild the floor and the building to see them.
