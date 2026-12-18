# Feedback timing and rise-time discrimination · U634–U637 and U644–U652

**The 2 ms experiment rejects all 264 earlier false admissions. A shaped disturbance still passes.** The timing, transition count and two-threshold checks are complementary tests of one signal. None proves that the source is operating correctly. Keep stage15b and R8-VIA disconnected. Stage15b J4.1 supplies 15 V where R8-VIA expects logic. No physical veto, compatible cable, production firmware or release follows. Powered tests and manufacturing remain on hold.

From the repository root, run `sh docs/rfq03/risecheck/review.sh` for all four additional checks or `sh docs/rfq03/risecheck/check.sh` for the Node calculations alone. The [transcript](results.txt) and [input hashes](results.sha256) identify this run. The full replay needs Node 18 or later, Python 3, a C11 compiler with address and undefined behavior sanitizers, patch, shasum and standard shell tools. The checks use tracked files. No KiCad, supplier access or hardware is needed. These checks are separate from the [earlier 97-suite record](../receipts/README.md).

## U634–U637 · Compare later decisions

The [C replay](../capture/README.md) treats the U622 result at 2,000 µs as provisional. Even the first alternative waits until 2,350 µs, outside the 2,000–2,009 µs grant window. In the [line simulation](line.cjs), waiting for that fall rejects all 264 false admissions across the 28 earlier fault traces. Both intact controls still pass every threshold. Two longer disturbances beginning at 1,670 and 2,680 µs and lasting 600 and 300 µs respectively pass even the eighth-edge test in 202 of 202 cases. Delaying release alone cannot establish source identity.

## U644–U647 · Keep the decision at 2 ms

The [search](timing.cjs) uses the [U622 assumptions](../earlyframe/README.md). In microseconds, allow 0–50 to PERMIT, another 0–50 to qualify, 0–30 common flight time and independent 0–184 rising and 0–54 falling delays. Use a clock scale from 0.99 to 1.01. Subtract the maximum starting-edge delay from the fastest width and round down to 10. Add the maximum ending-edge delay to the slowest width and round up. Require sampled widths inside 140–690 and disjoint first and second rise intervals.

Of all four-width prefixes on this 10 µs grid, 40 attain the earliest possible worst-case third rise of 1,790 µs. Only **330/200/430/500** puts fall two strictly before the earliest U593 second fall. Repeating that prefix drops the signal too early. Give the third pair the second pair's 930 µs rise interval and keep the U622 maximum sampled HIGH of 660. Of the four choices that stay HIGH through 2,009, **600/330** maximizes the earliest next fall. These are design choices for this comparison. Both ends would have to change.

| Edge | Nominal offset, µs | Sample window, µs | Preceding sampled width, µs |
|---|---:|---:|---:|
| Rise 1 | 0 | 10–320 | Idle, then 270–520 on repeat |
| Fall 1 | 330 | 330–520 | 140–390 |
| Rise 2 | 530 | 530–850 | 140–390 |
| Fall 2 | 960 | 960–1,160 | 240–490 |
| Rise 3 | 1,460 | 1,450–1,790 | 440–690 |
| Fall 3 | 2,060 | 2,040–2,270 | 410–660 |

The full period is 2,390 µs. The rise-interval windows of 340–720 and 730–1,130 have only one tick of separation. The earliest third fall is 2,039.4, leaving 30.4 µs beyond the decision window. Rise two can arrive at 849.3. Just 1 µs more common flight time can put that sample at 860. The [C receiver](../capture/cycle.c) rejects all four earlier formats in both directions and exercises the missed-transition example separately.

A correct transmission spaces its first two falls by 630 before clock and propagation error. This gives **560–700** between samples. Consider a uniform source with nominal period P between falls, each independently scaled within 0.99–1.01. Assume 0–54 falling delay, constant flight time and no missing or extra transitions. A sampled interval of at most 700 implies 0.99 P < 700 + 10 + 54. Since the second fall is sampled by 1,160, the third must arrive before 1,160 + 764 × 101 / 99 + 54 = 1,993.435. It is sampled by 2,000, preventing admission. When transitions disappear between ticks, this argument fails. The independent reconstruction also catches the first hidden pair at 210 µs.

## U648–U649 · Test forcing and count transitions

A missing final rise must now be replaced at **22 consecutive sample ticks** from 1,790 to 2,000 inclusive. Under the [U620 recovery model](../pulseguard/README.md), a single 152 µs disturbance leaves 48 µs to restore LOW and 10 µs for capture. U620 has only 1.038 mV worst modeled margin at 48 µs. With a settled closed sink, bounded initial charge after every pulse, LOW restored by 48 µs and maintained until the next disturbance, a pulse of at most 2 µs can affect at most five instantaneous ticks in a half-open interval of length 50 µs. Four pulses cover at most 20 ticks. This counting argument has no extra delay allowance and assumes memoryless sampling.

The simulator solves the two-node [U619 circuit](../pulseguard/pulse.cir) by a matrix exponential at 0.05 µs intervals. Switches change at the ends of the original 1 ns ramps. At 3 V it models 4 nF on the wire, 39 kΩ leakage to PERMIT, the conducting return and a 1 mΩ forcing path. The 101 fixed switching levels range from 0.750 to 2.250 V per load. All 30 [archived U625 admission counts](../pulsetrain/results.txt) match. The largest difference at the decision or final-window minimum is 98.1 µV. This is a comparison to saved ngspice results. The new cases use the independent solver.

The default disturbance starts 1.5 µs before the last accepted rise, now at 1,788.5 µs. The five-pulse 45 µs case starts at 1,784.5 and the 232 µs control at 1,778.5. Counting requires no additional crossings on the fine time grid between the coarse samples. Faster transitions could escape both grids.

| Missing final rise with disturbance | 1,052 pF sampled | 1,152 pF sampled | Both loads with count |
|---|---:|---:|---:|
| All 28 earlier fault traces at revised timing | 0 | 0 | 0 |
| Single 152 µs | 0 | 0 | 0 |
| Five 2 µs pulses at 40 µs spacing | 0 | 0 | 0 |
| Five 2 µs pulses at 45 µs spacing | 0 | 1 | 0 |
| Six 2 µs pulses at 40 µs spacing | 7 | 8 | 1 |
| Single 232 µs | 96 | 90 | 186 |
| Intact controls | 101 | 101 | 202 |

Counting removes 15 of the 16 new short-burst admissions. It leaves all 186 long-pulse admissions. The counts are deterministic examples with no statistical interpretation.

## U650 · Separate a hard clamp from a normal release

This proposed extra observation requires two independent threshold histories, each with exactly five ordered transitions through the decision. At every rise, require at least 17 µs between the lower and upper crossings. Assume lower and upper levels of 25% and 75% of a constant supply with an error of ±1 percentage point each and time error of at most 1 µs per recorded crossing. No such measurement path is established on the board.

For a release, let R be the parallel combination of the pull-up string and leakage to PERMIT. Its minimum is 9,654.288 Ω. Both sources are bounded by the rail V. Let B be R124 and P the pin voltage. With up to 1 µA injected on the wire, the static wire bound at fixed P is (B × (V + R × 1 µA) + R × P) / (B + R). Require the wire to start below this bound at the lower crossing. As P increases, the bound increases and the wire cannot cross it from below. A running maximum of P gives the same upper bound if P dips. Ignoring the shunt, charging current into the pin is at most (V − P + R × 1 µA) / (B + R) + 50 nA. This expression decreases with R and B over the crossing range. With B = 9,900 Ω, 952 pF and V = 3 V, even the shortest 26% to 74% rise takes at least **19.30833 µs** to the displayed precision.

For a sustained clamp holding the wire at or above 99% of V throughout the crossing, use B = 10,100 Ω, 1,152 pF, a 990 kΩ shunt in parallel with 1 MΩ and 50 nA leaving the pin. The longest modeled 24% to 76% rise is **14.20301 µs**. The 17 µs split leaves 0.308 µs and 0.797 µs respectively after 2 µs total timestamp uncertainty. The bounds apply only under those starting states and source conditions. In particular a slowly driven wire can evade the test.

## U651 · Check the load and threshold limits

The [loading sweep](loading.cjs) uses the [U566 grid](../j16limit/limit.rs) and an independent implementation of the [two-pole model](../edgewire/simulate.rs). It reproduces all 24 recorded 4 nF boundary times within 1 ps of the rounded table. This numerical agreement says nothing about physical accuracy. The grid crosses 40 line loads, 12 pin and probe combinations, five rails, two pull-up counts, three leakages and 64 component cases.

Over 921,600 paired cases, reaching 76% takes at most 161.976830 µs and falling to 24% takes at most 51.212086 µs. Reserving 1 µs for timestamp error leaves **21.023170 µs rising and 1.787914 µs falling** inside the 184/54 µs propagation budgets. At 23% the slowest fall takes 55.475402 µs and fails even before the timestamp allowance. Added input capacitance, leakage, hysteresis, gate delays and sensing bandwidth must fit the same budgets. These are separate step responses, with no proof of a complete frame over every load.

## U652 · Preserve a failing control

The nine threshold combinations per load use 24/25/26% and 74/75/76%. The two-threshold test accepts all 36 intact cases across both schedules and rejects the 252 earlier and 342 revised disturbance cases on this grid. The shortest intact crossing is 57.95 µs. These counts use different criteria from the 101 single-threshold comparisons above.

A missing final rise with a 1.5 V drive starting at 1,708.5 µs for 30 µs followed by 3 V for 270 µs passes every revised single-threshold and count check and **all 18 two-threshold comparisons**. This violates the hard-clamp premise. Keep the failure in regression. Require a separately effective shutdown path and physical validation of the interface before any release decision.
