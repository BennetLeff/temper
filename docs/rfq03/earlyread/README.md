# Publication and encoder cancellation · U284–U286

**Keep Start gated until the current Hall sample is published.** An earlier snapshot accepted a waiting Start during every simulated lift and push. The separate cancellation trial drops queued adjustments after an interrupted interaction. It retains the [U260 compact queue](../turntime/README.md), 5 ms Hall cadence and 100 ms step lifetime. It still misses clean inputs under the adverse [U277 read schedules](../drift/README.md).

The original root selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The firmware remains INHIBITED. Keep J4 disconnected and manufacturing on hold.

## U284 · Reject early publication

The [host-only negative control](premature.inc) exposes the current debounced GPIO inputs after direction, polarity and GPIO validation. It disarms Start for a sampled Back or Stop and for an already observed push. It still has the previous Hall state until the sensor transaction completes.

The [probe](probe.c) leaves a confirmed Start unconsumed, injects a field change before the next Hall sample and calls the real button API during its first SPI transaction. It also reads after publication. Ten Hall ticks from 350 to 395 exercise each challenge separately. The early snapshot accepted 10 of 10 Starts on a lift and 10 of 10 on a new push. U260 and the cancellation trial each rejected all 20. All three rejected the Back, Stop, failed GPIO, direction and polarity challenges. A new press after release and recovery registered in each case.

The early model is excluded from the [firmware patch](cancel.patch). These are API outcomes. The test never requests power or drives a state transition.

## U285 · Test an unconsumed adjustment

The [comparison](results.tsv) queues one adjustment in either direction after tick 320. A single challenge occurs at one of ten Hall ticks. Separate runs read the pending step immediately after that pass or 20 ticks later. The test consumes an observed Stop on its own path. The counts below combine both directions and both delays.

| Challenge | Steps returned by U260 | Steps returned by cancellation trial |
|---|---:|---:|
| Clean control | 40/40 | 40/40 |
| Back low | 40/40 | 0/40 |
| Stop low | 40/40 | 0/40 |
| Failed GPIO | 40/40 | 0/40 |
| Knob push | 40/40 | 0/40 |
| Wrong direction, lift or inverted polarity | 0/120 | 0/120 |

The trial clears pending steps and discards the current motion when controls are invalid, the knob is pushed or absent, or Back and Stop have yet to confirm release. Its [release test](edge.c) varies a turn's arrival relative to a single Back, Stop or missed GPIO sample. For zero through fourteen trusted releases U260 delivered all 90 steps and the candidate discarded all 90. At 15 and 16 releases both delivered all 12 steps. Both delivered all 102 subsequent fresh turns. A push uses the knob’s own release hysteresis. This policy can discard deliberate turns during an interruption or a deliberate push-and-turn gesture. Review the interaction before adoption.

## U286 · Preserve the other controls

Run `sh docs/rfq03/earlyread/check.sh /Users/bennet/Desktop/temper` in the integration checkout. The [runner](check.sh) verifies the hardware identity, firmware overlays and [applied source hash](patched.sha256) in disposable copies. It replays the [original polling cases](../readphase/README.md) against the cancellation trial and compares the complete U260 schedule results, including the two-tick failure. It then reruns transport and overlap cases, lifetime checks, 515,000 expiry splits and 250,000 ordered operations with AddressSanitizer and UndefinedBehaviorSanitizer. No retry, wait or stored Start was added. Device timing and input policy remain open.
