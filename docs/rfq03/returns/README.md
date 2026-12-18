# R8 controller returns · U116–U122

**Keep this controller in low-voltage review.** The comparison starts with the [U114 routing trial](../corridor/README.md). Both boards are disposable derivatives of the R8-VIA source. Neither replaces RFQ 03. Keep R8 disconnected from stage15b because the J4 pin 1 assignments conflict.

## U116 · Check the long UI clock run against exported copper

The [edits](edits.tsv) replace 30 unlocked 0.150 mm segments with 37 and move five existing through vias. Four 1.4 mm square local ground zones use 0.195 mm clearance around the UI_SCK transitions on In4. The existing In1 window at U50 moves with its via. The board-wide rules, footprint poses, locked tracks, components and schematic stay fixed. No vias are added.

| In3 clock projected onto In4 | U114 revised | Refined |
|---|---:|---:|
| Trace strokes | 24 | 34 |
| Nominal uncovered regions | 7 | 0 |
| Nominal uncovered area | 0.080837 mm² | 0 |
| Uncovered regions at +0.125 mm | 11 | 0 |
| Uncovered area at +0.125 mm | 0.470315 mm² | 0 |
| Uncovered regions at +0.130 mm | 11 | 0 |

The [readback](planes.py) compares the connected ground polygons read from the Gerbers with KiCad's saved fill. The [clock projection](clock.tsv) uses the same 0.200 mm allowance beyond each net's own terminal copper as U114. The [stitch check](ground.tsv) measures center distance to ground vias in the largest connected region. All 63 analog vias are within 2.4 mm on In1. The farthest of the six UI clock transitions is 5.894 mm from a ground via on In4. The projection does not measure impedance, return current or interference. This result covers the In3 run only.

## U117 · Preserve the sensor and supply checks

The [analog test](projection.tsv) includes all 718 F.Cu and In2 segments and 76 front lands on 22 nets. It finds zero gaps over In1 at nominal width and both expansions. The [independent opening check](antipads.tsv) finds no shortfall in 722,152 comparisons at either design or exported drill centers. The smallest clearance beyond an assumed 0.500 mm opening radius is 0.132107 mm. The [closest drilled edges](holes.tsv) for the analog set remain 1.207218 mm apart.

| Positive external sense | U114 | Refined |
|---|---:|---:|
| Same layer within 0.500 mm of UI signals | 7.470 mm | 6.067 mm |
| Parallel portion of that length | 3.054 mm | 1.921 mm |
| Projected overlap with In3 clock | 0.692 mm | 0.692 mm |
| Parallel overlap with In3 clock | 0 | 0 |
| Projected within 0.250 mm of In3 clock | 4.771 mm | 4.862 mm |

The [same-layer](exposure.tsv) minimum is still 0.257489 mm at UI_DC. The [adjacent-layer](adjacent.tsv) band increases by 0.091 mm. The [In2 supply comparison](supply.tsv) retains all U114 centers and pairs sharing a polygon at all 14 erosion radii, including 7,069 nominal pairs. It gains one pair at each of 400, 450 and 500 µm. The previously identified 3.3 V via outside the nominal fill remains outside.

Three alternatives were discarded. The first caused clearance violations and lost one supply pair at 350 µm. The second passed DRC but exceeded both the 0.7 mm overlap and 5 mm proximity limits from U114. The third doubled back on IL_WDI. The direct connection removes that reversal.

## U118 · Move the drill off U50 pad 7

The rtd2_refin_n via moves from (107.800, 40.915) to (106.180, 40.970) mm. Its original local window was centered 0.015 mm above the via. The [edit program](apply.py) verifies that offset before centering the window on the new drill. The nominal drill edge clears U50.7 by 0.241859 mm. The [stroke sum](lengths.tsv) on this reference net increases from 6.609 to 9.188 mm. Check the reference with display activity during low-voltage measurement.

The [drill test](drills.tsv) reconciles 1,328 via drills and 60 component holes, including the five intentionally moved centers. Removing the U50.7 entry from the U114 contact list must reproduce the new list exactly. 198 via drills still touch SMD copper, including four on the back. 153 centers lie on a land. Keep the filled and capped via requirement.

The [separation test](gaps.rs) checks the exported drill circles against all 999 SMD copper shapes using integer distances. [The same 223 disjoint pairs](gaps.tsv) fall within 0.100 mm before and after, including 19 within 0.050 mm. All share a net. The three smallest are R8.1 at 0.003519 mm, C85.1 at 0.009903 mm and U23.13 at 0.010000 mm. These are nominal dimensions. No process tolerance is assumed. The drill check excludes the annular ring, mask registration, paste and wicking.

## U119 · Rebuild from the pinned inputs

From the integration checkout with the [local KiCad tools](../terminals/README.md) available, run

```sh
sh docs/rfq03/returns/check.sh /Users/bennet/Desktop/temper
```

The [runner](check.sh) checks the [manifest](results.sha256), rebuilds U114 and the new trial from the local R8 inputs, and removes its scratch directory on exit. Expanded KiCad 10.99.0 checks on saved and refilled copper enable all ignored rules. The saved 10.0.4 check retains four inherited ignores. They require zero violations, opens and parity issues. The 22 layout checks and DFM metrics must match, apart from track count. The [artwork checks](read.sh) independently match 5,699 strokes and 1,328 flashes on each reference plane to the reloaded board. The assembly replay also compares the eight underside branches and mask clearances. These checks leave the existing fit, supplier, noise and revision decisions open.

## U120 · Follow UI_SCK across all four signal layers

The first trial covered the long In3 run. Expanding the same test to the other layers found nine more nominal regions. The [second set of edits](path.tsv) shortens the In2 detour, adjusts both front escapes and shifts the rim_filt via from Y 54.200 to 54.020 mm at X 176.700 mm. It replaces 19 strokes with 14. The [full clock check](clocks.tsv) includes the two front lands and retains the 0.200 mm own-terminal allowance.

| Signal and reference layers | U114 nominal gaps | U119 nominal gaps | U122 nominal gaps | U122 gaps at +0.130 mm |
|---|---:|---:|---:|---:|
| Front over In1 | 4 | 4 | 0 | 0 |
| In2 over In1 | 3 | 3 | 0 | 0 |
| In3 over In4 | 7 | 0 | 0 | 0 |
| Back over In4 | 2 | 2 | 0 | 0 |

The 59 UI_SCK strokes total 129.612 mm, down from 132.507 mm in U119. All 22 analog nets remain covered. The [3.3 V comparison](supply.tsv) is against the immediately preceding variant. The new route retains every center and pair at each of the 14 erosion radii. It adds one pair at nominal fill and through 250 µm, taking the nominal count to 7,070. The added pair initially tripped the fixed-count assertion. The replay now requires both the exact expected count per variant and preservation of every earlier pair.

## U121 · Remove intersecting zone outlines

The controller passed both expanded 10.99.0 checks, then 10.0.4 aborted in macOS Swift code on repeated saved DRC attempts. Three pairs of equal-priority ground zones overlapped around UI_SCK and UI_MOSI. The generator now unions seven In1 squares into five outlines and two In4 squares into one. The expected area subtracts 0.160 mm² on In1 and 0.040 mm² on In4. The replay checks for residual overlap between priority-one ground zones and leaves zone-intersection checking enabled. The stable run passed after merging. No retry or crash waiver is part of acceptance.

## U122 · Retain the full-route control

The same command above now rebuilds all three variants. The final variant is named `complete` for UI_SCK coverage. Both 10.99.0 reports and the saved 10.0.4 report were clean. The independent readers match 5,694 strokes and 1,328 flashes on each plane. The contact and near-miss lists are unchanged from U119. The [transition table](transitions.tsv) uses 412 ground vias in both main planes. The most distant UI transition is still 5.894 mm from one.

**Other clocks remain open.** The same projection detects seven nominal gaps on J7_SCK and 38 on RTD_SCK. They are separate signals. Locations, return paths, measurement uncertainty and switching noise need further review. A geometric gap flags a location for measurement.
