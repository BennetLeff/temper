# Blower permission on a repeated Start · U391–U394

**A refused retry reached PREHEAT in 12 of 21 transient-loss simulations. The isolated patch reduced that to zero.** These trials simulate successful self-test and positive pan readings. No test drove hardware. The actual unbound startup control remained in self-test fault. The [native detector](../panpath/README.md) has a different result from the positive pan mock. Keep J4 disconnected and manufacturing on hold.

## U391 · Reproduce stale state with real button events

The [replay](retry.c) uses the U366 input loop, the application's state machine and the U381 fake peripherals. In the button case with two earlier positive readings, the first Start produces a 5% request at tick 340. The pan mock returns present at 350 and 360. A Stop withdraws the request at 370. The UI then sees a confirmed release. In IDLE at tick 400 the prior confidence is still two. The fixture has never written the counter or timer.

A fresh press begins after tick 440. At tick 470 the blower permission check succeeds in IDLE and fails on entry to PAN_DET. The handler sets power to zero and returns before initializing detection. Permission is high on the next update. The old 5,000 ms timeout and the two earlier readings survive. A single positive at tick 480 satisfies the three-reading threshold, so the state advances to PREHEAT without a second detection request. This is a transition in the simulated application only.

## U392 · Separate the timer from accumulated confidence

With an earlier detection and zero, one or two previous positives, PREHEAT follows the refused retry by 30, 20 or 10 ms respectively. A cold start with no previous detection has a zero timer and times out instead. The [transcript](results.tsv) uses −1 for the cold control and zero for absent event ticks. The requests column counts nonzero calls over the entire scenario, including the original and any later valid restart.

| Recovery at next update | Before | With refusal patch |
|---|---:|---:|
| No previous detection, three entry paths | 0/3 | 0/3 |
| Previous detection followed by a one-poll Stop | 9/9 | 0/9 |
| Previous detection followed by a 15-poll Stop | 3/9 | 0/9 |

The numerator is entry to PREHEAT after the refused retry. The button path consumes a verified release and can retire an idle Stop. Direct profile and forced PAN_DET calls do not. A 15-poll Stop persists long enough to latch again after the first withdrawal. That pending Stop explains the six unaffected profile and forced retries. Those two entry points are API challenges. The test does not claim a live target caller.

## U393 · Finish the refusal

The [patch](deny.patch) clears the old confidence, timeout and profile when blower permission fails on entry. It uses the existing nonblocking message path to withdraw the request immediately and return to IDLE after 2,000 ms. While the message is pending, the state machine skips detection. A continuing press cannot restart. After release at 2,530 and a new press after 2,600 the test expects a fresh request. Persistent refusal, available permission, unbound startup and all three entry paths are included in the 46 cases per build.

From the integration checkout run `sh docs/rfq03/blowerretry/check.sh /Users/bennet/Desktop/temper`. The runner compiles both copies with AddressSanitizer and UndefinedBehaviorSanitizer, forces a clean rebuild after the patch, checks the handler compilation and compares all 92 results. The 10 ms cadence and one-sample permission loss are controlled inputs. The test does not establish physical timing, real blower response or a working detector.

## U394 · Keep the change in a separate image

The [INHIBITED build](../retrybuild/images.sha256) uses U366 plus only this refusal patch. Both 46-test runs pass and independent ESP32-S3 outputs match. Run `sh docs/rfq03/retrybuild/check.sh /Users/bennet/Desktop/temper` with ESP-IDF 5.3.6 active. The [combined host trial](../requestguard/README.md) adds two other experiments separately. No device was flashed and the RFQ is unchanged.
