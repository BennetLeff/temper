# U185–U187 · Controller artwork after the four-part move

This is an isolated [R8-VIA trial](../angular/README.md). Its selected power reference is native-21 stage15b from the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and the quote and manufacturing hold unchanged.

## U185 · Drill and opening readback

The [fresh exports](plots.tsv) change front mask, rear mask and paste, and plated drills versus [U168](../rear/plots.tsv). Front paste and non-plated drills match. All 1,328 vias match the IPC-D-356 coordinates within 1,720 nm per axis. The [reader](check.sh) compares the front contact set to the earlier combined trial, including via identity, land and paste association. All 193 remain, with 181 touching paste and 12 between openings. None remain on the rear at nominal registration. Retain via fill and cap.

The [closest rear opening](first.tsv) is still C45.2 at 0.093615 mm. [C44.2](inspection.tsv) drops from 0.159439 to 0.155416 mm. D4.2 to the nearest different-net drill drops from 0.360 to 0.345 mm. The U168 radial and translation counts still match. A 0.100 mm translation alone can bring a drill into an opening.

## U186 · Rigid registration sensitivity

The [rotation screen](twist.rs) rotates each exported artwork layer independently about the nominal board center (123, 58) mm. Positive angles are counterclockwise from the top, even for rear layers. This describes registration of the entire pattern to the drills. [Placement error](../anglefit/README.md) rotates each physical package about its own origin and has a separate budget.

For each of 1,328 circular via drills, the inverse rotation puts its center in the fixed aperture frame. The screen checks the zero-angle distance against the integer rounded-rectangle calculation. It covers both directions through each limit in [twist.tsv](twist.tsv). A drill at radius r moves at most r times the angular change in radians. That also bounds the change in signed distance. The solver excludes a pair only if this bound keeps the full arc farther away than an already sampled pose. For other pairs, subtracting the half-step arc from the smallest sample at 0.0001° spacing bounds the continuous interval. The table rounds outward with a further 1 nm reserve. Endpoint counts are pairs at each signed limit.

| Openings screened | Clear through | Example contact | Drill and land |
|---|---:|---:|---|
| 16 rear paste and 76 rear mask, all nets | ±0.075° | +0.076° | C42.2 and (203, 21) mm, both selv_gnd |
| 988 front paste, different nets only | ±0.245° | −0.246° | C39.2 selv_gnd and (220, 42.3) mm rtd_pan.adc-cs_n |
| 16 rear paste, different nets only | ±0.381° | −0.382° | D3.1 rtd_sense_p_ext and (209.696, 26.57) mm RTD_SCK |

The clear intervals assume zero relative translation. At ±0.050°, the rear lower bound is 0.037108 mm, leaving 0.012108 mm after a 0.025 mm radial translation. At ±0.075° the lower bound falls to 0.001324 mm before translation. The +0.076° witness is within tens of nanometres of tangency. Export precision, actual registration origin, hole size, fill quality, local distortion and process variation limit any physical inference. A geometric overlap alone cannot establish a short, solder loss or assembly yield.

## U187 · Panel comparison

The [panel replay](panel.sh) substitutes this board for the fourth case in the pinned [U168 separation study](../webs/README.md). It reads all four sets of 347 poses and fresh plots. All 736 combinations and 32 sites match after relabeling. The nine-joint alternative still requires independent cut positions and supplier confirmation. No panel or stencil is released.

From the integration checkout run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper`. The last stage verifies all generated tables and [input hashes](inputs.sha256) in disposable storage.
