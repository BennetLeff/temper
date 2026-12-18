# Combined controller and stencil · U262

**The first missed rim projection appears at just 2 µm of expansion on In2.** Treat zero nominal misses as a geometry result only. The [U251 controller](../rimfront/README.md) requires a local 0.175 mm clearance. Sensor noise, manufacturing variation and stencil registration remain open. Keep the RFQ unchanged, J4 disconnected and manufacturing on hold.

## How much expansion exposes the first miss?

The [sweep](range.sh) uses the U251 plotted ground polygons and the same 0.200 mm allowance around the net’s own through terminals. It expands the RIM_SENSE projection from 0 to 130 µm in 1 µm steps. The first nonzero sample is an upper bound on where the screen first detects a miss. It does not measure physical tolerance.

| Layer | First missed sample | Approximate location in mm | Missed regions at +130 µm |
|---|---:|---|---:|
| F.Cu | 86 µm | 182.100, 29.29 | 3 |
| In2.Cu | 2 µm | 183.715, 39.723 | 3 |
| In3.Cu | No rim segments or pads | — | 0 |
| B.Cu | 16 µm | 180.921, 29.855 | 6 |

The [524 samples](clearance.tsv) list layer, expansion in nm, region count and uncovered area in mm². Each first-miss row gives the expansion and the left, top, right and bottom box coordinates in nm. The first In2 remnant covers 0.000000022 mm². Polygon approximation matters at this scale. The same screen at +130 µm misses 0.025426809 mm² on that layer.

## Does the optimized stencil survive a real export?

The [trial](run.sh) applies the [U252 grid](../windowmargin/grid.tsv) to both the board and footprint library on a disposable U251 copy. The saved and refilled 10.99.0 checks and the stable 10.0.4 project check reported zero violations, unconnected items and schematic parity issues. Stable retains the four inherited ignores. DFM and 22 layout checks passed.

All six copper plots matched U251 after removing creation times. Both masks, rear paste and the two drill files also matched. Only front paste changed among the [compared outputs](plots.tsv). The independent Rust check matched every decoded aperture and drill record to the prediction from the centered control. The nine openings preserve 7.290000 mm² total area and leave 7.970 µm modeled drill clearance under the [stated motion assumptions](../windowmargin/README.md).

The [contact check](contacts.sh) cross-checks drilled openings against 996 lands and the native collision list. Of 1,328 vias, [193 contact lands](contacts.tsv), including 181 at paste and 12 between U4 apertures. Retain fill and cap. The optimized openings change the local margin without resolving those contacts.

Run [check.sh](check.sh) from the controller scratch directory after U251 with the absolute original root as its argument. The [full replay](../LOCAL.md) creates the required parents. The [output pins](outputs.sha256) identify the saved board, plot table and decoded front and rear artwork.

## U263 · Would the readers catch a misplaced opening?

The [negative controls](reject.sh) swap the lower-left and lower-center opening widths, preserving total area and the entire size inventory. A separate control moves the drill at (206.5, 50.11) mm by 10 µm in X without changing count, plating or diameter. The aperture prediction and native contact comparison each rejected both changes for the expected reason. These tests operate on decoded records and do not model physical fabrication error.
