# Wangan '94: a RealDash cluster skin

A 1920x720 digital cluster for an imaginary 1994 twin-turbo coupe with a 5-speed. It has day and night faces, glowing needles, amber LCD windows, a gear display, a shift light, warning lights and an ECU mapping.

![The dashboard starting up in RealDash](preview/realdash_startup.gif)

This is RealDash 2.7.7 on Windows starting the dashboard: its gauge sweep runs every needle to the end of its scale and back, then the day face comes on.

![Night face at cruise, browser preview](preview/preview_night_cruise.png)

![Day face with the warning lights on, browser preview](preview/preview_day_bulb_check.png)

## Open it in RealDash

Download [`realdash/Wangan94.rd`](realdash/Wangan94.rd). In RealDash, choose Edit, then File, then Load, and pick the file. Every needle, light and readout is a separate named gauge, so all of it can be changed in the editor.

![The tachometer needle selected in the RealDash editor](preview/realdash_editor.png)

The tachometer runs from 0 to 9000 rpm with the redline at 7500.

![Tachometer input and range in the RealDash editor](preview/realdash_editor_rpm_range.png)

To see a simulated drive without RealDash, clone or download the repo and open `web/index.html` in a browser. It plays a simulated drive, and you can switch between day and night, move the main needles and turn on each warning light.

## Files

| Folder | Contents |
|---|---|
| `assets/backgrounds` | Day and night faces, 1920x720 |
| `assets/needles` | Five needles on square transparent canvases with the pivot at the exact centre, plus hub caps. |
| `assets/telltales` | 15 warning lights, each as an ON and OFF transparent PNG |
| `assets/shift_light` | 9 shift segments, ON and OFF, lighting from 6000 to 7700 rpm |
| `assets/gear` | R, N and 1 to 5 for the gear window, day and night |
| `assets/manifest.json` | Position, pivot, range and angle of every part |
| `source` | Layered `wangan94_master.svg` (Illustrator, Inkscape) and `wangan94_master.psd` (74 named layers) |
| `realdash` | `Wangan94.rd`, the CAN mapping `wangan94_can.xml` and a drive simulator |
| `web` | The browser preview |
| `preview` | Screenshots |
| `build` | Python and Node scripts that generate the art, the source files, the preview and the `.rd` from the measurements in `build/art.py` |

## ECU data

`wangan94_can.xml` reads the ECUMaster EMU Black CAN stream (0x600 to 0x604) and one body frame (0x700) from a switch-input bridge. The night face follows the panel-light input. When the reverse switch closes, the gear input is set to -1; otherwise it shows the ECU's gear.

`python realdash/simulator.py` sends a 40-second drive over RealDash's CAN protocol on TCP port 35000. `python realdash/simulator.py --check` decodes the same drive through the XML and compares every value.

## Status

Tested in RealDash 2.7.7 on Windows. The dashboard loads, the startup sweep moves all five needles through their full range, the shift lights and the day and night faces work, and the file opens and saves in the RealDash editor. The SVG and PSD open correctly in Illustrator and Photoshop.

It has not been connected to a real ECU yet. The CAN mapping passes the simulator's `--check`.

RealDash does not document the `.rd` format. `build/rdfile.py` is based on published sample dashboards: it reproduces eight of their gauges byte for byte, and `build/build_rd.py` reads the finished file back to check its structure.

## Fonts

Archivo and DSEG, both under the SIL Open Font License. Licence texts are in `build/fonts`.
