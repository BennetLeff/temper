# Two control read offsets · U277

**The later read recovered every tested clean action with both polling schedules.** Measure actual publication and read times before changing the Hall rate. No waits, retries or device scheduling changes were introduced by this experiment. The diagnostic remains INHIBITED. Keep J4 disconnected and manufacturing on hold.

[U271](../readphase/README.md) used 19 stimulus times at 113 µs. This [extension](run.sh) uses 120 consecutive stimulus times at ticks 900–1019, covering the temperature poll at tick 1000, and ten phases of the 10-tick control period. Each scheduled call independently takes the earliest available collision within its jitter window, falling back to its nominal time when the window contains none. At the same tick, reading at or before the modeled publication time counts as a collision. Start and Back last 100 ticks. A turn and a one-tick Stop are tested separately.

| Modeled read | Allowed jitter | U260 clean hits per action | U270 clean hits per action | Latest first Start or Back, U260 / U270 |
|---|---|---:|---:|---:|
| 113 µs | Fixed | 960 / 1,200 | 1,200 / 1,200 | 24 / 44 ticks |
| 113 µs | ±1 tick | 480 / 1,200 | 1,200 / 1,200 | 24 / 84 ticks |
| 113 µs | ±2 ticks | 0 / 1,200 | 0 / 1,200 | Both missed all |
| 479 µs | Fixed, ±1 or ±2 ticks, each | 1,200 / 1,200 | 1,200 / 1,200 | 34 / 34 ticks |

Clean actions are Start, Back and turn. Across both offsets and all three jitter settings, Stop registered in 7,200/7,200 schedules per version. The longest delay was 14 ticks on U270. Each version also rejected 100 challenged Starts. These counts are from constructed cases with a particular collision rule. They give no probability or device deadline guarantee.

The 479 µs offset is one microsecond beyond the modeled Hall-only publication time. Temperature work and actual software overhead can still interfere. With at most five ticks between Hall polls, every ±2 tick window contains at least one Hall poll. At the earlier offset an adversarial reader can therefore collide on every call under either schedule. A physical trace must establish the timing distribution and acceptable latency.

Run `sh docs/rfq03/drift/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The script checks the [full trace hash](trace.sha256), including each one-tick miss, and compares the [result table](summary.tsv) after a sanitized host replay.
