# J16 bias and PERMIT discharge · U538–U540

**Keep J4 disconnected. Manufacturing and powered tests remain on hold.** The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. That board supplies 15 V on J4.1. This offline comparison needs a different source, receiver bias, cable and gate logic. No component or board has been changed or selected.

The proposed network passes the [modeled edge and tied-wire screens](results.tsv) with one series section shorted and one shunt missing. Its largest driven collision load is 5.937 mA against the earlier 6 mA screen. The GPIO can still take **59.619 µs** to reach 0.8 V after a charged short. Keep all disable functions independent of this observation.

## U538 · Check the split receiver and edge budgets

[The runner](check.sh) reconstructs the exact [U531 schematic](../j16gap/trial.sha256), SHA-256 `e5bb531f533380ad1670f38f4e5e01ec3adae27bfdd0815255d07f5682e7c7e9`, from the original R8-VIA sheet, split patch and field corrections. The [fresh KiCad endpoints](receiver.tsv) put J16.1 at R124, J16.2 at controller ground, J4.9 at PERMIT and J4.1 on an isolated pad. R124 is 10 kΩ to GPIO35, with 1 MΩ R123 and 1 nF C97 to ground. There is no installed pull-up or transmitter. The field correction helper also operates on a disposable original PCB. Only the regenerated sheet and netlist are used here. [U531](../j16gap/README.md) owns the layout checks.

For a future pair, retain the [U61-derived local disable path](../u61path/README.md), remove its R146 feedback connection and separately sense qualified heartbeat and U40 as in [U475](../edgewire/README.md). Assume a [floating contact](../j16return/README.md) across J16 with a 1.96 kΩ series limiter. Its control has no conductive path to either terminal. The ideal switch in [the driven deck](drive.cir) returns to controller ground through J16.2. No fourth inter-board ground is assumed.

| Proposed change | Reason |
|---|---|
| Five 3.24 kΩ sections in series from receiver supply to J16.1 | 16.20 kΩ nominal shortens rise time. One bypass leaves 12.96 kΩ to limit fault current. |
| Six separate 6.04 kΩ shunts at remote PERMIT to local return | 1.007 kΩ nominal. One open leaves 1.208 kΩ independently of the controller R103 return. |
| 1.96 kΩ in the floating output | Faster falling edge under leakage, at the expense of higher driven collision current. |

[The Rust sweep](bias.rs) reuses the U477 two-node model and all original tolerances. It tests both pull-up counts, six line loads from 100 pF to 5 nF, 1 TΩ, 47 kΩ and 39 kΩ bridges to driven PERMIT, five rails from 3.0 to 3.6 V and 64 endpoint combinations. These include ±1% resistors, ±5% C97 plus 2 pF, 0 or 50 Ω switch resistance, adverse 1 µA line and 50 nA pin leakage, 120 mV source loss, 100 mV sink offset and a falling start 50 mV above supply. The driver imposes voltage in this screen, so the parallel shunts affect its current separately. At 3.0 V an additional check forces PERMIT to 2.4 V during the rise.

All 11,520 cases cross [the GPIO 75% and 25% thresholds, p. 65](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf#page=65) within 180 and 50 µs. Slowest rise and fall are 171.958 and 48.272 µs. The unbridged 5 nF rise previously took 316.717 µs. Only 1.728 µs remains on the worst fall for delays outside the model. A 6 nF unbridged line misses rise. Bypassing two sections at 5 nF with 39 kΩ leakage misses fall.

At 3.3 V, eight ngspice pulse sets cover 2 and 5 nF, 39 and 47 kΩ and four or five surviving sections. The 8,040 comparisons differ by at most 9.380 µV. Each set passes the unchanged [U479 observer](../edgeframe/README.md) with sanitizers, including 4,896 timing cases. Across 101 fixed thresholds the intact and leaky working sources pass. Held low, open and 0.1 Ω bridged sources fail. An exact imitation can still pass.

## U539 · Discharge the tied conductors after loss of drive

Force a J16.1 to J4.9 hard tie, open the feedback sink and put the PERMIT driver in high impedance. In the worst DC case four sections remain at −1% and five shunts at +1%. Ignore R103, both gate pulls and the R124 branch. Add 33 µA to the line, including the [U493](../wireloss/README.md) allowance of 25 µA plus 1 µA per NAND and 5 µA for the buffer. At 3.6 V this gives **0.349374 V** on PERMIT and at most **0.450374 V** including 1 µA across 101 kΩ R135. The old [U476 case](../edgewire/bounds.tsv) reached 0.872031 V even before leakage.

The charged sweep restores R124, C97 and 1.01 MΩ R123. It varies both surviving counts, five rails, ±1% pull-up, shunts and R124, both C97 corners and both signs of 25 and 33 µA. All 6,400 cases through 20 nF on the tied conductors reach 0.8 V by 46.571 µs. At 20 nF with the original ±25 µA this improves 97.504 to 46.165 µs. The extra 1,280 cases at 30 nF include misses up to 68.515 µs. The 50 µs window is provisional and applies to the tied line only.

[The charged ngspice deck](decay.cir) starts at 20 nF with the pin and line fully charged. The reduced circuit agrees with the solver on both nodes within 0.003 µV at 50,026 times per supply. At 3.6 V GPIO35 only reaches 0.8 V at 59.619 µs. Even at 3.0 V this takes 52.397 µs. Neither time bounds firmware recognition.

The separate driven calculation includes all six shunts at −1%, R103, both 99 kΩ returns, 33 µA and a short to the active sink. At 3.6 V it leaves about 63 µA below the prior resistive screen. It excludes charging current and driver droop. Forcing 15 V across the limiter alone would demand up to 7.731 mA and 115.956 mW. No 15 V tolerance for any part or signal path follows.

## U540 · Limit what the Schmitt inputs establish

The loaded circuit restores R103, the two 101 Ω and 101 kΩ gate branches and R135. Each input has an illustrative 5 pF. Put the extra 8 µA directly at the receiving pins. At 3.6 V the modeled NAND inputs average 21,752 ns/V across the 2.0 to 0.8 V band. Reject the existing [SN74LVC1G00, p. 5](https://www.ti.com/lit/ds/symlink/sn74lvc1g00.pdf#page=5) against its 10 ns/V limit.

At **3.0 V only**, substitute [SN74LVC1G132, p. 6](https://www.ti.com/lit/ds/symlink/sn74lvc1g132.pdf#page=6) for both NANDs, retain U46 and add [SN74LVC1G17, p. 6](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf#page=6) before U9.2. The 2.4 and 0.4 V reference levels from [U37, p. 6](https://www.ti.com/lit/ds/symlink/sn74lvc1g08-q1.pdf#page=6) clear the driven input thresholds under these leakage assumptions. During decay both leg inputs cross 0.84 V by 32.171 µs, U46 by 36.811 µs and the new buffer crosses 0.89 V by 30.431 µs. The 3.6 V entries are 0.8 V observations only.

Qualification still needs actual thresholds across supply and temperature, output propagation and loading, bias during partial power, contact leakage and timing, return impedance, shunt independence, connector keying and measured end-to-end withdrawal through current extinction. The ideal grounds and floating contact do not prove isolation or main return continuity. Keep the [U525 mating restrictions](../j16return/README.md). No bench measurements were taken.

Run `sh docs/rfq03/j16bias/check.sh /Users/bennet/Desktop/temper` in the integration checkout. [Hashes](results.sha256) pin the inputs, decks, code and results. The runner rejects a restored legacy receiver and eight altered simulation decks.
