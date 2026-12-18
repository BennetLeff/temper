# Long first pulse pair · U609–U612

**580 / 490 / 330 / 200 µs** for HIGH / LOW / HIGH / LOW gives a 1,600 µs period. In this offline comparison the earliest next fall moves from 0.7 to **149.2 µs after the last decision tick**. A missing fall still expires by 2,400 µs from the command. The two allowed rise intervals are now separated by 150 µs, down from 190 µs. The [previous format](../framespan/README.md) and this candidate require different matched transmitters and receivers.

Keep J4 disconnected. The original native-21 stage15b board, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`, supplies 15 V on J4.1. The proposed J16 transmitter, independent veto and physical timing remain unqualified. Manufacturing and powered tests remain on hold.

## U609 · Search both pulse pairs

Retain separate 0–50 µs delays for PERMIT arrival and transmitter qualification. The [original electrical screens](../j16limit/README.md) allow 180 µs for a rise and 50 µs for a fall. For a stress case, increase each maximum by 4 µs and add 30 µs common to all edges after launch. The latter cancels from widths. This extra delay is an allocation for comparison. Neither qualification deadline changes.

The [grid search](grid.rs) allows every positive multiple of 10 µs through 690 µs in all four positions. For each duration, multiply by 0.99 and subtract the maximum delay of the starting edge, rounding down to a sample tick. Multiply by 1.01 and add the maximum delay of the ending edge, rounding up. Require each sampled width inside 140–690 µs and disjoint rise intervals. Require the last sampled rise by 1,980 µs, the next physical fall strictly after 2,009 µs and its sample by 2,390 µs. The last limit keeps held-HIGH expiry at the earlier format's 2,400 µs ceiling.

Of the passing schedules, 2,487 put the longer rise interval first and 88 put it second. The largest separation between sampled rise intervals is 150 µs. Two schedules tie for that separation. The selected one lowers the worst sampled width from 690 µs for 570/500/330/200 to 680 µs. Allowing a fall as late as 2,470 µs recovers 190 µs separation but extends the held-HIGH exposure. Raising both propagation bounds another microsecond while retaining the 2,390 µs deadline cuts the best separation to 140 µs.

A 400/200 µs first pair could shorten the wait for the next fall. With the stated delays, the period cannot exceed 1,640 µs on this grid. The first rise interval can reach 790 µs and the second interval's lower bound is at most 840 µs. The gap is at most 50 µs. For example, 400/200/580/460 and U593 at 100 µs launch, unit scale and zero propagation fit each other's admission gates. Their first five edges occur at 100/500/700/1280/1740 and 100/450/650/1280/1780 µs respectively. That choice would lose the earlier-format rejection.

## U610 · Check six edges

The stressed latest rise is 1,600 × 1.01 + 100 + 30 + 184 = 1,930 µs. The earliest next fall is 2,180 × 0.99 = 2,158.2 µs. Its latest time is 2,180 × 1.01 + 100 + 30 + 54 = 2,385.8 µs. The [observer overlay](phase.patch) checks the first five edges for admission and the sixth during continued operation.

| Edge | Absolute sample window, µs | Preceding width, µs |
|---|---:|---:|
| First rise | 10–320 | Idle |
| First fall | 580–770 | 390–640 |
| Second rise | 1,060–1,400 | 430–680 |
| Second fall | 1,390–1,600 | 140–390 |
| Third rise | 1,590–1,930 | 140–390 |
| First fall after admission | 2,160–2,390 | 390–640 |

Successive rise intervals must alternate between 870–1,270 and 340–720 µs. The [host replay](windows.c) varies both launch delays in 1 µs steps, applies one of three offset scales (0.99, 1, 1.01) and independently selects zero or maximum delay on each of six edges. Both 499,392-case profiles pass through the sixth edge. A physical first edge at zero is represented at the next tick. An observed HIGH at zero and a PERMIT delayed to 51 µs are separately rejected.

The 50 µs between the stressed fifth sample and the 1,980 µs design target is **not spare time in the programmed gate**. The fixed fifth gate ends at 1,930 µs. A 31 µs common delay already fails a tested corner. U479 and U593 reject the replacement at both profiles. The replacement rejects both earlier formats at their original delay bounds. The [transcript](results.txt) also preserves the attempt, timestamp, missing-sample, PERMIT, constant-level, single-rise and uniform-period rejection checks. Uniform periods are exercised at one alignment.

## U611 · Replay the modeled feedback and firmware

The [runner](run.sh) compares the generated drive against the ngspice stimulus. Twelve combinations cover four or five pull-up sections, 39 or 47 kΩ leakage and 2, 4 or 5 nF. The last load exceeds the proposed 4 nF screen. Every 1,005-point comparison against the independent [line calculation](../j16bias/bias.rs) stays below 10 µV residual. At 101 fixed thresholds from 25% through 75% of 3.3 V, intact and leaky paths always pass. Lost, open and hard-bridged paths always fail. These thresholds do not characterize GPIO switching.

The [simulated R8 handoff](../runproof/README.md) repeats the intact five-section 4 nF trace at 1.65 V, using the captured second period through phase 400 µs and checking every replay index. All 800 injections across 160 phases and five fault modes produced ordered latched stops without repeat start. The latest observed withdrawal was **690 µs**, compared with 700 µs in U594. Separate digital runs gave 690 µs over 320 sampled level faults and 699 µs over 3,200 one-tick transmitter losses. The latter uses ideal logic without analog propagation. All 20 prior handoff outcomes persist, including output release when the fault arrives during the call.

## U612 · Bound the held-HIGH case

The first fall after admission must be present by 2,390 µs. A fall exactly on that tick passes the tested corner. A missing fall or one tick late fails at 2,400 µs. With only the original delay bounds, the latest physical fall is 2,351.8 µs. A 2,360 µs gate passes all 499,392 original cases and expires at 2,370 µs. That tighter variant rejects a healthy stressed case. After this one absolute check the observer cycles through four phases. A long replay verifies 65,535 wraps and rejects stale capture and a skipped tick.

An exact imitation and a HIGH held after the last accepted rise can still pass admission. The 2,400 µs limit allows up to 400 µs after the first admission tick for that held level to be noticed. Freshness still needs an independent advancing clock. Verify source qualification, capture timing, noise, output races, independent disable and end-to-end withdrawal on a reviewed design. None of these host timings measures physical shutdown.

Run `sh docs/rfq03/phaseorder/check.sh "$TEMPER_ROOT"` from the integration worktree. The [checksums](results.sha256) bind the study and its source records. The runner uses disposable copies, address and undefined-behavior sanitizers and the original firmware and hardware identity checks.
