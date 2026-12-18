# Verify clock levels in ngspice · U712–U714

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks passed for all 69 inputs. **Keep J4 disconnected. Powered tests and manufacturing remain on hold.** These two timing nodes are hypothetical.

**A missing LOW can pass the 0.90 V upper limit.** At 1,010 Ω and 1,050 pF both nominal clocks admit the merged HIGH. A 0.57 V comparison catches these cases in this model.

## U712 · Compare the two timers

The [deck](level.inc) isolates the [U697 charging and bleed network](../pairvote/duration.inc). Two capacitors charge through separate resistors from an ideal 3 V rail. Each clock level closes a 10 Ω switch across the opposite node. Start in steady LOW, then use complementary clock stimuli with 0.1 ps transitions. The [checker](verify.rs) samples both voltages immediately before every change and at the end of the last level. It independently propagates the charging and draining exponentials, retaining the feed resistor during discharge.

The [table](results.tsv) crosses 990 and 1,010 Ω with 950 and 1,050 pF. Each row counts the combinations of HIGH minimum 0.24 or 0.26 V, LOW minimum 0.35 or 0.37 V and common upper threshold 0.80 or 0.90 V that accept **every** completed interval. A monotonic rise reaching the upper limit fails. The columns report only the last pair of voltages.

- Four cycles of 100/150 and 100/163 ns pass every combination. All their levels also stay below 0.55 V.
- The 50/75 ns case fails every combination. The 72/110 ns case passes both ceiling settings at 950 pF with the two lower minima. Its period is only 182 ns.
- Four cycles of 1,050/1,050 ns fail every new combination. At 1,010 Ω and 1,050 pF the peaks remain below the earlier 1.92 V threshold.

## U713 · Retain a short level as a fault

After 100/150 ns followed by 100/5 ns, a 50 ns HIGH reaches **323.9–350.7 mV** across the corners. Both minimum HIGH settings would accept that last interval. A 5 ns LOW did not allow the HIGH node to drain. The full-history test rejects the short LOW in all cases. A receiver that forgets the failed interval or cannot observe it lacks that protection.

## U714 · Delete one level

After two normal cycles, hold the original level throughout one opposite interval. Use the same tests after two 100/150 ns cycles with isolated 230 ns HIGH or 265 ns LOW probes. These shorter probes check the merged widths implied by 65 and 100 ns lower bounds. They do not assume those lower bounds pass the voltage checks individually.

| Changed level | Duration, ns | Peak, mV at 1,010 Ω and 1,050 pF | 0.90 V limit | Time to 0.57 V, ns |
|---|---:|---:|---|---:|
| A missing LOW | 350 | 864.4 | Pass | 213.02 |
| B missing LOW | 363 | 890.5 | Pass | 213.02 |
| A missing HIGH | 400 | 962.8 | Reject | 213.01 |
| B missing HIGH | 426 | 1,012.2 | Reject | 213.01 |
| Shorter HIGH probe | 230 | 608.6 | Pass | 213.02 |
| Shorter LOW probe | 265 | 686.3 | Pass | 213.01 |

At 990 Ω and 1,050 pF the 350 ns HIGH also passes 0.90 V. All four missing-level histories exceed 0.80 V at every corner. Every deletion and shorter probe crosses 0.57 V before the level ends. These are voltage crossings relative to the start of that level. Comparator and trip delays, supply variation, timing error, initialization outside steady LOW and the rest of the shutdown logic are excluded.

Run `sh docs/rfq03/levelwindow/check.sh` with Rust and ngspice 45.2. Each of 56 histories runs with 0.25 and 0.1 ns maximum time steps. Each run set checks 784 node voltages within 0.1 mV and 24 crossing times within 0.01 ns against the analytic calculation. The accepted counts must agree. The pinned table uses the finer step. Three deliberate changes to the switch resistance, discharge polarity and capacitance must fail voltage checks. These numerical tolerances apply only to this simulator comparison.
