# Expiring queued temperature steps · U244–U246

**The trial drops a one-second-old turn in all 20 tested cases and preserves a new turn in either direction.** A fresh Hall reading alone cannot establish the age of a pending adjustment. The 100 ms command lifetime is a trial assumption borrowed from the existing sensor timeout. Confirm the intended input behavior before adoption.

The original root selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected, the diagnostic INHIBITED and manufacturing on hold.

## U244 · Age the adjustment independently

The [U237 schedule](../phasefit/README.md) can repeatedly encounter an incomplete UI poll. A turn waits because [U231](../input/README.md) withholds non-Stop inputs until publication. Continued samples keep the Hall set fresh. In the [new replay](ages.c) the most recent set is at most 5 ms old when the consumer finally reads outside the protected interval. Each case covers both initial directions and ten consumer offsets. Every first step precedes a 32-bit millisecond rollover and every final read follows it.

| Inputs | Read age from first step | U231 | Expiry trial |
|---|---:|---:|---:|
| One step | 99 ms | 20/20 delivered | 20/20 delivered |
| One step | 100 ms or 1,000 ms | 20/20 delivered at each age | 0/20 delivered at each age |
| Two same-direction steps 80 ms apart | 99 ms | Both in 20/20 | Both in 20/20 |
| Same pair | 100 ms | Both in 20/20 | Younger only in 20/20 |
| Same pair | 180 ms | Both in 20/20 | Neither in 20/20 |

[Results](results.tsv) report signed sums relative to the first direction. A sum of 40 means two steps per case and −20 means one opposite step per case. The harness asserts each case before summing. Half the schedules exercise diagnostic readout before button calls. The remainder test the button path directly.

## U245 · Expire before combining opposite turns

The [isolated patch](turn.patch) retains the signed 100-step capacity. Each step receives the full-width timestamp of its originating Hall set. At publication, expired pending steps leave first. Opposite motion then cancels the oldest live steps. Additional same-direction steps append with their own timestamp. Adjustment reads and diagnostics check ages again if the writer stalls. Time comparisons use a current clock read under the existing UI critical section. An incoming sample already 100 ms old cannot enqueue a step.

A reversal 80 ms later cancels the live step in both versions. When the reversal arrives 100 or 1,000 ms later, U231 cancels it against the stale turn in all 20 cases at each delay. The trial delivers only the new opposite step in every case. At the same delays a same-direction turn produces one adjustment instead of two. The read occurs 1 ms after that second set.

## U246 · Check regressions and cost

The [runner](check.sh) exercises 220 schedules per version under AddressSanitizer and UndefinedBehaviorSanitizer. Direct queue tests cover saturation, circular index wrap, partial expiry, late publication and a full 32-bit clock cycle without a writer. The U231 transport and mid-poll tests reproduce their earlier output on the patched copy. No Start, Stop, sample validation or heating interlock code changes.

The shared UI structure grows from 240 to 1,040 bytes on this host. At most 100 expired steps may be removed in a critical section. Verify target memory and worst-case lock duration under load. The trial can discard an intentional adjustment. It leaves [repeated phase collisions](../phasefit/README.md), missed presses and physical timing open.

Run `sh docs/rfq03/expiry/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The script applies U152, U231 and this zero-context patch in order to a private copy. It checks both the [input pins](results.sha256) and the [patched file](patched.sha256). No device was flashed.
