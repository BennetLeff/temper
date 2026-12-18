# Rear mask at J12 and J7 · U206–U208

The selected power reference is native-21 stage15b in the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. R8-VIA controller source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. This disposable trial starts directly from [U193](../register/README.md). Its results do not transfer to other placements. Keep J4 disconnected, the quote unchanged and manufacturing on hold.

**Both rear layers now clear the 0.150 mm radial displacement screen.** This requires moving the J12 header away from its accepted nominal position. Review that departure with the enclosure owner. Check the real plug, three-wire sensor breakout, housing clearance, panel tabs and soldering before considering adoption.

## U206 · Respect connector constraints and preserve copper

The [pinned controller sources](owner.sha256) are under `worktrees/ctrl-c51/zapote/controller` in the original root. Decision C40 and the enclosure handoff specify a three-way B3B-XH-A at world (126, 86) mm. The older two-way comment in `layout/world.py` is stale. The [layout check](layout-check.json.diff) accepts radial center error up to 0.5 mm and requires the F.Fab body to stay on the board. The rim return is J12.2, while J12.3 is the harness drain.

| Mask opening | Change from U193 in board coordinates | Previous nominal gap | Trial nominal gap |
|---|---|---:|---:|
| J12.2 | Shift the whole J12 footprint 0.100 mm left. Keep the locked ground via at (185, 24) mm. | 0.096227 mm | 0.188155 mm |
| J7.2 | Keep the header fixed. Shift the unlocked v3v3 via from (93.6, 48.6) to (93.7, 48.6) mm. | 0.101692 mm | 0.180562 mm |

Gaps measure the distance from a mask opening to the nearest 0.300 mm via drill on the same net. J12’s trial body center is (125.9, 86) mm in world coordinates. J7 remains at (46, 60) mm with 0.074 mm maximum body edge error to its R33 box. The [pad stacks](pads.tsv) retain 1.700 × 1.950 mm lands and 0.950 mm component drills. Their nominal narrow-side annulus remains 0.375 mm. Both faces retain zero local mask expansion and neither header has paste apertures. The moved via retains a 0.600 mm diameter and 0.150 mm nominal ring.

## U207 · Check the electrical consequences

The [editor](edit.py) preserves the locked objects. Only [four trace endpoints and one via](geometry.diff) move in the routing inventory. The [Excellon delta](drills.diff) contains the three J12 pin drills and that via. Track widths, schematic and rules stay fixed.

- The [rim-sensor comparison](rim.tsv) is additional to the 22 RTD nets. RIM_SENSE shortens from 32.191713 to 32.095610 mm and the nearest UI gap grows from 1.179928 to 1.212549 mm. Both boards have a 0.172189 mm gap to an RTD_RAIL_OK via and 0.604016 mm of trace within 0.250 mm of the rail group. This would miss the RTD sweep’s 0.250 mm separation screen if extended to RIM_SENSE. Check rim-channel noise during rail transitions.
- The v3v3 via moves onto the vertical B.Cu trace at X 93.7 mm. Its dedicated In2 segment [grows by 0.100 mm](all.diff). The center now lies inside the nominal In2 pour. The [14 comparisons](supply.tsv) gain one center and 117 same-region pairs at zero erosion. That gain disappears by 0.050 mm erosion. No previous center or pair is lost at any tested radius. The [shared ground count](map.diff) increases from 412 to 413 because the unchanged (185, 24) mm center now falls inside both large ground polygons. The nearest clock stitches stay the same. These geometric observations do not measure current capacity or return impedance.
- Expanded 10.99.0 saved and refill DRC and stable 10.0.4 saved DRC pass with zero violations, opens and parity errors. Stable keeps four inherited ignores. The expanded checks keep none. DFM and all 22 layout checks pass. Eight J3 branches, 22 analog nets, three clocks and 722,152 opening comparisons at each set of drill centers reproduce U193.

## U208 · Verify the artwork separately

[Both masks and the plated drill export](plots.tsv) change relative to [U193](../regart/plots.tsv). Both paste layers and the non-plated drill export match. [IPC-D-356](crosscheck.tsv) identifies J12.2 and J7.2 on both masks and all 1,328 via centers within 1,720 nm per axis of the drill data. The front contact set retains 193 via contacts, including 181 touching paste. Retain fill and copper cap on every via.

- [Neither rear layer has any contact](radial.tsv) through 0.150 mm radial displacement alone. Both are now limited by [C44.2](inspection.tsv) at 0.155416 mm nominal. There are 76 rear mask openings and 16 rear paste openings.
- At zero translation, the [continuous rotation bounds](twist.tsv) about board center (123, 58) mm clear ±0.107° on both rear layers. At +0.108° C44.2 can touch its ground drill. At ±0.050° the lower bound is 0.080915 mm, leaving 0.030915 mm after an additional 0.050 mm translation. These are rigid registration cases. Local distortion, size errors and process variation remain open.
- With 0.025 mm independent reserve, the [two-point mask limit](limits.tsv) increases from [0.071140 mm](../regart/limits.tsv) to 0.130104 mm at each of C45.1 and J7.2. The paste limit remains 0.126997 mm at C42.2 and C45.2. These are sufficient model bounds only.

From the integration checkout run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper`. In a fresh U193 replay, [the board runner](run.sh) creates the separate maskfit copy and [the artwork runner](art.sh) repeats the plots, IPC comparison and interval checks. The previous panel and enclosure studies do not cover the shifted J12 body.
