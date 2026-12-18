# J4 feedback under resistive leakage · U144–U146

17 December 2026 · Offline only. The root `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both baseline checks passed for all 69 inputs. **Keep stage15b and R8-VIA disconnected.** The [15 V conflict](../interface/README.md) stands.

The analysis below concerns only these [archived inputs](../margin/inputs.sha256). It excludes U61 and subsequent layout trials.

| PCB | SHA-256 |
|---|---|
| s57 order | `609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19` |
| RFQ 03 R8-VIA | `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` |

**Hold the pairing.** GPIO35 can follow PERMIT even with U40 low. Retain independent shutdown, the 2 ms check and the INHIBITED image. Require independent evidence of the U40 response and an insulation test with a justified sensitivity for the selected assembly. These examples set no production limit.

## U144 · A bridge can hide missing feedback

[U40.4](../pairing/s57.txt) feeds both driver-disable NANDs directly and J4.1 through R146 (220 kΩ). A resistive bridge between J4.9 and J4.1 adds a parallel source on the connector side. [R124, R123 and C97](../interface/controller.txt) then filter the combined signal. With U40 held low the settled NAND model asserts both DIS outputs even if the MCU reads HIGH. This is a diagnostic blind spot. It establishes neither a driver turn-on nor a physical fault.

The [Rust sweep](bridge.rs) reuses the [two-node response and 48 corners](../margin/README.md). Cable capacitances are 100, 500, 1,000 and 2,000 pF. For a bridge of resistance R, the equivalent source resistance is R in parallel with R146. PERMIT contributes R146 / (R + R146) of the source voltage. The low-feedback case starts settled with both sources at zero. PERMIT steps to VDD − 120 mV and the pin sinks 50 nA. These are assumed stresses. The ideal current sink can make the initial modeled voltage slightly negative.

- At 2 ms, 39 kΩ and 47 kΩ clear the HIGH threshold by at least 96.9 and 9.8 mV respectively across this grid. The smallest 2 nF boundary is 47.946 kΩ. A separate DC current balance agrees within 1 Ω at each corner.
- With PERMIT at VDD, U40 at 120 mV and the pin sourcing 50 nA, the largest DC boundary at the LOW threshold is 625.83 kΩ. Voltages between the two logic levels have no assigned digital outcome. The [sweep](results.txt) marks missing HIGH crossings with a dash.

## U145 · An earlier sample has limited coverage

An early HIGH could separate a very low resistance bridge from a healthy rise only if the bridge has reached VIH while every healthy response remains below VIL. The fast healthy model assumes 2 ms of prior idle, including 90.3 µs of upstream fall delay, then an immediate U40 rise to VDD. At 500 pF the modeled interval for 10 kΩ is 43.052–87.724 µs from PERMIT. For 39 kΩ and 47 kΩ this interval is empty at all four capacitances. The clock starts at the actual PERMIT edge. No software timing guarantee follows.

One example uses 3.135 V, R146 at 217.8 kΩ, R124 at 10.1 kΩ, R123 at 990 kΩ, 1,052 pF at the pin, 2 nF on the wire, zero pin current, discharged nodes and 3.015 V high sources. Healthy U40 rises after 13.6 µs. Both histories produce the same digital observations at the two times below. VIL is 0.784 V and VIH is 2.351 V.

| History | 50 µs | 2 ms |
|---|---:|---:|
| Intact, healthy | 0.129 V LOW | 2.386 V HIGH |
| 47 kΩ bridge, U40 low | 0.730 V LOW | 2.363 V HIGH |

The [ngspice deck](bridge.cir) independently checks five stressed readings with explicit resistors, including the 47 kΩ case with a 50 nA sink. Agreement is within 10 ns or 12 µV. Five independently altered readings failed. Harness capacitance, source impedance, return shifts, leakage, loading and timing on physical units remain unknown.

## U146 · Independent indications and their limits

The [host probe](probe.c) gives the computed levels to the real R8 binding and GPIO adapter with fake peripherals. Ten idle polls precede the request. With intact feedback, low U40 causes refusal. A loss at 12 ms produces the first lost indication at 42 ms, on the third low observation. With 47 kΩ, the simulated binding accepts the low-U40 request and the monitor misses all seven post-loss polls. The [results](results.txt) use zero for no lost indication. The fake supplies zero tank current and no CT crossings during loss. It excludes hardware phase feedback, so post-release observations assume PERMIT remains high.

| Candidate indication | What it can distinguish |
|---|---|
| PERMIT_RB, BUS_FAULT, bus voltage and line timing | PERMIT_RB confirms U37. [BUS_FAULT](../protection/section.txt) combines bus protection and CT overcurrent. A local heartbeat failure can leave these and line conditions unchanged. |
| CT_MON, CT_ZC and RMS | Before pad release all six host cases have a clear BUS_FAULT, 1.650 V CT_MON and zero RMS. The binding reads CT phase only with live pads and sufficient current. |
| R8 U42, U44 and U8 P00/P01 | With RUN_EN low, U42 presets HA healthy and clears the LA fault. The inverted commands have no new clock edges during the start wait. These flags therefore cannot independently prove pre-release bias. |

After release the [phase model](phase.rs) requires HIGH at HA turn-off and LOW at LA turn-off. A static sign trips CAP_FAULT by the second edge in either order. One alternating sign history per order avoids a trip over eight edges. The [512 histories](phase.txt) count logical possibilities, with no probability or propagation claim. Actual zero-current sign, timing, pulse capture and driver response remain open. Keep this detector independent. Do not use a post-release indication to justify the earlier decision.

## Replay

Run from the integration checkout with the original Mac worktrees. The first command checks the [phase pins](phase-pins.txt), order identities and five altered inputs on fresh KiCad 10.0.4 exports. The second invokes [check.sh](check.sh) against the verified disposable diagnostic sources with Rust, ngspice and host address and undefined-behavior sanitizers. The simulated active mode exists only in the test harness.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/j4hold/phase.sh "$root"
sh docs/rfq03/verify-ui.sh "$root"
```
