# Combined rim, via and stencil trial · U306–U309

**166 vias intersect front lands, down from 180 on U295.** Of those, 154 intersect paste and twelve remain between the nine U4 openings. No rear contact is present. Keep all 1,328 vias filled and capped, J4 disconnected and manufacturing on hold. Neither the quote nor a supplier file was changed.

## U306 · Apply the two-axis search to the revised rim route

Start with the [In2 route](../rimin2/README.md). Apply the [27 moves](../viascan/moves.tsv) once, including the original 13. The U298 and U280 parents have the same land and via inventory. The [review](review.sh) compares the full geometry with the predicted edits on U298. Only 27 unlocked via centers and their 54 attached segments may move. All [121 proximity rows](../viascan/predicted.tsv) match. No measured approach gets closer and ends below 0.500 mm. No close parallel run grows. The selection permits small trace length increases. Review noise and supply behavior.

The [native and Excellon checks](delta.sh) use different coordinate grids. D9.1 starts at (135307948, 31146471) nm and moves to (134807948, 31446471) nm. Its exported center moves from (135308, 31146) to (134808, 31446) µm. The replay checks every old and new plotted position at that resolution and rejects half-micron ties. Native positions stay exact.

The [routed board](route.sha256) retains the three clock projections, all 22 analog projections and all 524 U298 rim samples. Four expanded rim regions remain uncovered at +130 µm. The first rear miss is +66 µm. These checks measure geometric coverage only.

## U307 · Restore the equal-area stencil

The [shaped board](outputs.sha256) uses the [U275 outline](../scallop/README.md). Both U306 and U307 pass saved and refilled KiCad 10.99.0 checks with all rules enabled, stable 10.0.4 with the four inherited ignores, DFM and 22 layout checks. Across those two boards, six copper layers, both masks, rear paste and both drill outputs match. The front paste plot matches U275. Four changed Gerbers must fail.

The [contact ledger](contacts.tsv) comes from the rectangular control. The 154 paste hits are outside the changed openings. The shaped-polygon check measures a minimum 20.497 µm land reserve and 20.906 µm drill reserve at U4 with 0.050 mm radial displacement and ±0.050° rotation. Use those results for U4 in place of the ledger's rectangular gaps.

## U308 · Measure mask sensitivity

The [mask screen](mask.rs) compares the 1,328 actual 0.300 mm plated via hits against 1,129 plotted openings on both faces. Tangency counts. The [nearest openings](mask.tsv) include both sides of every moved hole and all previously clear holes within 100 µm. The smallest moved gap is 164.502187 µm at R101.1. For the unchanged holes it is 3.519 µm at R8.1.

| Front mask translation radius | Previously clear holes individually reachable | Sampled common translations | Most added together | Most total contacts |
|---|---:|---:|---:|---:|
| 50 µm | 16 | 7,845 | 10 | 176 |
| 100 µm | 219 | 31,417 | 198 | 358 |

Individual reach uses a circular expansion of every rounded opening. A [common shift](grid.tsv) instead moves all openings on the same layer together at every whole-micron XY point inside each disk. At (+38, −25) µm ten new front contacts appear with none lost. At (+43, +83) µm 198 appear and six disappear. Neither disk produces a rear contact. These are sensitivity scenarios. They give no supplier tolerance, continuous optimum, failure probability or paste result. Verify mask registration, hole preparation, cap planarity and paste transfer.

## U309 · Identify every reachable pad

The [net ledger](nets.tsv) includes every opening within reach, even if another pad is closer. All 387 pairs share their respective net. The 166 nominal pairs gain 17 more within 50 µm and another 204 within 100 µm. Two holes already under an opening can also reach a second one, at U30.6 and U8.3. This explains the difference between pair and hole counts. The [negative control](nets.sh) changes the R8.1 net without changing its geometry and requires rejection. The test covers via drill circles against mask openings only. It cannot qualify copper annuli, solder bridging or exposed hole quality.

The [replay](check.sh) follows U298 in the [local collector](../LOCAL.md). It checks parent hashes, rebuilds both controllers in temporary directories and verifies the saved measurements against plotted artwork.
