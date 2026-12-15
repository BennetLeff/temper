# What an R8 reset must remember

**U53–U54 · 15 December 2026 UTC · Host model only.** Keep U47 INHIBITED. The archived R8-VIA circuit cannot demonstrate the required uninterrupted millisecond from the two status reads. Keep the [U51 patch](../protection/reset.patch) and the [receiver model](qualifier.h) out of the device build.

## Two histories with the same readback

The [pinned controller and interlock records](../protection/inputs.sha256) require a fresh falling RESET_N edge after at least 1 ms of continuous health. Consider a controller with Q already low from an earlier trip and RUN_EN low. At 0 and 1,000 µs, the firmware sees BUS_FAULT clear and P10 still indicating the latched fault. The expander returns the same cached word twice.

| Scenario at the request edge | Continuous health | U51 request sent | R8 settled latch model sets Q | Model with complete history sets Q |
|---|---:|---|---|---|
| Healthy since −2,000 µs | 3,000 µs | Yes | Yes | Yes |
| Fault from 400 to 600 µs | 400 µs | Yes | Yes | No |
| Fault and recovery after the final read, before the edge in the same clock bin | Under 1 µs | Yes | Yes | No |

Q is the internal latch. In every case the fake RUN_EN remains low, the output stays low and no hardware is linked. The active-mode requests occur only in the test fixture. The inhibited image has no such request.

The [checked net list](../protection/controller.txt) puts all_good on U24.4 and the asynchronous clear of [U20](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf) at pin 6. D is tied high. A second clear while Q is low leaves the same state. The GPIO and expander snapshots alone cannot distinguish the first two histories. No new data reaches the MCU on all_good. This result is about logical observability, with propagation, pulse capture and recovery timing excluded.

## What the simulation established

The [test](test.c) runs the actual U51 binding candidate with the R8 status function and decoder, fake GPIO, a clock and a cached expander. Every half-open interval with integer endpoints 1 ≤ start < end ≤ 999 µs fits between the reads. All **498,501** requests were sent in both models. The unqualified model accepted all of them. The receiver model with a complete event stream accepted zero. Deliberately omitting the pulse events without declaring lost coverage brought back the false grant.

| Ideal spacing between direct reads | Missed pulses out of 498,501 | Missed 200 µs pulses out of 799 |
|---|---:|---:|
| 1,000 µs | 498,501 | 799 |
| 250 µs | 124,251 | 199 |
| 200 µs | 99,301 | 0 |
| 100 µs | 49,401 | 0 |

The grid has no jitter, sampling latency or cache delay. Counts describe this enumeration only. Faster polling still misses short faults. A true lower limit on fault width and an upper limit on every observation gap would be needed to give polling credit.

## Candidate requirement for a future receiver

1. A fault or declared loss of coverage cancels eligibility. Recovered health starts a new interval. Reject a backwards or wrapped clock until reinitialization.
2. Evaluate the request at the receiving edge with all fault events through that edge accounted for. Require a previous valid high and a new falling edge. A held request never grants later by itself.
3. Allow for the first partial tick. At a **minimum** tick duration of 1 µs, 1,001 elapsed counts guarantee 1,000 whole ticks. At exactly 1 µs, 499,500 of a million nanosecond offset pairs would be early under a 1,000-count rule. At 1,001 counts none were early. A real timebase needs its own fastest-clock and delay budget.

An independent consecutive-sample check agreed at 638,976 transitions across all 4,096 twelve-step histories with 13 request placements. See the [results](results.txt). The model assumes ordered transitions, including simultaneous events resolved with fault priority. A missing event cannot be inferred from timestamps. The current board has no demonstrated source meeting this contract. Pulse integrity, the specified minimum reset width, asynchronous timing, clock health and power-loss behavior still require review on a selected revision. Keep the independent shutdown path intact.

## Replay

Run `sh docs/rfq03/verify-ui.sh /Users/bennet/Desktop/temper` from the integration checkout with the original Mac worktrees. The [runner](check.sh) checks [source hashes](inputs.sha256), patches a disposable binding and executes the test with address and undefined-behavior sanitizers. It compares stdout to the saved results. The normal firmware builds use the original U47 binding.
