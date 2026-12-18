# Whole-frame feedback timing · U653–U655

**The earlier stepped disturbance fails a tighter timing check, but changing its timing defeats that check.** The proposed restriction also rejects half of each [independent-delay profile](../capture/README.md). Keep it experimental. The physical source, input, cable, clock and shutdown path remain unqualified. Keep J4 disconnected and manufacturing and powered tests on hold.

Run `sh docs/rfq03/wholeframe/check.sh` from the repository root with C11, libm, Node 18 or newer, patch, shasum and standard shell tools. The [runner](run.sh) uses temporary copies, verifies the [transcript](results.txt) through the check script and leaves the existing receiver untouched.

## U653 · Carry both capacitor voltages through the train

The [solver](frames.c) uses the two real modes of the [U566 network](../j16limit/limit.rs). Every one of 921,600 passive and load combinations receives two separate fixed source profiles. Each uses the same rail, component tolerances, capacitances, probe and leak resistances throughout.

| Source quantity | Lower drive | Higher drive |
|---|---:|---:|
| Pull-up | Rail − 120 mV | Rail |
| Active PERMIT | 2.4 V at 3 V, otherwise rail − 120 mV | Rail |
| Wire and pin current into nodes | −1 µA, −50 nA | +1 µA, +50 nA |
| Closed return offset | 0 | 100 mV |

Starting from settled closed contact with PERMIT at zero, raise PERMIT and hold the contact closed until the first release. The direct replays pair 0, 40 and 80 µs of this hold with period scales 0.99, 1 and 1.01 respectively. Each propagates the actual pin and wire state through two repetitions of 330/200, 430/500 and 600/330 µs HIGH/LOW. That gives 5,529,600 two-cycle traces and 66,355,200 transitions. Each boundary must remain inside the following separate state bounds.

The conductance equations have nonnegative coupling between the two nodes. A larger starting state gives a componentwise larger trajectory in the same mode. Stepping from closed to open equilibrium increases both voltages monotonically, and stepping from open to closed decreases them. The initial derivatives have the corresponding signs and evolve under that same order-preserving linear system.

- Every rising phase starts between the idle equilibrium and the state obtained by closing from open equilibrium for 198 µs, the shortest LOW. This includes any prelaunch hold from 0 to 80 µs.
- Every falling phase starts between the state obtained by opening from idle for 326.7 µs, the shortest HIGH, and open equilibrium.
- The solver verifies the ordering at every network. In particular, the lower starting state for a fall is above active closed equilibrium, so each subsequent rise starts at or above that equilibrium. These bounds repeat by induction and cover individual width scaling throughout 0.99–1.01.

The largest initial LOW is 0.199717 of the rail. The smallest starting HIGH is 0.866599. Each segment's pin response is a constant plus two exponentials and has at most one internal extremum. The endpoints straddle every threshold from 24% to 76%, so each threshold is crossed exactly once per phase. This numerical enclosure covers the sampled networks under the stated fixed conditions. Changing rails, varying propagation, nonlinear switching, contact bounce and disturbances need separate tests.

## U654 · Check slew, samples and a failure control

For any threshold in that range, the enclosed crossing delays are 1.445–152.314 µs rising and 1.886–50.689 µs falling, rounded outward. Allow ±1 µs timestamp error, 0–130 µs common launch offset and sampling on the next 10 µs tick. For a difference of ticks, round the minimum physical difference down and maximum up. All six startup windows, six cyclic widths, both rise intervals and the first two falls meet [the U644 limits](../risecheck/timing.cjs). The latest third rise is sampled by 1,760 µs and the earliest third fall at 2,050 µs.

For a rising pin P normalized to supply, write its response as `D + u exp(−s t) + z exp(−f t)`, with steady value D and fast rate f greater than slow rate s. The coefficient z is smallest at the greatest starting wire voltage and least starting pin voltage because the pin's own decay rate exceeds s. All 1,843,200 worst coefficients are nonnegative. Then `P′ ≤ s(D − P)`. Integrating from 26% to 74% gives the shortest threshold separation a lower bound of 20.35988 µs. After 2 µs combined error, at least 1.35988 µs remains above the proposed 17 µs screen.

The [23% negative control](../risecheck/README.md) still fails with real residual charge in the model. At 3 V with four sections, a 39 kΩ bridge, the higher drive profile, corner 62, 4 nF wire, 100 pF extra load and no extra shunt, the third fall at unit rate takes 54.952011 µs to reach 23%. This exceeds the 54 µs budget even before timestamp error.

## U655 · Compare two rises on the same line

After the first LOW interval, both subsequent rises start between active closed equilibrium and the upper initial bound from U653. On each network, an opening from active closed equilibrium reaches or exceeds both coordinates of that upper bound within 0.077 µs. By order preservation, the delay to cross the **same fixed threshold** on rises two and three can differ by at most 0.077 µs. Their nominal spacing is 930 µs. Allow ±1% scale and ±1 µs error per timestamp. After 10 µs sampling the spacing must be **910–950 µs**. Two fixed thresholds also yield a maximum difference between the two measured rise durations of 2 × 0.077 + 4 = 4.154 µs. The latter check requires finer timestamps.

The [single additional gate](span.patch) checks only the sampled interval, once during startup. The [line replay](reference.cjs) holds the [U652 solver](../risecheck/line.cjs) fixed and varies the timing of its stepped drive. The [C comparison](receive.c) checks the 401 samples at each of 101 switching thresholds per load with the original and revised observers.

| Input | Sampled spacing, µs | U644 admitted | Extra gate admitted | Rise durations match |
|---|---:|---:|---:|---:|
| Intact | 930 | 202/202 | 202/202 | 18/18 |
| U652 stepped drive | 1,010–1,050 | 202/202 | 0/202 | 0/18 |
| Retimed stepped drive | 910–950 | 202/202 | 202/202 | 18/18 |

The retimed control starts at 1,590 µs with 1.5 V for 56 µs followed by 3 V for 394 µs while the intended final release is missing. The two-threshold counts use the nine U652 level combinations at each pin load, nominal modeled timestamps and the same 17 µs minimum with 2 µs reserve. No immunity or probability follows from these examples.

The tighter interval is incompatible with accepting arbitrary independent edge delays. In each earlier profile, independently choosing opposite extremes on rises two and three rejects 249,696 of 499,392 weighted schedules. Adopting this restriction would require evidence of stable thresholds, repeatable transmission, bounded input delay and an independent shutdown mechanism. No such change is made.
