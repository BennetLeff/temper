# Additional rear rim clearance · U327–U329

**Three small horizontal adjustments move the first sampled B.Cu miss from +131 to +146 µm.** The front and In2 still miss at +142 µm on the [U324 reference](../rimland/README.md). This study uses its saved and exported In4 plane. It predicts the result of the changes before a separate board build and refill.

The original root selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The study uses the RFQ 03 controller only. Keep J4 disconnected, the quote unchanged and manufacturing on hold.

## U327 · Find the limiting bends

The [projection check](project.sh) verifies the largest connected ground polygon from the exported In4 rings against the saved fill. Each of [twelve trials](cases.tsv) moves three junctions in memory along X only. One trial leaves all fixed. Every trial projects the ten rear RIM_SENSE tracks at 22 expansions from +130 to +151 µm, using the prior allowance of 0.200 mm at the net's own through terminals. The [zero-offset control](projections.tsv) reproduces all 22 prior entries.

| X offset at Y = 29.910, 33.900, 35.100 mm, respectively | First missed expansion |
|---|---:|
| 0, 0, 0 µm | +131 µm |
| 0, +20, −15 µm | +137 µm |
| +25, 0, −15 µm | +131 µm |
| +25, +20, 0 µm | +142 µm |
| +25, +20, −15 µm | +146 µm |

The revised route's first missed area is just 0.000000004 mm². Polygon approximation and sampling limit the precision. The screen does not establish an electrical or manufacturing tolerance.

## U328 · Compare nearby conductors

Four trials have zero missing regions through +145 µm. The [Rust comparison](exposure.rs) reuses the [conductor model](../clock/sweep.rs) to check the trial traces against other B.Cu traces and all through vias. It preserves each measured group minimum and screens for at least 0.350 mm to the v3v3 and RTD_AVDD groups. This is a local comparison criterion chosen to distinguish the candidate bends. The +25, +20, −10 µm trial clears the projection but leaves only 0.346320 mm at RTD_AVDD. Of the three remaining cases the [selected move set](moves.tsv) has the smallest total absolute motion at 60 µm. The search does not establish a global optimum.

| [Rear trace metric](exposure.tsv) | U324 | Trial |
|---|---:|---:|
| Total length, mm | 18.563533 | 18.558884 |
| Closest foreign copper in this screen, mm | 0.225000 | 0.225000 |
| v3v3 gap, mm | 0.333341 | 0.350868 |
| RTD_AVDD gap, mm | 0.340773 | 0.350423 |
| RTD_RAIL_OK gap, mm | 0.690783 | 0.694921 |
| FAN_TACH gap, mm | 0.631455 | 0.643393 |
| Length within 1 mm of FAN_TACH, mm | 2.232855 | 2.365954 |

FAN_TACH has a larger minimum gap but 0.133099 mm more nearby trace. Length within 1 mm also increases slightly at v3v3 and RTD_AVDD. Check coupling separately. Pads and filled zones are outside the trace and via comparison.

## U329 · Pin the selection for an applied trial

Each row of the move list gives old X, old Y, new X and new Y in nm. The [editor](edit.py) requires two unlocked 0.150 mm segments per moved junction and exactly five changed traces overall, with the middle segment sharing two moved endpoints. It checks the saved inventory and connectivity on the disposable board. The [predicted delta](geometry.diff) fixes every altered segment and retains all other coordinates. No vias, pads or zone settings are edited.

From the integration checkout run `sh docs/rfq03/rimheadroom/check.sh "$U324_DIRECTORY"` with the retained U324 scratch path. The [replay](check.sh) reads the selected coordinates directly from the editor, checks all twelve cases and reproduces the predicted geometry. The separate applied-board check must still verify saved and refilled DRC, exported copper and the actual ground-plane projections.
