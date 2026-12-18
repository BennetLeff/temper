# Control reads during UI sampling · U236–U237

**A fresh Hall sample can coexist with a queued turn from about a second earlier.** The [U231 trial](../input/README.md) blocks the tested mid-poll Start admissions. A repeated scheduling collision can also hide a valid press or delay an adjustment. Keep this change in the isolated diagnostic pending timing and queue-age review.

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected, the firmware INHIBITED and manufacturing on hold.

## U236 · What a 10 ms reader can miss

In the [pinned R8 plus U47 sources](rates.sha256), `main/main.c` runs the control loop on core 1 with a 10 ms period. The button calls in `main/state_handlers.c` depend on state. The UI I/O task on core 0 requests one tick of delay at the end of each pass. At the default 1 kHz tick that request is 1 ms. The separate UI rendering task has a 50 ms period. Work, bus contention and scheduler latency can vary the actual interval.

The [host test](cadence.c) makes one button call at a time. It models an eligible consumer every 10 ms at each of ten offsets, with one completed UI pass per simulated millisecond. Each call falls inside the expander direction read after the GPIO transfer until a chosen cutoff. Subsequent calls occur after publication on their scheduled ticks. Each schedule makes exactly 103 calls. The stimulus starts at the end of tick 320, after the knob is seated and armed. Start and Back release at the end of tick 420. A single knob turn and one sampled low Stop are separate controls.

| First tick eligible for a post-publication read | U231 Start and Back, each | U231 turn |
|---|---|---|
| 320 or 385 | All ten by tick 420 | All ten by 420 |
| 421 or 425 | All ten on ticks 421–434 | All ten on ticks 421–434 |
| 430 | Five on ticks 430–434 and five missed | Five on ticks 430–434 and five later |
| 435 | All ten missed | All ten on ticks 435–444 |
| 1320 | All ten missed | All ten on ticks 1320–1329 |
| 1350, end of observation | All ten missed | All ten still unobserved |

[The results](results.tsv) show first acceptance. The release takes 15 polls to debounce. U152 alone accepts all these clean inputs by tick 420. Both variants report Stop within ten simulated ticks in every tested phase. The harness checks the button API, without running a state transition, power request or RTOS. The counts describe constructed schedules and give no likelihood of a collision.

## U237 · Distinguish queue age from sensor age

After a single turn, the producer continues supplying valid samples through tick 1319. U231 still has one queued step on all ten schedules with sustained mid-poll reads. U152 already delivered the step once. With the producer then paused, the test advances the clock to a specified age since the last successful Hall set.

| Hall set age | U231 temperature steps accepted | Stop reported on each version |
|---|---:|---:|
| 99 ms | 10/10 | 0/10 |
| 100 ms | 0/10 | 10/10 |

The freshness check can reject stale sensor data while admitting an old adjustment. Review an explicit bound on the age of a pending step before adoption. The host test imposes no new expiry policy.

A separate diagnostic moves every nth clean Back or temperature read to just after the snapshot on **the same tick**. It sweeps all ten offsets and all n choices of which read moves. It adds no calls, retries or waits. Start and Stop are excluded from this experiment. Compare [U152](back.tsv) and [U231](sample.tsv).

| U231 interval between post-publication calls | Back | Temperature step |
|---|---|---|
| 10 ms | 10/10 by 24 ms | 10/10 by 14 ms |
| 20 ms | 20/20 by 34 ms | 20/20 by 24 ms |
| 80 ms | 80/80 by 94 ms | 80/80 by 84 ms |
| 110 ms | 100/110 by 114 ms, ten missed | 110/110 by 114 ms |

These times are measured from the simulated stimulus. A regular opportunity after publication helps in this model. Real task traces must establish whether such a schedule is feasible without delaying control, changing Stop behavior or accepting a request after an intervening fault.

Run `sh docs/rfq03/phasefit/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](check.sh) verifies both hardware identities and the [input and result pins](results.sha256), reconstructs the two trial sources in private storage and compares the tables under AddressSanitizer and UndefinedBehaviorSanitizer. No source board, firmware installation or RFQ files change.
