# An earlier last rise · U622–U624

The **600/410/330/200 µs** HIGH / LOW / HIGH / LOW trial leaves 130 µs between the last acceptable rise and the decision, up from 70 µs in [U612](../phaseorder/README.md). **Both receivers accept some transmissions from the other format**, including sustained traffic. This host comparison leaves U612 unchanged. Do not mix the two formats or infer transmitter identity from timing.

Keep J4 disconnected. The original native-21 stage15b board, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`, supplies 15 V at J4.1. The proposed J16 transmitter, input thresholds, interference envelope and shutdown path remain unqualified. Manufacturing and powered tests remain on hold.

## U622 · Reserve time before admission

[U619–U621](../pulseguard/README.md) found that one disturbance could supply a missing final HIGH. Assume it starts by the latest permitted rise, lasts at most 72 µs and the working sink then restores LOW within 48 µs. Allocate 10 µs more for capture. This consumes all 130 µs. The 48 µs result has only about 1 mV margin at the tested worst corner. The [digital replay](windows.c) holds the first four edges valid and provides the last rise at 1,870 µs. A return to LOW sampled at 1,990 or 2,000 µs prevents admission. At 2,010 µs the receiver trips **after** admission. This is a timing condition only. Repeated pulses, loss of sink drive, larger voltage excursions, asynchronous sampling or additional input delay can defeat it.

The [grid search](grid.rs) keeps both 0–50 µs launch delays, a common 30 µs flight allowance and independent propagation limits of 184 µs rising and 54 µs falling. For each width or rise interval, scale by 0.99, subtract the start edge delay and round down to 10 µs. Scale by 1.01, add the end edge delay and round up for the upper bound. Require sampled widths inside 140–690 µs, disjoint rise intervals, a sampled final rise by 1,870 µs, the next physical fall after 2,009 µs and its sample by 2,350 µs. All four nominal widths vary on the 10 µs grid.

All 606 surviving schedules put the longer rise interval first. Ten maximize interval separation at 90 µs, down from 150 µs in U612. Among those ten, 600/410/330/200 places the earliest subsequent fall latest. Its maximum sampled width is 660 µs. If shorter maximum widths matter more, 570/440/330/200 gives 630 µs but sacrifices 29.7 µs of fall clearance. Only the first schedule receives the full replay.

| Event | Sample window, µs | Previous width, µs |
|---|---:|---:|
| Rise 1 | 10–320 | Idle |
| Fall 1 | 600–790 | 410–660 |
| Rise 2 | 1,000–1,340 | 350–600 |
| Fall 2 | 1,330–1,540 | 140–390 |
| Rise 3 | 1,530–1,870 | 140–390 |
| First fall after admission | 2,120–2,350 | 410–660 |

The 1,540 µs period gives a latest physical rise of 1,540 × 1.01 + 100 + 30 + 184 = 1,869.4 µs. The earliest fall is 2,140 × 0.99 = 2,118.6 µs, leaving 109.6 µs beyond the last decision tick. Its latest time is 2,140 × 1.01 + 100 + 30 + 54 = 2,345.4 µs. The first fall gate consumes the entire 30 µs common allocation. A 31 µs common delay can also push the last sampled rise to 1,880 µs. The first two rise intervals alternate between 810–1,210 and 340–720 µs.

## U623 · Test both directions of mismatch

For each profile the [receiver tests](windows.c) use 51 PERMIT and 51 qualification delays, three period scales and independently early or late propagation on six edges. The original limits are 180/50 µs with zero common delay. The stress limits are 184/54 µs plus 30 µs common. Each matched replay passes all 499,392 cases through the sixth edge. A launch exactly at zero is first observed at the next sample. HIGH already observed at zero or PERMIT arriving after 50 µs fails.

| Receiver | Transmitter | Delays | Admitted of 499,392 | Valid through next fall |
|---|---|---|---:|---:|
| U612 | U622 | Original | 144,398 | 115,544 |
| U612 | U622 | Stress | 180,974 | 139,261 |
| U622 | U612 | Original | 189,658 | 152,240 |
| U622 | U612 | Stress | 132,638 | 103,252 |

For the mismatch counts only, group equal total launch times and weight by legal splits. Each split has PERMIT by 50 µs and by the first HIGH. After those conditions, only total delay affects the sampled waveform. The counts have no probability interpretation.

At 100 µs launch, unit rate and a 20 µs delay on each second rise alone, **each receiver accepts 1,024 complete periods of the other format**. For the U622 transmitter that delay stretches the first LOW from 410 to 430 µs, just inside U612's range. The local interval tests cannot distinguish these trains. Under the same bounded delays and clock scales a span between corresponding post-startup rises 14 full periods apart would have disjoint limits, at most 21,960 µs for U622 versus at least 21,990 µs for U612. Neither receiver makes this check, and it would arrive too late for the 2 ms decision.

U479 and U593 still reject U622 under both delay profiles. U622 rejects their original profiles. The [results](results.txt) retain all timestamp, attempt, missing sample, PERMIT, constant and single-rise rejections, plus 19,900 uniform-period controls at one alignment.

## U624 · Check expiry, the circuit and simulated handoff

A fall at 2,350 µs passes. A missing fall or one tick late expires at 2,360 µs. The original delay profile alone admits a 2,320 µs deadline with expiry at 2,330 µs. That tighter gate rejects a healthy stressed case. A separate long capture verifies 65,535 phase wraps, stale evidence and one skipped tick. An exact imitation and a held HIGH after a valid rise can still pass admission. An independent advancing clock must enforce freshness.

The [runner](run.sh) applies [the new overlay](early.patch) after the U593 and U612 patches in disposable copies. It compares the encoder with the ngspice drive. Twelve configurations combine four or five pull-up sections, 39 or 47 kΩ leakage and 2, 4 or 5 nF. The 5 nF point exceeds the proposed 4 nF limit. Each trace agrees with the independent [line model](../j16bias/bias.rs) within 10 µV at 1,005 comparisons. At 101 fixed thresholds, intact and leaky paths pass and lost, open and hard-bridged channels fail. These are ordinary feedback and fault controls. They do not simulate the forcing disturbance described above.

The [simulated firmware](../runproof/README.md) repeats the nominal intact 4 nF trace sampled at 1.65 V with checked wrap through phase 460 µs. All 770 losses across 154 phases and five fault modes caused ordered latched stops without repeat start. The latest observed withdrawal was **670 µs**, compared with 690 µs in U612. Separate tests gave 670 µs for 308 sampled stuck levels and 619 µs for 3,080 one-tick transmitter losses in ideal logic. All 20 earlier handoff outcomes remain, including release during a fault in the output call. Keep an independent hardware inhibit. These host timings do not establish physical shutdown.

From the integration worktree run `sh docs/rfq03/earlyframe/check.sh "$TEMPER_ROOT"`. The [checksums](results.sha256) pin the sources and results. The runner verifies original identities, uses address and undefined-behavior sanitizers and compares the transcript.
