# J4-I · Hardware authorization and J11 firmware trial

**Review only. Keep stage15b and R8-VIA disconnected.** Original J4.1 carries 15 V on one side and expects logic on the other. Both schematics in this experiment require hardware changes. No PCB, DRC, target release, independent shutdown qualification or manufacturing approval follows from these results.

## What changed

The [power delta](source.patch) applies after F, G4 and H. It removes C223, revises eight devices and adds 70. The [part table](parts.tsv) overrides the earlier rows by reference. J11 remains a two-pole local held control on the candidate. The controller never asserts it. New power J12 sends ARMED to new controller J16. J4.1 carries the guard’s grant indication. A real connection remains prohibited.

| Condition | How the new veto works | What can still be common |
| --- | --- | --- |
| U133 or U163 stays high past its own window | U167 and U168 each recompute approval from that channel’s authorization, contact pair and live window. U172 and U173 require both checks before U80 can retain PWM permission. | The earlier authorization latches, window logic and physical key mechanism |
| U58 stays high after watchdog or OK loss | U169 adds a second one-shot on J4_CLK. U170 requires both heartbeat outputs and J4_OK. U174 also takes B out of service on health loss. | The source clock, J4_OK wire and power |
| U51 or U57 hides a trip | U171 separately requires U106’s aggregate check, U101’s rail indication and U170. | The raw sensors and rail. Thresholds and propagation can disagree. |

The [guard sweep](guard.txt) treats two healthy observations of the same demand as equal before a single output is forced. KiCad gate evaluation and the Rust model agree across 16,384,000 transitions. In 15,872,000 demanded trips no driver input was high on a leg with DIS low. A single path sometimes failed, as the DIS-only and PWM-only counts show. The 31,744,000 recovery steps are additional Rust checks. The [previous H result](../j4h/guard.txt) admitted 375 cases. **Making both observations falsely healthy reproduces all 375** in the I negative control. Neither sweep is a sensor failure rate or an electrical guarantee. Faults at the final feedback gates can still misreport a blocked condition.

The [event tests](events.txt) drive the exported supervisor from contact, command, grant and loss events, with each oscillator tick separate. The history search covers 1,106 states and 15,484 transitions in its 14-event alphabet. Other tests force one approval high during asymmetric expiry, keep U58 high during lost heartbeat or OK, and check status before and after grant. The watchdog levels and timer expiries are explicit stimuli. The model assumes settled logic, nominal rails and simultaneous shift updates.

## Faults upstream of the guard

An initial review of e00334968 exposed an error in treating a single forced guard input as a complete single-fault test. U132 or U162 stuck high could mislead both approvals. When the earlier window expired, a grant before the other expiry could latch permission. A running latch stuck high had the same effect.

U187 now requires both running latches. U188 and U189 independently combine that result with each channel’s start window. U167 and U168 consume these new signals. All 44 combinations of the two expiry orders, two command orders and 11 selected outputs stuck high blocked the late start. A **timer output itself stuck high** leaves the intact timer as the only start deadline. Both directions admit a grant in the skew and reject it after the intact timer expires. The maximum time for either timer alone remains unqualified.

| Demand | Original output | Separate output | Common input |
| --- | --- | --- | --- |
| Bus trip | U9 | U190 | BUS_FAULT_HOT |
| CT positive, negative | U10, U11 | U191, U192 | CT monitor and thresholds |
| Low, high A and high B bias | U32–34 | U193–195 | Respective monitor input, supply and local return |

U13 and U25 retain the original outputs. U104 and U105 now receive the separate outputs. In a running session after both windows expire, 63 nonempty demand masks times 13 conditions (one of 12 outputs blind or no fault) all stopped admission. Bias filtering was still inactive in this test. If the input to a pair is already falsely healthy, **all six negative controls admit drive**. The model injects receiver levels and cannot establish physical response. Review extra load on the analog references and pull-ups, decoupling, rail headroom, thresholds, common-mode transients, power sequencing and isolation geometry. The circuit has no independent energy disconnect. Pin references follow the TI [ISO7710 DW](https://www.ti.com/lit/ds/symlink/iso7710.pdf#page=3) and [TLV3201 DBV](https://www.ti.com/lit/ds/symlink/tlv3201.pdf#page=3) tables.

## Residual charge

[ngspice and the analytic replay](rc-control/results.txt) reproduce H’s second 1.994 V peak from two 62 µs pulses separated by 5 µs. A stronger shunt still reached 1.977 V in a 0.5 µs gap case. The eight-stage fast-clock comparison in that folder was an alternative only.

J4-I removes the intentional storage capacitor from the ARM input. U175, R180 and C299 form a free-running clock. U176–179 and U180–183 each need four rising edges. Separate U185 and U186 gates asynchronously clear their respective banks on loss of either permission. The first implementation cleared only the affected side. With a stuck stage this allowed six early returns. Both reset gates now observe both permissions. U108 requires both final stages before U76. U184 requires ARM and both guard memories before signalling ARMED.

The [filter tests](filter.txt) rejected the original pair in all 6,059,967 phase and loss combinations and covered 60 single-fault dropout cases. The assumed 3 V clock envelope gives 1.233–6.436 ms to four edges. This is a sensitivity estimate using ideal swing, independent threshold extrema, 10 kΩ ±1% and 100 nF ±10%. A deliberately fast 20 µs clock admits 4,000 of 20,000 phases. Missing both resets can retain earlier samples. Two simultaneous faults can also shorten qualification. Establish real oscillator limits, capacitor effective value, supply sequencing, clear pulse width, recovery, skew, propagation and any residual parasitic charge before relying on this design.

TI references for the [clock gate](https://www.ti.com/lit/ds/symlink/sn74lvc1g132.pdf), [flip-flop](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf) and [one-shot](https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf) describe the component behavior. The model does not establish system-level timing.

## Controller and firmware

| Signal | Experimental path | Meaning |
| --- | --- | --- |
| J11 | Local contacts to power supervisor | Both released and quiet before a new press |
| ARMED | Power J12.1 through 330 Ω source path to controller J16.1, U53, U8 P03 | Active high. Pin 2 is SELV ground. No spare direct GPIO assumed. |
| Grant | Revised J4.1 to existing feedback reader | Must stay low before RUN_EN and be high at the post-request check |

The [controller schematic changes](controller/README.md) preserve 1,061 existing pins and add 17. The proposed J16 mates with thermal probe headers J1 and J2. Resolve keying before physical use. The DC screen covers only matched 3 V assumptions. Neither the 3.3 V operating range nor cable faults have been validated.

The [firmware patch and host adapter](firmware/README.md) require an observed low after pads go quiet and a later high on a new bus transaction. Startup waits without blocking acquisition. The five-second wait is an experimental human-input policy. C244 and C270 increase to 1 µF, for a nominal 100 ms RC product with 100 kΩ. That product is not a guaranteed one-shot duration. Budget contact skew, four clock edges, 10 ms polling, bus delay, grant and feedback inside the shorter actual window. The separate 2 ms feedback wait begins after RUN_EN.

The [host replay](firmware/results.txt) includes all 65,536 port words and 85 adverse polls. Checking J4.1 only after the post-gate I²C read originally accepted a 2,001 µs transition. The binding now checks on wakeup and after the poll. It also rechecks low before requesting RUN_EN. A delayed high following a valid low is still ambiguous. There is no transaction ID on this wire. The target bus has no demonstrated 900 µs bound, and live capture resumes only after pad release. A controller stall, false indication or startup transient must not defeat independent physical shutdown.

The [coupled replay](firmware/linked.txt) exchanges commands and feedback between the C binding and the Rust supervisor. The first host grant observation must begin and finish exactly 2 ms after the software gate timestamp. This deliberately rejects late wakeups and cannot be guaranteed by the current task delay. In one test a contact opened after the input read while J4.1 falsely reported grant. The controller released PWM until its next poll. The simulated local veto continued to block the driver inputs. This distinction requires independent physical validation.

## Reproduce

Run from docs/rfq03 with the pinned Mac worktrees, [G4 prerequisites](../j4g/README.md), populated offline uv cache, KiCad 10.0.4, ngspice 45.2, Rust and Clang with sanitizers.

```sh
set -eu
root=/Users/bennet/Desktop/temper
work=$(mktemp -d)
unset KICAD_DEV_CLI
sh j4f/check.sh "$root" "$work/f" --build-only
sh j4i/check.sh "$root" "$work/f" "$work/i"
KICAD_CONFIG_HOME="$work/f/settings" sh j4i/controller/check.sh "$root" "$work/controller"
sh j4i/compare.sh "$work/i/sheet" "$work/controller"
```

[Power replay](replay.txt) compares 677 parts, 430 nets and 2,249 endpoints between Atopile and KiCad. It rejects 107 pin, eight net and one part mutations plus a separate CLEAN bypass. [Power ERC](erc.json) reports 17 ground-pin warnings and 72 single-pin label warnings. [Controller ERC](controller/erc.json) reports 28 single-pin label warnings. Both reports have zero errors. The controller uses passive parity symbols. The eight additional ground warnings concern pins 1 and 7 of U190 and U193–195. These must stay on their respective local returns. Neither report establishes electrical correctness. Six Atopile net names changed when the bias monitor signals gained external loads. The verifier checks their exact fanout and renames them one to one for comparison. The [cross-check](paths.txt) validates all 16 revised J4 positions, both return paths and all six receiver pairs, and rejects three modified controller pins. The [controller replay](controller/replay.txt) is separate. Original hardware, owner firmware and RFQ archives stay unchanged.
