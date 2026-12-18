# Rear RIM_SENSE route · U278–U280

**The first rear miss moves from +16 to +66 µm without reducing any clearance setting.** The [U266 In2 path](../rimreserve/README.md) now limits the four-layer projection at +42 µm. These geometric margins require review against sensor noise, return current and board tolerances.

The original root selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The trial uses a private R8-VIA controller copy. Keep J4 disconnected, the RFQ unchanged and manufacturing on hold.

## U278 · Redistribute the rear bends

The [editor](edit.py) redirects eight unlocked 0.150 mm B.Cu strokes. Straightening the jog near (181, 30) mm frees two vertices for steering between the v3v3 and RTD_AVDD vias near (184, 34) mm. The upper bend at (181.460, 28.350) mm stays clear of the ground via at (182, 27) mm. The [geometry comparison](geometry.diff) and [plot comparison](verify.sh) retain via positions, pad positions, all 5,694 strokes by count, reference-plane settings, five other copper plots and the drill export. Only B.Cu changes among copper plots.

| [Coupling screen](clearance.tsv) | U266 | U280 |
|---|---:|---:|
| Total RIM_SENSE length, mm | 32.537701 | 32.039308 |
| FAN_TACH minimum gap, mm | 0.401923 | 0.631455 |
| Length within 1 mm of FAN_TACH, mm | 3.811939 | 3.446869 |
| RTD_RAIL_OK minimum gap, mm | 0.295820 | 0.295820 |
| Length within 1 mm of RTD_RAIL_OK, mm | 6.686617 | 6.723329 |

Review the additional 0.036712 mm near the rail. The RTD and UI group minima and clock and RTD projections retain their prior results.

## U279 · Reject the wider elbow

The [negative control](reject.sh) restores the rejected (181.650, 28.200) mm bend on a private copy. KiCad 10.99.0 refills it with all track errors and the expanded rules. The [expected report](rejected.json) requires both copper clearance of 0.0373 mm against 0.1500 mm and hole clearance of 0.1873 mm against 0.2500 mm at the same ground via. A better projected return cannot justify this conflict.

## U280 · Verify the exported route

The [524 samples](samples.tsv) repeat the prior projection from each verified plane at 1 µm steps through +130 µm. The 0.200 mm allowance at the net's own through terminals is unchanged. The first rear miss at +66 µm is near (181.319, 28.300) mm. For every sampled expansion from +16 to +130 µm the missed area decreases. Other signal layers retain every U266 sample. At +130 µm the whole net has seven remaining regions across front, In2 and rear.

| B.Cu expansion | U266 regions | U280 regions | U266 missed area, mm² | U280 missed area, mm² |
|---|---:|---:|---:|---:|
| Nominal | 0 | 0 | 0 | 0 |
| +16 µm | 1 | 0 | 0.000004438 | 0 |
| +125 µm | 6 | 1 | 0.111327577 | 0.000494649 |
| +130 µm | 6 | 1 | 0.120045871 | 0.000616621 |

From the disposable controller root after U266, run `sh /Users/bennet/Desktop/temper/worktrees/rfq03-integration/docs/rfq03/rimrear/run.sh /Users/bennet/Desktop/temper` with the pinned KiCad environment. The [runner](run.sh) requires zero violations, opens and parity findings on saved and refilled 10.99.0 and stable saved 10.0.4, DFM and 22 layout checks. Stable retains four inherited ignores. From a retained rimrear directory, [check.sh](check.sh) verifies the [board hashes](boards.sha256), compares geometry, artwork and projections, and reruns the rejected elbow.
