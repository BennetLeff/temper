# Clock return margins · U382–U384

**All 40 U357 approaches admit a 200 µm wide corridor to the nearest shared ground via in the model with 50 µm fill retreat and 24 µm radial drill error.** Three approaches need a different point on the same via to complete this check. At 201 µm, two fixed In4 anchors are too close to a fill boundary for any destination to help. The trial uses unchanged copper. The dimensions are sensitivity probes, with no fabrication capability or electrical performance implied. J4 stays disconnected and manufacturing stays on hold.

## U382 · Retest the fixed paths

The [margins](margins.tsv) use the 40 integer-nm U357 paths from [U371](../stitchpaths/README.md) that begin on a trace or pad. At 150 µm width, the smallest spare fill margin is only **4 nm** on RTD (205.8, 59.2) In4. The minimum spare drill margin is **24.685 µm** on J7 (94.3, 55.4) In4. The first figure exposes a shortcut that almost grazes the available boundary. Finding a different path in the same fill resolves it.

For each segment, the [calculation](study.rs) measures distance to every plotted ground boundary and distance to every exported drill disk, including the stitch itself. It reserves 1 nm, floors each minimum to integer nm and subtracts the 75 µm path radius. Anchor and target margins isolate the two endpoints. The nominal 250 µm target radius leaves only about 25 µm between a 75 µm path radius and the 150 µm drill radius. Drill centres in the export are rounded to whole µm. A 25 µm drill offset therefore puts the target at the rounding and guard limit. Only six of the 40 nearest targets pass at 25 µm fill retreat and 25 µm drill error.

## U383 · Search for wider paths

The search keeps the signal-side anchors fixed and allows the path through existing ground to change. For full width W, fill loss F and radial drill error D, every centreline segment must clear each fill edge by W/2 + F and each nominal drill perimeter by W/2 + D. The latter covers any drill-centre displacement of magnitude at most D, or an equivalent combined displacement and radius increase. The admissible path is fixed across that whole disturbance range.

| Width / F / D, µm | Target radius, µm | Original paths retained | Fresh paths to nearest, fixed angle | Crossings with both paths, any local via |
|---|---:|---:|---:|---:|
| 150 / 24 / 24 | 250 | 16/40 | 40/40 | 20/20 |
| 150 / 50 / 24 | 250 | 13/40 | 40/40 | 20/20 |
| 150 / 75 / 24 | 250 | 9/40 | 39/40 | 20/20 |
| 150 / 50 / 49 | 275 | Changed target | 39/40 | 20/20 |
| 200 / 50 / 24 | 275 | Changed target | 37/40 | 20/20 |
| 201 / 50 / 24 | 275 | Changed target | 35/40 | 18/20 |

At 201 / 50 / 24, the required fill clearance is 150.500 µm. The guarded anchor distances at UI (181.4, 56.3) and RTD (201.6, 46.4) on In4 are 150.337 and 150.452 µm. Even adding back the guard and floor leaves both short. The UI anchor places a model ceiling below **200.678 µm** at 50 µm fill loss. The 200 µm witnesses also satisfy 150 / 75 / 49 since the two required clearances are unchanged.

## U384 · Compare target directions and alternative vias

Each [route](routes.tsv) uses one shared via on In1 and In4. The search screens 420 ground vias and tries all 106 crossing and via combinations within 6 mm of the signal centre per scenario. Targets face the approach anchor. The 275 µm target centre is 25 µm inside the nominal via pad radius. At 200 / 50 / 24, the nearest choice gives 17 complete pairs. Three other vias supply the missing pairs. Five of the 17 complete pairs have a shorter summed witness through another via by more than 1 µm. At RTD (176.3, 38), choosing (175.843724, 36.216141) decreases the sum from 9.605476 to 2.950087 mm.

Keeping the original nearest vias also works. The [angle search](angles.tsv) tries offsets of +15°, −15°, +30°, −30° and so on through 180° on unsuccessful 275 µm legs. Positive angles are clockwise in the plotted Y-down frame. At 200 / 50 / 24, RTD (61.5, 79.6) In4 clears at −15° and RTD (92.1, 36.1) In1 at +30°. Both original targets failed the clearance test. The remaining RTD (114.5, 33.8) In4 path was unresolved on the grid and clears at +15°.

The [summary](summary.tsv) separates endpoint exclusions from unresolved searches. The U371 solver uses a 25 µm grid with a 2 mm surrounding search window. Every successful route is rounded to integer nm and checked continuously against the full original rings and drills with both thresholds applied independently. Grid failure can miss feasible paths. Lengths cover the two approaches and omit barrel travel. This model excludes the connection to the barrel beyond each target, annular ring qualification, current sharing, impedance and EMC.

Run [check.sh](check.sh) with the retained U336 and U357 directories in that order. It verifies both trial manifests, the pinned U371 paths, the date-normalized drills and the unchanged plotted rings. The eight Rust tests include separate fill and drill limits, an obstacle inside a segment, anchor failure and target angle changes. The replay compares all four result tables byte for byte.
