# House VR beta changes

The packaging script takes the version from the newest entry. Add an entry before each new zip.
Versions follow Semantic Versioning; the format follows Keep a Changelog.

## [0.3.0] - 2026-12-29

### Added

- Wi-Fi mode: `start-vr.cmd --wifi` or `serve_vr_preview.py --wifi` maps the port over wireless adb.
- `start-vr.cmd`, which runs the server with any options you give it.
- A `VERSION` file and a version line in the README.

## [0.2.0] - 2026-12-29

### Added

- Right thumbstick up or down goes one floor up or down.
- A reload message when the browser loses its WebGL context. VR ends first.

### Fixed

- Walls stop at the floor above, so doorways on upper floors are open.
- The service stair can be reached and climbed on every floor, from the subcellar to Floor 7.

## [0.1.0] - 2026-12-29

### Added

- First beta: the VR entrance route from the East 71st Street footpath into the hall and Room A.
