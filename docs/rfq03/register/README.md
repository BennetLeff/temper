# Rear opening clearance · U191–U193

The power reference is native-21 stage15b, pinned in the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The R8-VIA controller source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. This is a disposable edit of the [U184 controller](../angular/README.md). Keep J4 disconnected, the quote unchanged and manufacturing on hold.

## U191 · Screen the alternatives

The [local comparison](controls.tsv) checks rounded lands against fixed 0.300 mm ground drills. At C42 it uses the (203, 21) mm drill for the ground land and (206, 21) for the signal land. At C45 it uses (218, 21) and (215, 21) respectively. The [calculation](controls.rs) also measures the direct signal branch to J3 and its opening angle to the companion diode branch.

- C42 moves left across the drill instead of closing the body gap to J3. Moving 1.150 mm left alone would extend the branch to 3.008195 mm, over the 3 mm limit. Adding 0.045 mm along positive board Y brings it back to 2.979390 mm.
- Moving C45 left 0.100 mm alone leaves 0.324714 mm from C45.1 to the different-net drill, below the previous 0.345000 mm rear minimum. Moving it 0.100 mm along positive Y alone leaves a J3.4 opening of 81.140705°, below the inherited 82.615° screen. The retained diagonal leaves 0.375483 mm to that drill and opens the junction from 82.642515° to 82.912867°.

## U192 · Move three parts without moving a drill

| Part | ΔX in mm | ΔY in mm | U184 ground land to return drill in mm | Trial gap in mm |
|---|---:|---:|---:|---:|
| C42 | −1.150 | +0.045 | 0.110000 | 0.176951 |
| C45 | −0.065 | +0.040 | 0.093615 | 0.166503 |
| D2 | +0.020 | 0 | 0.149471 | 0.165214 |

The [three poses](poses.tsv) move [six rear pads](trial.nm.diff) and one endpoint each on [six unlocked traces](geometry.diff). All component holes, 1,328 vias and locked items stay put. The [minimum own-drill gap](solder.tsv) is now C44.2 at 0.155416 mm. The broader [artwork screen](../regart/README.md) includes through-hole mask openings. J12.2 still has only 0.096227 mm to a ground drill. Retain via fill and cap. The [STEP and R43 checks](../regfit/README.md) address separate placement and enclosure constraints.

## U193 · Rebuild and check

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](run.sh) adapts the pinned U184 editor and [readers](adapt.sh), checks the [geometry hashes](geometry.sha256), and compares the complete Excellon export after removing timestamps. Expanded 10.99.0 saved and refill DRC and stable 10.0.4 saved DRC each report zero violations, unconnected items and parity errors. The expanded profiles ignore no checks. Stable keeps four inherited ignores. DFM and the 22 controller layout checks match.

[All eight branches](branches.tsv) retain In4 coverage through +0.175 mm. The 22 analog nets and three clocks reproduce U184 coverage through +0.130 mm on their previously checked layers. Supply and stitch comparisons match and all 722,152 analog opening comparisons pass at each set of drill centers. The [positive force branches](all.diff) grow from 4.140049 to 4.864213 mm total and the eight rear ground links grow from 8.239517 to 8.394007 mm. The [positive force exposure](sweep.diff) within 0.5 mm of the RTD digital group stays at 0.597832 mm. Check noise and sensor response with real parts before adoption.
