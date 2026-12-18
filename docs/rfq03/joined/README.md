# Combined controller · U215–U217

The selected power reference is native-21 stage15b in the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. R8-VIA controller source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. Only the disposable controller changes. Keep J4 disconnected, manufacturing on hold and the quote unchanged.

**The two edits combine without losing or overriding a placement, trace or via change.** J12 remains 0.100 mm left of its accepted center. Obtain enclosure approval and measure the sensor channels under display and rail activity before adoption. See the [joined artwork](../joinart/README.md) and [separate mechanical checks](../joinfit/README.md).

## U215 · Apply both edits to one board

The [U193 controller](../register/README.md) is the common parent. The [runner](run.sh) copies the checked [J12 and J7 trial](../maskfit/README.md), then applies the same [J3 edit](../relief/edit.py) used for the standalone [J3 trial](../relief/README.md). The four controllers have distinct [canonical geometry hashes](geometry.sha256). The saved combined board in this replay has SHA-256 `e08ddd82b7ff6bdcbb166dd0611eebd38434ead89f93dabf2b593e1bb7d20334`. The runner checks each scratch board’s saved bytes during the replay.

| From U193 | Footprints | Pads | Track segments | Vias |
|---|---:|---:|---:|---:|
| J12 and J7 | 1 | 3 | 4 | 1 |
| J3 group | 4 | 10 | 20 | 2 |
| Combined | 5 | 13 | 24 | 3 |

The [inventory reader](snapshot.py) loads all four boards with KiCad and exports one record per item identity. The [Rust comparison](compare.rs) checks 8,447 records per board. Each joined record must match its sole editing parent or the unchanged U193 record. It rejects overlap even if both edits would write the same value. [The counts](items.tsv) cover placement, pad positions and nets, and routed geometry. Pours and plots have separate checks.

## U216 · Check the routed result

The [readback](adapt.sh) uses the revised J3.4 center at (213.750, 23.561875) mm and compares supply regions to the standalone J3 variant. The junction opening is 82.890776°. From either single-edit parent to the joined board, the [fast check](check.sh) requires the other edit’s exact delta from U193. It compares geometry, land and via records, exported via centers and trace lengths from the copper plots. The full Excellon comparison against the J3 parent changes only J12’s three component drills and the J7 supply via, excluding timestamps.

- The [eight branches](../relief/branches.tsv) retain coverage through +0.175 mm. C42 is longest at 2.987670 mm, just 0.012330 mm below the 3 mm screen. All 22 RTD nets and three clocks reproduce the J3 trial’s plane coverage. The 722,152 opening comparisons at each set of via centers pass. The moved RTD_SCK transition’s nearest shared ground center is [1.618448 mm away](../relief/stitches.diff).
- The [14 supply comparisons](../maskfit/supply.tsv) retain the J7 trial’s one additional via center and 117 additional pairs at nominal geometry. That gain is gone at 0.050 mm erosion. The [ground membership comparison](../maskfit/map.diff) retains the J12 stitch on both main ground polygons. Neither comparison establishes electrical performance.
- The [RTD exposure sweep](../relief/sweep.diff) retains 0.608347 mm of positive force and 7.189836 mm of negative external sense trace within 0.5 mm of the RTD digital group. Both increased from U193. The [additional rim check](../maskfit/rim.tsv) still finds a 0.172189 mm gap to the RTD_RAIL_OK via. The rim net is outside the 22-net RTD screen.

## U217 · Reproduce and challenge the result

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. The combined trial passes expanded 10.99.0 refill and saved DRC and stable 10.0.4 saved DRC, each with zero violations, opens and schematic parity errors. Expanded DRC ignores no checks. Stable retains four inherited ignores. DFM and all 22 layout checks pass. The only difference in the detailed layout report from the J3 parent is J12’s center and associated error.

For a retained replay, run the absolute path to [check.sh](check.sh) with `sh` from its `joined` scratch directory. It rereads the boards and checks retained measurements without rerunning DRC or exporting fresh plots. Four tests exercise a valid combination, overlapping edits, a missing change and an extra change.
