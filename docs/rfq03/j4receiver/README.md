# Single-cable J4 feedback at the original R8-VIA controller

**Keep the boards disconnected.** This calculation assumes that a revised power board has removed the stage15b 15 V export and can drive J4.1 from a supervised 3.3 V push-pull output through two 10 kΩ resistors. The [actual interface](../interface/README.md) remains incompatible. The proposed line can reproduce a healthy reading even with the feedback source disconnected. Independent shutdown is still necessary.

## What reaches GPIO35

[Original endpoints](../interface/endpoints.tsv) place R124 (10 kΩ) between J4.1 and U4.28. R123 (1 MΩ) and C97 (1 nF) connect the GPIO to ground. [The firmware](../../../firmware/config.yaml) checks for HIGH at startup after 2 ms and judges idle LOW after at least 2 ms. The model starts its clock at the **output** step. Any delay before that step consumes the same budget. Neither deadline establishes response to an in-service fault.

Each unbridged row uses 640 combinations. Rails of 3.0, 3.135, 3.3, 3.465 and 3.6 V feed both boards, with a common ideal ground. Cable loads are 100 and 500 pF and 1, 2, 3, 5, 10 and 20 nF. Vary the total source resistance, R124 and R123 by ±1% and C97 by ±5%, with 2 pF added at the pin. The [two-node response](../margin/step.rs) begins settled at zero drive for a rise or full supply for a fall. Constant adverse leakage of 1 µA on the line and 50 nA at the pin applies throughout each edge. The rising initial condition can therefore be slightly negative. Compare against 75% and 25% of the controller rail. [Espressif WROOM-1/1U p. 27](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=27) gives these DC levels at 3.3 V and 25 °C. Other conditions are sensitivity tests.

| HIGH loss / LOW offset at output | HIGH at 2 ms | Latest passing rise | Latest fall | Worst HIGH margin at 2 ms |
|---|---:|---:|---:|---:|
| 150 / 100 mV | 640/640 | 728.000 µs | 633.397 µs | 470.902 mV |
| 300 / 100 mV | 640/640 | 850.877 µs | 633.397 µs | 326.588 mV |
| 600 / 400 mV | 640/640 | 1,552.196 µs | 845.625 µs | 37.959 mV |
| 700 / 100 mV | 384/640 | 1,906.279 µs | 633.397 µs | −58.250 mV |

For [SN74LVC1G08 SCES217AA pp. 5–6](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf#page=6), the 150/100 mV allowances apply at 100 µA over the wider temperature range. Charging an initially empty wire can demand up to about 182 µA at 3.6 V. At 3 V, the 16 mA table row gives 2.4 V HIGH and 0.4 V LOW. Applying the same 600/400 mV offsets across the grid leaves just 447.804 µs for all other startup delays in the worst sample. These fixed voltages are conditional screens. They exclude source slew, driver propagation, return shifts, separate supply sequencing, component temperature drift and actual cable behavior. The AND gate also requires input edges within 10 ns/V at 3.3 V ±0.3 V.

## Faults the level check misses

- Removing the driver after sustained HIGH leaves R123 to discharge the line and C97. With 50 nA flowing into the pin and no wire leakage, all 80 corners at 100 pF reach LOW within 2 ms. At 500 pF all 80 are undefined. At 10 nF all 80 remain HIGH.
- With the source open, a 47 kΩ bridge to driven PERMIT can imitate both levels in **320/320** cases. PERMIT steps between 100 mV and the rail less 120 mV. Each edge starts settled with adverse leakage. Source resistance drops out of this sweep. In a 3 V, 5 nF example the disconnected GPIO reaches 2.677 V. This is a two-fault counterexample, with no estimate of occurrence probability.
- With both drivers connected, force PERMIT and feedback in opposite directions. The 47 kΩ and 1 kΩ bridges prevent both expected crossings throughout this stress grid. Midband has no assigned logic value. A zero time in the [transcript](results.txt) indicates no passing edge when the pass count is zero.

## High-impedance PERMIT with a hard feedback short

Assume the AND output is stuck at 3.6 V. The controller releases PERMIT and the proposed 2.2 kΩ pull-down at the U59 input remains. Ignore R103 and R124 for the DC upper screen and inject [33 µA](../j16bias/README.md) as a stress assumption. With the pull-down at +1% and remaining source sections at −1%, the tied line settles to 0.429164 V with both sections or 0.719776 V with one bypassed. The 0.8 V comparison is provisional. The pull-down alone adds up to 1.653 mA to a driven HIGH.

If the pull-down opens, restore nominal R103 (10 kΩ), R124 and R123, with no injected leakage and both sections intact. The line reaches **1.192131 V**, or 3.530097 V with the PERMIT wire open upstream of the short. Neither case credits R6 or R14 because the proposed gate logic separates these paths from J4.9.

At **3.0 V only**, [SN74LVC1G17 SCES351Y p. 6](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf#page=6) lists 0.89 V minimum falling threshold. With both nodes initially charged, R103 absent, 33 µA on the tied line and 50 nA injected at the GPIO, the intact shunt takes up to 68.082 µs to reach this threshold at 20 nF, or 82.127 µs with a bypassed source section. No propagation or gate shutdown delay is included.

## Replay

Run `sh docs/rfq03/j4receiver/check.sh` from the integration root. Append the original Temper checkout path to verify the [source files](../interface/inputs.sha256), local datasheet hashes and firmware binding. The [Rust check](check.rs) compares against an [independent ngspice deck](check.cir) at three crossings and four sampled voltages, then rejects each corrupted measurement separately. These checks cover receiver assumptions only. They do not establish the proposed circuit's presence, its supervision, hardware timing or fitness for production.
