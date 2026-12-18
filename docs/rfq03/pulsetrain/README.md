# Disturbance tests with the earlier edge cutoff · U625–U627

**The [1,870 µs cutoff](../earlyframe/README.md) rejects the previous 40 and 72 µs cases. Four short pulses can still be mistaken for one sustained HIGH.** A higher assumed switching threshold rejects that example, but a longer pulse can defeat it. Keep J4 disconnected. These simulations neither qualify a receiver nor authorize a board, firmware or manufacturing change.

## U625 · Give the input time to recover

The [earlier study](../pulseguard/README.md) put the last acceptable rise at 1,930 µs. A valid U624 pattern must now be HIGH continuously at all 14 sample ticks from 1,870 to 2,000 µs inclusive. Assuming a missing final rise and an effective sink throughout the disturbance, a single pulse that causes that first HIGH must start no later than 1,870 µs. If it lasts at most 82 µs, at least 48 µs remain until the decision. The [U620 calculation](../pulseguard/results.txt) verified recovery by 48 µs at the sampled corners under its initial charge and loading limits. Reserving another 10 µs for uncertainty leaves 72 µs. The 82 µs figure includes no such allowance.

The [simulation](model.py) uses the U619 biased circuit, command and 30 µs delay with the proposed 600/410/330/200 µs timing. It runs 15 cases per load. The control transmitter either sends the full pattern or stops after four edges, leaving the contact closed. For the remaining tests that last rise stays missing. A hypothetical strong pulse forces the line to the 3 V supply starting at 1,868.5 µs relative to the command. One longer control starts 10 µs earlier. The [compiled observer](sample.c) consumes 401 consecutive readings ending at the decision, with no hardware actions. A reported admission includes current evidence through 2,009 µs.

| Imposed waveform | Admissions at 1,052 pF | Admissions at 1,152 pF |
|---|---:|---:|
| Valid complete pattern | 101 | 101 |
| Missing final rise, no pulse | 0 | 0 |
| Single 2, 22, 40, 72 or 82 µs pulse, each | 0 | 0 |
| Single 100, 120 or 132 µs pulse, each | 11 | 10 |
| Single 132 µs pulse starting 10 µs earlier | 96 | 90 |
| Two or three 2 µs pulses at 40 µs spacing | 0 | 0 |
| Three 2 µs pulses at 50 µs spacing | 0 | 0 |
| Four 2 µs pulses at 40 µs spacing | 7 | 8 |

Each count covers the same 101 fixed thresholds from 0.750 to 2.250 V used in U621. Moving a pulse changes when its rising edge can first be sampled. An earlier start gives a higher threshold more time to cross before the deadline. Counts are deterministic and have no statistical interpretation.

## U626 · Check the entire sample sequence

The four pulses in the [false admission](results.txt) last a combined 8 µs. Stored charge keeps every final sample above 0.800 V in both cases. The smallest of those samples is 0.84910 V without and 0.86370 V with the extra 100 pF. Three pulses at 50 µs spacing instead leave the decision sample above 0.800 V but fail an earlier sample. Both outcomes matter when testing a decoder against a single end reading.

A fixed switching point at 60% of the supply rejects the four-pulse example and accepts both legitimate patterns. The earlier 132 µs pulse still passes. This switching point is a hypothetical design constraint. No such threshold is assumed guaranteed by the installed GPIO.

## U627 · Bound a repeated pulse sequence

The [analytical comparison](bounds.rs) uses the [U566 load grid](../j16limit/README.md) and [two-node equations](../edgewire/simulate.rs). The contact remains closed with the prescribed leakage and offset, PERMIT is held at the rail and the line is forced no higher than the rail. Each pulse is at most 2 µs. Start spacing is at least the stated interval. Before the first disturbance, require the closed sink to have been effective for at least 100 µs from an initial charge at most 50 mV above the supply. The example starts 398.5 µs after the contact closes. Verify actual closure time separately. A burst earlier in a transition needs a different initial bound.

The calculation holds the wire at the supply for the full 2 µs and propagates the pin with its scalar RC response. It then releases the wire to the closed sink for the minimum remaining interval. The voltage at the next start is an affine function of the initial pin voltage. The solver verifies slope below one and adds 10 nV to the fixed point to obtain a repeating upper bound. The 100 µs initial state clears that bound in all sampled cases.

Neither node can leave the upper supply boundary under these sources once it has settled below it. Extending a shorter force to 2 µs can therefore only raise the comparison state. After release the two exponentials give a single peak before the next allowed start. Extra time reduces the pin voltage. The bound thus applies inductively to later pulses and covers the delayed peak between samples. This argument uses linear, lumped elements and fixed conditions for each run.

| Minimum start spacing | Peak as a fraction of the rail | Independent ngspice peak at 3 V |
|---|---:|---:|
| 40 µs | 0.525401 | 1.576200 V |
| 30 µs | 0.549469 | 1.648405 V |
| 20 µs | 0.608387 | 1.825157 V |

Fractions round upward to six decimal places. A switching point of 0.60 times the rail clears the first two modeled peaks. The 20 µs example can cross it. Crossing alone does not establish a valid frame. For all three spacings the largest ratio occurs at 3 V with four pull-up sections, 39 kΩ leakage to PERMIT, 4 nF line load, no probe and U566 corner 52. The [SPICE comparison](contact.cir) uses a 1 mΩ switch, 1 ns edges and that corner. All three measured peaks agree within 10 µV of the analytical calculation.

Run `sh docs/rfq03/pulsetrain/check.sh "$TEMPER_ROOT"` in the integration checkout. It checks 30 traces, the measured observer outputs, 921,600 cases per spacing and nine altered peak records. The new timing and U612 also [accept some of each other's traffic](../earlyframe/README.md). Keep the designs separate. Actual thresholds, hysteresis, fault duration, physical line behavior, independent disable and the complete shutdown time remain open.

## U628 · Check the sample after a spurious HIGH

The 20 µs train can cross a 60% threshold between samples. Its peak occurs before 10 µs from the start of the force in every tested case. By that time the worst upper solution has fallen below **57.503% of the rail**. It keeps decreasing until the next pulse. The same calculation gives at most 53.192% and 51.311% for 30 and 40 µs spacing. These are bounds at 10 µs from the start, including the 2 µs forcing interval.

With a memoryless 60% threshold, direct samples exactly 10 µs apart, and the stated preconditions, a spurious HIGH must occur less than 10 µs after pulse onset. The following sample must then occur before the next allowed onset and after recovery below threshold. The 14 consecutive HIGH readings required to replace the missing rise are impossible in that model. This covers any spacing of at least 20 µs because the shortest spacing defines an upper solution for longer intervals.

The claimed rejection assumes no capture latency or hysteresis. A lower falling threshold could stretch a HIGH, and a different pulse width or frequency requires another calculation. The actual signal path offers no proven switching point at 60% of supply. No bound here covers a sustained fault, a missing sink, startup outside the initial condition or the long disturbance in the table.
