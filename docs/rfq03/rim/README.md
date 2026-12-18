# Rim sensor separation · U223–U225

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The controller trial starts from the disposable [U217 joined board](../joined/README.md). **Keep J4 disconnected and RFQ 03 unchanged. Manufacturing remains on hold.**

## U223 · Reroute one joint

The [KiCad edit](edit.py) moves one unlocked B.Cu joint of RIM_SENSE from (183.300, 31.700) to (183.400, 31.000) mm. It keeps the endpoints at (181.000, 30.000) and (184.200, 32.600) mm. The [two affected traces](geometry.diff) stay 0.150 mm wide. The editor reloads the saved board, compares the inventory by UUID and checks connectivity. Pads, placements, vias and locked items retain their original records.

The [same-layer and via sweep](clearance.tsv) uses the earlier [RTD metric](../maskfit/README.md) with the 0.250 mm separation screen extended to RIM_SENSE. It also checks FAN_TACH because the changed trace passes between two of its vias. The scan tests rim traces against target traces and vias. It excludes rim vias and component pads as sources.

| Compared group | U217 minimum, mm | Trial minimum, mm | U217 length within 0.500 mm | Trial length within 0.500 mm |
|---|---:|---:|---:|---:|
| RTD_RAIL_OK | 0.172189 | 0.295820 | 2.691503 | 1.325913 |
| FAN_TACH | 0.327780 | 0.401923 | 0.985635 | 0.687163 |
| RTD digital | 1.450000 | 1.450000 | 0 | 0 |
| UI digital | 1.212549 | 1.212549 | 0 | 0 |

The length within 0.250 mm of RTD_RAIL_OK drops from 0.604016 mm to zero. The closest approach now occurs on In2. The [routed length](all.diff) grows by 0.255992 mm to 32.351602 mm across three layers. The length within 1 mm of FAN_TACH grows from 2.963853 to 3.141561 mm. Measure the rim channel during rail switching and fan activity before adoption.

## U224 · Inspect return coverage separately

The established three clock and 22 RTD projections still clear +0.130 mm. RIM_SENSE lies outside that group. This [additional measurement](projection.py) checks front and In2 against the largest In1 ground polygon, and In3 and back against In4. It reuses the same 0.200 mm allowance beyond the net’s own via and through-hole copper. There is no In3 rim routing.

| [Rim projection](rim-planes.tsv) | U217 nominal outlines | Trial nominal outlines | U217 nominal uncovered mm² | Trial nominal uncovered mm² |
|---|---:|---:|---:|---:|
| Front | 3 | 3 | 0.002554719 | 0.002554719 |
| In2 | 2 | 2 | 0.001423906 | 0.001423906 |
| Back | 6 | 5 | 0.078164828 | 0.047171068 |

At +0.130 mm the back drops from eight outlines to six and from 0.458971754 to 0.314790750 mm². **Ten nominal outlines remain across the rim net.** These geometric screens leave the physical return path and noise performance open.

The optional [locator](locate.sh) reports [bounding boxes](locations.tsv) in board nanometres. One nominal back gap spans X 184.249500–184.275000 and Y 34.932357–35.267641 mm. It persists across both [sensitivity checks](sensitivity.tsv). Expanding the own-terminal exclusion by just 0.001 mm splits the front outlines from three to eleven even as their combined area decreases. Adding 0.015 mm removes those nominal front outlines and leaves all five back outlines. These probes help interpret the geometry. Keep the original 0.200 mm exclusion for comparison.

## U225 · Verify the rebuilt copy

Both expanded KiCad 10.99.0 runs and stable 10.0.4 passed with zero violations, opens and parity issues. Stable retains four inherited ignores. DFM and all 22 layout checks passed. The two rebuilds gave PCB SHA-256 `b538e8fef3a50fcc76321904b78a36ecf0a601a2d0c85f2b36a7201183349d74`.

The [check](check.sh) matches all five unedited copper layers and the drill file after removing timestamps. It checks the [two B.Cu plot hashes](back.sha256) separately. The [rear ground refill](back.tsv) retains 22 outlines and loses about 1.323 mm². All eight rear branch projections, ground membership, 14 supply comparisons and the 722,152 drill checks at each set of centers reproduce U217. The J12 enclosure departure and other holds remain.

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. The [trial](run.sh) requires the U217 scratch tree. In a retained replay, run the absolute paths to `check.sh` and optionally `locate.sh` with `sh` from the scratch `rim` directory. The [trial pins](results.sha256) and [locator pins](diagnostics.sha256) are separate.
