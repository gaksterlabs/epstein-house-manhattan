# House VR | Quest 3 implementation plan

## First milestone • From the pavement and back

Start on the East 71st Street footpath roughly three metres from the main entrance, facing the doors. Use only the Touch Plus controllers and headset to enter through the open doors, cross the lower landing, climb eight steps, explore at least one adjoining ground-floor room, turn around and return to the same footpath. No physical walking, keyboard, floor jumps or teleportation should be necessary. Support seated and standing use.

Deliver this route first. Use the current simplified model at 1:1 scale in Quest Browser with Three.js and WebXR. The headset renders the scene. The development PC builds and serves it. Keep the desktop viewer and its offline workflow intact. No APK, Unity conversion, public hosting or new modelling workflow is needed for this milestone.

## Where to start

Recheck these pointers against the prepared checkout. Treat the latest saved reconstruction as authoritative. Rebuild before diagnosing geometry. Generated HTML and scene snapshots may lag the source.

| Existing component | What to inspect or reuse |
| --- | --- |
| `tools/reconstruct_building.py` | Scene generation, street datum, façade, door records, script bundling and generated outputs |
| `tools/building-preview.js` | Scene groups, surroundings, exterior, walkStreet, walkSpots, walkLevels, setWalk, renderFrame and desktop restoration |
| `tools/building-walk.js` | createWalkMode, createWalkCollision, travel, ground support, wall sliding, stair smoothing and walkTo tests |
| `tools/reconstruction-geometry.js` | Entry stair, door meshes, thresholds and landings |
| `tests/building-walk.test.cjs` and `tests/building-walk-browser.cjs` | Existing movement checks and generated-scene browser harness |

Prefer a small XR adapter loaded by the existing build. Share the scene, coordinate transforms and locomotion rules. Isolate input, camera ownership and session lifecycle. Avoid copying the viewer or maintaining a second building model.

## Implementation order

### 1. Establish the baseline and prove the entrance route

- Read project instructions and inspect the current diff. Record the bundled Three.js revision and available XR APIs. Run existing walking checks before editing and record baseline failures.
- Trace the main opening through the generated façade, wall cutouts, door leaves, pavement and entry stair. Distinguish the main entrance from service doors. The existing default entry spawn may be at the top of the stairs.
- Derive a named pavement spawn from the main opening centre and outward normal. Verify ground support and body clearance. Face inward. If unavailable, report the missing geometry instead of silently starting indoors.
- Use the actual surroundings sidewalk as walking ground. The translucent street reference plane is a visual aid. Check that exterior walking works outside the F1 slab and that the visible façade and collision opening agree.
- Keep the main leaves open in VR. Preserve the surround, jambs, lintel, adjacent solid wall and desktop appearance. Avoid broad collision exemptions. If the model has a gap, isolate and document a narrowly scoped, derived walking surface. Preserve authored geometry.
- Add a repeatable browser test with intermediate checkpoints in both directions. Exercise actual movement between checkpoints. Log position, support height and blocking feature at the first failure.

| Checkpoint | Expected height above pavement in the inspected model |
| --- | ---: |
| Footpath | 0.000 m |
| Lower entry landing | 0.203 m |
| Main F1 floor | 1.524 m |

The eight risers span 1.321 m. Use the current model values in code. Check feet against support independently of smoothed eye height. Confirm that adjacent masonry still blocks movement.

### 2. Enter and leave immersive VR

- Feature-detect immersive-vr and secure context support. Provide a user-activated Enter VR control, a seated/standing choice and actionable diagnostics when unavailable. Keep ordinary desktop operation available.
- Start with physical floor elevations, full-height walls, exterior and surroundings enabled. Suppress cutaways, evidence markers, routes, editor overlays and orbit controls. Preserve their previous state.
- Use one XR-compatible animation loop. The existing dirty-frame rendering optimisation must never suppress tracked frames. Avoid duplicate desktop and XR loops. Use the runtime's stereo camera projections.
- Place the tracked camera under a player rig. Apply virtual translation, floor height and yaw to the rig. Leave tracked head pose to WebXR. Use floor-relative tracking where supported. Account for the initial horizontal headset offset and yaw so the user starts at the intended spot.
- Standing mode uses tracked height. Seated mode applies a one-time offset to approximately 1.70 m eye height. Preserve subsequent leaning and head movement. Never add the desktop eye height twice.
- On exit, session rejection, interruption or re-entry, clear stale inputs and restore camera, controls, scene visibility, render loop and viewer settings. Test two consecutive sessions.

### 3. Connect the controllers

| Input | First milestone behaviour |
| --- | --- |
| Left stick | Head-relative forward, reverse and strafe, with pitch removed |
| Right stick horizontal | 30-degree snap turn around the current head position, once per deflection |
| Headset | Natural looking and leaning, with no artificial head bob |
| Hold Y | Recover to the validated pavement spawn, with a deliberate hold to avoid accidental resets |

- Resolve controllers by handedness and supported input mapping. Handle missing or disconnected controllers. Apply a radial dead zone, analogue speed up to 1.4 m/s and diagonal clamping. Require stick release before another snap turn.
- Feed movement through shared collision and ground logic. Bound elapsed time after pauses and subdivide travel to avoid tunnelling. Smooth virtual step elevation without filtering physical head tracking.
- Keep the collision body aligned with the tracked horizontal offset. Avoid forcibly moving the tracked view when a real lean enters a wall. Use a gentle fade if needed. Stop locomotion on loss of focus or tracking.
- Keep both thumbsticks usable from a stationary chair. No mandatory controller pointing or hand gestures for the route.

### 4. Launch locally and measure

- Provide `3d-models/preview-vr.cmd` or the prepared checkout's equivalent. Rebuild using the project environment, serve only necessary preview assets on loopback and print the URL. Keep the editable review server and private archive out of the served directory.
- For USB development, check ADB availability and authorised devices. For example, map the chosen port with `adb reverse tcp:8080 tcp:8080` and open `http://localhost:8080/` in Quest Browser if serving the preview root. Match the actual port and path. Handle missing, unauthorised or multiple devices without guessing. Print manual fallback steps. Clean up only resources the launcher created.
- Document developer mode, USB debugging approval, launch, exit and troubleshooting. An ordinary LAN HTTP address may lack the secure context WebXR needs. Defer wireless setup until USB works.
- Measure frame times on the footpath, at the entrance, facing the staircase and inside a room. Aim for sustained 72 Hz initially, about 13.9 ms per frame. Record actual refresh rate, dropped frames where available, draw calls and triangles. Optimise measured bottlenecks first. Keep required adjoining surfaces visible through doors and stair openings.

## Verification and handoff

| Test | Pass condition |
| --- | --- |
| Automated movement | Dead zone, diagonal speed, snap rearming, yaw pivot, pause recovery, seated offset and collision checks pass |
| Generated model | Continuous route succeeds both ways, including descent. No unsupported gap, wall bypass or teleport |
| Desktop regression | Offline preview, orbit, Walk, picking, floor selection, cutaway and separation still work after exit |
| Quest 3 seated and standing | Correct scale and facing, independent head tracking, comfortable steps, no drift, controller-only return and recovery |
| Session resilience | Disconnect, resume, exit and second entry produce no stuck movement or duplicate rendering |

Report changed files, launch instructions, checks actually run, baseline failures, remaining defects and measurements. If hardware is unavailable, complete all independent work and mark headset acceptance pending. Desktop emulation cannot establish comfort, stereo alignment or sustained Quest performance.

## After the first route passes

1. Extend continuous traversal to the grand, service and spiral stairs. Verify each landing, basement, subcellar, upper floor and roof separately. Guard shafts and document unresolved connections.
2. Add floor and room navigation, optional teleportation, precision movement, vignetting and smooth turning. Keep a continuous walking test independent of shortcuts.
3. Profile larger scenes and add visibility management, batching or texture budgets as needed.
4. Add interactive doors, lifts, furniture collisions, materials and lighting. Later, link evidence photographs to camera markers and calibrate viewpoints before claiming accurate overlays.

## Development references

- [Meta WebXR first steps](https://developers.meta.com/vr/documentation/web/webxr-first-steps/)
- [Meta browser remote debugging](https://developers.meta.com/vr/documentation/web/browser-remote-debugging/)
- [Three.js WebXR basics](https://threejs.org/manual/en/webxr-basics.html) — check examples against the project's bundled revision.
