# Start age at pan detection entry · U395–U397

**A Stop can already be latched when the application asks for 5%.** Checking the accepted button sample once more before the request blocks this case. An unread Stop and a pause after that check still defeat it. Keep the [experiment](entry.patch) on the host. The unbound service stays at zero requested watts throughout. Keep J4 disconnected and manufacturing on hold.

## U395 · Suspend the control update

The [two-thread replay](bridge.c) runs the actual U366 UI I/O loop and control handlers from the [U381 host bridge](../handoff/README.md). The original self-test control remains in FAULT. The separate timing runs simulate successful self-test and available blower permission. They retain the unbound service and simulated native-21 hardware. No test enables the gate or PWM outputs.

At tick 340 the Hall observation completes at 478 µs. Publication and the nominal button read occur at 518 µs, when the sample is 40 µs old. The control thread pauses at one of three points in the [transcript](results.tsv).

| Stage | Point in the control call | What has already happened |
|---|---|---|
| 1 | First blower query in IDLE | Button accepted |
| 2 | Blower query in PAN_DET entry | State transition started |
| 3 | Inside the 5% recorder, before it forwards the request | Application has already called the power API |

The fake clock advances explicitly. The UI thread can run through the next GPIO transaction while the control call is suspended. On U366 the request still arrives when resuming at the direction read, 534 µs after Hall, with Stop already latched. Resuming after the entire poll gives 552 µs. Both requests withdraw on the next control update at tick 350. The recorder logs application calls. No physical power was measured. Zero in a tick or age column means no corresponding event except for the deliberate zero delay inputs.

## U396 · Veto before the call

For the physical Start path, the trial stores the original Hall timestamp when the button is consumed. Starting a new poll or changing Start enablement clears that timestamp. PAN_DET entry consumes the timestamp once under the existing shared lock, checking that the sample is under 100 µs old, no poll is in progress, Start is enabled and no Stop is pending. Denial immediately returns to IDLE so the refused detection cannot advance. The control thread performs no SPI transfer and adds no semaphore wait. The profile and forced entry paths remain outside this experiment.

| Challenge at stage 1 or 2 | U366 | Trial |
|---|---|---|
| 59 µs delay after nominal button acceptance | Request | Request |
| 60 µs delay, or 59 µs before acceptance plus 1 µs after | Request | Veto |
| Advance the clock by a full 32-bit millisecond range | Request | Veto |
| Disable, or disable then enable Start | Request | Veto |
| Set the Stop latch at age 40 µs in isolation | Request | Veto |
| Resume during next GPIO, after latching Stop or after publishing Stop | Request | Veto |

The isolated latch test sets only the shared Stop flag. The two later Stop tests read the pin through the actual fake SPI transaction. The trial preserves the latch and explicitly checks that a second attempt cannot reuse the accepted timestamp.

## U397 · Recovery and limits

After a 60 µs delay causes denial, a release at tick 360 and a fresh press at 400 produce one request at 420. Across 19 press origins and ten control phases, both variants accept 148/190 presses lasting 36 ms and 190/190 each at 61 and 86 ms. Long presses take up to 44 ms. These runs assume no additional scheduling delay on the clean path.

Changing the Stop pin before a new poll leaves the shared status unchanged. Both variants issue the request at tick 340 and withdraw it at 350. Stage 3 also reproduces stale requests in both variants because the last application check has already finished. The test does not establish target scheduling, hardware timing or independent protection.

Run `sh docs/rfq03/entryage/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](check.sh) verifies the original stage15b baseline, the RFQ inputs and the parent replay, then builds both variants in a disposable copy with AddressSanitizer and UndefinedBehaviorSanitizer. The original transport tests and the complete timing transcript must reproduce exactly.
