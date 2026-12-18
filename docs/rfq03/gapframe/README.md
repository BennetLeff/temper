# Carry the 23 µs interruption into the following cycle · U676

**The extra charge changes the falling edge, but the sampled networks remain inside the timing limits.** The [common command and late withdrawal failures](../gatecheck/README.md) remain. This is a hypothetical receiver calculation. Keep the two boards disconnected and powered tests and manufacturing on hold.

From the repository root run `sh docs/rfq03/gapframe/check.sh` for this study or `sh docs/rfq03/gapframe/review.sh` for the twelve offline groups since U633. The [runner](run.sh) inserts [one additional comparison](gap.h) into temporary copies of the U669–U670 solver and verifies the [transcript](results.txt) via the [hash list](results.sha256) and check script. The new calculation requires C11, libm, patch and shasum. For the other groups also provide C sanitizers, Python 3.9+, Node 18+ and standard shell tools.

## Bounds over the transition window

Keep the [one-sided 1 µs switching window](../gatedframe/README.md) for each commanded change. Use 0.99–1.01 time scaling on each interval. The third release starts at nominal 1,460 µs. The end resistor turns off 352 µs later and returns at a relative 375 µs. The low branches remain open until relative 600 µs.

Even allowing the full microsecond for the preceding release, the first interruption starts after at least 347.48 µs in the settled HIGH topology. At least 221.75 µs in that topology remain after the end contact is restored. The [U670 lower trajectory](../gatedframe/skew.h) starts from the strongest closed equilibrium with PERMIT low. It reached the falling-edge starting floor after 325.7 µs. By 347.48 µs it reaches at least 85.51% on the wire and 83.75% at the pin across all 3,686,400 networks.

The aggregate off-state conductance of three branches of at least 10 MΩ is below even the weakest enabled end path. At these wire voltages the interruption can only reduce the current drawn from the wire. The positive coupling therefore keeps the modulated state between the uninterrupted lower trajectory and the fully open equilibrium used as the U670 ceiling. This remains true after the end resistor returns. Thus neither internal switch edge can cross a 24–76% pin threshold and both coordinates stay inside the starting bounds for the next fall. The following LOW again bounds the next rise. This argument assumes the same fixed linear profiles, passive switching within the stated limits and no charge injection, bounce outside the interval or added sensing load.

## Matched traces

For each network start from the active LOW equilibrium at rise three. Compare the same HIGH with and without the 23 µs interruption at scales 0.99 and 1.01, taking either zero off conductance or three 10 MΩ paths. Preserve both capacitor voltages through the following LOW. These 14,745,600 paired comparisons use synchronized switching. The separate state bounds above cover switching order.

| Quantity | Largest observed value |
|---|---:|
| Extra wire voltage at restoration | 127.909 mV |
| Extra pin voltage at restoration | 100.840 mV |
| Extra pin voltage just before fall three | 2.863 mV |
| Extra pin voltage at the next release | Below 1 nV in the linear model |
| Delay to 24% at fall three | 50.670 µs |

Values are rounded up. The final residual is a numerical comparison and has no claim to physical measurement resolution. This exercise checks the voltage path. A qualified independent command, synchronized current measurement, physical veto and a verified receiver still do not exist in this study.
