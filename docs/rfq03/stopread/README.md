# Stop when the primary GPIO read looks released · U408–U410

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep J4 disconnected and manufacturing on hold.** All changes use disposable copies of the [U404 host trial](../requestguard/README.md). No target image or board changed.

**A second transfer catches a single false high if Stop remains pressed at that read.** Both transfers use the same expander, pin and bus. A persistent false release on that path still defeats both. The trial also exposed an unlocked write in the Start handoff, corrected separately here.

## U408 · Protect the Start timestamp

The [earlier entry patch](../entryage/entry.patch) clears the 64-bit `s_ui.entry_us` at the top of the UI pass outside the critical section. The consumer reads and writes it under `s_mux`. That leaves a potential data race. The [lock correction](lock.patch) moves the clear into the existing critical section that begins sampling, together with `s_ui.sampling = true`.

The [test](bridge.c) counts lock ownership at all five direct accesses, including the producer clear. Each of 380 schedules runs 401 UI iterations. U404 produced 152,380 accesses outside the lock, one per pass. Both corrected builds produced zero. This counts unprotected accesses, without inferring a number of collisions or torn writes. The lock correction alone reproduced every Stop result and the original guarded two-thread [handoff transcript](../entryage/results.tsv).

## U409 · Read the same pin again

The [second trial](repeat.patch) keeps the immediate latch on the first GPIO read. It issues a separate GPIO read after direction and polarity. Either low requests Stop. A reported error on either transfer requests Stop and invalidates the poll. The second read only adds a Stop veto. It grants no other button and gives no extra debounce credit. A second-only low persisted through 14 released polls and cleared on the 15th.

The [transcript](results.tsv) compares U404, the lock correction and the corrected version with repeated sampling. Each case starts at ten phases after the accepted Start and has ten matching no-press controls. The app requests 5% at tick 340 after simulated startup. The unbound service stays inhibited with zero requested watts. Real unbound startup and the missing-blower control issue no request.

| Challenge | Withdrawals with one read | With two reads | Two reads, no press |
|---|---:|---:|---:|
| First read falsely high, one-tick press | 0/10 | 10/10 | 0/10 |
| First read always high for 40 ticks, 20-tick press | 0/10 | 10/10 | 0/10 |
| Both reads always high for 40 ticks, 20-tick press | 0/10 | 0/10 | 0/10 |
| Second read reports failure | 10/10 | 10/10 | 10/10 |
| Second read falsely low | 10/10 | 10/10 | 10/10 |

The single-read control has no second transaction. It withdrew in zero of the no-press controls for the two new fault locations. An erroneous low and a reported failure already caused withdrawal on the first read. The extra read adds another chance for that behavior. No occurrence rates or physical timing follow from these counts.

## U410 · Check the remaining timing gaps

The SPI model samples at transfer completion, 7 and 37 µs into the poll. A low spanning 20–60 µs is seen in 10/10 dual-read schedules and 0/10 single-read schedules. A 100 µs delay on the second read loses all ten. A low spanning 12–24 µs falls between both. A reported error on the delayed transfer still triggers withdrawal even without a press. The model advances one millisecond per UI tick, with the consumer after the UI every tenth tick. Delay columns count tick boundaries from just before the scheduled poll. Zero indicates no withdrawal by tick 400.

A separate uninstrumented handoff build adds 10 modeled µs before Hall sampling. Hall and publication move to 488 and 528 µs. The sample remains 40 µs old at nominal acceptance. The [runner](replay.sh) compares the full earlier transcript with exactly two expected changes. When the consumer resumes inside the request on the next GPIO or direction transaction, the recorded ages fall from 524 and 534 µs to 514 and 524 µs. Acceptance counts and withdrawals match. These schedules leave the existing preemption and unread-Stop limitations open.

From the integration checkout run `sh docs/rfq03/stopread/check.sh /Users/bennet/Desktop/temper`. The runner verifies the baseline and RFQ inputs, builds each driver in a clean directory with AddressSanitizer and UndefinedBehaviorSanitizer, and compares all 1,140 schedules plus the transport and handoff controls.
