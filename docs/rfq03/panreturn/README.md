# Pan replacement after a simulated removal · U417–U419

The original Temper root selects native-21 stage15b via `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and manufacturing on hold.

**The earlier handler could return to PREHEAT on a single match even after the replacement timer expired.** It also accepted any match when its saved reference was zero or negative. The isolated [replacement trial](replacement.patch) requires three consecutive qualifying observations, checks the deadline before and after detection, and rejects non-finite and nonpositive values. Three observations reuse the existing initial-detection count. This is an experimental policy, with no claim of independent measurements.

## U417 · Use the classifier's actual input range

The [host driver](bridge.c) starts with [U413](../panfault/README.md) and the [U408 lock fix](../stopread/lock.patch). It simulates successful startup and one Start press, reaches PREHEAT at tick 370 and enters NO_PAN at 380. The [input stub](classify.inc) sends synthetic edge counts through the firmware's actual classifier and uses its 1000 / edges impedance scale. No timer, pulse, physical detector, C1 loop or bound power stage participates. The earlier 5.0 positive mock tested state transitions independently of this scale.

Of the 25 ordered pairs of positive edge counts from 3 to 7, only the five identical counts clear the existing strict 10% comparison. They all resume on the first match in the prior code and the third in the trial. Different pans can yield the same count. Repeated stale matching values still pass.

## U418 · Exercise the three-second boundary

The UI keeps polling while the test holds the control dispatch. The fake 32-bit millisecond clock wraps during the long waits. Times below are relative to entry into NO_PAN. The prior handler evaluates the reading before the timeout. The trial treats equality as expired and rechecks elapsed time before transition.

| Scheduled matching observations | Prior handler | Trial |
|---|---|---|
| 2,979 / 2,989 / 2,999 ms | Resumes at 2,979 ms | Resumes at 2,999 ms |
| 2,980 / 2,990 / 3,000 ms | Resumes at 2,980 ms | COOLDOWN before third read |
| First dispatch at 3,000, 3,001 or 3,010 ms | Resumes on that dispatch | COOLDOWN without a read |
| Third call starts at 2,998 ms and takes 1 / 2 / 3 ms | Already resumed on first call | Resumes at 2,999 ms only |

The time checks do not guarantee execution by a deadline after preemption. Host watchdog stubs permit a delayed dispatch. These tests establish handler ordering only.

## U419 · Compare interruptions and invalid saved values

A valid negative after two matches clears the trial count. In the sequence `ppappp`, the third consecutive match is at 60 ms. A classifier error after two matches takes the U413 withdrawal path. A zero or negative saved reference previously skipped the comparison. Both now schedule COOLDOWN, as do NaN and infinity.

Run `sh docs/rfq03/panreturn/check.sh /Users/bennet/Desktop/temper` from the integration checkout. Two independent sanitizer builds each run [45 cases](cases.sh) in separate processes and compare the [transcript](results.tsv). Patterns use `p` for a positive class, `a` for eight edges and `f` for zero edges. A zero resume time means no return during the sequence. Each case stops at the first transition, a pending message or the end of its pattern. No original firmware was edited or flashed.
