# 0027: Architectural drag protection and screen-direction alignment

- Date: 2026-12-13
- Status: Accepted; next minor application release after 2.18.0
- Extends: 0010, 0011, 0017 and 0024

## Decision

Derive architectural membership from `shape_type` (`wall`, `door`, `window`),
without a per-record lock field or schema migration. Require Ctrl for pointer
movement/resizing of these types immediately after drawing. Unmodified drags
use the existing plan pan path while allowing selection. Explicit keyboard and
numeric edits remain available. Other furnishing types remain unlocked.

For independent Arch objects / Plan objects visibility, include `open_space`
alongside these architectural types while retaining its existing unlocked editing
and local-top alignment. Selection or drawing reveals only the affected category. Preserve wall-first
rendering and door/window hit targets. Keep global wall appearance as validated
browser preferences, separate from authored records. This supersedes decision
0010's fixed wall styling; fill/outline colours and overall opacity are editable.

Use physical Numpad event codes for Alt-direction alignment, with Num Lock on
or off. Directions match the visible keypad/screen, as requested by the owner,
and compensate for plan-view rotation. Cameras and fixture/furniture local tops
face the direction; architectural spans use first→second vertex. Research
graphics retain their existing independent lock, callout anchors and history.
Reuse existing geometric rotation and draft undo/save paths. Top-row shortcuts,
stored source coordinates, reference hashes and database schemas are unchanged.

## Validation

Node tests cover shape/direction combinations, rotated views, geometric
invariants, focus/modifier/busy guards, immediate locking, cancellation, separate
visibility categories and preference validation. Native Chromium regression
checks cover pan/resize gestures, physical numpad events, independent visibility,
preference persistence and unchanged furniture editing using disposable storage.
