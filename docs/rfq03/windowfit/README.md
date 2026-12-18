# U4.41 land and via limits · U241–U242

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The geometry here belongs to the disposable [R8-VIA rim study](../rim/README.md). Keep J4 disconnected, all 1,328 vias filled and capped, the quote unchanged and manufacturing on hold.

## U241 · Test both failure modes under the same motion

The RF_Module library footprint ESP32-S3-WROOM-1U in the [pinned project](../windows/parent.sha256) places pad 41 at (−1.5, −0.69) mm. The 3.9 mm square land carries copper and mask. Nine separate squares carry paste. The three library X values in the last row explain the 0.004394 mm left offset. The [decoded plots](../windows/outputs.sha256) and [native land records](lands.sha256) put the fixed land at (206.5, 49.41) mm.

Rotate the entire paste layer about (123, 58) mm through ±0.050° and allow another 0.050 mm of translation in any direction. Coordinates here are board top view, Y down. The [calculation](bounds.rs) tests paste containment in the nominal land and clearance to nominal Ø0.300 mm via drills. Either contact counts against the screen. The component, mask and drills stay fixed.

| Opening dimensions X × Y, mm | Total area, mm² | Land margin, µm | Drill margin, µm | Minimum web, mm |
|---|---:|---:|---:|---:|
| Original 0.900 × 0.900 | 7.2900 | −24.482 | −24.094 | 0.500 |
| Centered 0.900 × 0.900 | 7.2900 | −24.486 | −24.094 | 0.500 |
| Centered 0.840 × 0.840 | 6.3504 | 5.540 | 5.906 | 0.560 |
| Centered 0.851 × 0.851 | 6.517809 | 0.035 | 0.406 | 0.549 |
| Centered 0.960 × 0.843750 | 7.2900 | 3.613 | 4.031 | 0.440 |
| Centered 0.960 × 0.844 | 7.29216 | 3.488 | 3.906 | 0.440 |

The first three rows use exported openings. The other rows use dimensions substituted at the centered grid positions. The fourth KiCad export matched the 0.960 × 0.843750 mm prediction on all decoded records. The [bounds](limits.tsv) round outward with an additional 1 nm numerical allowance. Each reported minimum can occur under a different pose. Negative entries have an adverse endpoint witness. A rigid motion preserves the distance between openings.

For each corner, the arc length is smaller than the distance to either axis through the pivot. Both coordinates therefore vary monotonically over the angular interval. The endpoints bound all four land edges. For a drill, rotate its center in the opposite direction and bound its two coordinates independently over the arc. The distance between this enclosing box and the stationary opening is a lower bound. A real endpoint reproduces the global minimum to within 0.0001 nm in the calculation. The worst translation subtracts its full radius along the limiting direction. All 1,328 drill centers are screened. Twelve lie within the 3 mm half-width search box. Every opening stays within 2.2 mm of the land center on each axis even after translation, leaving more than 0.65 mm to any excluded drill edge.

## U242 · Preserve area by changing aspect ratio

The long horizontal lever arm makes rotation consume more Y clearance than X. Centering alone still permits contact. A 0.852 mm square fails, and the passing 0.851 mm square offers only 35 nm of calculated land margin.

For nine identical axis-aligned rectangles at the centered grid positions, zero rotation and 0.050 mm translation already limit either side to 1.000 mm. Keeping the original 0.810 mm² per opening therefore requires each side to reach at least 0.810 mm. The solver enumerates all seven ordered factor pairs in that interval with integer nanometre half-dimensions. **Only 0.960 × 0.843750 mm passes both screens.** Reversing X and Y fails. The separate 1 µm rounding trial adds 0.00216 mm² across nine windows.

Equal opening area does not establish delivered paste volume, thermal performance or yield. The equal-area option loses 0.060 mm of web relative to the original. Its 3.613 µm modeled land reserve could be consumed by aperture, drill, stencil or board variation. Review actual process capability and the hidden joint before adoption.

Run the absolute path to [check.sh](check.sh) with `sh` from the U234 scratch plots directory. Passing a fourth decoded plot as the sole argument also compares every record to the centered plot with only the nine predicted dimensions changed. Five tests check rotation sign, area and spacing, record ordering, rejection of the original squares and an unrelated drill change.
