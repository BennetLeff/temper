# Simulated feedback return current · U662–U668

**Current through a separate return distinguishes the two stepped voltage faults in these trials. A shared fault and a late loss still pass.** A sensed return would require a new circuit on both sides. In the [J16 controller study](../j16bias/README.md), J16.2 is tied to ground. These calculations replace that tie. They do not apply to the original boards, the current J16 trial layout or a cable modification. Keep stage15b and R8-VIA disconnected. No powered tests or manufacturing release.

Run `sh docs/rfq03/returncheck/check.sh` to verify the [hashes](results.sha256) and [transcript](results.txt) or `sh docs/rfq03/returncheck/review.sh` for the eight U634–U668 groups. This uses Node 18+, C11, libm, patch, shasum and shell tools. The combined replay also needs Python 3.9+ and C sanitizers. Temporary copies contain all changes to the [whole-frame solver](../wholeframe/README.md).

## U662 · Observe two quantities together

In this hypothetical network W is J16.1 before R124, P is the filtered pin after R124, and the sole return to local ground passes through 49.9 Ω. The first remote model has 1.91 kΩ in series with a floating contact. A 330 kΩ end resistor bridges the contact. Closed means LOW, open means HIGH. A commanded release still draws some current. A broken lead draws none.

The [resistance screen](budget.cjs) carries over the U539 assumed load of `3.6 × (6/6040 + 1/10000 + 2/100000) / 0.99 + 33 µA` in addition to the remote path. With a shorted shunt the 1.8 kΩ alternative reaches 6.101847 mA, exceeding the trial 6 mA ceiling. The 1.91 kΩ version reaches 5.985501 mA, or 5.937028 mA with an intact shunt. This is a DC resistance test. It gives no limit for transients, supply droop, hard shorts or 15 V.

Use [U644 digital timing](../risecheck/README.md) independently. The extra observation consists of 24 simultaneous W and shunt readings at 320, 520, 900, 1,300 and every 10 µs from 1,800 through 1,990. For this schedule allow 0–130 µs launch plus flight, clock scale 0.99–1.01, ±1 µs contact displacement and ±1 µs aperture. The earliest HIGH observation is at least 188 µs after release. The earliest LOW observation is at least 54.7 µs after closure. The shortest guard before the following edge is 2.7 µs. These allowances test placement of the observations. The U653 waveform checks keep their own ±1 µs timestamp allowance.

| Command | Trial reading requirement |
|---|---|
| HIGH | W ≥ 60% of the simultaneous rail and 150–1,000 µV on the shunt |
| LOW at 520 and 1,300 µs | At least 2,000 µV on the shunt |
| Any missing or incoherent pair | Deny the trial |

Assume a 3.0–3.6 V rail, W between zero and rail + 50 mV, return offset 0–100 mV, resistance tolerance ±1%, contact resistance 0–50 Ω, total W uncertainty ±2% of rail and **total current-channel error within ±100 µV referred to the shunt**. None of these limits is verified on hardware. No particular sensor or source is selected.

For a closed contact the [bound](budget.cjs) starts W at zero and uses a 2.88 V pull-up through 16,362 Ω, P ≥ −1 mV through 9,900 Ω, 1 µA worst drain, minimum path resistance and 4 nF on W. For a lower current bound I and upper conductance g, W after 53 µs is at least `(I/g) × (1 − exp(−53g/0.004))`. PERMIT cannot drain W at this floor. The 0.258143 V result gives at least 3,849 µV on the shunt before error. With released W ≥ 76% of rail the minimum margin after error is 71.21 µV. Zero return leaves only 50 µV margin to rejection.

## U663 · Account for the added load

The [step sweep](steps.cjs) reproduces the two U651 crossing maxima, then repeats its 921,600 rise/fall pairs per end resistance. The criteria are 76% by 183 µs rising and 24% by 53 µs falling. Loads include the stated probe budget. Sensing hardware must fit within that same budget.

| End resistance | Slowest rise, µs | Slowest fall, µs | Misses |
|---|---:|---:|---:|
| U651 control | 161.976830 | 51.212086 | 0 |
| 240 kΩ | 186.121184 | 51.208515 | 52 |
| 330 kΩ | 178.360882 | 51.208605 | 0 |

The 330 kΩ trial has at least 79.589% of rail at W by 183 µs. Retain it for simulation only.

## U664 · Separate voltage and current evidence

The [trace replay](trace.cjs) uses the U652 3 V example, 4 nF at W, 1,052 or 1,152 pF at P, 39 kΩ leakage, 1 Ω contacts, 100 mV closed offset and 130 µs launch plus flight. It advances by 0.05 µs up to 2,000 µs. Each row has four distinct counts.

- `timed_counted` counts the 101 thresholds from 0.75 to 2.25 V that meet U644 timing at 10 µs and show exactly five transitions on the finer grid.
- `span` also requires the U655 sampled rise spacing of 910–950 µs.
- `paired` separately tests the nine combinations of 24/25/26% and 74/75/76%. Each rise must take at least 19 µs and the last two durations must agree within 4.154 µs under the fixed conditions.
- `return` is one extra decision per trace. It requires all the simultaneous readings. The last column reports the first shunt reading of the final HIGH.

The U655 retimed disturbance still passes 202/202 spacing checks and 12/18 paired checks on this changed network. Both return checks reject it. Injecting exactly the difference between closed and open branch currents at W reproduces both intact voltage trajectories. It still produces the wrong return current. A broken conductor, a missing end resistor and a shorted shunt are also rejected. A single contact failing open precisely at 1,590 µs gives the same readings as the desired release and passes.

## U665 · Retain a path after one open contact

The second model uses two parallel branches of 3.90 kΩ each with a normally closed floating contact in series. A separate 330 kΩ resistor now spans the remote pair. Both contacts must open to request HIGH. A refusal must command both closed to tolerate either failing open. Each opened branch must present at least 10 MΩ including leakage. Assume no further paths. The shorted-shunt resistance screen gives 5.957467 mA, leaving 42.53 µA under the trial limit.

A wire reading that qualifies HIGH implies actual W ≥ 1.74 V. Even one intact closed branch then gives at least 19,956.855 µV after error. Adding another passive path to that same return can only increase the current. [Corner checks](separation.cjs) accept 2,560 expected HIGH states and reject 12,800 others. The HIGH range is 223.066–699.769 µV and the LOW floor 3,789.205 µV after error.

With the end resistor missing, open-branch leakage can reach 136.791 µV after error. That leaves only 13.209 µV. Two 5 MΩ leakages can reach 163.821 µV and pass. Combining an old current observed at W = 30 mV with a later 3 V wire reading can also pass, even though each simultaneous pair fails. Correlation and leakage are physical requirements.

## U666 · Replay both branches across the frame

The [temporary overlay](parallel.patch) replays both source profiles across 1,843,200 networks and 5,529,600 two-cycle trajectories. The observed crossing ranges are 1.455707–169.919166 µs rising and 1.435986–50.283725 µs falling. The 26–74% slew lower bound is 21.500359 µs. The 23% falling control still misses. With separate adverse resistance extremes fixed for each edge, 230,400 isolated pairs give maxima of 179.764826 and 51.322544 µs. W reaches at least 79.391% by 183 µs. These results assume synchronous switching and an ideal algebraic shunt.

## U667–U668 · Keep the counterexamples

The two-branch model rejects the single failed contact. With that failure and U655 forcing together, all 202 spacing checks and 12 paired checks still pass, while the two return checks fail. Each topology rejects 342 timing, integrity or reading controls.

A common command opening both contacts or an interruption of both low paths leaving the end resistor intact exactly reproduces the healthy observation at both loads. Loss at 1,999.5 µs passes the 1,990 µs reading and the pin tests through 2,000 µs. The idealized shunt already shows the loss at 2,000 µs. These replays stop at the decision and establish no physical reaction time.

Retain an independent veto requirement. Neither the sensing channel nor its bandwidth, matching, offset, isolation, interference immunity, failure behavior or response time has been established. The [next trial](../gatecheck/README.md) changes the end resistor path and examines those two counterexamples.
