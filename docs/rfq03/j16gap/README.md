# J16 feedback return projection · U529–U531

**Review only. Keep J4 disconnected.** The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. It has no qualified feedback source for this controller. RFQ 03, the power-board selection and the manufacturing hold are unchanged.

## U529 · Locate the missed area

The existing 56 projection records cover the selected clocks and analog signals. The new J16 input and the MCU side of R124 need [eight additional measurements](before.tsv). Project the traces and pads onto the largest plotted ground fill used by the original checks. Use the existing 0.200 mm expansion of same-net terminals for the subtraction. The adapter [records the remaining polygons](measure.sh) from KiCad's integer geometry operations.

On the rear input trace the [three nominal uncovered regions](before-bounds.tsv) include a narrow patch at X 220.599500–220.611030 mm and Y 55.491072–55.694594 mm. The 3.3 V via is at (221.100, 55.600) mm. This gap is distinct from two regions next to the signal vias. The [location check](check.rs) reports a region as terminal-adjacent only when its whole box falls within ±0.600 mm on both axes of a via centre, here (220.600, 52.100) and (220.600, 72.100) mm. This tag never removes any area from the measurement.

## U530 · Move a shared vertex

Apply the [two-line edit](bend.patch) to the [U528 copy](../j16parts/corrected.sha256) and refill the board with its own project and rules. The common end of two 0.150 mm rear strokes moves from (220.300, 68.000) mm to (220.270, 56.600) mm. The pads, vias and segment count stay fixed.

| Rear input projection | Before, regions | After, regions | Before, mm² | After, mm² |
|---|---:|---:|---:|---:|
| Nominal | 3 | 2 | 0.017283938 | 0.015685740 |
| +0.125 mm | 4 | 3 | 0.137155290 | 0.047327880 |
| +0.130 mm | 4 | 3 | 0.144598737 | 0.050068381 |

The [two remaining nominal boxes](after-bounds.tsv) are adjacent to the signal vias. Both remain in the totals. Expanded gaps persist. The [other seven rows](after.tsv), including all four for BIAS_GOOD_RB, are unchanged. Neither a projection nor a clean DRC establishes return impedance or immunity to interference.

## U531 · Reproduce the decision

[Run the comparison](check.sh) with the original root and the checked U528 directory as arguments and the original U357 directory exported as `parent`. The [controller replay](../LOCAL.md) supplies these automatically. Both versions use the original U357 copper readers and independent artwork exports. Both must preserve all 56 original records, eight J3 branches and the U4 region. The direction check rejects swapped before and after data.

[The resulting copy](trial.sha256) passes three expanded refill checks, three expanded saved-fill checks and three stable saved-fill checks with schematic parity. The [independent rebuild](../j16parts/review.sh) also compares DFM, 22 layout results, native positions and IPC-D-356. Preserve the [cable and source restrictions](../j16return/README.md). This is a local geometry improvement only.
