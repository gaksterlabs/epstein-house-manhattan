# House VR on Quest 3

The building preview has an **Enter VR** button. In Quest Browser it puts you on the
East 71st Street footpath, 3 m from the house, facing the open main doors, at 1:1 scale.
You move with the controllers. You do not need to walk physically or teleport.

This is the first milestone of the [House VR plan](house-vr-plan.md): the street, the
entrance steps, the ground-floor hall and the rooms you can reach from it.

## Set up once

1. Enable developer mode for the headset in the Meta Horizon phone app.
2. Install Meta Quest Developer Hub. The command uses its adb first, then `adb` on PATH or the Android SDK.
3. Connect the Quest to this computer with a USB cable.
4. Put on the headset and accept **Allow USB debugging**. Tick **Always allow from this computer**.

## Launch

Double-click `3d-models\preview-vr.cmd`, or run it from the project folder:

```powershell
.\3d-models\preview-vr.cmd
```

The command rebuilds the building preview, then serves it on `127.0.0.1:8080` only.
It runs `adb reverse tcp:8080 tcp:8080`, so `http://localhost:8080/` on the headset reaches
this computer. Quest Browser needs this secure localhost address for WebXR. A LAN address
such as `http://192.168.x.x` does not work. The command then opens Quest Browser at that address.

In Quest Browser, select **Standing** or **Seated** beside **Enter VR**, then select **Enter VR**.
Press Ctrl+C in the command window to stop. The command removes only the adb mapping it made.

### Over Wi-Fi

```powershell
.\3d-models\preview-vr.cmd --wifi
```

With the cable connected, `--wifi` switches the headset to wireless adb (`adb tcpip 5555`) and
connects to its Wi-Fi address. After the message "You can unplug the USB cable", unplug it.
The page still opens at `http://localhost:8080/`, so WebXR still works. Later runs with `--wifi`
find the wireless connection without the cable. The headset turns wireless adb off when it
restarts, so connect the cable once after each restart. The computer and the headset must be on
the same network.

Options: `--wifi`, `--port 8090`, `--serial <id>` when several devices are connected, `--no-launch`,
`--no-adb` (serve only) and `--open-desktop`. Without a ready headset, the command prints the
manual steps and keeps serving.

## Beta package

To send the preview to a tester, add an entry at the top of `docs/house-vr-beta/CHANGES.md`,
rebuild the preview, then run:

```powershell
.\.venv\Scripts\python.exe tools\package_vr_beta.py --tester NAME
```

It writes `.asset-work\share\9E71-house-vr-X.Y.Z.zip`, named from the newest change-log entry.
The zip holds the page, this launcher, `start-vr.cmd`, a README from
`docs/house-vr-beta/README.md`, the change log and a `VERSION` file with the build time, source
commit and page checksum. It refuses to replace a zip of the same version without `--force`.
The tester's name goes only into the zip.

## Controls

| Input | Action |
| --- | --- |
| Left thumbstick | Move in the direction you look, up to 1.4 m/s. Push less to move slower. |
| Right thumbstick left or right | Turn 30°. Return the stick to centre before the next turn. |
| Right thumbstick up or down | Go one floor up or down, at the same spot if it is free, else at a free spot on that floor. |
| Hold Y for 1 second | Go back to the footpath start. |
| Meta button, then exit from its menu | Leave VR. The desktop view comes back. |

Walls, rails and closed openings stop you. Steps lift you smoothly. The view fades briefly during a floor change. Movement stops while the
system menu is open, when tracking is lost, or with no controllers. If you lean through a wall,
the view fades to black. Step back to clear it.

**Seated** puts your eyes 1.70 m above the floor when you enter. **Standing** uses your real
height above the guardian floor. Select **Enter VR** again to start a new session.

## On-device checklist

Record the result of each check. These checks are pending until a person does them on a Quest 3.

1. `preview-vr.cmd` finds the headset and opens Quest Browser at `http://localhost:8080/`.
2. **Enter VR** starts a session. You stand on the footpath facing the open main doors.
3. The street, façade and steps look life-size in both Standing and Seated modes.
4. Left stick: move to the lower landing, up the eight steps and into the hall.
5. Go through a door off the hall into an adjoining room, for example Room A on the west side.
6. Right stick: turn 30° at a time. Turning does not move you.
7. Go back down the steps and out to the footpath.
8. Hold Y for 1 second anywhere. You return to the footpath start.
9. Push the right stick up, then down. You move one floor up, then back down.
10. From the hall, walk to the service stair (toward the back, on the right as you come in) and climb to Floor 3.
11. Press the Meta button. Movement stops. Resume, and movement works again.
12. Exit VR. The desktop view returns. Enter VR again, and the route still works.
13. Note any discomfort, flicker or judder. After you exit, the desktop page shows
    "Last VR session: N frames, mean X ms, 95th percentile Y ms." Record that line.
    Nominal 72 Hz needs about 13.9 ms or less.

## Geometry assumptions

- The street is 1.524 m below the F1 finish, from the drawing's sidewalk elevation.
- The start point is the centre of the main doorway, 3 m in front of the sidewalk edge.
- The entry stair is `F1-ENTRY-STEPS`: a landing 0.203 m above the footpath, then eight
  0.165 m risers to the hall.
- Between the sidewalk edge and the landing, the model had no floor. The preview adds a
  derived threshold at landing height across the doorway width.
- The cellar walls under that threshold are capped below the landing to 1.0 m outside it
  (`ENTRY_THRESHOLD_REACH_M`), so they do not block the doorway.
- The façade's closed door panel and window bars in the main opening are hidden in VR, so
  the entrance stays open. Desktop views still show them.
- Walls stop under the slab of the floor above. Near a stair or a well they stop at the floor
  above's surface. Only walls around the grand-stair well keep their full height
  (`cap_storeys`, `STAIR_SHAFT_MARGIN_M` = 0.4 m).
- The estimated service-stair enclosure leaves out walls inside the saved service corridor or
  lobby beside its landing.
- The cellar and Floor 7 service landings reach their floors through estimated passages
  (`access_passages_m` in `building.json`). Review them against the plans.

## Known limitations

- Performance is not measured. No headset was connected during development.
- Room B's door (Door_06) has no floor on its far side, so you cannot enter Room B.
- The F1 front wall stands about 0.36 m in front of the limestone façade. You pass
  through both at the doorway.
- The desktop caption can say CELLAR while you stand on the footpath or landing.
- Physical walking moves you within the house, but a wall stops you and fades the view.
- Only immersive VR in Quest Browser is supported. No passthrough, hands or point-and-teleport.
- The spiral stair from Floor 2 cannot be climbed: its access steps sit inside a solid red wall
  on the Floor 2 red-wall plan. Floor 3 and Floor 4 are reachable by the service stair. The
  spiral from Floor 3 to Floor 4 works.
- The service stair stops at Floor 7. No stair reaches the roof.
- The front half of the cellar does not connect to the rear half or to the service stair.
- The command leaves the adb server running after it stops.

## Automated checks

```powershell
node --test tests\building-xr.test.cjs
```

```powershell
node tests\building-vr-browser.cjs
```

```powershell
.venv\Scripts\python.exe -m unittest tests.test_serve_vr_preview
```

The browser check uses a mocked WebXR device in headless Chrome. It drives the full route,
exit and re-entry against the freshly built preview. It does not replace the on-device checklist.
