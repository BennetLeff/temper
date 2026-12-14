# Historical s57 to R8-VIA feedback margin

**14 December 2026 · offline study only.** The root `hardware/CURRENT.tsv` selects native-21 stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. [Stage15b and R8-VIA remain incompatible](../interface/README.md). Keep them disconnected.

The calculations below concern only the following [pinned inputs](inputs.sha256). No order, connection, firmware timing change or operating release follows.

| Artifact | SHA-256 |
|---|---|
| Historical s57 order PCB | `609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19` |
| RFQ 03 R8-VIA PCB | `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` |

## Decision

**Include measurement loading in any GPIO35 timing review.** With 500 pF on the modeled cable, a 1 MΩ input with 15 pF at the pin moves the high sample into the undefined logic band. The simulated voltage at 3.135 V falls from 2.430 V to 2.047 V against a 2.351 V requirement. Even a 10 MΩ input with 15 pF leaves only 34 mV of modeled margin. The resistance boundary in this example is 5.58 MΩ. These are assumed instrument loads. A real instrument and harness need their own budget.

**Retain the 2 ms check for the offline study.** The earlier c50 estimate of 0.53 ms to high does not cover the added stresses here. At 500 pF the latest modeled high takes 0.988 ms. The output must deliver at least 2.9174 V relative to the controller's return at 3.135 V under the assumed timing and loading without an instrument. With 120 mV of total source loss, another 439 nA sink on the cable consumes all remaining high margin. These bounds are separate. Combining maximum losses would double count the available margin.

| Assumed cable capacitance | Latest high / low, ms | Spare at 2 ms, driven high / low, mV | Spare at 2 ms, charged line disconnected, mV |
|---:|---:|---:|---:|
| 100 pF | 0.747 / 0.369 | +81 / +676 | +282 |
| 500 pF | 0.988 / 0.462 | +79 / +674 | +28 |
| 1,000 pF | 1.293 / 0.579 | +69 / +661 | −251 |
| 2,000 pF | 1.907 / 0.814 | +13 / +596 | −648 |
| 3,000 pF | 2.524 / 1.048 | −84 / +490 | −901 |

A charged line disconnected at the source retains both cable and input capacitance. Its pull-down may need more than 2 ms to establish a low above roughly 549 pF. The driven high loses its margin near 2,150 pF. A negative spare means a required level is unproven. It cannot predict the digital reading inside the undefined band. The open calculation is timed from the actual opening, independent of firmware sampling and debounce.

**Do not infer a harness short from an early digital high alone.** The c50 §5 optional check (d) treats a high anywhere in the 50–406 µs window as evidence of bypass. A healthy ideal circuit reaches 1.762 V at 200 µs after the U40 edge. At 3.3 V that lies between the 0.825 V and 2.475 V specified logic levels. An actual receiver could already report high. VIH is a guaranteed high level under its specified conditions, not the earliest possible switching point.

## Model and evidence

- **Design.** The s57 BOM specifies U40 SN74LVC1G17DBVR and R146 RC1206FR-07220KL (220 kΩ). The RFQ archive specifies R124 RC0603FR-0710KL (10 kΩ), R123 RC0603FR-071ML (1 MΩ), C97 CL10C102JB8NNNC (1 nF) and U4 ESP32-S3-WROOM-1U-N8. Controller C49 puts R123 and C97 at the MCU after R124. Firmware requests no internal pull. The signal path uses the full 230 kΩ series resistance. The older controller calculation omitted R124 from the divider and treated it separately for the time constant. Nominal pin voltage is 3.3 / 1.23 = 2.683 V. The single-pole time constant is (230 kΩ in parallel with 1 MΩ) × 1 nF = 186.99 µs.
- **Published values.** [TI SCES351Y p. 6](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf) gives the 100 mV output allowance at 100 µA. [Espressif WROOM-1/1U v1.8 p. 27](https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf) gives 0.75 and 0.25 times VDD, 50 nA input current and 2 pF typical input capacitance at 3.3 V and 25 °C. [Local PDF hashes](sources.sha256) identify the versions read.
- **Assumptions.** Sweep 3.135, 3.3 and 3.465 V with ±1% on each resistor and ±5% on C97, giving 48 combinations. Apply the module values as stress assumptions across this sweep, with adverse constant input current and 2 pF at the pin. Add an illustrative 20 mV rail and return budget to 100 mV output loss. Model a step from zero to VDD − 120 mV for rise, from VDD to 120 mV for fall. The c50 study and power-stage decisions supply illustrative upstream allowances of 13.6 µs and 90.3 µs. The 2 ms firmware start wait begins at the RUN_EN edge. Any additional command-to-PERMIT delay, rail error or U40 delay consumes the budget. The model excludes hot leakage, ringing, bounce, ground transients, GPIO threshold spread outside the cited conditions and actual rail sequencing.
- **Numerical check.** [Rust](step.rs) solves the two-node RC response with cable capacitance between the two series resistors and C97 at the pin. A separate [ngspice circuit](step.cir) checks two crossings, both sampled voltages, a switched open and a loaded pin. Agreement within 10 ns and 2 µV checks the equations at those examples. The test also corrupts each measured quantity independently and requires rejection. See [results](result.txt).

Run `sh docs/rfq03/margin/check.sh /Users/bennet/Desktop/temper` from the integration checkout with Rust and ngspice. The test rechecks the original identities, configured 2 ms values and numerical output. The optional local PDF integrity check runs from the original root with `shasum -a 256 -c worktrees/rfq03-integration/docs/rfq03/margin/sources.sha256`.
