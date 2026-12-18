# Start admission after knob lift · U330–U332

**The strict trial eliminates the next-tick Start after a simulated lift. It still admits Start within the same millisecond, and an early reader can miss every valid press.** Keep the experiment isolated. Do not infer physical protection, a working device schedule or permission to operate. J4 must remain disconnected. The selected power board is native-21 stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Manufacturing remains on hold.

## U330 · Require a Hall observation after debounce

On the [U326 release control](../releasebuild/README.md) a previously seated knob can still authorize a pending Start until the next Hall observation. The [trial](frame.patch) requires both raw and debounced Start to be low in the poll that checks the knob. It also requires trusted GPIO, a seated and armed gate, no push and completed publication. The reader checks that the Hall set and trusted GPIO timestamps both equal the current full boot millisecond. Every poll replaces the flag. No Start is queued, no retry is introduced, and accepting Start still consumes the confirmed release.

The [one-tick control](grace.patch) additionally allows the immediately following poll if Start stays valid and the old Hall set is at most one timestamp tick old. Both trials keep the U300 schedule and U326 release rule. In the [lift probe](boundary.c) the modeled field drops to zero immediately after a valid frame. Each of ten Hall frames is tested separately at each delay from one through seven ticks. A second experiment positions debounce completion one tick after the lift.

| API observations | U326 | One-tick control | Strict |
|---|---:|---:|---:|
| Start after lift with an unread press | 37/70 | 10/70 | 0/70 |
| Start after lift just before debounce completes | 37/70 | 0/70 | 0/70 |
| Start after raw release | 0/70 | 0/70 | 0/70 |
| Subsequent fresh Start, observed throughout recovery | 70/70 | 70/70 | 70/70 |

All versions observed Stop by the next Hall poll in the lift cases. With the task paused immediately after a valid frame the strict reader also rejects calls after 1, 2, 100 and 2³² ms. These are host API checks, independent of any state-machine transition.

## U331 · Measure the missed presses

The [schedule sweep](sweep.c) models one API call per nominal ten ticks. Fixed reads cover 120 consecutive stimulus ticks starting at 900 and all ten reader phases. A 100-tick press is never accepted after the modeled release. The subset with jitter uses 19 stimulus ticks and ten phases. At each nominal call it selects the first occupied or ineligible tick in the allowed window, otherwise the nominal tick. A same-time publication counts as busy.

| Modeled read | U326 Start | One-tick Start | Strict Start |
|---|---:|---:|---:|
| 113 µs fixed | 1,200/1,200 | 1,167/1,200 | 0/1,200 |
| 479 µs fixed | 1,200/1,200 | 1,200/1,200 | 1,173/1,200 |
| 479 µs, adverse ±1 tick | 190/190 | 0/190 | 0/190 |
| 479 µs, adverse ±2 ticks | 190/190 | 0/190 | 0/190 |

In a separate favorable experiment the simulated reader chooses the first known Hall frame within ±2 ticks. At 479 and 815 µs the strict variant accepts all 1,200 clean Starts at each offset. Latest first acceptance is 38 and 28 ticks respectively. This uses the measured mock frame sequence to pick a phase in advance. It supplies an opportunity bound only. The product does not have such a scheduler.

## U332 · Test the observation limit and crossed controls

In the [sub-tick test](subtick.c) the model changes the field immediately after a Hall pass ending at 478 µs. Without another observation the strict API still accepts all ten reads at 479 µs and all ten at 999 µs. It rejects all ten at 1,000 µs and all ten at 1,001 µs. A millisecond boundary limits timestamp age. It cannot establish when the sensor physically captured a field or detect movement between samples.

The [full results](results.tsv) include Back, turn and Stop at both primary offsets for fixed, ±1 and ±2 tick schedules. Those outcomes agree across all three versions, including the existing loss of Back and turns at 113 µs with ±2 ticks. Stop passes all 1,140 cases per version. All 300 challenged Starts per version are rejected. The [gesture and expiry replay](errors.sh) retains the 280 U300 gestures, push and lift controls, 17 release counts, turn lifetime and wrap checks. It observes a new Start at Hall tick 589 instead of tick 590 and during ticks 700–715 after fault recovery. This deliberately tests recoverability apart from the fixed-read losses above.

Run `sh docs/rfq03/liftguard/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [driver](run.sh) checks the pinned inputs, builds temporary host copies with AddressSanitizer and UndefinedBehaviorSanitizer and compares the full output. It does not flash or run hardware.
