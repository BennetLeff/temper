# Controller drill, mask and stencil review · U133–U137

The selected power board is native-21 stage15b in the original root's `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The R8-VIA controller source is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. Keep them disconnected. This is a disposable low-voltage layout study. The quote, component selections and order instructions have not changed.

## U133 · Match the holes to each board

The [six R8 files](plots.tsv) match the controller's REVIEW-gerbers.zip after normalizing only creation dates. That archive has SHA-256 `9434f6f82ca9065fe6b3192073a040291484c99d626bfafe59aeb408b43303c5`. Each variant gets a separate export. The [decoder](readback.py) accepts the KiCad 10.0.4 absolute metric flash and drill subset observed here. The [Rust checker](inspect.rs) matches Excellon centers within 500 nm per axis to unique design vias, reconciles the complete native KiCad contact list, then checks mask and paste shapes on both faces. Contact includes tangency. These results use nominal drill diameters, without registration or plating allowances.

| Variant | 0.300 mm plated vias | SMD copper contacts | Drill touches paste | Between U4 windows | Back paste openings |
|---|---:|---:|---:|---:|---:|
| R8 quoted | 1,326 | 196 | 184 | 12 | 0 |
| trial, U126 | 1,328 | 198 | 186 | 12 | 16 |
| moved, U134 | 1,328 | 198 | 186 | 12 | 16 |
| j7, U135 | 1,328 | 197 | 185 | 12 | 16 |

Each has 55 other plated holes and five NPTH holes. Keep those 60 out of the fill selection. Follow the controller's original standard-vias/README.md process requirement for epoxy fill and copper cap on **all** 0.300 mm plated vias. The subset in [contacts.tsv](contacts.tsv) is an inspection list only. The U4.41 thermal array's 12 holes miss all nine apertures, with 0.095606 mm minimum nominal gap. The last row of apertures is offset 0.004394 mm in X. Four trial backside contacts are C42.2, C43.2, C44.2 and D5.2. Before any build the fabricator must confirm drill selection, fill and cap planarity and the assembler must check both stencils, registration, reflow sequence and first-article joints. There is no physical process or yield evidence here.

## U134 · Separate the U34.6 opening from the via

U34 is TPS389001DSER. The [TI DSE0006A board and stencil examples](https://www.ti.com/lit/ds/symlink/tps3890.pdf#page=25) distinguish mask-defined pads 1–3 and non-mask-defined pads 4–6. Preserve the board's −0.050 and +0.050 mm mask margins respectively. The RTD_RAIL_OK drill clears copper and paste at U34.6 by 0.025 mm yet enters its larger mask opening by 0.025 mm. This is the only extra mask contact. It does not establish a solder defect on a capped via.

[Move one via](relocate.py) from (182.400, 31.700) to (182.190, 31.560) mm and follow with the two attached endpoints. [Readback](summary.txt) gives 0.131215 mm to mask and 0.181215 mm to copper and paste. Two preliminary positions were rejected. At (182.600, 31.500) the via shorted RIM_SENSE. At (182.200, 31.590) the U34.6 connection measured 0.0184 mm against the 0.150 mm width rule. Neither position is retained as a candidate.

Only RTD_RAIL_OK [lengths](lengths.tsv) change at this step. The [three changed nearest distances](separation.diff) all increase, each above 20 mm. The sweep's exposure lengths, reference projections and via opening screens are unchanged. The components, locked copper and 198 copper contacts stay fixed.

## U135 · Follow the clock through J7

The first five local zones at 0.195 mm clearance reduced seven nominal J7_SCK gaps to two. Reducing clearance alone left a front gap even at 0.155 mm. Moving the U38.1 edge via to (97.800, 55.550) mm still left 0.034918 mm² uncovered. These exploratory controls informed the retained trial. The replay covers the retained design and the pre-change control.

The [final edit](../j7/windows.py) moves that via from (97.500, 55.300) to (97.950, 55.550) mm. Two 0.150 mm signal endpoints follow it. Merge the intersecting windows before filling. Four local ground zones use 0.195 mm clearance and the In4 window at the J7 pin uses 0.180 mm. Review both clearances before adoption. J7_SCK [length](../j7/lengths.tsv) rises from 9.436939 to 10.087618 mm. The removed U38.1 edge contact is the only change in contact membership. Another via still sits in that pad.

The [plotted projection](../j7/j7.tsv) shows zero gaps at nominal, +0.125 and +0.130 mm. The own-terminal allowance stays at 0.200 mm. All 22 analog nets, UI_SCK and RTD_SCK match the preceding projection. All 14 supply comparisons retain their memberships and pairs. The two new variants each passed expanded 10.99.0 saved and refill DRC, stable 10.0.4 saved DRC, parity, opens, the 22 layout checks and DFM. Stable retained four ignored checks. Both expanded runs had none. Independently read the 5,694 strokes, 1,328 vias and both plotted reference planes for each trial. This does not measure return current or switching noise.

## U136 · Prioritize the RTD clock review

[All 38 nominal residual regions](../j7/gaps.tsv) are sorted by area. The nearest via to each bounding-box center is a search aid. The center can fall outside its polygon and proximity cannot assign cause. Thirty are closest to RTD_SCK. The other eight account for 0.091822 of 0.218500 mm², about 42%. Start with the back-layer gaps near ct_buf_out, RUNAWAY_RTD and CT_ZC_MCU. Review the sense and current-monitor paths before moving any neighboring copper.

The [transition list](../j7/stitches.tsv) checks the nearest of 412 ground vias with centers in both main reference fills. Maximum center distances are 1.810822 mm for J7_SCK, 5.894065 mm for UI_SCK and 7.034640 mm for RTD_SCK. Review the RTD transition at (205.8, 59.2) mm and measure clock noise during display activity before adoption.

## U137 · Replay and challenge the comparison

From the integration checkout use the [KiCad and CAD setup](../coverage/README.md) and the original root.

```sh
sh docs/rfq03/stencil/check.sh /Users/bennet/Desktop/temper
```

The [runner](check.sh) extends the pinned U126 controller reconstruction and retains the U127 chassis check on its original placement. The [negative tests](negative.sh) independently reject eight alterations including quote artwork on the trial, a stale drill set with the right count, a missing backside stencil, a moved U4 window and a missing collision. The [manifest](results.sha256) pins programs and expected records. Generated KiCad identifiers and serialization order can differ between scratch rebuilds. Compare geometry, electrical checks and plotted output. No edited board or supplier package is published.
