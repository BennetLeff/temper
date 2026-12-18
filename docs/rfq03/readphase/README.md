# Hall poll staggering · U270–U272

**Keep this trial isolated.** Staggering helped with repeated Hall collisions but left a complete loss of clean input possible. Keep J4 disconnected, firmware INHIBITED and manufacturing on hold. The original root selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`.

## U270 · Advance one Hall poll in four

Apply [stagger.patch](stagger.patch) to the [U260 compact trial](../turntime/README.md). Only the UI task's Hall deadline changes. The first three poll intervals request five milliseconds each, the fourth four. The task uses elapsed unsigned time since the actual last poll and never catches up with a burst. There is no added wait, retry or saved Start. The publication guard, immediate Stop, release requirements, interlocks, freshness checks and control period stay intact.

The 19 ms cycle moves through every phase of a 10 ms reader. With one pass per tick the replay counted 183 Hall polls instead of 174 over ticks 320–1189. The nominal rate rises from 200 to about 211 Hz. A 200-poll diagnostic interval becomes 950 ms and 20 bad polls span 95 ms of poll budget. Changing U23 cadence requires reviewing the sensor, bus load, reinitialization and rendering budgets. Time-based 100 ms expiry and 200 ms seat acquisition constants remain unchanged.

## U271 · Try to collide on every read

The [host replay](replay.c) brackets publication in each private copy as in [U255](../polling/README.md). It records the SPI model's publication times, then schedules **one** API call per nominal control period. At each nominal tick it independently chooses the earliest tick within the jitter window that would collide. If none exists it keeps the nominal tick. It checks actual modeled times against that trace during the clean runs. A tie counts as a collision. No API result feeds the schedule.

At a modeled 113 µs relative read offset, sweep ten control phases and 19 stimulus times ending ticks 940–958. Start and Back last 100 ticks. A single turn and a single observed low Stop are separate runs. The window includes the slower temperature poll. The [results](results.tsv) count observed inputs separately for each action.

| Allowed jitter | U260 Start, Back, turn each | Staggered each | Latest staggered first Start or Back | Latest staggered Stop |
|---|---:|---:|---:|---:|
| Fixed | 152/190 | 190/190 | 44 ticks | 10 ticks |
| ±1 tick | 76/190 | 190/190 | 84 ticks | 11 ticks |
| ±2 ticks | 0/190 | 0/190 | No hit | 14 ticks |

The fixed-phase U260 successes took at most 24 ticks for Start and Back. Staggering can lengthen that response. At 30 µs even a buttons-only poll is still busy and both versions miss all ten clean cases per action. Every Stop pulse was observed across all 620 schedules per version. These constructed schedules give neither event probabilities nor device latency bounds. A real task can overrun, sensor conversions can split, and software, lock and bus times can shift the observed phase. Obtain actual GPIO, Hall, publication and control timestamps under load before choosing a cadence.

## U272 · Retain the adverse controls

For each version, hold an unconsumed Start and challenge the first eligible read with Back, GPIO failure, bad direction, polarity hiding Stop or ordinary Stop. Across six relative read times and ten phases, zero of 300 Starts passed at the challenge or afterward. The staggered copy also repeats the U231 transport and overlap controls, moving the ten Hall probes to actual staggered frames. U246 age tests retain the 99 and 100 ms boundary and align later motion with whole 19 ms cycles. The U259 queue comparison checks 515,000 prefix splits and 250,000 mixed operations.

Run `sh docs/rfq03/readphase/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](check.sh) verifies both baseline checks, all applied firmware hashes and the complete pinned output under AddressSanitizer and UndefinedBehaviorSanitizer. It only modifies temporary copies.
