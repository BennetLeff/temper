# Hall samples during an armed Start · U341–U343

**Both host variants recover the existing transport test, including its read at tick 340. Neither solves early reads or the physical lift hazard.** Keep these changes isolated, the diagnostic INHIBITED and J4 disconnected. Manufacturing remains on hold. The original root selects native-21 stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`.

## U341 · Request more observations while Start is eligible

The [same-frame trial](../liftguard/README.md) rejects the unchanged transport test's Start because tick 340 has no Hall sample. The [demand trial](demand.patch) keeps that guard and asks for Hall observations at intervals of two, two and three ticks while a trusted, debounced Start is held with the gate armed and seated and the knob unpushed. The UI task alone polls the sensor. The control path neither waits nor queues a pending Start. It still needs a valid published observation when it calls. Outside demand the normal stagger resumes, using elapsed time from the most recent poll.

The [existing transport source](transport.sha256) runs unchanged on both new variants under AddressSanitizer and UndefinedBehaviorSanitizer. Both pass the tick 340 acceptance and duplicate rejection, all 105 Stop pulses, link outage, polarity recovery and OLED failure cases. The [host probe](probe.c) measures 37 Hall polls in the 86 ticks of an eligible unread press, versus 18 with the previous stagger. An eligible press can maintain this rate as long as it remains held and unconsumed. Review bus occupancy, display slots, sensor conversion phase, diagnostic interval and the effect of the additional short lock on every pass. Host shared UI state remains 352 bytes.

## U342 · Bound the observation age at the read

The [additional patch](age.patch) records the microsecond fraction of a successful Hall read. It retains both full-millisecond comparisons and requires less than 100 µs from set read completion to Start admission. The 100 µs limit is a sensitivity trial. It has no basis as a physical safety threshold. A conversion may precede the transaction. A valid result can also expire before publication on a busy task.

The [lift challenge](results.tsv) changes the field immediately after a successful simulated observation at 478 µs on tick 340. The demand-only copy admits Start at all four read offsets from 479 to 999 µs. The additional bound admits 479 and 577 µs and rejects 578 and 999 µs. Both observe Stop after the subsequent Hall poll. A movement between measurement and consumption remains unobservable until another sample.

## U343 · Measure the usable read window

For each offset the test models 19 stimulus ticks from 320 to 338 and ten fixed phases of a ten-tick consumer. A Start press lasts 100 ticks. A separate Stop lasts one tick. The host brackets the critical section, assigning a tie to the busy side, and advances the mock sub-tick clock at later reads. There are no adversarial timing, temperature or physical conversion guarantees in this short sweep.

| Read offset | Previous strict Start | Demand Start | Demand and age bound Start |
|---|---:|---:|---:|
| 113 µs | 0/190 | 0/190 | 0/190 |
| 479 or 577 µs, each | 186/190 | 190/190 | 190/190 |
| 578 or 999 µs, each | 186/190 | 190/190 | 0/190 |

At 479 µs the latest observed first Start moves from 100 ticks to 44. All 950 separate Stop cases per variant pass within ten ticks. The narrowed timing window can reject every clean press at other offsets. Measure real publication, scheduling and conversion timing before choosing a policy.

Run `sh docs/rfq03/freshstart/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](cases.sh) applies the [strict patch](../liftguard/frame.patch) to U326 in a temporary copy, then verifies the [demand](patched.sha256) and [bounded](bounded.sha256) source hashes in sequence. This suite performs no device operations.
