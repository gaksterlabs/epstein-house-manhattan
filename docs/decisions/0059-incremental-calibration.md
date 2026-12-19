# 0059  Separate plan calibration from architectural reconstruction

Status accepted for the pilot. The owner selected A-106 dimensions at the
Stage 0 gate. The shared grid remains available for comparison.

## Context

The existing previews combine room studies, inferred structure and authored
objects. A visually plausible view can conceal a scale error. The saved F5
trace also differs in longitudinal scale from the clean A-106 drawing.

## Decision

Keep the editor and its native trace pixels authoritative. Read one floor with
`rooms.load_spaces` and a read-only SQLite query. Preserve physical space IDs,
annotation IDs, permanent object numbers and evidence references. Rebuild from
current saved inputs. Keep the pilot configuration under version control and
write only derived output under `.asset-work`. Never feed that output back to
the editor. Treat missing or stale registrations as errors.

Use a right-handed building frame in metres. Reuse the existing XY registration
and ground-relative elevation schedule. Compare a separately labelled sheet
fit in the same axis convention. The two adapters consume the same points and
are mutually exclusive. Neither changes the correction basis. A drawing
dimension can constrain a scale without proving which wall or slab face to use.

Keep source capture, registration and diagnostics in `plan_calibration.py`,
packaging in `inspect_calibration.py`, and projection, picking and view state
in the browser. Draw only a registered image and evidence marks at Stage 0.
Later geometry builders must accept an approved adapter and source IDs and
emit metric geometry independent of the viewer. Keep assumptions, manual
corrections, model choices and material assignments outside generated meshes.

## Consequences

An offline review is a snapshot. A new save requires a rebuild. Inspecting
alternative scales cannot move a saved object. Each additional floor needs
its own checked registration, datum mapping and evidence. A cross-floor
alignment is a separate validation step. The existing furnished previews
remain available. See the [pilot measurements and approval log](../incremental-reconstruction.md).
