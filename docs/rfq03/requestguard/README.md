# Combined host replay · U404–U406

**The three changes reproduce their individual results when compiled together.** They leave the two known timing gaps intact. A Stop that has not yet been sampled cannot reject a request. A preemption after the last veto can still delay withdrawal. Keep this experiment on the host, keep J4 disconnected and retain the manufacturing hold.

## U404 · Combine the input and entry checks

The [runner](replay.sh) builds on the U366 input code in a disposable copy. The [fault latch](../stopage/guard.patch) rejects reported read failures. The [entry check](../entryage/entry.patch) consumes one grant for the physical button, requires the original Hall sample to be younger than 100 µs and rejects an intervening UI poll. The [blower refusal](../blowerretry/deny.patch) clears prior detection state and schedules a return to IDLE on loss of permission at entry. The [two source hashes](patched.sha256) must be identical across four driver builds. The one-tick Stop age experiment stays separate because it also cancels after a single missed poll without a press.

## U405 · Compare Stop and Start timing

The runner compares every line of both guarded sections against the independent transcripts. This includes both original UI transport tests.

- The [Stop replay](../stopage/results.tsv) reproduces all 930 schedules of the fault-latch version. An unreadable one-tick press cancels the recorded request in all ten tested phases. A false high with no visible fault still misses all ten.
- The [Start replay](../entryage/results.tsv) reproduces both suspension points before the application call and the suspension inside it. The two pre-call checks block a Stop seen during handoff. Both 61 and 86 ms presses register 190/190 times. The 36 ms case remains at 148/190.

## U406 · Check the state handlers and real detector

All 46 [patched retry cases](../blowerretry/results.tsv) reproduce. The button, direct profile API and forced state challenges retain the original distinction between a physical press and other entry paths. Only the physical path uses the button-age check.

The five [detector controls](../panpath/results.tsv) also match. The real unbound startup fails self-test. With simulated successful startup only the positive pan test double reaches PREHEAT. The native wrapper returns absent 501 times before timeout. These comparisons check for interactions under the existing stimuli. They do not include all possible combinations of simultaneous faults.

Run `sh docs/rfq03/requestguard/check.sh /Users/bennet/Desktop/temper` from the integration checkout. This rebuilds under AddressSanitizer and UndefinedBehaviorSanitizer. It neither flashes a device nor binds a power driver. The [U394 image](../retrybuild/images.sha256) includes only the blower-refusal change on top of U366.
