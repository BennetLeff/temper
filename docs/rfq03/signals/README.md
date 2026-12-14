# RFQ 03 • Pan probe and fault input

**Scope.** The root `hardware/CURRENT.tsv` selects native-21 stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Its 69 inputs passed the separate identity check. This study concerns only the low-voltage R8-VIA controller `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` in the RFQ 03 study, archive `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c`. No s57 or stage15b behavior is inferred.

**Decision, December 13, 2026.** Retain the quoted R47 for feasibility. Add an independent resistance comparison to J3 fixture review. Keep powered tests and procurement on hold. No change to copper, order, runtime thresholds, diagnostic permissions or firmware.

## A clear P11 can accompany an incorrect temperature

The prior R8 log check requires P11 clear and a fresh, self-consistent pan conversion. It cannot tell whether the voltage actually represents the probe. [Calculated examples](results.tsv) use a nominal 25 °C Pt100 and unity gain with the real C loading correction.

| Modeled connection | Indicated °C | Ideal P11 |
|---|---:|---|
| Intact | 24.93 | Clear |
| SENSE+ contact open, 150 kΩ path from board SENSE+ to ground | 56.88 | Clear |
| 7 kΩ across the element | 20.57 | Clear |
| 0.05 Ω bridge at J3 pins 1 and 2 | 27.23 | Clear |
| 0.05 Ω bridge at J3 pins 3 and 4 | 27.33 | Clear |

Each of the four single opens asserted P11 in the nominal DC model at 25 and 250 °C. All added faults above are **hypothetical**. The leakage resistor is an injected fault, with no assertion about TVS leakage or its likelihood. These calculations assume healthy rails and ideal logic. They do not predict MAX31865 diagnostic flags, recovery, or sensor response time. An open force path can move the bias load outside its specified range.

[The added history check](history.rs) reuses the preceding R8 checker, including the seven J1/J2 steps, J3 sample freshness, P11, calibration and actual C conversion. All 321 previous negative tests still failed as expected. Each of the four erroneous codes above was inserted into each of seven otherwise valid snapshots with synthetic clear flags. All 28 passed the earlier consistency test. **All 28 failed** the additional comparison against independent probe resistance using an illustrative 0.5 Ω discrepancy budget. This test does not imply the real converter would return clear flags.

One reference point remains ambiguous. A constructed 131,442 Ω leakage path with an open SENSE+ contact produced the identical 25 °C code 8366. In a second calculation with a 100 Ω element, that same fault indicated 19.69 °C instead of −0.06 °C. The independent check rejected the second synthetic history. Require another independently characterized point before relying on this method for a contact-fault challenge. Physical fixture review must address lead mapping, repeatability, temperature stability, settling and converter fault flags.

## Evidence replay and use

From this directory in the isolated worktree, use the original Temper root with sibling ctrl-c51, ps-unified and fw-unified. The extended replay needs the existing pilot-r8 host environment. The default needs KiCad 10.0.4 pcbnew, Rust, a host C compiler, ngspice and unzip. The headless KiCad build may print a wxApp warning. The replay verifies the extracted rows and the archive hashes.

```sh
root=/Users/bennet/Desktop/temper
sh check.sh "$root" --history-tests
sh check.sh "$root" synthetic.csv
```

The [example CSV](synthetic.csv) is synthetic. For future saved evidence, use a single record of all six terminal-pair resistances on the disconnected probe, in ohms, indexed from the board drawing. Verify mating orientation separately. J3 pins 1–4 are FORCE+, SENSE+, SENSE−, FORCE−. Enter the worst absolute per-pair error including fixture and contacts. Set the independent element band using a traceable reference at the stabilized fixture temperature. Keep instrument identity, probe serial, exact image hash and reference evidence with the capture. The checker cannot attest that these refer to the same physical assembly.

```sh
sh check.sh "$root" probe.csv
sh check.sh "$root" probe.csv seven-snapshots.log "$reviewed_limit_ohm"
```

[The passive check](fixture.rs) solves four conductor resistances and the element from all six readings. The opposite-pair sums must agree within four measurement uncertainties. A conductor estimate carries 1.5 times the single-reading error and the element estimate twice that error, using absolute coefficient sums. The entire estimate interval must fit 1.62–1.98 Ω per conductor, the C38 screening assumption for this harness, and the supplied element interval. A different cable requires separate limits. Wires swapped on the same end can be indistinguishable. After the original history passes, each logged resistance must agree with the disconnected estimate within the reviewed budget, counting twice the pair uncertainty plus 0.00055 Ω for printed values. Establish that budget independently, allowing for gain, probe drift, self-heating and measurement error. There is no default for real captures.

## Adversarial replay, December 13

The first passive screen at `412d1e65b` accepted a 0.05 Ω element and a 1 MΩ element when the caller also supplied an incorrect band around each. It rounded a just-too-small upper bound up to 109.75 Ω. The history parser also accepted seven edits the firmware cannot print, including a nonunity gain with an eighth decimal that rounded to unity in a float.

- The entire external band now has to lie strictly inside the pinned R8 short and open thresholds from `config.h`. Use positive plain decimals with one to nine integer digits and up to nine fractional digits for CSV values and the discrepancy budget. No exponent, sign or padding. Keep the probe ID unquoted. The reserved ID SYNTHETIC is case insensitive.
- The checker uses integer nano-ohms with quarter units for the inverse. The resolution is a file-format limit. Instrument uncertainty still controls the comparison. The history screen enforces the pan record's printed precision and rejects a budget that covers even the farthest end of the converter range plus the uncertainty and print allowances. The reviewer still owns the actual budget.
- Local tests exercise all 729 combinations of −0.01, 0 and +0.01 Ω errors on six readings, exact boundaries and excursions of 0.000000001 Ω. They reject the 7 kΩ shunt with the example band. Of 24 terminal permutations, 16 fail. Eight preserve the two end pairs and cannot be distinguished on resistance alone.

**A bridge can resemble a valid probe.** In the synthetic example, two 1.8 Ω conductors with a 50.4 Ω bridge at their connector give 3.36 Ω between those pins. All six readings exactly match a different, intact network with two 1.68 Ω conductors and a 109.79 Ω element in place of 109.73 Ω. Both fit the assumed limits. The test records that ambiguity explicitly. Verify lead identity and insulation independently before crediting the harness. A saved file cannot establish those facts.

## Model and bounds

[KiCad pad map](pins.tsv) covers 57 references including J3, the input network, comparators and fault readback. The archived 343-part job has one deliberate override among those 57. R47 uses Vishay TNPW060361K9BEEA, C1870282, in place of RT0603BRD0761K9L in the PCB. Both are 61.9 kΩ. R47/R48 return to SENSE−. R49/R50 return to ground. R76/R77 sense BIAS relative to SENSE−. U31 and U32 feed U33, U35 and the pulled-up line into U9.13. U9.7 goes to U8.14 (P11). U10 feeds the separate U41 path. Matching assignments cannot establish manufactured continuity or calibration.

[The Rust solve](pan.rs) includes the 499 kΩ pull-ups, both SENSE− loads, four leads and switch resistance. The ADC and comparator inputs are ideal at DC. A separate [ngspice circuit](oracle.cir) retains the filter resistors and R51 explicitly. Eight node voltages agreed within 10 nV for each nominal 25 °C and 150 kΩ stress solve. This is numerical agreement only. The results file indexes the four pins from zero. Positive margins mean W above the low threshold, W below the high threshold, and W below U10's threshold, respectively.

| Ideal Pt100 | Minimum U31 | Minimum U32 | Minimum U10 headroom |
|---|---:|---:|---:|
| 0 °C | 179.49 mV | 318.76 mV | 260.75 mV |
| 25 °C | 206.86 mV | 290.99 mV | 233.57 mV |
| 250 °C | 409.62 mV | 85.35 mV | 32.28 mV |

Each temperature uses all 65,536 independent endpoint combinations of 16 inputs. For a fixed set of other branches, varying one conductance changes the grounded linear circuit by a rank-one update. Each voltage difference is therefore a ratio of affine functions of that conductance with positive denominator. It is monotone or constant. Each source voltage enters linearly. This justifies endpoint extrema for the stated ideal DC model. The table subtracts 7.75 mV per comparison, consisting of the project C38 5.75 mV comparator stress and an added 2 mV input-loading allowance. Neither is a measured limit. The 10,000 seeded uniform draws per temperature test the interior and illustrate sensitivity without estimating yield. At 250 °C switch resistance moved U32 headroom by 42.49 mV across the sweep, the largest single influence on that margin.

The C38 lead and switch scenarios use 1.8 Ω ±10% and 0.5–20 Ω, respectively. The switch value is an assumption. R39 uses ±0.18%, R40/R41 ±2%, and the three precision dividers ±0.30% as independent stresses. These include illustrative drift. See the controller DECISIONS C38/C52 and RFQ 03 quote-jlc resistor notes. [MAX31865 p. 3](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX31865.pdf#page=3) supplies the 1.95–2.06 V BIAS range. [REF2025](https://www.ti.com/lit/ds/symlink/ref20.pdf) supplies the nominal 1.25 V half reference, swept ±0.2%. [TLV3201 §§6.5–6.8](https://www.ti.com/lit/ds/symlink/tlv3201.pdf#page=5) gives comparator test conditions. The calculation omits routed copper resistance, active device dynamics, supply transients, input protection leakage in normal use, Pt100 tolerance, converter noise and thermal coupling. No conclusion about shutdown performance follows.
