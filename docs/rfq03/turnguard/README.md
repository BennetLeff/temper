# Turn origin after a push · U299–U301

**A knob turn sampled on the release of a push could appear as an adjustment up to 99 ms later.** The diagnostic trial takes the first seated, unpushed angle after a push as the new origin. It clears the crossing step and any partial angle accumulated during the push. A deliberate push-and-turn gesture can lose real movement under this policy. Confirm the intended interaction before adoption.

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected, firmware INHIBITED and manufacturing on hold. This is a host API study. No device timing or state transition is implied.

## U299 · Find the command that survives cancellation

The [original cancellation trial](../earlyread/README.md) discards pending motion and suppresses new adjustments while pushed. At release the knob interpreter can still produce a step using a reference angle from before release. The [probe](release.c) changes the modeled field one tick before the release sample. Ten Hall frames in both directions give 20 cases per gesture and read delay. It checks the actual control APIs during the direction, polarity and Hall transactions and after publication.

| [Read after release](results.tsv) | U286 fixed | Cancellation plus stagger | Drop the release step only | New angle origin |
|---|---:|---:|---:|---:|
| First adjustment at release | 20/20 | 20/20 | 0/20 | 0/20 |
| First adjustment at 99 ms in a separate run | 20/20 | 20/20 | 0/20 | 0/20 |
| First adjustment at 100 ms in a separate run | 0/20 | 0/20 | 0/20 | 0/20 |
| After about 11° further motion | 20/20 | 20/20 | 20/20 | 0/20 |
| First genuine reverse step from release | 0/20 | 0/20 | 0/20 | 20/20 |

The last two rows follow the initial read in separate forward and reverse gestures. The test also repeats each sequence with the initial read delayed 20 ticks. The same cases without a push retain both original adjustments. The 100 ms step lifetime stays unchanged.

## U300 · Discard the crossing step and restart the angle

The [candidate](release.patch) applies after [U286 cancellation](../earlyread/cancel.patch) and [U270 Hall staggering](../readphase/stagger.patch). It checks the push state from before and after the same knob update. On a falling push with the knob still present, the producer copies the latest angle into the step reference and offers zero steps to publication. Invalid samples and removal retain their own unseating logic. The UI task owns both angle fields. No additional bus transactions, timer, delayed input or wait is introduced by the release change.

The [drop-only control](cases.sh) removes the reference assignment. The next small movement then triggers a command from the old angle. With the new reference a further turn past the normal 16° threshold delivers the expected adjustment. Tests include held rotation, a partial turn below one detent, motion on release, reversal and a simultaneous held Start. Each profile runs 280 cases, and every case checks a fresh Start after release.

## U301 · Recheck the release threshold and adverse schedules

The earlier U285 test turns from modeled X/Y counts (10,700, 4,300) to (11,500, 1,200) after a push. That is 15.937° from the new release reference. It previously produced a step using residual travel. The replay checks the same vector first as a rejection, then extends it to (11,500, 800), about 17.914°, and requires exactly one fresh adjustment. Both directions and both read delays are tested. The combined control still runs the original U285 recovery assertions. The guard trial replays the Stop, Back, failed GPIO, direction, polarity and lift cases plus all 17 release counts.

The [runner](run.sh) also compares the complete prior U272 timing, fault, U231 transport, queue expiry and ordered-operation results under AddressSanitizer and UndefinedBehaviorSanitizer. In particular, the [staggered timing limitations](../readphase/README.md) remain. With the modeled 113 µs read offset, ±1 tick admits all 190 clean cases per action and ±2 ticks can still defeat all of them. The higher Hall polling rate and resulting diagnostic timing require review.

Run `sh docs/rfq03/turnguard/check.sh /Users/bennet/Desktop/temper` from the integration checkout. [Combined](combined.sha256) and [final](patched.sha256) hashes apply to the temporary UI source only.
