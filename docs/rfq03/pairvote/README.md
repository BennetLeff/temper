# Approval before lockout · U689–U698

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep J4 disconnected. Manufacturing and powered testing remain on hold.**

These tests extend the [U684 circuit trial](../dualveto/README.md). The first path asserts the disable input (DIS). The second masks the pulse-width modulation (PWM) request. A bypass forces that contribution permissive. Each trace observes both legs.

| Decision | Simulation finding | Consequence |
|---|---|---|
| U689–U690 · Retain both approvals at each veto | In the earlier design, A alone with the mask bypassed or B alone with DIS bypassed admitted a request for at least 4.28 µs at the quick corner and 7.28 µs at the slow corner. | Both local memories blocked those cases. Bypassing both paths still admits a request without any approval. |
| U691 · Compare each local pair | Losing a command at one copy escaped the original comparison. A retry 60 µs later completed the stale pair. | Local comparisons rejected all four retries across both choices of missing input and both timer corners. |
| U692–U693 · Observe the interval around expiry | With 4,349 ns or 7,369 ns between approvals at the respective corners, both legs read high 9–15 ns after the second edge, then low by 100 ns. | Two rising clock edges per path suppressed all four examples. The observation window only establishes that the grant appeared. |
| U694 · Test a late withdrawal | At the tested phases a 900 ns delay escaped with masking bypassed. A 1,100 ns delay escaped with both paths intact. | The independent calculation below varies both phases. Neither deadline nor independent authorization is established. |
| U695 · Qualify reset | A 40 ns PERMIT drop released the old timeout lock. Requiring a new reset edge after both clocks observed disarm twice rejected it. | The separate 1 ms continuous health requirement remains open. |
| U696 · Stop the clocks | Permission persisted after both clocks stopped. Injecting another fault or guard loss suppressed both outputs in all 24 cases. | Retain asynchronous inhibition and detect clock loss independently. |
| U697 · Time both levels of each clock | In both step settings the monitor caught all 36 imposed high or low stops by 1.15 µs after onset. Both outputs were low by 1.2 µs. | A monitor upstream of a broken branch missed the stop. Two clocks with 125 ns periods escaped the maximum-duration check. |

## Test conditions

[The runner](runner.rs) reuses the U684 stimulus, level windows and extrema validation. [The overlays](circuit.rs) use a 3 V sentinel request, PERMIT rising at 1 µs and the first approval normally at 3 µs. Both outputs represent logical permission only. The [sampled design](sample.inc) uses periods of 250 ns and 263 ns and first rising edges at 45 ns and 81 ns. It clears asynchronously. [The startup cases](suite.rs) cover immediate grants, expiry, late withdrawal and reset, including controls with both vetoes bypassed. In the expiry race the high reading over 9–15 ns is evidence of a grant. It does not measure pulse width.

Each [level timer](duration.inc) charges through 990 Ω and 950 pF or 1,010 Ω and 1,050 pF, with a 10 Ω switch discharging it during the opposite level. The upper thresholds are 1.48 V and 1.92 V respectively. In [the clock tests](clockloss.rs), the initial low timers start charged. Their indication clears by 200 ns. Cutting A, B or both from 6–9 µs withdraws permission with either single bypass or with neither bypass. The monitor clears by 9.6 µs. The first fresh approval at 16 µs is insufficient. After a second at 18 µs, both outputs are high by 18.6 µs. The [separate reset](quiet.inc) applies only to mismatch expiry. The controller’s [1 ms health constraint](../resetproof/README.md) remains open.

## U698 · How clock phase changes the outcome

Assume both approvals are valid at time zero. Guard validity is lost 500 ns earlier, and the indication arrives after the listed delay. Clocks have 250 ns and 263 ns periods. Enumerate first usable rising edges strictly after zero at 1 ns intervals. The second edges fall at 251–500 ns and 264–526 ns. With both paths intact the later edge determines readiness. With one bypass the remaining path determines readiness.

| Guard delay | Inhibits | Ready first | Tied | Guard first |
|---|---|---:|---:|---:|
| 510 or 750 ns | Each case separately | 0 | 0 | 65,750 |
| 900 ns | Both intact | 20,264 | 286 | 45,200 |
| 900 ns | DIS bypassed | 34,000 | 250 | 31,500 |
| 900 ns | Mask bypassed | 39,187 | 263 | 26,300 |
| 1,100 ns | Each case separately | 65,750 | 0 | 0 |

At 900 ns the guard arrives at +400 ns. There are 149 DIS phases and 136 mask phases strictly earlier. Their product is 20,264. Allowing equality gives 150 × 137 = 20,550, leaving 286 ties. The grid counts do not estimate failure probability. The model omits analog transitions, propagation, jitter and setup and hold margins. Matching false approvals remain indistinguishable from healthy ones.

The [phase calculation](phases.cjs) checks its enumeration against closed-form counts. See the [table](phases.tsv) and [follow-up study](../clockbounds/README.md).

## Replay

Run `sh docs/rfq03/pairvote/check.sh` or `sh docs/rfq03/pairvote/review.sh` for the 16 groups since U633. Use the [previous dependencies](../dualveto/README.md), including ngspice 45.2 with XSPICE, Rust and Node. Each of the two maximum step sizes checks 1,456 extrema in 298 histories. The [transcript](results.txt) contains case names and assertion counts. The [ten mutation tests](mutations.sh) must fail on specific measurements. Run them in a separate temporary directory so the source-directory guard cannot invalidate the test. The earlier 97 suites are separate.
