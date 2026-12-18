# How long the pan detection request survives Stop · U388–U390

**Keep both changes host-only.** One unreadable GPIO sample can hide a one-tick Stop. The [fault latch](guard.patch) closes that case. The extra [age check](age.patch) also covers missing polls, at the cost of cancelling on a single delayed UI tick. Neither can detect a falsely high Stop bit when all other responses look correct. Neither can act for a stalled control task.

## U388 · Check the path after Start

The [host bridge](bridge.c) reuses [U381](../handoff/README.md) with the [U366 UI](../lastread/README.md), actual state machine, handlers and unbound power service. In each build the actual unbound PWM self-test leaves startup in FAULT. A separate simulated successful self-test allows IDLE. Missing blower permission still prevents any request. The timing runs simulate a successful self-test and available blower, hold Start, and require exactly one application request of 5% at tick 340. No pan is detected. The fake binding stays INHIBITED, gate and outputs low, requested watts zero. All times refer to the application returning to zero. No power or physical timing was measured.

Each row in the [transcript](results.tsv) covers ten origins just after ticks 340 through 349. The first possible low is on the next poll. Width zero is the paired no-press control. UI skips begin at tick 341. The control task runs every ten ticks, with the selected early updates omitted and no catch-up. After acceptance the consumer runs just before or just after UI work on coincident ticks. The model advances one millisecond per tick even if a task is skipped. Each row reports how many runs returned a low GPIO bit, how many withdrew the request by tick 520, and the range of withdrawal tick minus origin tick for successful withdrawals. Both times are zero if none withdrew.

| One-tick Stop, ten origins per row | U366 withdrawals | Fault latch | Fault latch and age |
|---|---:|---:|---:|
| Normal polling | 10 | 10 | 10 |
| One failed GPIO transfer on the pulse | 0 | 10 | 10 |
| Low seen, then direction or polarity read fails | 10 | 10 | 10 |
| Low masked high with direction mismatch | 0 | 10 | 10 |
| Low masked high with polarity mismatch | 10 | 10 | 10 |
| Low masked high with clean readbacks | 0 | 0 | 0 |
| Five UI polls skipped | 5 | 5 | 10 |
| Ten UI polls skipped | 0 | 0 | 10 |
| 120 ms of control updates skipped, UI running | 10 | 10 | 10 |

Every visible low led to a withdrawal in all three builds. Normal one-tick presses took 1–10 simulated ms with the consumer after publication and 2–11 ms with it before publication. Skipping twelve control updates delayed withdrawal to 121–130 ms even though the UI saw all ten presses. U366 still caught a two-tick press with only its first read lost, after 2–11 ms. The independently delayed tasks do not model RTOS jitter, watchdog expiry, mid-transfer preemption or electrical pulse width.

## U389 · Latch a failed transaction

The original primary read latched a reported low before testing the expander configuration. An unreadable GPIO disarmed Start but left the request intact. The trial latches Stop immediately on a failed primary GPIO, direction or polarity read, or a configuration mismatch. It keeps the release debounce and all existing freshness limits. The fake SPI interface injects exactly one failure or bad register result, with separate cases that force the Stop bit high. A reported fault now also withdraws the request with no press. A silent high with valid direction and polarity is still indistinguishable from release in this model.

## U390 · Check missing observations and false alarms

The second trial adds a Stop if the last trusted poll is more than one nominal UI period old. The producer remembers the gap on recovery. The consumer checks independently while the UI is stalled. With a single missed UI poll and no Stop press, this trial withdrew in 10/10 schedules against 0/10 for each other build. One millisecond is the requested delay after work. Real scheduling can exceed it. This trial does not establish an acceptable deadline.

The no-press controls exposed another reason to distinguish a withdrawal from a sampled Stop. With nine skipped polls, the next Hall transaction is ten milliseconds after acceptance. The fake sensor advances eight conversions at 1,250 µs each. Its three-bit counter repeats. The replay asserts the stale-set error and unseated knob latch before the consumer runs. With ten skipped polls, U366 continued in all ten one-tick Stop cases. With 98 missed polls it also continued. With 99 missed polls the first new observation reaches the 100 ms knob timeout. This expiry is separate from the UI link's strictly greater than 100 ms threshold.

Across 740 pulse schedules per build the application withdrew in 580, 610 and 730 respectively. Across 190 paired no-press schedules it withdrew in 60, 110 and 170. These totals include protective cancellations on faults and repeated control conditions. They are scenario counts with no weighting by real-world frequency.

## Replay

From the integration checkout run `sh docs/rfq03/stopage/check.sh /Users/bennet/Desktop/temper`. The runner verifies the pinned native-21 stage15b board and original files, then materializes [three verified sources](variants.sha256) in temporary storage. It runs the transport suite and 930 timing schedules per source under AddressSanitizer and UndefinedBehaviorSanitizer. An independent calculation from each input schedule checks the exact withdrawal tick, including cases where none is expected. The replay compares the complete transcript and rechecks the originals. No firmware image changed. Keep J4 disconnected and manufacturing on hold.
