# PS2 derating and lead assumptions

**20 December 2026 · Keep MPM-30-24 as the layout candidate.** At 76 °C local air and 3,000 m, the estimated PS2 budget after reserve is **14.46 W**. That leaves **5.68 W** for the 45% high-side efficiency sizing case at 60 kHz or **5.08 W** at 40%. This screens the module's steady output only. Hold electrical and mechanical approval.

## Conditions behind the estimate

The [Mean Well MPM-30 specification](https://www.meanwell.com/Upload/PDF/MPM-30/MPM-30-SPEC.PDF) dated 2024-10-30 gives 24 V, 1.3 A, 31.2 W continuous and 5,000 m for the PCB version on page 2. Use the horizontal mounting curve on [page 3](https://www.meanwell.com/Upload/PDF/MPM-30/MPM-30-SPEC.PDF#page=3). The [same revision in a second copy](https://www.mean-well.ru/uploads/files/datasheets/MPM-30-24.pdf#page=3) corroborates the plotted points.

- Page 2 note 8 shifts the ambient limit down 3.5 °C per 1,000 m above 2,000 m for a fanless supply. At 3,000 m, evaluate the curve at local air plus 3.5 °C. No forced-air credit.
- Interpolate between 100% at 60 °C, 80% at 70 °C, 50% at 80 °C and 40% approaching 85 °C. At 79.5 °C the fraction is 51.5%. Apply the [U806](../shutdown/README.md) design reserve once. The result is 31.2 W × 0.515 × 0.90 = 14.4612 W.
- Page 3's separate 60 Hz line curve permits 100% at 120 VAC. Page 2 note 1 defaults unspecified test conditions to 230 VAC, rated load and 25 °C. Applying the ambient curve at 120 VAC is a sizing assumption. Verify low-line operation at temperature, startup and protection, enclosure airflow and actual module orientation. No joint line, altitude and temperature test is claimed.

The [calculator](thermal.rs) reads all 20 [U806 demands](../shutdown/loads.tsv), checks the required MPM-30 fractions and recomputes margins. [Results](thermal.txt) retain arithmetic precision for replay. At **81.5 °C local** the 11.232 W budget is the **left-hand limit** at the end of the chart. There is no temperature margin there. The 40% efficiency, 80 kHz stress case exceeds that budget by 0.1344 W. This frequency is outside the 35–60 kHz operating study. Do not extrapolate above the endpoint. Verify U26 and U41/U42 dissipation separately and re-budget any added PS2 load.

## Mechanical interpretation

[Page 4, case IRM30](https://www.meanwell.com/Upload/PDF/MPM-30/MPM-30-SPEC.PDF#page=4) gives a 69.5 × 39 × 24 mm body, general ±1 mm tolerance, nominal 1.04 mm leads and 3.5 ±1 mm protrusion. The bottom view shows a middle position 5.5 mm from AC/L toward AC/N. This leaves 24.5 mm to AC/N on the 30 mm input span. Mirror the columns for the component side. Keep the [fifth hole](../recovery/MPM30_ReviewOnly.kicad_mod) at (0, 5.5) mm with the 3.25 mm copper setback. The drawing labels four signals and does not specify the fifth lead's electrical function. Confirm isolation, NC status and soldering requirements with Mean Well.

A 1 mm expansion of each nominal case face screens body spacing only. It does not bound the stack of lead placement, case registration, drill tolerance and assembly motion. The nominal radial allowances are 0.28 mm in a 1.6 mm finished hole and 0.58 mm in the 2.2 mm reservation. Obtain lead-pattern tolerances and check actual parts against a hole gauge before releasing the land pattern.

## Replay

Run from this directory.

```sh
tmp=$(mktemp -d)
rustc --edition 2021 -D warnings -O thermal.rs -o "$tmp/thermal"
"$tmp/thermal" > "$tmp/thermal.txt"
cmp "$tmp/thermal.txt" thermal.txt
```
