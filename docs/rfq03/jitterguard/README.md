# Slower Hall polling and stale Start · U316–U318

**Keep both slower schedules out of the target.** The seven-tick trial recovers clean inputs during the ±2-tick collision sweep, but extends the time in which the API can admit Start after a simulated knob lift. A separate release check removes a stale Start on the [existing U300 cadence](../turnguard/README.md). Review missed taps, switch bounce, lift detection and real task timing before adoption.

These are host API results on temporary firmware copies. The selected power board remains native-21 stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected, firmware INHIBITED and manufacturing on hold.

## U316 · Widen the gaps between Hall samples

At 113 µs the modeled buttons-only work has completed but a Hall pass is still busy. Each ±2-tick window contains five possible calls. With at most five ticks between Hall polls, every such window contains a collision. The [first trial](six.patch) repeats five six-tick intervals followed by one five-tick interval. This creates a collision-free window centered three ticks into each longer gap and rotates the phase every 35 ticks. A coincident temperature transaction can still occupy that window.

The [sanitized replay](timing.c) uses the [U271 hooks and collision selection](../readphase/replay.c) with the [U277 stimulus range](../drift/README.md). One nominal API call every ten ticks takes the earliest modeled collision within the allowed jitter, or the nominal tick if none exists. The model keeps the original polling guard, GPIO period, temperature period and turn lifetime. There is no delayed read, retry or buffered Start. For each separate action, ten phases and 120 stimulus ticks from 900 through 1019 cover the temperature transaction at tick 1000.

| 113 µs, ±2 ticks | Start | Back | Turn | One-tick Stop | Last first Start, ticks |
|---|---:|---:|---:|---:|---:|
| U300 stagger | 0 | 0 | 0 | 1,200 | No hit |
| Six with rotation | 1,160 | 1,160 | 1,159 | 1,200 | 114 |
| Seven with sampled release guard | 1,200 | 1,200 | 1,200 | 1,200 | 84 |

For the six-tick trial, 14 of those Start hits and 14 Back hits first arrive after the modeled 100-tick press ends. The [full record](results.tsv) reports the late count separately. Shorter sweeps use seven stimulus ticks and ten phases. The same mechanism defeats all clean actions on every schedule at 30 µs with ±2 ticks and at 113 µs with ±3 ticks. At 479 µs and ±2 ticks the three schedules capture all 70 cases per clean action.

## U317 · Test a seven-tick interval against lift detection

The [seven-tick trial](seven.patch) with the [release guard](raw.patch) has two possible window centers per gap. The latest observed first turn and Stop occur at 73 and 14 ticks respectively at 113 µs with ±2 ticks. Each schedule rejects 300 challenged Starts across six modeled offsets. The [additional checks](guards.sh) on the seven-tick guarded copy preserve 280 U300 gestures, 17 release counts across Back, Stop and failed GPIO, the 99/100 ms age boundary, reversals and clock wrap. Paired motions are aligned to whole seven-tick intervals.

The [lift test](boundary.c) holds an unread Start and sets the field to zero immediately after a valid Hall sample. Ten frame selections and seven read delays give 70 independent cases. On U300, 37 reads admit Start before the next sample, up to four ticks after lift. On the slower version 60 do, up to six ticks. After the new Hall sample all reject Start and report Stop when checked. The release guard has no effect on this lifted-knob case. The slower version would also stretch 200 diagnostic polls to about 1.4 seconds at ideal cadence. Neither the collision sweep nor these API observations imply a heating state transition or measured deadline.

## U318 · Cancel an unconsumed press at raw release

When a raw Start has returned high but the debounced input remains low, [disarm Start](raw.patch) under the existing publication lock. A subsequent accepted press requires a fresh release and a new debounce. Apply the patch separately to U300 and to the slower control. In both versions all 70 reads one through seven ticks after release return Start without the guard and zero do with it. The next deliberate press after 28 ticks of release succeeds in all 70 runs on each version. This policy can lose short taps or bounce-affected presses. It does not resolve the existing schedule's jitter failures.

Run `sh docs/rfq03/jitterguard/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [driver](run.sh) checks both hardware identities, applies the pinned U300 stack, then compiles the host probes with AddressSanitizer and UndefinedBehaviorSanitizer. No device build or installation is part of this replay.
