# J4-H · Local supervisor and one authorization per request

**19 December 2026 · Schematic study only. Keep the original boards disconnected. No fabrication, assembly or powered testing.** Nothing here changes the selected stage15b export of 15 V on J4.1 or the R8-VIA logic input. J4-H is a new power-board circuit. It has no matching PCB. The earlier J4-F DRC does not apply.

## Design decision

Remove the external OK_A, OK_B and ARM stimuli at TP101–103. A dedicated J11 input represents a local, normally open, two-pole hold control. A new press is required for **each** PERMIT rising sequence, including after an aborted request. The user must release both poles between requests. This is a deliberately restrictive feasibility choice. A drive pause can also drop RUN_EN in the existing firmware, so this policy is not suitable for automatic cycling without a reviewed system change. No physical switch, harness or operator control is approved.

The [Atopile change](source.patch) applies to the [G4 trial](../j4g/README.md). It adds [138 components](parts.tsv), removes the three input points and moves U80.5. U100 creates a local supervisor supply from PS1.4. The TPS70933DBVR uses the plain DBV pinout and its internal enable bias. EN and NC are explicitly open. C213 and C214 are nominal 10 µF. Verify effective capacitance, ESR, supply headroom, dissipated power and fault sequencing before using the rail. U101 observes controller V3V3 separately. U110 and U140 observe the local supply.

The supervisor has its own regulator, timers and logic and does not ask the controller to generate ARM. It shares SELV ground, upstream sensors, the input contacts, the U108/U76 arm path and parts of the feedback path. The existing gate logic and comparator outputs depend on controller V3V3. This design does not provide independent energy isolation.

## How an arm is consumed

| Stage | Physical design | Behavior in the event model |
|---|---|---|
| Released | U123/U153, U124/U154 | Each release timer vetoes capture until both inputs have been open through its quiet interval. Health returning with both open also starts the interval. An edge during the interval is discarded. |
| First closing contact | U114/U144, U127/U157, U128/U158 | The first pole starts both finite start windows and clocks two authorization memories. Idle, prior ARM low, feedback low, local power, controller power, watchdog and startup qualification are required. |
| Both contacts closed | U115/U145, U133/U163, U108, R171, C223, R159, U76 | Both approvals are required before the local delayed arm edge. The original U79/U80 memories still sample G_READY and retain their direct asynchronous clears. No remote ARM command is accepted. |
| Active request | U164, U129/U159, U131/U161 | U164 requires both buffered command signals and the PWM memory. A rising local J4_DRIVE during each valid window with command and PWM pass present can retain authorization beyond startup. |
| Withdrawal | U119–U121 and U149–U151 | Falling buffered command, loss of the two-contact condition, or falling local report latches a veto. A high request after withdrawal cannot reuse the press. A complete release also drops both approvals. |
| Health loss | U104–U106, U111–U113, U141–U143, U125/U155 | Channel A checks raw isolated bias and bus/CT faults. B checks aggregate faults and CLEAN. Each requires its own reset, target rail, J4_READY and J4_CLRN. Either withdrawal blocks both downstream guard branches. Recovery alone does not clock authorization. |

J11 is reserved for two passive contacts in the study. Pins 1/2 are sourced and sensed high. Pins 3/4 are sunk and sensed low. U102/U103 and U165/U166 independently receive the same two wires. A failed single receiver had been able to stand in for a missing pole in the earlier trial at feaf3659a. The two-channel version rejects that case. A false state on the wire itself can still fool both receivers. There is no message identity or protection against a new electrically valid false press.

## Results and limits

- The [replay](replay.txt) compares Atopile 0.2.69 and KiCad 10.0.4 with the frozen source plus F, G and H deltas. It checks 608 components, 357 nets, 1,947 endpoints and 14 explicit unconnected pins. It compares resolved MPNs because the Atopile library aliases 320 of them. The [negative checks](negative.sh) corrupt 59 pins, five nets and a resolved MPN. A separate gate evaluation must reject a dual CLEAN bypass.
- [ERC](erc.json) has zero errors and 82 warnings. There are 73 isolated labels and nine ground-pin warnings. The prior isolated 15 V label now has the regulator and input capacitor attached. The design retains the existing project ignores. No layout, DRC or physical compatibility is claimed.
- The [closed-loop tests](supervisor.rs) evaluate the two supervisor channels from XML pin numbers and MPNs and feed their outputs into the guard model. Sensor outputs, request, grant, startup status, watchdog, timer expiries and RC threshold crossings are stimuli. Monostable edges and asynchronous clears settle between events. The tests do not simulate power ramps, metastability, gate propagation or simultaneous analog transitions.
- The 14-event search visited 1,995 states and 27,930 transitions, including 1,377 command withdrawals. It required a fresh qualified press for every active outcome and found no stale reuse. The 440 additional traces inject stuck outputs at 55 supervisor sites before withdrawal, with the fault either retained or removed on retry. These tests exercise the design under the stated event ordering only.
- The separate [guard sweep](guard.txt) directly forces supervisor outputs and other inputs, including inconsistent states. All 14,286,848 evaluations agreed with the XML-derived gate calculation. Of 13,840,384 demanded trips, 20,480 were hidden at a shared signal. **375 admitted at least one high input on a leg with DIS low**, 75 each for OK_A, OK_B, POR, CLEAN or CLRN stuck high. The remaining 13,819,904 trips admitted none. These are injected boundary stresses. They are not demonstrated reachable failures of the complete supervisor, real switching events or probabilities.
- [Host checks](host/README.md) used software-only attempt IDs and a synthetic reply deadline on temporary copies. The physical J11 does not carry those IDs. The controller currently idles with PWM active and permits a very short quiet period before RUN_EN. It has no implemented wait for J11 qualification. An existing software image cannot be assumed compatible.

## Electrical screening

The [contact screen](contacts.rs) checks the bypass placement by net and 2,048 static combinations at 3.0 V. R167/R168 are 2.2 kΩ/10 kΩ. R169 is 330 Ω and R170/R176 form a 50 kΩ pull-up. The grid uses ±1% resistors, 0 or 100 Ω series contact resistance and ±10 µA combined leakage per return. A hard short between the two returns did not assert both channels in any case. The [minimum static threshold margin](contacts.txt) was 0.1638 V. With both poles open or both closed the receiver voltages differ from the equal-divider case. This screen excludes resistive bridges, transient skew and other supply voltages. Contact B requires a switch suitable for very low current.

[ngspice 45.2](arm.cir) used an ideal 3 V U108 output with the nominal passive ARM network. The [simulated rise](arm.txt) crossed the U76 threshold range after 71.12–110.67 µs. Two 62 µs pulses separated by 5 µs reached 1.348 V and then 1.994 V. **RC filtering alone cannot reject repeated short pulses.** The quiet and startup timers each use 100 kΩ and 100 nF. Their RC product is 10 ms. Do not equate that product with a guaranteed pulse width. The design needs bounded timer tolerance, discharge, reset recovery, skew, contact bounce and one-shot retrigger tests, including the controller's 2 ms observation constraint.

Component references include the TI [TPS709 pin table](https://www.ti.com/lit/ds/symlink/tps709.pdf#page=3), [1G123 trigger table](https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf#page=13), [1G74 function table](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf#page=10), [1G17](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf#page=6) and [1G132](https://www.ti.com/lit/ds/symlink/sn74lvc1g132.pdf#page=6) threshold tables.

## Replay

Run in docs/rfq03 on the review branch with the [pinned Mac prerequisites](../j4g/README.md) and ngspice 45.2. Both build directories must be new. The first command below uses F as a source for the schematic and skips the unrelated F board DRC.

```sh
root=/Users/bennet/Desktop/temper
work=$(mktemp -d)
unset KICAD_DEV_CLI
sh j4f/check.sh "$root" "$work/f" --build-only
sh j4h/check.sh "$root" "$work/f" "$work/h"
```

The H checks require the pinned owner worktrees and populated offline uv cache. Run the [logic replay](simulate.sh) separately from a scratch directory containing xml-parts.tsv and xml-pins.tsv. The package README gives the exact commands. Do not use the F layout as an H board.
