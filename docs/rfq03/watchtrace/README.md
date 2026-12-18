# U21 independent timeout evidence · U659–U661

**A stale expander reading cannot establish a physical reset.** The [offline evaluator](evaluate.py) checks a single timeout and the first active-low reset pulse using externally recorded edge intervals. The [example](example.json) and all new tests are synthetic. No trace from an assembled controller is available. Keep J4 disconnected and powered testing and manufacturing on hold.

## U659 · Separate the two observations

The seven [U643 software cases](../reelreview/readback.tsv) reproduce the firmware boundary. A valid cached HIGH remains fresh at age 50,000 µs and expires at 50,001 µs. Neither that change nor a fresh LOW supplies an edge time at U21.1. The [commissioning correction](../reelreview/commissioning.patch) calls for independent evidence.

Use Python 3 from the repository root to verify the replay or evaluate one event record.

```sh
sh docs/rfq03/watchtrace/check.sh
python3 -IB docs/rfq03/watchtrace/evaluate.py docs/rfq03/watchtrace/example.json
```

The command prints JSON. Only `within` returns exit code zero. It indicates timing consistency under the stated assumptions, including for the synthetic control. It cannot certify the trace origin, actual acquisition quality, source of the reset, downstream latch behavior or suitability of the system deadline.

Use the exact keys in the example. Keep one attempt per record. Unknown and duplicate keys fail. Numerical inputs use nonnegative integers.

| Field | Meaning |
|---|---|
| `source` | `synthetic` or `recorded`. Retain the raw evidence separately. |
| `pins` | The [TPS3823A pin map](https://www.ti.com/lit/ds/symlink/tps3823.pdf#page=4) identifies WDI at U21.4, RESET_N at U21.1, MR_N at U21.3 and local VDD at U21.5. A P14 channel cannot replace RESET_N. |
| `complete`, `independent_clock`, `wdi_nonfloating` | Require true only for continuous coverage without gaps or missed changes, a time base independent of the halted task and WDI held at defined levels. Floating WDI can disable timeout. These are input declarations. |
| `conditions` | Device, nominal test environment, voltage extrema and worst logic levels and slew throughout the record. Bound these conservatively including measurement error. |
| `events_ns` | A list of [name, earliest, latest] triples. Each closed interval covers one edge in nanoseconds from a common origin. Include quantization, drift, trigger, threshold and channel skew uncertainty. Successive intervals must be strictly ordered. |
| `p14` | Zero or more [age in µs, valid boolean, HIGH boolean] diagnostic snapshots. Use an empty list when no polling continues. They never set the timeout or width. |

Begin with `begin_low_reset_high` while WDI is LOW and RESET_N is HIGH. Include zero or more complete `wdi_rise`, `wdi_fall` pairs. Then require exactly `wdi_rise`, `last_wdi_fall`, `reset_fall`, `reset_rise`, `end`. Reject extra transitions including WDI during the pulse, the absence of either reset edge, a trace ending mid-pulse or any missed coverage. A missing edge does not become a measured duration.

[TI SLVS165O §7.3.4](https://www.ti.com/lit/ds/symlink/tps3823.pdf#page=15) identifies the falling trigger. The application example in §8.2.1 mentions either polarity. Selecting a final falling edge with no later change avoids ambiguity. For this single-attempt screen the initial quiet span through the first fall and all preceding fall intervals must remain below 0.9 s. A longer interval could allow a prior timeout. The initial state and prior normal operation must be established separately.

## U660 · Require one assertion time for both intervals

[TI §§6.7–6.8](https://www.ti.com/lit/ds/symlink/tps3823.pdf#page=8) give a 900–2,500 ms interval from the last falling WDI edge to reset assertion and 120–300 ms of reset under the tabulated conditions. The 1,600 ms value is nominal. For the example, the measured timeout is 2,000 ms ±200 ns and the pulse is 200 ms ±200 ns. Both are inside their limits.

Let F, A and R denote the possible times of the final feed, reset assertion and reset release. The lower duration bound subtracts the latest possible start from the earliest possible end. The upper bound subtracts the earliest start from the latest end. The same assertion time must satisfy **both** limits. In milliseconds its feasible range is the intersection of A, [F_min + 900, F_max + 2,500] and [R_min − 300, R_max − 120].

For example, take F = 0, A = [899, 901] and R = 1,019.9 ms. Each duration separately overlaps its allowed range. The timeout requires A ≥ 900 while the pulse requires A ≤ 899.9. Both cannot hold. The [tests](test.py) compare the shared-edge calculation against direct integer enumeration over 13,500 sets of intervals near the four limit combinations.

| Timing result | Interpretation |
|---|---|
| `within` | All allowed edge choices satisfy both inclusive limits. |
| `uncertain` | At least one consistent choice exists and at least one choice violates a limit. |
| `outside` | No consistent assertion time exists under the supplied interval bounds. |
| `unqualified` | The stated setup or feed history does not support this timing comparison. |
| `invalid` | Missing, unsupported or contradictory evidence prevents a usable record. |

## U661 · Reject measurements outside the model

The [recommended conditions](https://www.ti.com/lit/ds/symlink/tps3823.pdf#page=5) and [A-device threshold table](https://www.ti.com/lit/ds/symlink/tps3823.pdf#page=7) anchor these checks. The timing table assumes 25 °C, 1 MΩ and 50 pF. The three nominal fields use millidegrees Celsius, ohms and pF. Their equality is a fixture identification check only. Fixture and temperature uncertainties require independent review. The local supply envelope must stay between 3,200 and 5,500 mV for this comparison. The lower bound covers the 3.00 V maximum falling threshold plus 0.20 V. The upper bound is the device limit, with no inference about the controller's allowed rail.

Express logic bounds in thousandths of simultaneous VDD. MR_N must stay at least 700. WDI LOW and HIGH plateaus must be at most 300 and at least 700 respectively. The worst input transition must take at most 100 ns/V. Each WDI pulse must be at least 100 ns after uncertainty, including the conservative initial LOW coverage. Include edge slew in event uncertainty so that pulse checks cover guaranteed plateaus. The [regression](results.txt) rejects 13 unqualified cases and 25 invalid records. No powered test or change to the frozen design follows.
