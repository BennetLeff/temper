# Recognizing current feedback · U478–U480

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep stage15b and R8-VIA disconnected.** J4.1 carries 15 V on stage15b. This study concerns a proposed change to both ends of the [separate U61 and R8-VIA interface](../u61path/README.md). No selection, hardware, firmware or order change follows. Manufacturing and powered tests remain on hold.

## U478 · Require evidence of activity

The [1 µs transmitter model](encoder.c) receives PERMIT, the U40 indication and a separate recent-heartbeat indication. At idle it reports U40, making a persistent HIGH visible. After PERMIT it allows 50 µs for both indicators to be true. Loss after launch, or failure to start in time, holds the line low until withdrawal. A healthy message alternates 350 µs HIGH, 200 µs LOW, 960 µs HIGH and 200 µs LOW. The rising intervals are 550 and 1,160 µs. The runner compares generated edges with the [electrical stimulus](../edgewire/link.cir).

The 51 launch delays from 0 to 50 µs pass. A late launch and an idle HIGH fail. Injecting a one-tick loss of either qualified input at each phase of one period produces 3,420 detected losses. These are ideal digital inputs. U40 propagation, independent heartbeat conditioning, power-on defaults and clock availability still need a physical design.

## U479 · Bind each window to its own request

The [observer](receiver.h) consumes 401 consecutive 10 µs observations from −2 ms through +2 ms relative to the actual RUN edge. Each needs the same nonzero attempt identifier. Idle must have both signals low. PERMIT must arrive by 50 µs and stay present. Require five transitions inside absolute windows, distinct alternating rise periods, bounded HIGH and LOW widths, and a final HIGH. The observer continues enforcing edge deadlines after admission. A separate time source must check capture freshness even if the producer stops.

The [tests](trial.c) vary all 51 launch delays, three period scales (0.99, 1 and 1.01), and 32 independent combinations of early and late edges. All 4,896 pass with rising delays of 0 or 180 µs and falling delays of 0 or 50 µs. The [five analog inputs](../edgewire/signals.tsv) use a constant initial value for the simulated idle interval and 101 fixed thresholds from 25% through 75% of 3.3 V. The intact and 47 kΩ working paths pass throughout. An inactive source held low, an open sink and a hard bridge fail throughout. This sweep does not characterize any receiver's switching behavior in its undefined band.

## U480 · Preserve the counterexamples

The [transcript](results.txt) records 401 faults each for unknown samples, a changed attempt and wrong timestamps, plus 196 PERMIT gaps. It rejects 202 constant or single-rise sequences and 19,900 constant-period sequences at one alignment. Across 342 sustained level faults the latest observed expiry was 1,040 µs after injection. If samples stop, the last observation expires in 10 µs when a separate clock still checks it.

A copy of the permitted waveform passes. A signal stuck high after the last valid rise can also look healthy at the decision. The receiver provides a diagnostic with finite latency. It cannot identify which circuit generated a matching signal. Keep the independent disable paths and verify the actual [handoff](../runproof/README.md) before considering hardware.

From the integration checkout run `sh docs/rfq03/edgeframe/check.sh /Users/bennet/Desktop/temper`.
