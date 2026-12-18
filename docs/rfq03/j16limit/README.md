# Separate feedback and tied-line load limits · U565–U567

**Retain the original 10 kΩ R124 and 1 nF C97 for this comparison.** The model meets its timing targets with up to 4 nF on the feedback line and 13 nF total when tied to PERMIT, at the sampled loads below. A 2 µs disturbance can still enter the undefined logic band. Cable loading, transient rejection and actual shutdown remain unverified.

The controller is [U531](../j16gap/trial.sha256) with the hypothetical [U538 bias and floating contact](../j16bias/README.md). The original root still selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`, with 15 V on J4.1. **Keep J4 disconnected. No powered tests, manufacturing or order changes.**

## U565 · Find the timing boundaries

[The calculation](limit.rs) separates the capacitance seen at J16.1 while PERMIT is driven from the total capacitance seen after a hard bridge to J4.9 with both conductors charged and drive removed. The latter includes the feedback conductor. Keep C97, 2 pF nominal input capacitance and extra GPIO loading separate from either line value. These are lumped circuit quantities including board, wiring, fixtures and transmitter parasitics. No cable length or measured harness follows.

| Additional load at GPIO35 | Largest feedback load for 180 µs rise | Largest feedback load for 50 µs fall | Largest combined load for 50 µs discharge |
|---|---:|---:|---:|
| None | 5,306 pF | 5,484 pF | 15,224 pF |
| 15 pF | 5,284 pF | 5,364 pF | 15,084 pF |
| 15 pF with 1 MΩ | 4,980 pF | 5,686 pF | 15,379 pF |
| 100 pF | 5,158 pF | 4,642 pF | 14,276 pF |
| 100 pF with 1 MΩ | 4,857 pF | 4,993 pF | 14,578 pF |

The [twelve profiles](results.tsv) cross four pin capacitances with open, 10 MΩ and 1 MΩ extra shunts. A 1 MΩ instrument can improve discharge and hide a slow fall while causing a rise failure near 5 nF. The 20 nF tied case still exceeds 50 µs. The integer boundaries are numerical brackets under the model assumptions. Physical measurement uncertainty can exceed the 1 pF difference by a wide margin.

[The ngspice deck](boundary.cir) checks the worst corner at each uninstrumented boundary and at the most restrictive instrumented boundary for each event. All six pairs pass at the tabulated value and fail 1 pF higher. Twelve compared voltages differ by at most 0.324 µV. The tied case uses 3.6 V, one bypassed pull-up section, one missing shunt, +33 µA line and +50 nA pin. The limiting rise uses 3.0 V, five sections, 120 mV loss and a 1 TΩ bridge. The limiting fall uses 3.0 V, four sections, 39 kΩ leakage to driven PERMIT, 100 mV sink offset and 50 Ω switch resistance. Each deck uses adverse component corners.

## U566 · Apply a smaller load budget

The proposed screens reserve at least 2 µs of modeled time across the sampled profiles. No system requirement establishes how much reserve the real interface needs.

| Sampled condition | Slowest modeled crossing | Trial limit |
|---|---:|---:|
| Feedback rise at 4 nF | 156.428 µs | 180 µs |
| Feedback fall at 4 nF | 47.897 µs | 50 µs |
| Both tied wire and GPIO35 LOW at 13 nF | 47.495 µs | 50 µs |

The 2,918,400 checks include 40 feedback loads at 100 pF spacing and 65 tied loads at 200 pF spacing for each profile. The edge sweep uses 1,920 cases per feedback load. It retains both pull-up counts, three bridge resistances and the [U538 tolerances](../j16bias/bias.rs). A 3.0 V rise uses 2.4 V on PERMIT, adverse for leakage compared with 2.88 V. The 2,560 tied cases per load use all [U557 resistance and leakage corners](../j16filter/filter.rs), including ±50 nA at the pin in addition to ±33 µA on the line. Every case checks the line against 0.8 V and GPIO35 against the lower of 0.8 V and 25% of supply at 50 µs. Both sweeps use five rail points from 3.0 to 3.6 V. [Espressif's module table, p. 27](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=27) characterizes the input at 3.3 V and 25 °C. Other conditions are stress assumptions.

Run `sh docs/rfq03/j16limit/check.sh /Users/bennet/Desktop/temper` from the integration checkout. To screen a separate measured load profile, build in a temporary directory and replace these illustrative inputs with the upper bounds in pF followed by the parallel instrument resistance in MΩ or `none`.

```sh
d=$(mktemp -d)
rustc -Dwarnings --edition 2021 -O docs/rfq03/j16limit/limit.rs -o "$d/limit"
"$d/limit" --screen 4000 13000 100 1
```

The arguments are feedback, tied total, extra pin capacitance and probe resistance in that order. The reader rejects values outside 100–4,000 pF, 200–13,000 pF, 0–100 pF or less than 1 MΩ. It recomputes the three timing screens for the supplied point. Include tolerances, measurement uncertainty and both ends' parasitics. Check instrumented and uninstrumented cases separately. The sweep samples specified points and does not establish bounds for arbitrary distributed lines or all intermediate loads.

## U567 · Check the starting voltage of a disturbance

[U557](../j16filter/README.md) tested a forceful 3.3 V, 2 µs pulse starting at zero. With the original filter that reaches 0.597 V. In the [new comparison](pulse.cir) the intact sink is already on, referenced to controller ground, with the 16.2 kΩ pull-up and 1.98 kΩ sink path. The nominal GPIO starts at 0.355 V. Forcing J16.1 to the rail now crosses 0.825 V after 1.745 µs and reaches **0.887 V**. This enters the undefined band below 2.475 V. The calculation and ngspice agree within 2 µV for both starting and final levels of the biased case.

A line load limit alone cannot establish noise immunity. The pulse comes from a stiff hypothetical source and is no estimate of real interference. Keep the original filter pending a measured disturbance envelope, input thresholds over operating conditions, source qualification, output contention review and end-to-end withdrawal evidence. No shutdown function may rely on this diagnostic alone. The [runner](check.sh) verifies [input hashes](results.sha256), rejects nine invalid load records and six changed simulations, and leaves owner files unchanged.
