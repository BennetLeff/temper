# RTD clock returns · U138–U140

The selected power board is native-21 stage15b in the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. R8-VIA controller source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. This study starts from the disposable [U135 J7 trial](../stencil/README.md). Keep J4 disconnected because the two pin 1 assignments conflict. Fabrication, purchasing and mains operation remain on hold.

## U138 · Follow the RTD clock across four layers

The [edit list](edits.tsv) replaces 52 unlocked 0.150 mm clock strokes and six attached strokes on neighboring nets. The 15 RTD_SCK vias stay fixed. The back trace now clears the openings near ct_buf_out, RUNAWAY_RTD and CT_ZC_MCU without moving those three nets. The [editor](apply.py) unions 31 local ground squares with three existing J3 outlines into 14 In1 and 15 In4 zones. Most use 0.195 mm local clearance. The In1 square by U4.20 uses 0.175 mm and the In4 pair by I2C_SDA and V_BLOWER uses 0.170 mm. Review these local clearances and the remaining ground necks before adoption. The project rules, parts, positions, pad nets and locked copper stay fixed.

| Neighboring through via | U135 center in mm | Trial center in mm | Reason for the move |
|---|---|---|---|
| CT_RMS_ADC | 61.000, 80.300 | 61.250, 80.460 | Clear the expanded U15.7 projection |
| RTD_SDO | 207.100, 59.300 | 207.160, 59.160 | Clear the expanded U4.19 projection while staying in U4.20 |
| rtd_force_n | 213.500, 26.600 | 213.500, 26.750 | Leave the existing J3_VIA_11 clearance at 0.195 mm |

An earlier RTD_SDO position at (207.320, 59.300) mm shorted EXT_ADC_CS_N. A second at (207.170, 58.980) mm violated CT_ZC_MCU clearance. Both were rejected. The replay retains U135 as the control and builds the final trial only.

## U139 · Verify the exported returns and quantify the tradeoffs

| [RTD_SCK projection](planes.diff) | U135 regions | U135 uncovered area in mm² | Trial regions | Trial uncovered area in mm² |
|---|---:|---:|---:|---:|
| Nominal | 38 | 0.218500 | 0 | 0 |
| +0.125 mm | 52 | 1.480627 | 0 | 0 |
| +0.130 mm | 54 | 1.561945 | 0 | 0 |

The footprint and stroke projections use In1 for F and In2, In4 for In3 and B, and the original 0.200 mm allowance beyond the net’s own terminal copper. The 22 analog nets, J7_SCK and UI_SCK retain zero gaps. The [clock stroke sum](all.diff) rises from 258.440 to 259.734 mm across 109 strokes. The [shared-plane stitch distances](../j7/stitches.tsv) are unchanged, including the 7.034640 mm maximum at (205.8, 59.2) mm. This test cannot establish current paths, impedance or noise immunity.

The [same-layer sweep](sweep.diff) removes 1.131371 mm of parallel exposure within 0.5 mm on rtd2_force_p. Within 1 mm of the RTD group, rtd_force_n exposure increases by 0.145615 mm and vbias by 0.424679 mm. The [closest analog drilled edges](holes.tsv) stay 1.203102 mm apart. Both design and plotted centers pass the 722,152 opening comparisons. At all [14 In2 erosion radii](supply.tsv) the 3.3 V fill retains every prior center and pair. The center at (192.2, 33.6) mm joins at 250 through 400 µm, adding 12 pairs at 250 µm and three at 300 µm. The previously unfilled nominal center remains outside.

## U140 · Reproduce the study

From the integration checkout with the [local controller tools](../coverage/README.md) run

```sh
sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper
```

The [board replay](run.sh) passes expanded 10.99.0 saved and refill DRC with no ignored checks, 10.0.4 saved DRC with four inherited ignores, parity, connectivity, DFM and 22 layout checks. The [readers](read.sh) check 5,694 strokes, 1,328 via flashes per plane and both plotted fills. The [inventory comparison](verify.rs) checks the complete edit, drill and land sets. In the [mask and paste exports](plots.tsv), 197 contacts remain including 185 touching paste and 12 between U4 apertures. Only the U4.20 contact center moves. Preserve the filled and capped process on all 1,328 plated 0.300 mm vias. Review registration, planarity and the short clearances with the supplier. Measure sensor, current-monitor and clock behavior under display activity on an isolated low-voltage setup before adoption.
