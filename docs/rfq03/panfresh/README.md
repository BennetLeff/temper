# Fresh pan observations · U423–U425

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and manufacturing on hold. This host trial uses simulated successful startup, synthetic edge counts and the unbound power service. No pulse was generated or device flashed.

**U423 · Three matching responses can reuse an old reading.** The [U419 handler](../panreturn/README.md) sees a status and a cached impedance. The [fault fixture](feed.inc) challenges the third positive at initial detection and again in separate runs after removal. The earlier handler entered PREHEAT in all 16 challenged cases in the first three rows below. Results refer to the challenged transition only.

| Third response | Earlier handler | Trial |
|---|---:|---:|
| Duplicate sequence, older sequence, sequence gap or no completed window | 8/8 | 0/8 |
| Completion timestamp 1 µs before entry, 1 µs after return, or call duration 10,000 µs | 6/6 | 0/6 |
| Eight edges classified absent but reported present with cached matching impedance | 2/2 | 0/2 |
| Three fresh equal counts, with normal timing or 9,999 µs on the third read | 4/4 | 4/4 |
| Zero edges or refusal by the native pulse service | 0/4 | 0/4 |
| Old raw count supplied to a newly completed window | 2/2 | 2/2 |

**U424 · Check each completed window.** In the [experimental patch](producer.patch), the detector records its count, 32-bit sequence and 64-bit completion time at the end of a capture window. Reading a cached status cannot advance the sequence. The state handler requires exactly one increment modulo 2³², a strictly newer timestamp inside this call and agreement with the edge classifier. It derives impedance from that same count. The trial rejects a call that consumes one entire 10 ms simulated dispatch interval. That limit is an experiment, with no timing qualification on target.

The [driver](scenarios.inc) exercises a sequence wrap on the challenged fresh observation. Replacement also crosses the 32-bit millisecond clock wrap. Both variants use the same producer instrumentation. Only the trial consumes its metadata. The synthetic path calls the same completion function that follows the native window read. The refused case uses the real detector wrapper and unbound service with dummy handles, and asserts that no capture ID advances.

**U425 · Check withdrawal and the remaining blind spot.** An invalid observation clears confidence, reference and profile state. During initial detection the application withdraws on tick 370 and schedules IDLE. After removal it stays at zero and schedules COOLDOWN. The [transcript](results.tsv) records dispatch ticks. A zero event value means no event before the end of the case. The three builds use ASan and UBSan in separate directories. The first two run 26 cases each. The third reproduces all 45 trial rows in the [U419 transcript](../panreturn/results.tsv).

Reusing the previous raw edge count and stamping it as newly completed still passes. The check assumes one synchronous producer and consumer. It cannot establish whether the ISR saw a live signal, distinguish cookware with equal counts, or guarantee freshness across preemption after the check. The [inhibited firmware](../panpath/README.md) still has no demonstrated path to a positive detection. These trials do not qualify the C1 loop or automatic restart.

Run `sh docs/rfq03/panfresh/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](replay.sh) checks the original inputs and the isolated source patches before comparing the complete outputs.
