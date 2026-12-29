# 9 East 71st Street: House VR preview

Version {version}, built {built}. See `CHANGES.md` for what changed.

{greeting} a work-in-progress 3D reconstruction of the house at 9 East 71st Street,
New York. You can view it in VR on a Quest, or in a desktop browser.

`index.html` is the whole viewer in one file. It needs no network connection.

## Run it on your Quest

Quest Browser starts VR only from an `https://` address or from `http://localhost`. A USB port
mapping makes the headset's `localhost` reach your computer.

You need:
- A Quest 3 with developer mode on. Turn it on in the Meta Horizon phone app.
- adb, from Android platform-tools or Meta Quest Developer Hub.
- Python 3.9 or newer.

1. Connect the Quest with a USB data cable.
2. Put on the headset and accept **Allow USB debugging**.
3. Double-click `start-vr.cmd`, or run the server in this folder:

   ```
   python serve_vr_preview.py
   ```

   It serves only `index.html`, on `127.0.0.1:8080`. It runs `adb reverse tcp:8080 tcp:8080`,
   then opens Quest Browser at `http://localhost:8080/`. Press Ctrl+C to stop. The script removes
   only the port mapping it made.

   To use Wi-Fi, run `start-vr.cmd --wifi` or `python serve_vr_preview.py --wifi` with the cable
   connected. It switches the headset to wireless adb and connects to its Wi-Fi address. When it
   says "You can unplug the USB cable", unplug it. Later runs with `--wifi` need no cable. After a
   headset restart, connect the cable once more. The computer and the headset must be on the same
   network.

   Options: `--wifi`, `--port 8090`, `--serial <id>` when several devices are connected, `--no-launch`,
   `--no-adb`. Run `python serve_vr_preview.py --help` for all options.

If you prefer to do it yourself, any static server works:

```
python -m http.server 8080 --bind 127.0.0.1
adb reverse tcp:8080 tcp:8080
```

Then open `http://localhost:8080/` in Quest Browser.

## Or host it

Put `index.html` on any HTTPS static host, then open that address in Quest Browser. Please keep
the address private. Do not publish it.

## Enter VR

In the toolbar, select **Standing** or **Seated**, then select **Enter VR**.
You start on the East 71st Street footpath, 3 m from the house, facing the open front doors.

| Controller | Action |
| --- | --- |
| Left thumbstick | Move in the direction you look, up to 1.4 m/s. Push less to move slower. |
| Right thumbstick, left or right | Turn 30°. Let the stick return to centre before the next turn. |
| Right thumbstick, up or down | Go one floor up or down. You land at the same spot if it is free, else at a free spot on that floor. The view fades briefly. |
| Hold Y for 1 second | Go back to the footpath start. |
| Meta button | Open the system menu, which has the option to leave VR. |

Walls and rails stop you. Steps lift you smoothly. If you lean through a wall, the view fades to
black. Step back to clear it. Movement stops while the system menu is open.

**Seated** puts your eyes 1.70 m above the floor when you enter. **Standing** uses your real height.

## What's new in this version

{whats_new}

## What works in this version

- The footpath, the entrance landing, the eight front steps, the ground-floor hall and the rooms
  off the hall.
- Room A, through a door on the west side of the hall.
- Every floor from the subcellar to Floor 7. Use the right stick to change floor, or walk.
- The service stair, at the back of the hall on the right, climbs from the subcellar to Floor 7.

## Known limitations

- Room B is blocked: the model has no floor past its door.
- There is no stair to the roof.
- The bedroom spiral stair cannot be climbed from Floor 2 to Floor 3. From Floor 3 to Floor 4 it works.
- The front half of the cellar does not connect to the rear half.
- The floor plan images do not load in this copy. Walking is not affected.
- If the view goes black, the browser lost its WebGL context. Exit VR and select **Reload the page**.
- The desktop caption can say CELLAR while you stand on the footpath or the landing.
- The geometry is an estimate from plans and photographs. It is not a survey.
- Testing on a real Quest 3 has only just started. Frame rate has not been measured.

After you exit VR, the page shows a line such as "Last VR session: N frames, mean X ms,
95th percentile Y ms." Please send that line back, with the version number and anything that
felt wrong.

## Desktop

Open `index.html` in a desktop browser. Drag to orbit, scroll to zoom. Select **Walk** to walk
through the house with W, A, S, D and the arrow keys. Esc returns to the overview.
