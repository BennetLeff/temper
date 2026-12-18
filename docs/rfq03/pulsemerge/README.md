# What a missed clock pulse looks like · U715–U717

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep J4 disconnected. Manufacturing and powered testing remain on hold.**

**A clock can lose a whole pulse without exceeding the old maximum level duration.** The [prior interval model](../clockbounds/README.md) assumes an invalid interval cancels the grant. This calculation asks when a missing pulse actually produces such an interval. Run `sh docs/rfq03/pulsemerge/check.sh` for the [Rust calculation](bounds.rs) and [results](results.txt).

## U715 · Separate nominal operation from a fully suppressed level

If the opposite level disappears entirely and timing otherwise stays fixed, two HIGHs and the intervening LOW become one uninterrupted HIGH. Nominal 100/150 and 100/163 ns clocks yield 350 and 363 ns. The 0.90 V threshold can miss either case. A 0.75 V ceiling separates these nominal examples, yet a 72/110 ns clock can lose a LOW and produce only 0.733 V after 254 ns at the fast RC corner. Checking only nominal clocks overstates coverage.

Use the previous 65 ns HIGH and 100 ns LOW minima for **valid underlying** intervals. A complete loss now makes the merged HIGH at least 230 ns or the merged LOW at least 265 ns. This argument requires uninterrupted observation at the register, a verified initial discharge and retained rejection of earlier bad levels. A shortened level that still discharges a capacitor is a different case.

## U716 · Compare hypothetical upper thresholds

Keep the 3 V supply, 990–1,010 Ω charge resistor, 950–1,050 pF capacitor, 10 Ω discharge switch and ±2 ns effective timing error. Allow ±1 ns additional variation around nominal widths. A healthy level lasts at most 164 ns. With an initial voltage up to 38 mV, even the fastest charge for 166 ns reaches only 0.517260 V. A merged level charging from zero for at least 228 ns at the slow corner reaches at least 0.580359 V.

The full threshold interval must fit strictly between those voltages. With an assumed ±10 mV spread, centers 528–570 mV pass on a 1 mV grid. Maximizing the smaller time margin picks **550 mV**. This gives 8.654 ns before an early trip on the longest nominal input and 8.886 ns before the shortest merged level ends. The calculation checks the voltage inequalities separately from the time inequalities at each grid point.

This is an illustrative sensitivity screen. The margins exclude comparator and lock propagation, noise, supply variation, hysteresis and timing uncertainty beyond the assumptions. They do not establish that permission is withdrawn in time. An upper trip also narrows the set of usable slow clocks.

## U717 · Check the initialization assumption

The endpoint sweep tests 6,912 paired intact and merged histories. It varies R, C, interval errors, trip thresholds, both nominal clocks, polarity, three widths and the preceding capacitor voltage. It also checks 64 limiting merges from initial voltages of 0 or 38 mV. The lower thresholds use their most restrictive 0.26 and 0.37 V values for the intact cases.

Extending the independent width variation to ±2 ns is conditional. A 98 ns HIGH observed 2 ns early at the slow corner reaches 0.259641 V from zero and misses the 0.26 V minimum. Starting from the divider floor instead yields 0.286507 V. Do not credit the divider floor until startup and reset conditions are established. No claim is made about immunity to an unobserved branch failure or to common false commands.
