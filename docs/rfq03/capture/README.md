# Digital confirmation and capture · U634–U637 and U644–U647

**Keep stage15b and R8-VIA disconnected.** The selected power board supplies 15 V on J4.1 where the controller expects logic. The controls here operate only on host memory. No input circuit, monitoring hardware or shutdown latency is qualified. Powered tests and manufacturing remain on hold.

Run `sh docs/rfq03/capture/check.sh` from the repository root. It checks the [input hashes](results.sha256), applies only the receiver hunks in temporary copies and compares the [transcript](results.txt). A C11 compiler with address and undefined behavior sanitizers, patch, shasum and standard shell tools are required. Leak detection is off because the traced runner cannot run LeakSanitizer. There is no dynamic allocation in the tests.

## U634–U637 · Wait for later edges

The [comparison](confirm.c) takes the [U622 observer](../earlyframe/README.md) through its original decision, then considers four separate alternatives. All miss the 2,000–2,009 µs deadline. The grant is valid for one tick only, including its next nine integer microseconds. An independent time source must check it, and a caller would have to consume it at most once for the same attempt.

| Alternative | Evidence | Possible grant time, µs |
|---|---|---:|
| Sixth | First post-decision fall accepted and still LOW at 2,350 | 2,350–2,359 |
| Seventh | Next valid rise | 2,530–2,899 |
| Stable seventh | Still HIGH 130 µs after that rise | 2,660–3,029 |
| Eighth | First fall after the seventh edge | 2,860–3,109 |

The timing grid uses two 0–50 µs delays for PERMIT and qualification, three clock scales (0.99, 1 and 1.01), and independently early or late propagation on each edge. The first profile uses rise/fall limits of 180/50 µs. The second uses 184/54 µs plus 30 µs shared flight time. Both sweeps group equal sums of the two launch delays and weight by their number of legal splits. Every split has PERMIT by 50 µs and by the first HIGH. After those checks only the sum affects the receiver. A nominal rise at zero is first observable at 10 µs. An observed HIGH at zero fails.

All four alternatives admit the 1,997,568 weighted healthy schedules per profile. On a late-start trace, each of 99 instants from 2,120 to 3,100 µs receives six separate faults. Wrong attempt, unreadable sample, PERMIT loss, skipped timestamp, repeated timestamp and silence all deny evidence at the affected tick. A fall 10–130 µs after the seventh edge defeats immediate confirmation but fails the 130 µs hold. A signal stuck HIGH after edge seven can still pass that hold. Waiting for edge eight rejects that example.

## U644–U645 · Retain the deadline with three pairs

The [temporary overlay](cycle.patch) changes nominal HIGH/LOW widths to 330/200, 430/500 and 600/330 µs. The [timing checks](cycle.c) replay every 10 µs sample including the 2 ms idle interval. The revised receiver accepts both 499,392-case profiles through the sixth edge. In either direction all four earlier formats fail startup. Every earlier receiver requires fall two at or after 1,170 µs. The new receiver requires it by 1,160 µs. This distinguishes timings only when the observed edges correspond to the actual transitions.

At the stressed timing corner, 1 µs extra shared delay can miss rise two. An extra 2 µs can miss rise three. A LOW at 2,000 µs denies startup. At 2,010 µs it withdraws the earlier grant. A missing third fall expires by 2,280 µs. The host maintains the cyclic phase for 65,535 counter wraps. At all 239 sampled phases, stuck LOW, stuck HIGH, lost PERMIT, unknown input and silence give 1,195 cases. Evidence expires within 700 µs, including immediate expiry on the fault tick in the last three modes. This uses ideal logic and an independently advancing caller.

## U646–U647 · Distinguish delayed and missed transitions

An 800 µs source with HIGH 360 and propagation delays 80, 50, 0, 0, 0 and 50 µs yields edges at 80, 410, 800, 1,160, 1,600 and 2,010 µs. Removing just the fall-spacing check allows a grant through 2,009 µs. Requiring 560–700 µs between the first two falls rejects it at 1,160 µs.

The 200 µs source in [the alias test](cycle.c) produces 24 transitions per 2,400 µs block. Some 3 µs LOW and 7 µs HIGH intervals disappear between ticks. The sampled observer sees six changes and accepts 1,024 blocks. Its first hidden pair lands at 206 and 209 µs. Requiring a coherent count of all transitions since the preceding sample rejects the pair at **210 µs**. The count must saturate at two or flag overflow. Both inconsistent and unpaired readings fail. Among 2,048 discrete ten-bit histories with both possible initial levels, all 2,026 multiple-transition cases fail.

A source that actually produces only the six visible transitions still passes. A physical counter would need verified bandwidth, atomic pairing with the sample, stale-data handling and independent shutdown. None is installed here.
