# BIAS_GOOD_RB return path · U544–U546

**Review only. Keep J4 disconnected and manufacturing on hold.** The original Temper root still selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This trial changes the controller side of R124 on a disposable [U531 copy](../j16gap/README.md). The [source and cable restrictions](../j16return/README.md) remain in force.

## U544 · Locate the readback gaps

Reproduce [all eight U531 feedback measurements](../j16gap/after.tsv) from new Gerbers. The [reader](read.py) reconstructs the two ground layers from 91 In1 and 31 In4 regions, compares each with its saved KiCad fill, and projects the signal onto the largest connected region. It uses the U357 readers with the original 0.200 mm same-net terminal exclusion. All reported areas include the remaining terminal gaps.

Of the ten [nominal BIAS_GOOD_RB gaps](before.tsv), one front gap lies outside the signal vias. Its box spans X 221.296938–221.496362 mm and Y 58.025000–58.034062 mm beside a 3.3 V via at (221.396650, 57.533562) mm. The file columns are layer, X, Y, width and height in nm, area in mm² and a proximity flag. A flag of 1 means the entire box lies within ±0.600 mm on each axis of a same-net via centre. This flag only describes location.

## U545 · Reroute nine existing strokes

The [patch](route.patch) moves six shared bends. On the front, the route passes between the two UI_CS_OLED_N vias, moves the horizontal run from Y 58.100 to 58.260 mm and ends the incoming diagonal at the existing C97 via. The original via-to-pad segment stays in place. On the back, the shared bend moves from (218.800, 56.100) to (218.925, 55.975) mm to pass farther from the UI_CS_EXP_N via. All seven front and two back strokes retain their identifiers, 0.150 mm width and layer. No pads, vias, zone boundaries or other signals move.

| Readback projection | Regions before → after | Area before → after, mm² |
|---|---:|---:|
| Front nominal | 6 → 5 | 0.008922289 → 0.007521008 |
| Front +0.125 mm | 8 → 7 | 0.150395667 → 0.039702410 |
| Front +0.130 mm | 8 → 7 | 0.160508579 → 0.044255675 |
| Rear nominal | 4 → 4 | 0.031425958 → 0.031415705 |
| Rear +0.125 mm | 5 → 4 | 0.101757761 → 0.085287801 |
| Rear +0.130 mm | 5 → 4 | 0.106491095 → 0.087620947 |

All [nine remaining nominal gaps](after.tsv) are next to signal vias. One front terminal gap at C97 grows from 0.000280201 to 0.000379653 mm². The overall front area falls at each projection width. The wider projections still show misses between the two UI_CS_OLED_N vias.

The plotted In1 ground strip explains this limit. Intersect the segment between the via centres at (219.100, 57.200) and (218.400, 58.300) mm with the In1 ground contour. The two crossings occur 0.500966 and 0.802874 mm from the first centre. The 0.301908 mm of ground between them accommodates the 0.150 mm nominal trace. The +0.125 and +0.130 mm projections are 0.400 and 0.410 mm wide. Moving the trace within that gap cannot cover either wider projection. Closing both would require a different path or changes to the surrounding geometry.

[All four J16 input rows and both inner readback rows](feedback.tsv) stay unchanged, as do the 56 legacy analog and clock measurements. This geometric comparison cannot establish return impedance, noise immunity or hardware compatibility.

## U546 · Reproduce and check the result

Use the original Temper root and a U531 review directory produced by [the U531 rebuild](../j16parts/review.sh), including its expanded project, rules and libraries. Use the same KiCad 10.0.4 environment and pinned `KICAD_DEV_CLI` 10.99.0 as [the controller replay](../LOCAL.md). From this folder run

```sh
sh check.sh "$TEMPER_ROOT" "$U531_DIR"
```

An optional third argument names a new absolute directory for a review copy with the expanded project. The [runner](check.sh) checks the hardware baseline and RFQ inputs before and after, uses private copies and verifies the [resulting board identity](trial.sha256). It compares the exported front and back readback strokes against KiCad, verifies the U4 stencil region and compares all four inner copper layers, both faces of paste and mask, and both drill files after removing timestamps. Positions and IPC-D-356 must match byte for byte. The [direction check](compare.py) must reject swapping the two trials.

The trial must also pass all 22 controller layout checks, DFM and the existing [nine-run DRC and schematic parity comparison](../j4split/drc.sh). Three runs use the expanded rules with a fresh refill, three use the expanded rules with saved fills and three use the stable profile with saved fills. These checks leave the RFQ and manufacturing hold unchanged.
