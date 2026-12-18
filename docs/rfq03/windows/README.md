# U4 ground-pad stencil · U232–U234

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. These checks concern disposable R8-VIA controller copies based on the [U225 rim route](../rim/README.md). The quoted artwork stays unchanged. Keep J4 disconnected and manufacturing on hold.

## U232 · Center the bottom row

The 3.9 × 3.9 mm ground pad U4.41 has 12 locked thermal vias and nine paste windows. The bottom row sits 0.004394 mm left of the other rows. The [trial builder](build.sh) moves its three windows right by exactly that amount on both the board and the project-local footprint copy. This increases the minimum opening-to-drill gap and land inset from 0.095606 to 0.100000 mm without changing paste area. Tangency still counts as contact. Exactly 0.100 mm of translation can touch six drills at once.

## U233 · Compare the square windows

The [geometry check](bounds.rs) uses the actual flashed dimensions and all 1,328 plotted via positions. Only the 12 thermal drills can approach these windows over the tested range. In each reachable pair the drill center stays within the square along one axis for every translation of at most 0.200 mm. Along the other axis contact starts at a single signed displacement. Intersecting those conditions gives a rectangle for any specified set of contacts. Its closest point to zero uses either zero or a threshold on each axis. Testing those combinations therefore gives the exact maximum count for a common translation, including diagonal motion.

| [Trial](bounds.tsv) | Area in mm² | Land coverage | Minimum nominal gap in mm | Most drills touched at 0.100 / 0.140 / 0.150 mm |
|---|---:|---:|---:|---:|
| Original 0.900 mm on U225 | 7.2900 | 47.93% | 0.095606 | 6 / 8 / 12 |
| Centered 0.900 mm | 7.2900 | 47.93% | 0.100000 | 6 / 6 / 12 |
| Centered 0.840 mm | 6.3504 | 41.75% | 0.130000 | 0 / 6 / 6 |

The smaller windows lose 12.89% of nominal aperture area. At ±0.050° about (123, 58) mm and 0.050 mm additional translation the farthest corner travels at most 0.125009 mm. This leaves at least 0.004991 mm to both the drills and the edge. The conservative arc bound alone cannot settle the two larger grids. It assumes rigid motion relative to the nominal board.

## U234 · Read back each trial

The [exporter](export.sh) compares all six copper layers after removing creation dates. Both mask plots, the back paste and both drill files retain the [parent fingerprints](plots.tsv). On the front only the nine U4 paste-only positions or dimensions can change. The KiCad 10.99.0 saved and refill runs, 10.0.4 saved run, DFM and 22 layout checks passed on each square variant. Stable retains its four inherited ignores. Four tests cover contact direction, tangency, altered drills and windows, and the narrow-grid threshold.

All 193 front flags remain. Of these, 181 touch paste and 12 lie between U4 windows at nominal alignment. Keep all 1,328 trial vias filled and capped and exclude the 60 other holes. A contact is a geometric flag. No test here measures cap flatness, deposited volume, voiding, transfer efficiency or joint quality. Keep solder-process review open.

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. With the U225 scratch tree retained, run the absolute path to [check.sh](check.sh) with the original root as its argument from the directory containing `rim/`.

## U243 · Preserve area with a rectangle

The [independent sweep](../windowfit/README.md) motivated a fourth KiCad trial. Center each of the nine openings at its U232 position and set the board X and Y dimensions to 0.960 × 0.843750 mm. Each opening retains exactly 0.810 mm² of nominal area. The tradeoff is directional. The minimum gap at rest drops to 0.070 mm along X, so a 0.100 mm translation alone can cause contact. Under the separate ±0.050° and 0.050 mm combined screen, rotation near this module moves the artwork mostly along Y. The worst bounds leave 0.003613 mm inside the land and 0.004031 mm to a drill. The nearest web falls from 0.500 to 0.440 mm.

The rectangular copy passed the same three KiCad runs, DFM and 22 layout checks. The [fourth plot](oblong.sha256) reproduces every predicted record, and the six copper layers, masks, other paste face and drill files remain unchanged. The minimum modeled margin of 3.613 µm is small. Verify actual stencil rounding, web, registration, deposit transfer and process variation. No supplier tolerance or manufacturing approval is implied.
