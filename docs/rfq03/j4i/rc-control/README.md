# J4-H ARM residual charge

**Offline comparison only.** This experiment covers the path from U108 through R171, C223 and R159 to U76. The synthetic drive pulses are injected into that path. They are not shown to be reachable through the full contact and supervisor network. Keep the boards disconnected.

## Why a shunt alone is insufficient

With an ideal 3 V drive, 62 µs high, 5 µs low and 62 µs high, the original H network peaks at 1.348 V and 1.994 V. The rising thresholds of U76 at a 3 V supply span 1.48 to 1.92 V. The two short assertions together can produce a rising edge. Thresholds are from [TI SN74LVC1G17 p. 6](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf#page=6). Do not apply these limits to other receiver supplies.

One alternative places a switched discharge path in parallel with C223, active while U108 is low. Model a low-side NMOS behind a series current-limiting resistor with combined on-resistance of 10–15 Ω. No transistor is selected. Compare the original 1 kΩ feed with 1.5 kΩ. The shunt releases immediately on a high command and closes after 20 or 100 ns on a low. These are sensitivity assumptions. At 3.6 V and 10 Ω the initial shunt current could reach 360 mA. Pulse capability, drive loss, MOSFET capacitance, partial supply behavior and rail transients need their own validation.

The [result table](results.txt) shows nominal values, intentionally adverse cases and the limiting peak of an indefinitely repeated pair. The 1.5 kΩ version kept that peak below 1.434 V at all 2,560 grid points with a 5 µs gap. A fully charged 3.6 V capacitor followed by a 5 µs low and a 62 µs high can still reach 1.453 V. The margin is small. With a 0.5 µs gap the second pulse reached 1.977 V. An open shunt, missed low, or capacitance loss can independently defeat the filter. A permanently conducting shunt blocks the positive control.

The grid varies the drive high over 2.7, 3.0, 3.3 and 3.6 V and low over 0 and 0.2 V. Other inputs are ±1% feed and pull-down resistance, 0 or 50 Ω source resistance, 80–120 nF in 10 nF steps, ±10 µA current injection, and both endpoints of each shunt range above. The 60 nF example lies outside that grid. None of these choices bounds a real assembly.

The [Rust check](screen.rs) integrates each first-order segment exactly. It computes the periodic fixed point from the affine pulse recurrence. Voltage-controlled switch decks use 1 ns drive and switch transition times in ngspice 45.2. Eleven comparisons run at 20 ns and 5 ns maximum simulation steps. All three voltage measurements must agree between runs within 1 mV and with the analytic model within 3 mV.

## Digital comparison

Prefer clearing the history on each low and qualifying a continuous high using a bounded clock. For example, an eight-stage shift register can clock ones through while the assertion remains high. Every low must asynchronously clear all stages, including lows between clock edges. Use a synchronized clear release and retain direct asynchronous vetoes. An illustrative device is the [SN74LV164A](https://www.ti.com/lit/ds/symlink/sn74lv164a.pdf#page=6). Table 6.7 specifies at least 5 ns clear-low width and 2.5 ns clear-release setup at 3.3 V ±0.3 V. Real timing also needs routing, propagation, setup and metastability margins.

The model counts the earliest coincident rising edge, gives clear priority on withdrawal and excludes any synchronizer latency. It sweeps 9,500–10,500 ns clock periods in 25 ns increments, every integer-ns offset in a period and low gaps of 50, 500, 5,000 and 20,000 ns. Two 62 µs highs failed to assert the final stage in all 1,640,000 ideal asynchronous-clear cases. Each successful continuous high needs seven complete periods after its first edge. The 100 µs control asserted for all 410,000 phases. A sampled-only reset sometimes missed the low, and an 8,000 ns clock period admitted all phases despite asynchronous reset. H does not establish this frequency envelope. The chosen timing is an experiment, not a system deadline.

The experiment does not prove rejection of gaps too short to reach every clear pin, a clock stuck or running fast, skewed resets, false permissions or a delayed stale command. It does not qualify a supervisor or authorize layout or manufacture.

## Replay

Run with Rust and ngspice 45.2, pointing to the H source directory with its sibling j4g directory.

```sh
sh check.sh /path/to/docs/rfq03/j4h
```

The runner checks the pinned H and G tables, repeats the original H deck, then verifies the new table from temporary copies. No source edits or powered tests are performed.
