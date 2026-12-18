# GPIO35 discharge and interference tradeoff · U556–U558

**Hold the value change.** A 390 pF C97 meets the added 50 µs GPIO35 observation screen through 20 nF in this model. A strong 2 µs pulse that remained within the guaranteed LOW range with 1 nF now enters the undefined band. No permissible pulse envelope is established. Keep J4 disconnected. The original root still selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`, which supplies 15 V on J4.1. No source, board, firmware, order or release changes follow.

## U556 · Repeat the electrical and receiver checks

Start with the hypothetical [U538–540 pair](../j16bias/README.md), including its five series pull-up sections, six remote PERMIT shunts, limited floating switch and Schmitt receivers. On a [temporary copy](adapt.sh), [change only C97](filter.patch) electrically, from 1 nF to 390 pF with ±5% tolerance. Keep 2 pF at the input and retain the 10 kΩ series resistor. The new assertion checks GPIO35 itself in addition to the existing line and logic inputs. The 50 µs goal is an engineering comparison. It carries no shutdown or compliance claim.

| [Replay](replay.tsv) | Original | 390 pF |
|---|---:|---:|
| Worst rise through 5 nF, µs | 171.958 | 147.556 |
| Worst fall through 5 nF, µs | 48.272 | 31.045 |
| Tied conductors, 20 nF and ±33 µA, worst time to 0.8 V, µs | 46.571 | 44.934 |
| GPIO35 in the 3.6 V reduced ngspice case, time to 0.8 V, µs | 59.619 | 49.071 |
| Last loaded Schmitt input at 3.0 V, µs | 36.811 | 35.659 |

The 11,520 edge cases, eight ngspice pulse sets, unchanged [observer tests](../edgeframe/README.md), 7,680 charged cases and nine negative controls run again. The 39 and 47 kΩ leakage tests and hard bridge refusal still pass. An unbridged 6 nF rise and the 5 nF fall with only three sections remaining now fit the original windows. An unbridged 7 nF rise and a 39 kΩ bridge with only two sections remaining at 5 nF still fail. The 30 nF discharge also fails. Across 8,040 pulse comparisons, the peak numerical residual was below 25 µV. Gate propagation, actual return behavior, physical inhibition and recognition by firmware remain unverified.

## U557 · Include pin leakage, loading and contention

[Espressif WROOM-1/1U, p. 27](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=27) lists 3.0–3.6 V operation. Its DC table at 3.3 V and 25 °C specifies 0.25 and 0.75 of supply, 50 nA input current and 2 pF typical capacitance. Applying those input characteristics to other rails is a stress assumption. Neither 2 pF nor the additional 15 pF is a guaranteed maximum.

[The added sweep](filter.rs) requires GPIO35 to fall below the smaller of 0.8 V and 25% of the rail. Each row uses five rails, four combinations of surviving bias sections and shunts, and 128 combinations of ±1% resistances including R123, ±5% C97, ±50 nA at GPIO35 and ±33 µA at the tied line. Both nodes start at the rail. Additional 15 pF represents capacitive loading only. See [the earlier probe study](../margin/README.md) for the effect of a resistive probe on a different source.

| C97 | Worst time at 20 nF, µs | With 15 pF added, µs | Pin peak for 2 µs pulse at 3.3 V |
|---|---:|---:|---:|
| 1 nF | 59.648 | 59.916 | 0.597 V |
| 470 pF | 50.351 | 50.580 | 1.138 V |
| 430 pF | 49.718 | 49.943 | 1.220 V |
| 390 pF | 49.098 | 49.318 | 1.316 V |
| 330 pF | 48.188 | 48.402 | 1.489 V |

[The cross-check](filter.cir) uses an independent ngspice circuit for the 390 pF case with pin loading, both positive leakage currents and a combined resistor fault. Two separate circuits apply a 3.3 V, 2 µs low-impedance pulse directly at J16.1. Across 50,029 times per node the largest disagreement is below 42 µV. [All results](calc.tsv) are simulated or calculated.

The [controller source](../margin/inputs.sha256) at `elec/src/controller.ato` lines 154–155 and firmware README lines 185–189 identify two reasons for the filter. R124 limits contention and the RC network filters cable disturbances. With the old 220 kΩ transmitter the historical 190 µs estimate included its resistance. The pulse here instead forces the connector node. At nominal values the time to leave the guaranteed LOW band drops from 2.887 µs to 1.130 µs. A pin peak above 0.825 V and below 2.475 V gives no defined logic reading. No tested value meets both the 20 nF timing goal and the original rejection of this pulse.

Retain R124. If a misconfigured GPIO drives HIGH with U37 high impedance, a hard tie, one bypassed pull-up, one missing shunt and adverse leakage, the modeled U46 input reaches 0.779 V including R135. Reducing R124 to 4.7 kΩ raises this to 1.078 V. In the opposite direction, include R124, R123 and 50 nA pin leakage in the driven collision load. The normal input gives 5.941 mA. A GPIO forced LOW against U37 HIGH with the sink active gives a **6.301 mA upper bound**, exceeding the prior 6 mA screen with either capacitor. This additional fault remains open.

## U558 · Keep the schematic edit isolated

[The field trial](overlay.sh) reconstructs [the exact U531 sheet](../j16gap/trial.sha256), changes only C97 to `390pF_REVIEW_ONLY` and clears its part identity to `UNSELECTED`. KiCad must reproduce all 1,063 connections and all other BOM fields unchanged. The modified sheet exists only in scratch. The PCB and all owner sources remain untouched.

[TDK CGA3E2C0G1H391J080AA](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=CGA3E2C0G1H391J080AA) illustrates a 390 pF ±5%, C0G, 50 VDC, 0603 part. Its PA, PB and PC reflow recommendations are each 0.60–0.80 mm. The inspected U531 C97 lands are 0.90 × 0.95 mm with a 0.65 mm gap. Package naming alone cannot establish fit. Resolve the land pattern, real leakage, capacitance and transient envelope before choosing a part. A capacitor rating gives no authorization to connect a 15 V source.

Run `sh docs/rfq03/j16filter/check.sh /Users/bennet/Desktop/temper` from the integration checkout. [Hashes](results.sha256) pin the study and [separate hashes](replay.sha256) bind the temporary replay. The runner rejects five additional circuit mutations. Manufacturing and powered tests remain on hold.
