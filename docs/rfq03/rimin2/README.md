# In2 RIM_SENSE return · U296–U298

**The first sampled In2 miss moves from +42 to +142 µm.** At +130 µm, four uncovered regions remain on other layers, down from seven overall. The rear limits the projection at +66 µm. These are geometry screens. Return current, noise and fabrication tolerance still require physical evaluation.

The original root selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The study modifies only a disposable [U280 controller](../rimrear/README.md). Keep J4 disconnected, the original RFQ unchanged and manufacturing on hold.

## U296 · Steer the trace around clearances in the plane

The [editor](edit.py) changes eleven unlocked 0.150 mm RIM_SENSE segments between the fixed vias at (184.200, 39.600) and (179.600, 40.800) mm. A 0.300 by 0.400 mm diagonal leaves the eastern via, reaching Y 40.000 mm. The trace steps north to Y 39.900 mm over the line via, then south to Y 40.200 mm near the rail via. The [geometry difference](geometry.diff) retains both terminal locations and all track identities. No zone, rule, pad or drill changes.

The [full trace](clearance.tsv) grows from 32.039308 to 32.156465 mm. The minimum gap to RTD_RAIL_OK improves from 0.295820 to 0.425000 mm. FAN_TACH remains limited by B.Cu at 0.631455 mm. The [In2 comparison](in2.tsv) uses the same segment and via geometry on the two boards, restricted to this route layer.

| In2 group | U280 minimum, mm | U298 minimum, mm | U280 length within 1 mm | U298 length within 1 mm |
|---|---:|---:|---:|---:|
| RTD_RAIL_OK | 0.295820 | 0.425000 | 2.448762 | 2.448762 |
| line | 0.425000 | 0.425000 | 2.343215 | 2.630034 |
| v3v3 | 0.303189 | 0.369327 | 2.335555 | 2.452712 |
| FAN_TACH | 1.427776 | 1.252882 | 0 | 0 |

Review the additional 0.286819 mm near line and 0.117157 mm near v3v3, plus the closer fan approach on this layer. The RTD and UI group minima stay unchanged.

## U297 · Challenge two bends independently

The [controls](limit.sh) change one portion of the route at a time in memory against the same exported In1 ground polygon. Straightening the eastern exit to 45° restores one miss at +130 µm covering 0.000012515 mm². Running flat at Y 40.000 mm across the line via restores one miss covering 0.000837711 mm². Neither alternative was exported as a board. The [extended sweep](limits.tsv) shows no In2 misses through +141 µm and a 0.000000652 mm² remnant at +142 µm. Polygon approximation matters at this scale.

## U298 · Check saved and exported geometry

The [524 samples](samples.tsv) use the largest connected fill and retain the 0.200 mm allowance around the net's own through terminals. Every other layer agrees with U280. The three In2 misses at +130 µm previously covered 0.014300922 mm². On the new route no sampled In2 expansion from 0 to +130 µm misses the plane. At +130 µm the front still misses three regions covering 0.020488834 mm² and the rear misses one covering 0.000616621 mm². In3 has no rim trace or pad.

The [runner](run.sh) verifies the [board hashes](boards.sha256), expanded saved and refilled KiCad 10.99.0 and stable saved 10.0.4 DRC, DFM and 22 layout checks. Stable retains four inherited ignores. All three DRC runs require zero violations, opens and schematic parity findings. The [export comparison](verify.sh) requires 5,694 strokes, matching clock and RTD evidence, exact drill identity and five unchanged copper plots. Only In2 changes among the six.

From the disposable replay directory after U280 run `sh /Users/bennet/Desktop/temper/worktrees/rfq03-integration/docs/rfq03/rimin2/run.sh /Users/bennet/Desktop/temper` in the pinned KiCad environment. The [retained check](check.sh) re-evaluates saved geometry, exported artwork, coupling screens and both controls from within an existing rimin2 scratch directory.
