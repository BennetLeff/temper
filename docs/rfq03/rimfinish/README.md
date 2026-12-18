# Rear rim return through +130 µm · U310–U312

**The first sampled rear miss moves from +66 to +131 µm.** Three front regions remain at +130 µm. All three come from pads. The earliest miss across the board now occurs on F.Cu at +86 µm.

The original root selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This study changes only a disposable copy of the [U298 controller](../rimin2/README.md). Keep the quote unchanged, J4 disconnected and manufacturing on hold.

## U310 · Recover a bend without adding a track

The [editor](edit.py) joins two collinear RIM_SENSE tracks on In2 from (183.900, 40.000) to (183.200, 40.000) mm. Their shared point at X 183.500 lies on the segment. The [geometry comparison](geometry.diff) shows one freed track identity moving to B.Cu. The upper route now passes (181.400, 27.400) before turning to (181.650, 28.200) mm. That first bend lets the route clear the ground via at (182, 27) mm which rejected the [earlier single elbow](../rimrear/README.md). No pad, drill, locked item, plane or clearance setting moves.

## U311 · Check the extra exposure and the remaining gaps

The [coupling screen](clearance.tsv) shows total trace length increasing from 32.156465 to 32.261276 mm. Distance to FAN_TACH remains 0.631455 mm. Length within 1 mm of that group increases from 3.446869 to 3.487747 mm. The rail gap remains 0.425000 mm and the RTD and UI group minima retain their prior values. Check sensor noise and operating behavior before adoption.

The [projection extension](limits.sh) tests every rear increment from +130 to +170 µm. At +131 µm one region misses by 0.000010749 mm². This one-micron boundary is sensitive to polygon approximation. The [front attribution](limits.tsv) uses KiCad to project each of four tracks and three pads separately at +130 µm against the largest connected In1 fill. None of the tracks misses. The three regions sum to 0.020488834 mm² at the original reporting precision.

| Pad | Regions | Uncovered area, mm² |
|---|---:|---:|
| R96.2 | 2 | 0.011672491 |
| R97.1 | 1 | 0.008816343 |
| D7.1 | 0 | 0 |

## U312 · Verify exported geometry

The [board hashes](boards.sha256) and [plot comparison](verify.sh) require identical drill files and four unchanged copper layers. The [other two plots](plots.sha256) retain 5,694 total strokes across the board. B.Cu gains a RIM_SENSE stroke while In2 loses one and retains the same trace length. Both ground plots match U298. The [524 samples](samples.tsv) use the prior 0.200 mm terminal allowance, with the other three layers unchanged. The clock and 22 analog projections retain their prior results. All three DRC checks, DFM and 22 layout checks pass. Saved and refilled KiCad 10.99.0 use all checks, while saved 10.0.4 retains the four inherited ignores.

Run [run.sh](run.sh) with the original root as its argument from the disposable controller replay after U298. The [retained check](check.sh) runs from the resulting rimfinish directory. The recorded run executed these build and verification stages separately on the same board. Geometric coverage alone cannot establish return current or immunity to interference.
