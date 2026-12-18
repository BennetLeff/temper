# Waiting for an in-progress Hall read · U346–U348

**The early reader recovers 190/190 Starts in the host model, but a late Stop, Back, release or lift can still coincide with admission.** Keep this isolated. The control task can now pause during an idle Start. The deadline, pulse detection and device timing require independent review. Keep the firmware INHIBITED, J4 disconnected and manufacturing on hold. The selected power board remains native-21 stage15b with PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`.

## U346 · Wait only for an eligible Hall transaction

The [pinned sources](../phasefit/rates.sha256) run the control loop on core 1 at a nominal 10 ms interval. The idle handler checks Start before the target and blower checks. The separate UI I/O task on core 0 samples GPIO, then Hall when due, then publishes. A 113 µs Start call can repeatedly precede the 478 µs modeled publication. The [U345 variant](../freshstart/README.md) rejects all such calls in this sweep.

The [diagnostic patch](wake.patch) adds a static binary semaphore. A single Start reader can wait while a trusted, armed, debounced press has a demanded Hall transaction underway. The reader releases the critical section first. The UI task publishes under the lock then signals outside it. The reader requires the same transaction generation, a completed publication and the existing admission checks, including a valid set observed less than 100 µs ago. A timeout fails closed. There is no deferred Start command or extra state-machine update.

Only the idle Start path can request the one-tick wait. The timeout is specified in RTOS ticks. Scheduling delay can extend elapsed time. The control loop also owns RTD, watchdog and power services. Check their deadlines even though a Stop call never uses this wait.

## U347 · Compare read offsets

The [sanitized host replay](cases.sh) first reproduces the U345 parent. It then runs the unchanged transport test on the patched copy. That fixture lacks a binary semaphore, so its build excludes the wait. The separate [two-thread probe](probe.c) explicitly enables the same wait branch as the ESP32 build. A condition variable scripts each handoff between the actual UI loop and the button call. The fake bus supplies the clock. The probe sets the reader's offset during a Hall transfer or brackets publication on other passes. These are specified interleavings, not measured scheduler latencies.

Each offset covers 19 stimulus ticks and ten phases of the nominal 10 ms reader. The modeled press lasts 100 ticks. Each separate Stop pulse lasts one tick.

| Reader offset | U345 Start | One-tick wait Start | Stop with wait code enabled |
|---|---:|---:|---:|
| 113 µs | 0/190 | 190/190 | 190/190 |
| 479 and 577 µs, each | 190/190 | 190/190 | 190/190 |
| 578 and 999 µs, each | 0/190 | 0/190 | 190/190 |

At 113 µs a 1 or 99 µs dispatch delay after publication captures all tested Starts within 44 ticks. A 100 µs delay misses all. The successful 99 µs case pauses the modeled reader for 464 µs. Across all five offsets, 950/950 Stop pulses were seen within ten ticks and no Stop reader waited.

## U348 · Retain the counterexamples

The [results](results.tsv) include 703 forced timeouts and 703 premature signals across 190 presses each. Neither admitted Start. A reader delayed until a newer eligible Hall publication also rejected the mismatched generation. Disabling Start, advancing the clock by one or 2³² ms, failed inputs, failed Hall reads and an observed lift all rejected the challenged press.

Stop, Back and release asserted **before** the GPIO read each prevented Start. Changing the modeled pins **after** that read, during the Hall transaction, admitted Start once in each of three cases. The late Stop was visible at the next UI poll. A lift immediately after the successful Hall observation also admitted Start. Rechecking trusted controls after Hall would need a separate bus and timing evaluation. A single digital sample leaves a finite interval before consumption. No host result here establishes a physical interlock or a power transition.

Run `sh docs/rfq03/startwindow/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The experiment uses disposable firmware copies and both AddressSanitizer and UndefinedBehaviorSanitizer.
