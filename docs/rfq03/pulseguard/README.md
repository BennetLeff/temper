# A missing final rise at startup · U619–U621

**One 2 µs simulated pulse can complete the earlier feedback pattern after the transmitter stops sending.** Moving the last acceptable rise earlier removes that example. A 40 µs pulse still defeats the new timing in the simulation. Keep J4 disconnected, keep the independent inhibit and hold manufacturing. These are host and circuit models. No controller code runs on hardware.

## U619 · Reproduce a false admission

The [previous pulse study](../j16limit/README.md) measured a 2 µs disturbance at the instant it ended. The [new ngspice simulation](pulse.cir) follows the stored charge through the decision. It connects the same two-node filter to a hypothetical conducting floating contact. The switch opens for the first two HIGH intervals, then stays closed. There is no transmitted fifth edge.

In this stress case the 3 V supply feeds four surviving pull-up sections totaling 12,830.4 Ω. A 39 kΩ path connects to PERMIT. The closed switch and limiter total 2,029.6 Ω to a 100 mV return. Line and pin currents add 1 µA and 50 nA. R124 is 10.1 kΩ, R123 is 1.01 MΩ, and line capacitance is 4 nF. GPIO35 sees 1,052 pF including the assumed pin capacitance, with or without another 100 pF. These are [U566 model corners](../j16limit/limit.rs). They do not specify actual input thresholds at 3 V.

The command occurs 2 ms into each trace. PERMIT follows by 50 µs and launch by another 50 µs. The [short-first pattern](../framespan/README.md) has no added delay. The [long-first pattern](../phaseorder/README.md) uses its proposed 30 µs common delay. Each disturbance forces the connector to the supply through a hypothetical 1 mΩ switch, starting 1.5 µs before that format's last acceptable sample for the fifth edge. The stimulus tests the observer. It does not predict field interference, fault energy or safe device currents.

At a fixed illustrative 0.800 V threshold and 1,152 pF, the [two compiled observers](sample.c) saw the following edges in µs relative to the command. The decision is at 2,000 µs.

| Observer and pulse | First four edges | Last rise | Next fall | GPIO at decision | Admitted |
|---|---|---:|---:|---:|---|
| U593, 2 µs | 120, 500, 670, 1,330 | 1,980 | 2,020 | 1.09006 V | Yes |
| U612, 2 µs | 150, 760, 1,220, 1,580 | 1,930 | 1,970 | 0.61760 V | No |
| U612, 22 µs | Same | 1,930 | 2,000 | 0.72019 V | No |
| U612, 40 µs | Same | 1,930 | 2,020 | 1.02896 V | Yes |
| U612, 72 µs | Same | 1,930 | 2,050 | 2.96601 V | Yes |

At 1,152 pF the pin is still rising just after the 2 µs pulse. It reaches 1.37929 V at the following sample. The 40 µs stimulus ends over 31 µs before admission, so limiting attention to a pulse still present at the decision would miss that failure too.

## U620 · Bound recovery from one disturbance

U612 requires the fifth HIGH sample by 1,930 µs. Assume a continuously functioning sink after the fourth transition, a missing final rise, and no other false HIGH. Any single forcing interval responsible for the fifth edge must have started by 1,930 µs. After a 2 µs pulse at least 68 µs remain until the decision, compared with 18 µs under U593. After 22 µs, U612 has at least 48 µs left.

The [calculation](recovery.rs) exercises the existing U565 falling transition on 921,600 combinations per time. These are 12 pin loading profiles, 40 line capacitances from 100 to 4,000 pF, five supplies, two pull-up counts, three bridges and 64 component corners. Both nodes start at the supply plus 50 mV, which bounds the modeled post-pulse states. In the [linear network](../edgewire/simulate.rs), each node's derivative increases with the other node's voltage. A lower initial state cannot overtake the upper solution. Both derivatives start negative in the upper solution and remain nonpositive by the same comparison applied to the derivatives. The measured margin is 25% of the supply minus the pin voltage.

| Time after forcing ends | Minimum modeled LOW margin |
|---|---:|
| 18 µs | −1.098396 V |
| 47 µs | −0.009320 V |
| 48 µs | +0.001038 V |
| 68 µs | +0.111605 V |

This bounds the sampled corners for a single pulse up to 22 µs at the input under the stated assumptions. The 48 µs case leaves only about 1 mV. It assumes the pin level is sampled directly and immediately. It assigns no additional delay to capture or synchronization. Repeated disturbances, loss of sink drive, overshoot, distributed cables, rail changes or a stuck input require separate tests. The negative margins alone do not establish false admission.

## U621 · Verify both observers and keep the counterexample

Run `sh docs/rfq03/pulseguard/check.sh "$TEMPER_ROOT"` from the integration checkout. The [runner](run.sh) applies each verified timing patch to temporary copies. It uses ngspice with a 50 ns maximum time step and linearly interpolates to 10 µs observer ticks. Each fixed switching threshold from 0.750 through 2.250 V in 15 mV increments sees the complete idle interval, command, decision and following 50 µs. These 101 deterministic cases are neither probabilities nor a model of hysteresis. The additional 0.800 V witness checks individual edge times and expiry under ASan and UBSan.

In the [results](results.txt), the five count columns cover short-first with a 2 µs pulse, long-first with a 2 µs pulse, long-first with the listed longer pulse, then both missing-rise controls with no disturbance. U593 admitted its 2 µs case at 11 thresholds without added load and 10 with it. U612 rejected both the 2 and 22 µs cases across the sweep. It admitted the 40 and 72 µs cases at 11 and 10 thresholds respectively for the two loads. Both observers rejected the other timing format and the undisturbed missing edge. Later trips cannot undo an earlier release. A supervised independent shutdown path and a measured disturbance envelope remain necessary.
