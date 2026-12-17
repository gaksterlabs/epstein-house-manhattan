# 0038: Keep the photographic facade separate from the room reconstruction

Date: 2026-12-17. Status: accepted for the current reconstruction study.

The initial whole-shell display/control restrictions below are superseded by
[0039: integrate facade sections with the floor controls](0039-facade-floor-controls.md).

The owner requested a switch to enclose the building in its external facade,
providing front/roof photographs, an illustrative diagram and two oblique rear
satellite views. These establish the general appearance but do not establish
surveyed exterior openings or reliable rear details.

Generate an optional exterior scene from the registered F1–F6 envelope and drawing
elevations, using independent masonry/window geometry and schematic materials.
Retain the front's three bays, entrance arches, balconies, mansard dormers and
upper setbacks. Use simplified rear masonry/windows and explicit uncertainty.
Place the estimated hipped skylight at the registered roof light-court region.
Do not rescale the model from infographic dimensions or modify editor annotations.

In whole-building 3D, the Exterior facade switch shows the opaque envelope,
temporarily hides the interior assembly and suspends separation/cutaway controls.
Restore those controls on exit, including floor/source-plan navigation. Keep the
choice for returning to the whole-building view. Fit the exterior bounds rather
than basement/extreme provisional interior bounds. Focused stairs and old inputs
without the opt-in retain their existing views.

Freeze the configuration and reference checksums in snapshots; include source
links and uncertainty in the viewer and report. Configuration 1.4.0 and scene/input
1.6.0 add this optional feature, retaining older supported formats. Published
release reviews are unchanged. Geometry tests cover true window voids, schedule
heights, orientation and input fidelity; browser tests cover rendering and controls.
