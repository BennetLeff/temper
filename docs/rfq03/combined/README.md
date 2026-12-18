# J3 placement with RTD clock returns · U159–U161

The selected power identity is native-21 stage15b in the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. R8-VIA controller source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. This is a disposable controller study. Keep J4 disconnected because of the pin 1 conflict. The quote remains unchanged and manufacturing remains on hold.

## U159 · Combine both edits on one board

[Start with the revised J3 placement](../j3fit/README.md) and [adapt the RTD clock edit](adapt.sh) at its three differing input locations. Keep the J3 trial’s RTD_SCK via at (209.696, 26.570) mm and rtd_force_n via at (214.650, 25.525) mm. Replace the old front bend at (213.900, 25.930) mm with the [RTD trial’s route](../rtd/edits.tsv). The second rtd_force_n via follows that trial to (213.500, 26.750) mm. No component moves after the J3 step. The combined reader checks all tracks, drills and contacts against the J3 trial, and both clock variants against U135 for the plotted differences.

| Controller | Clock length in mm | Nominal RTD_SCK gaps | +0.125 mm | +0.130 mm | Closest analog drilled edges in mm |
|---|---:|---:|---:|---:|---:|
| U135 | 258.440 | 38 | 52 | 54 | 1.203102 |
| [RTD only](../rtd/README.md) | 259.734 | 0 | 0 | 0 | 1.203102 |
| [J3 only](../j3fit/planes.tsv) | 258.518 | 37 | 52 | 54 | 1.207218 |
| [Combined](planes.diff) | 259.747 | 0 | 0 | 0 | 1.207218 |

## U160 · Check the consequences of the combination

The [109 clock strokes](all.diff) retain the same 0.200 mm own-terminal allowance. The [projected differences](planes.diff) show no change on 22 analog nets or UI_SCK and J7_SCK. All 14 supply comparisons give the [same center and pair changes](../rtd/supply.tsv) as RTD alone. The [minimum drill gap](holes.tsv) lies between rtd2_force_n and ground. Both nominal and exported centers pass the 722,152 analog opening comparisons. The [stitch distance](stitches.tsv) at the moved clock via falls from 1.715288 to 1.631474 mm. The 7.034640 mm maximum remains. These projections do not establish return current or analog accuracy.

The [same-layer comparison](sweep.diff) shows 7.112173 mm of rtd_sense_n_ext within 0.5 mm of the RTD group, down from 7.247516 mm. Its route grows by 0.301612 mm. The length of vbias within 1 mm rises by 0.424679 mm. Review the 0.170 and 0.175 mm local ground clearances and measure the sensor and current-monitor signals with clock and display activity.

The [mask and drill readback](plots.tsv) reconciles 1,328 plated vias, 197 copper contacts, 185 paste contacts, 12 U4 drills between windows and 16 back apertures. The U4.20 drill moves within its own land. Retain the full filled and capped via requirement. Confirm process limits, stencil registration and planarity with the supplier before adoption.

## U161 · Repeat the board and enclosure checks

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. The [board replay](run.sh) passes expanded 10.99.0 saved and refill DRC, stable 10.0.4 saved DRC, connectivity, parity, DFM and all 22 layout checks. The stable profile keeps four inherited ignores. The expanded profiles keep none. The [readback](read.sh) checks both plotted ground planes, the eight backside branches, their mask clearances, the re-exported J3 STEP bodies, the displacement budget and the R43 fit record.

The [R43 overlay](../j3fit/fit.tsv) uses the historical s57/U61 assembly placement. J3 clears the power-class objects by 7.193875 mm on the original mounting pattern and 9.693875 mm in the 2.5 mm forward comparison. The original misses the project’s 8 mm screen. Neither the hole pattern nor the physical assembly has changed. The translation-only [0.100 mm displacement test](../j3fit/budget.tsv) leaves just 0.010 mm beyond the 1 mm target at the edge and between D3 and D4. Verify actual tolerances, cables, withdrawal and fit before deciding on mounting changes.
